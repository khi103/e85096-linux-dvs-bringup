"""Private Mali-G52 OpenCL renderer. Fixed kernel, fixed shapes, bounded local IPC."""
from contextlib import ExitStack, contextmanager
import ctypes as C
import json
import os
from pathlib import Path
import re
import socket
import stat
import struct
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
if __name__ == '__main__':
    sys.path.insert(0,str(HERE))
from device_health import actual, need, read

PIXELS = 480 * 360
OPENCL = '/opt/e850-gpu-r38p0/libOpenCL.so.2.1.0'
DIRECTORIES = '/opt/e850-gpu-r38p0-deps:/opt/e850-gpu-r38p0'
FILES = {
    OPENCL:'9c8aa0becf6596838d86b00041c2834b05cf295b87cfad2284450f199e40184e',
    '/opt/e850-gpu-r38p0/libmali.so.0.38.0':'65e2a9a53c2ae23946069fad81bea2baf2f3519b5077e32ac35782fdf3e1c9f2',
    '/opt/e850-gpu-r38p0-deps/libdrm.so.2.4.0':'2d9d3c8d24be2cabf6ff8af026928ffc6b1f7782d4b8f19f859f6a0918a40ab3',
}
V,U,I,Z,L,B = C.c_void_p,C.c_uint32,C.c_int32,C.c_size_t,C.c_uint64,C.c_char_p
PV,PU,PI,PZ = (C.POINTER(x) for x in (V,U,I,Z))


def private_runtime():
    for directory in DIRECTORIES.split(':'):
        p = Path(directory)
        need(p.resolve(strict=True)==p and p.is_dir() and p.stat().st_uid==0
             and stat.S_IMODE(p.stat().st_mode)==0o700, 'GPU library directory')
    for name, digest in FILES.items():
        info = os.stat(name)
        need(info.st_uid==0 and not info.st_mode & 0o022 and actual(name)==digest,
             'GPU runtime digest '+Path(name).name)


def mapped():
    paths = set()
    for line in Path('/proc/self/maps').read_text().splitlines():
        fields = line.split(None,5)
        if len(fields)==6 and Path(fields[-1]).name.lower().startswith(('libmali.','libopencl.','libdrm.')):
            paths.add(fields[-1])
    need(paths == FILES.keys(),'loaded Mali/OpenCL/DRM runtime')
    dev = Path('/dev/mali0').stat()
    need(stat.S_ISCHR(dev.st_mode) and read('/sys/class/misc/mali0/dev') ==
         f'{os.major(dev.st_rdev)}:{os.minor(dev.st_rdev)}','Mali character device')
    for p in Path('/proc/self/fd').iterdir():
        try:
            st = p.stat()
        except FileNotFoundError:
            continue
        if stat.S_ISCHR(st.st_mode) and st.st_rdev==dev.st_rdev:
            return
    raise RuntimeError('no open Mali device')


class OpenCL:
    def __init__(self,stack):
        self.stack = stack
        self.lib = C.CDLL(OPENCL,mode=os.RTLD_LOCAL|os.RTLD_NOW)
        need(C.sizeof(V)==8 and C.sizeof(L)==8 and C.sizeof(U)==4,'OpenCL ABI')
        n = U()
        self.call('GetPlatformIDs',[U,PV,PU],0,None,C.byref(n))
        need(0<n.value<=8,'OpenCL platform count')
        platforms = (V*n.value)()
        self.call('GetPlatformIDs',[U,PV,PU],n,platforms,None)
        found = []
        for p in platforms:
            rc = self.fn('GetDeviceIDs',I,[V,L,U,PV,PU])(p,4,0,None,C.byref(n))
            if rc == -1:
                continue
            need(rc==0 and 0<n.value<=8,'OpenCL GPU enumeration')
            devices = (V*n.value)()
            self.call('GetDeviceIDs',[V,L,U,PV,PU],p,4,n,devices,None)
            for d in devices:
                name,vendor = (self.text(d,i) for i in (0x102b,0x102c))
                kind = L()
                self.call('GetDeviceInfo',[V,U,Z,V,PZ],d,0x1000,8,C.byref(kind),None)
                if re.search(r'\bMali[- ]G52\b',name,re.I) and 'arm' in vendor.lower() and kind.value==4:
                    found.append((p,d,name,vendor))
        need(len(found)==1,'unique ARM Mali-G52 required')
        p,d,name,vendor = found[0]
        self.info = dict(name=name, vendor=vendor, driver=self.text(d,0x102d),
                         version=self.text(d,0x102f),type=4)
        props = (C.c_ssize_t*3)(0x1084,p,0)
        device = (V*1)(d)
        ctx = self.make('Context','Context',[V,U,PV,V,V],props,1,device,None,None)
        mapped()
        self.queue = self.make('CommandQueue','CommandQueue',[V,V,L],ctx,d,2)
        source = (HERE/'events.cl').read_bytes()
        need(1<=len(source)<8192,'polarity program size')
        lines = (B*1)(source)
        lengths = (Z*1)(len(source))
        prog = self.make('ProgramWithSource','Program',[V,U,C.POINTER(B),PZ],ctx,1,lines,lengths)
        rc = self.fn('BuildProgram',I,[V,U,PV,B,V,V])(prog,1,device,b'',None,None)
        if rc:
            buf=C.create_string_buffer(8192)
            self.call('GetProgramBuildInfo',[V,V,U,Z,V,PZ],prog,d,0x1183,len(buf),buf,None)
            raise RuntimeError('kernel build '+str(rc)+' '+buf.value[:1200].decode(errors='replace'))
        self.kernel = self.make('Kernel','Kernel',[V,B],prog,b'polarity')
        self.src = self.make('Buffer','MemObject',[V,L,Z,V],ctx,4,PIXELS,None)
        self.out = self.make('Buffer','MemObject',[V,L,Z,V],ctx,2,3*PIXELS,None)
        for i,mem in enumerate((self.src,self.out)):
            self.call('SetKernelArg',[V,U,Z,V],self.kernel,i,C.sizeof(mem),C.byref(mem))
        self.rgb = C.create_string_buffer(3*PIXELS)
        self.shape = (Z*2)(480,360)
        self.stack.callback(self.call,'Finish',[V],self.queue)

    def fn(self,name,ret,types):
        f=getattr(self.lib,'cl'+name)
        f.restype,f.argtypes = ret,types
        return f

    def call(self,name,types,*args):
        status=self.fn(name,I,types)(*args)
        need(status==0,'cl'+name+' '+str(status))

    def text(self,dev,key):
        buf=C.create_string_buffer(512)
        self.call('GetDeviceInfo',[V,U,Z,V,PZ],dev,key,len(buf),buf,None)
        return buf.value.decode('ascii')

    def make(self,api,release,types,*args):
        err = I(-999)
        item = V(self.fn('Create'+api,V,types+[PI])(*args,C.byref(err)))
        need(item and err.value==0,'clCreate'+api+' '+str(err.value))
        self.stack.callback(self.call,'Release'+release,[V],item)
        return item

    def render(self,source):
        need(len(source)==PIXELS,'GPU input length')
        transfer = [V,V,U,Z,Z,V,U,PV,PV]
        event = V()
        self.call('EnqueueWriteBuffer',transfer,self.queue,self.src,1,0,PIXELS,source,0,None,None)
        self.call('EnqueueNDRangeKernel',[V,V,U,PZ,PZ,PZ,U,PV,PV],
                  self.queue,self.kernel,2,None,self.shape,None,0,None,C.byref(event))
        need(event,'missing GPU event')
        try:
            self.call('EnqueueReadBuffer',transfer,self.queue,self.out,1,0,len(self.rgb),
                      self.rgb,0,None,None)
            self.call('Finish',[V],self.queue)
            status=I(-1)
            self.call('GetEventInfo',[V,U,Z,V,PZ],event,0x11d3,4,C.byref(status),None)
            need(status.value==0,'GPU command incomplete')
            start,end = L(),L()
            for value,key in ((start,0x1282),(end,0x1283)):
                self.call('GetEventProfilingInfo',[V,U,Z,V,PZ],event,key,8,C.byref(value),None)
            need(0 < start.value <= end.value,'GPU timestamp order')
            return self.rgb.raw,end.value-start.value
        finally:
            self.call('ReleaseEvent',[V],event)


def receive(sock,size,channel='GPU'):
    buf=bytearray()
    while len(buf)<size:
        piece=sock.recv(size-len(buf))
        need(piece,channel+' IPC closed')
        buf.extend(piece)
    return bytes(buf)


def serve(sock):
    sock.settimeout(90)
    with ExitStack() as resources:
        renderer=OpenCL(resources)
        identity=json.dumps(renderer.info,sort_keys=True).encode()
        sock.sendall(struct.pack('<I',len(identity))+identity)
        while True:
            op=receive(sock,1)
            if op==b'Q':
                break
            need(op==b'R','GPU command')
            raw,ns=renderer.render(receive(sock,PIXELS))
            sock.sendall(struct.pack('<Q',ns)+raw)
        mapped()
    sock.sendall(b'DONE')


class Client:
    def __init__(self,sock):
        self.sock=sock
        size,=struct.unpack('<I',receive(sock,4))
        need(8<=size<=2048,'GPU identity frame')
        self.info=json.loads(receive(sock,size))
        need(self.info['type']==4 and 'arm' in self.info['vendor'].lower()
             and re.search(r'\bMali[- ]G52\b',self.info['name'],re.I),'GPU handshake')
        sock.settimeout(3)
        self.count=0

    def render(self,source):
        need(type(source) is bytes and len(source)==PIXELS,'GPU plane')
        begin=time.monotonic_ns()
        self.sock.sendall(b'R'+source)
        kernel,=struct.unpack('<Q',receive(self.sock,8))
        rgb=receive(self.sock,3*PIXELS)
        total=time.monotonic_ns()-begin
        need(0<=kernel<=total and total>0,'GPU duration')
        self.count+=1
        return rgb,total,kernel


@contextmanager
def service(directory):
    private_runtime()
    with tempfile.TemporaryDirectory(dir=directory,prefix='mali-') as temp, ExitStack() as stack:
        a,b=socket.socketpair()
        stack.callback(a.close)
        stack.callback(b.close)
        a.settimeout(25)
        env=dict(PATH='/usr/bin:/bin',LC_ALL='C',HOME=temp,TMPDIR=temp,XDG_CACHE_HOME=temp,
                 LD_LIBRARY_PATH=DIRECTORIES)
        cmd=['/usr/bin/python3','-IB',str(HERE/'gpu.py'),'--renderer',str(b.fileno())]
        p=subprocess.Popen(cmd,env=env,pass_fds=(b.fileno(),),stdin=subprocess.DEVNULL,
                           cwd=temp,stdout=subprocess.DEVNULL)
        b.close()
        try:
            client=Client(a)
            yield client
            a.sendall(b'Q')
            need(receive(a,4)==b'DONE' and p.wait(timeout=5)==0,'GPU release')
        finally:
            a.close()
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                # This child owns only the private compute context.
                p.terminate()
                p.wait(timeout=5)
                raise


if __name__=='__main__':
    need(sys.flags.isolated and os.geteuid()==0 and len(sys.argv)==3 and
         sys.argv[1]=='--renderer' and os.environ.get('LD_LIBRARY_PATH')==DIRECTORIES,
         'renderer environment')
    with socket.socket(fileno=int(sys.argv[2])) as sock:
        need(sock.family==socket.AF_UNIX and struct.unpack('3i',sock.getsockopt(
             socket.SOL_SOCKET,socket.SO_PEERCRED,12))[:2]==(os.getppid(),0),'renderer peer')
        serve(sock)
