"""Binding to the checked packet decoder. Capture never awaits the desktop."""
import ctypes as C
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import mmap
from pathlib import Path
import statistics
import time

from device_health import need

HERE = Path(__file__).resolve().parent
PIXELS, GRID, DMA = 480*360, 160*120, 8192*128
CALIBRATION = '200ec5ced1dd15afbe13abe0e94431a66d6b4d5a1b38d881058cdb7d85cddf78'
NAMES = ('buffers rows words on off supported columns refs subs ends first_us last_us '
         'elapsed_us wraps frame min_step max_step prefix bad_row bad_word error').split()
ERRORS = ('OK length empty-row unknown-packet column group sub-time scan-gap end-gap '
          'missing-context padding clock callback').split()
P = C.c_void_p
SINK = C.CFUNCTYPE(C.c_int,P,C.c_uint64,P)


def native(path=HERE/'events.so'):
    lib=C.CDLL(str(path))
    for name,ret,args in (
        ('size', C.c_size_t, []),('init',None,[P]),('bind',None,[P,SINK,P]),
        ('feed',C.c_int,[P,P,C.c_size_t]),('metrics',C.POINTER(C.c_uint64),[P]),
        ('map',P,[P]),('grid',P,[P]),('rgb',None,[P,P]),
        ('scrub',C.c_int,[P,C.c_size_t,C.c_int]),
        ('band',C.c_int,[P,C.c_uint]),('collect',C.c_int,[C.c_uint,P,P,P,P]),
        ('preview',C.c_int,[P,C.c_uint]),
        ('fast_view',C.c_int,[P]),
    ):
        f=getattr(lib,'dvs_'+name)
        f.restype,f.argtypes=ret,args
    need(300000<lib.dvs_size()<800000,'decoder ABI')
    return lib


def scrub_check(lib):
    with mmap.mmap(-1,2*DMA) as area:
        addr=C.addressof(C.c_char.from_buffer(area))
        need(lib.dvs_scrub(addr,len(area),1)==0,'clear initialized mapping')
        need(area[:DMA]==bytes(DMA) and area[DMA:]==b'\xa5'*DMA,'initial extent')
        area[0]=area[DMA-1]=0xeb
        need(lib.dvs_scrub(addr,len(area),0)==0 and not area[0] and not area[DMA-1],
             'clear reused mapping')
        area[-1]=0
        need(lib.dvs_scrub(addr,len(area),0)==-2,'detect overrun')


@dataclass(frozen=True)
class Slice:
    us: int
    pixels: bytes
    grid: bytes
    on: int
    off: int
    kept: int


class Decoder:
    def __init__(self,lib,fast=False):
        self.lib=lib
        self.storage=C.create_string_buffer(lib.dvs_size())
        self.ptr=C.addressof(self.storage)
        self.callback=SINK(self.slice)
        self.lib.dvs_init(self.ptr)
        self.step=30000 if fast else 60000
        if fast:
            need(self.lib.dvs_fast_view(self.ptr)==0,'preview timing')
        self.lib.dvs_bind(self.ptr,self.callback,None)
        self.fault=None
        self.previous=(0,0,0)
        self.ready=[]
        self.windows=0
        self.elapsed=0
        self.last_edge=0
        self.last_ends=0
        self.gap=0
        self.maximum_ns=0

    def metrics(self):
        return dict(zip(NAMES,self.lib.dvs_metrics(self.ptr)[:len(NAMES)]))

    def slice(self,p,us,arg):
        try:
            need(self.ptr==p and arg is None and us==self.last_edge+self.step
                 and len(self.ready)<32,'window order/overload')
            a=self.lib.dvs_metrics(p)[3:6]
            delta=tuple(i-j for i,j in zip(a,self.previous))
            self.ready.append(Slice(us,C.string_at(self.lib.dvs_map(p),PIXELS),
                                    C.string_at(self.lib.dvs_grid(p),8*GRID),*delta))
            if us%60000==0:
                self.previous=a
            self.last_edge=us
            return 0
        except BaseException as e:
            self.fault=e
            return 1

    def feed(self,data):
        need(type(data) is bytes,'packet storage')
        start=time.monotonic_ns()
        rc=self.lib.dvs_feed(self.ptr,data,len(data))
        self.maximum_ns=max(self.maximum_ns,time.monotonic_ns()-start)
        if self.fault is not None:
            raise self.fault
        stats=self.metrics()
        need(rc==0,f'packet {ERRORS[rc]} row={stats["bad_row"]} word={stats["bad_word"]}')
        if self.elapsed==stats['elapsed_us'] or self.last_ends==stats['ends']:
            self.gap+=1
        else:
            self.gap=0
        need(self.gap<3,'sensor clock or frame number stalled')
        self.elapsed,self.last_ends=stats['elapsed_us'],stats['ends']
        frames,self.ready=self.ready,[]
        self.windows+=sum(f.us%60000==0 for f in frames)
        return frames

    def verified(self):
        s=self.metrics()
        return (s['buffers']>=16 and s['rows']==128*s['buffers'] and not s['error']
                and s['subs']>=200 and s['ends']>=200 and s['refs']>0
                and self.windows>=2 and s['on']>0 and s['off']>0 and s['supported']>0
                and 247<=s['min_step']<=s['max_step']<=741)


class Parallel:
    """Four independent column bands see the same packet headers and scan boundaries."""
    def __init__(self,lib,fast=False):
        self.lib=lib
        self.bands=[Decoder(lib,fast) for _ in range(4)]
        for i,part in enumerate(self.bands):
            need(lib.dvs_band(part.ptr,i)==0,'column range')
        self.pool=ThreadPoolExecutor(max_workers=3,thread_name_prefix='DVS columns')
        self.windows=self.maximum_ns=0
        self.totals=self.bands[0].metrics()
        self.map=C.create_string_buffer(PIXELS)
        self.grid=C.create_string_buffer(8*GRID)
        self.mode=0

    def preview(self,mode):
        need(type(mode) is int and 0<=mode<=2,'preview setting')
        if mode!=self.mode:
            for part in self.bands:
                need(self.lib.dvs_preview(part.ptr,(0,6000,3000)[mode])==0,'preview range')
            self.mode=mode

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.pool.shutdown(wait=True,cancel_futures=True)

    def metrics(self):
        return self.totals.copy()

    def verified(self):
        return Decoder.verified(self)

    def feed(self,data):
        start=time.monotonic_ns()
        pending=[self.pool.submit(part.feed,data) for part in self.bands[1:]]
        frames=[self.bands[0].feed(data)]+[job.result() for job in pending]
        counts=[part.metrics() for part in self.bands]
        for name in NAMES:
            if name in ('on','off','supported'):
                self.totals[name]=sum(c[name] for c in counts)
            else:
                need(all(c[name]==counts[0][name] for c in counts[1:]),'band metadata '+name)
                self.totals[name]=counts[0][name]
        out=[]
        for group in zip(*frames,strict=True):
            edge=group[0].us
            for i,f in enumerate(group):
                need(f.us==edge and self.lib.dvs_collect(i,f.pixels,f.grid,self.map,self.grid)==0,
                     'band time or geometry')
            out.append(Slice(edge,self.map.raw,self.grid.raw,sum(f.on for f in group),
                             sum(f.off for f in group),sum(f.kept for f in group)))
        self.windows+=sum(f.us%60000==0 for f in out)
        self.maximum_ns=max(self.maximum_ns,time.monotonic_ns()-start)
        return out


def samples():
    # Isolated edges, dense input, polarity combinations, and deterministic noise.
    yield bytes(PIXELS)
    yield bytes([1,2,3,4,5,6,7,0])*(PIXELS//8)
    seed=hashlib.sha256(b'e850-96:dvs:rgb:1').digest()
    block=hashlib.shake_256(seed).digest(PIXELS)
    for keep in (5,25,85,195):
        lut=bytes(((v%3+1)|(v&4)) if v<keep else 0 for v in range(256))
        yield block.translate(lut)


class Renderer:
    def __init__(self,lib,gpu,guard):
        self.lib,self.gpu,self.guard=lib,gpu,guard
        self.buf=C.create_string_buffer(3*PIXELS)
        self.cpu_ns=self.gpu_ns=self.kernel_ns=0
        self.cpu_count=self.gpu_count=self.compared=0
        self.benchmark=None
        self.sequence=0
        self.backend=''

    def cpu(self,pixels):
        need(type(pixels) is bytes and len(pixels)==PIXELS,'CPU plane')
        start=time.monotonic_ns()
        self.lib.dvs_rgb(pixels,self.buf)
        rgb=self.buf.raw
        self.cpu_ns=time.monotonic_ns()-start
        self.cpu_count+=1
        return rgb

    def mali(self,pixels):
        self.guard.check()
        rgb,self.gpu_ns,self.kernel_ns=self.gpu.render(pixels)
        self.guard.check()
        self.gpu_count+=1
        return rgb

    def compare(self,pixels):
        a=self.cpu(pixels)
        b=self.mali(pixels)
        need(a==b,'Mali RGB mismatch')
        self.compared+=1
        return b

    def calibrate(self):
        need(self.benchmark is None,'renderer already calibrated')
        digest=hashlib.sha256()
        times=[]
        for image in samples():
            digest.update(self.compare(image))
            times.append((self.cpu_ns,self.gpu_ns,self.kernel_ns))
        cpu,gpu,kernel=(int(statistics.median(col)) for col in zip(*times[1:]))
        need(digest.hexdigest()==CALIBRATION,'calibration reference digest')
        self.benchmark=dict(cpu_ns=cpu,gpu_ns=gpu,kernel_ns=kernel,sha256=digest.hexdigest(),
                            pairs=self.compared,preferred='Mali' if gpu<cpu else 'CPU')
        return self.benchmark

    def render(self,pixels):
        need(self.benchmark is not None,'renderer not calibrated')
        self.sequence+=1
        # A sampled pair keeps real GPU processing and a correctness check even
        # when crossing the process boundary costs more than this small image.
        if self.sequence%16==1:
            self.backend='Both'
            return self.compare(pixels)
        if self.benchmark['preferred']=='Mali':
            self.backend='Mali'
            return self.mali(pixels)
        self.backend='CPU'
        return self.cpu(pixels)

    def stats(self):
        return dict(cpu_us=self.cpu_ns//1000, gpu_us=self.gpu_ns//1000,
                    kernel_us=self.kernel_ns//1000, cpu=self.cpu_count,gpu=self.gpu_count,
                    compared=self.compared, backend=self.backend,
                    preferred=self.benchmark['preferred'])
