"""Read-only platform health, live kernel records and DVS state transitions."""
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import threading
import time

import device_health as device
from device_health import need, read

MODULE = Path('/sys/module')
PLATFORM = Path('/sys/bus/platform/devices')
I2C = Path('/sys/bus/i2c/devices')
SENSOR = PLATFORM/'14410000.is_sensor1'
CORE = PLATFORM/'14430000.exynos_is'
MALI = Path('/sys/devices/platform/11500000.mali')
CPU = Path('/sys/devices/system/cpu/cpufreq')
CIS = MODULE/'is_cis_s5krc1s/parameters/dvs_status'
CAMERA_MODULES = ('fimc_is','is_cis_ov5647','is_cis_s5krc1s','e850_dvs_ports','dvs','dvs_power')
PARAMETERS = dict(crc_keep='0',crc_count='0',err_stop='10',speed='0',settle='0')
BAD = re.compile(
    r'E850_DVS_STOP|E850_CORE STOP|CSIS_ERR_|DTP detected|System MMU fault|SysMMU.*fault|'
    r'VRESOL.*mismatch|(?:CSI|CAMERA|VC0).*(?:CRC error|ECC error|overflow|lost interrupt|'
    r'overlapped|NDONE|already DMA enabled|fail\(-\d+\))|'
    r'RAW (?:VC0 .*?(?:mismatch|out of range|without stream)|force|forced)|'
    r'queued buffer is not empty|dvfs table is NOT selected|already DMA enabled|'
    r'is_sensor_g_module.*(?:NULL|fail)|is_sensor_[im]clk_(?:on|off).*fail|'
    r'is_sensor_gpio_(?:on|off).*fail|v4l2_(?:module|csi)_call.*is fail|'
    r'sensor stream off is failed|is_sensor_stop:.*ischain is NULL|'
    r'csis_flush_vc_buf_done.*(?:fail|ldr_framemgr)|(?:csi|sensor).*tag.*(?:fail|error|-22)|'
    r'is_video_poll is fail|is_i2c_pin_config: Failed|wq_csis_dma is being delayed|'
    r'17000040\.devfreq_cam.*(?:failed set frequency|power domain .* is offed|failed get freq)|'
    r'overlapped interrupt|interrupt lost|no Shot|NDONE\(|ownership mismatch|late shot|'
    r'Lost (?:start|end)|frame was done with error|GPIO.*already requested|'
    r'GPU.*(?:fault|reset failed|power on failed)|I/O error|firmware panic',re.I)
DMA = re.compile(r'\[CSI(\d+)\]\[VC0\]\[F(\d+)\] DMA (on|off) \[(\d+)/(\d+)/(\d+)\]')
FORMAT = re.compile(r'\[CSI(\d+)\]\[VC0\] DMA format\(([0-9a-f]+)\) \(size: (\d+), (\d+)\)',re.I)
LINK = re.compile(r'\[CSI(\d+)\] settle\((\d+)x(\d+)@(\d+)\) = (\d+), speed\((\d+) Mbps\), '
                  r'(\d+) lane, potf\((\d+)\), otf_batch\((\d+)\)')
KMSG = re.compile(rb'^(\d+),(\d+),(\d+),[^;]+;([^\n]*)')
PROBE_OPEN = re.compile(r'\[@\]\[ERR\]is_([a-z0-9]+)_video_open:(\d+):'
                        r'(\[SS1:V\] )?is_resource_open is fail\(-11\)')
# The two readiness checks in is_resource_open precede any hardware access.
# Keep source locations and per-provider bounds specific to this exact build.
CORE_OPEN={'3aa':(206,2),'3xc':(199,2),'3xp':(199,2),'ixs':(135,1),'ixc':(133,1),
           'ixp':(132,1),'orbxc':(131,2),'mcs':(139,2),'mxp':(264,6),'vra':(102,1),
           'ixg':(101,1),'ixv':(101,1),'ixw':(101,1)}
SS_OPEN={'ssx':(127,1),'ssxvc0':(149,1),'ssxvc1':(141,1),'ssxvc2':(141,1),'ssxvc3':(141,1)}


def irq():
    items=device.irq_counts(read('/proc/interrupts'))
    need([len(v) for v in items.values()]==[5,1,5,2] and
         not any(sum(v) for v in items.values()),'PMIC OCP, OI or thermal IRQ')


def state(boot):
    need(device.boot_id()==boot and read('/proc/sys/kernel/tainted')=='12288'
         and read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0'
         and read('/sys/block/mmcblk0boot1/force_ro')=='1','boot/taint/storage protection')
    temps=device.thermal()
    need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulated thermal')
    for name in device.PROTECTION:
        need((MODULE/name).is_dir(),'missing '+name)
    for key,want in (('scheduler_ready','Y'),('tables_ready','Y'),('provider_ready','Y'),
                     ('policy_failed','N')):
        need(read(MODULE/'ems/parameters'/key)==want,'EMS '+key)
    need(read('/sys/devices/system/cpu/online')=='0-7','core offline')
    for policy in ('policy0','policy4'):
        base=CPU/policy
        need(read(base/'scaling_governor')=='schedutil' and
             tuple(map(int,read(base/'scaling_available_frequencies').split()))==device.FREQUENCIES,
             'DVFS '+policy)
    irq()
    return temps


def rail_path():
    rails=[p for p in Path('/sys/class/regulator').glob('regulator.*') if read(p/'name')=='vdd_ldo32']
    need(len(rails)==1,'sensor rail identity')
    return rails[0]


def rail(path,on):
    need(read(path/'name')=='vdd_ldo32' and read(path/'microvolts')=='3300000'
         and read(path/'state')==('enabled' if on else 'disabled')
         and read(path/'num_users')==('1' if on else '0'),'sensor supply state')


def idle(path):
    rail(path,False)
    need(all(read(p/'power/runtime_status')=='suspended' for p in (SENSOR,CORE)) and
         read(SENSOR/'power/runtime_usage')=='0' and not os.path.lexists('/run/e850-camera/latest'),
         'camera is not idle')


def unowned(allow_gpu=False):
    for proc in Path('/proc').glob('[0-9]*'):
        if int(proc.name)==os.getpid():
            continue
        try:
            need(read(proc/'comm') not in ('insmod','rmmod','modprobe'),'module operation')
            for fd in (proc/'fd').iterdir():
                try:
                    path=os.readlink(fd)
                except FileNotFoundError:
                    continue
                need(not re.match(r'/dev/(?:video\d+|media\d+|dma_heap/|fb\d+|i2c-7\b)',path)
                     and (allow_gpu or not path.startswith('/dev/mali')),'conflicting device user')
        except (FileNotFoundError,ProcessLookupError):
            continue


def csi():
    for name,value in PARAMETERS.items():
        p=MODULE/'fimc_is/parameters'/('e850_csi_'+name)
        need(not p.stat().st_mode & 0o222 and read(p)==value,'CSI protection '+name)


def cis():
    stage,err,reg,attempted=read(CIS).split()
    need(err=='0' and reg=='0000' and stage in ('0','1','2','3','4','5') and
         (attempted=='1' if stage=='4' else attempted=='0'),'CIS stop '+stage+' '+reg+' '+err)
    return int(stage)


def modules(notes,dvs):
    expected={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'} if dvs else {'fimc_is','is_cis_ov5647'}
    observed={n for n in CAMERA_MODULES if (MODULE/n).is_dir()}
    need(observed==expected and set(notes)==expected,'camera module set')
    for name,digest in notes.items():
        data=(MODULE/name/'notes/.note.gnu.build-id').read_bytes()
        need(device.digest(data)==digest,'camera build ID '+name)
    if dvs:
        need(not os.path.lexists(I2C/'7-0036/driver') and
             not (SENSOR/'of_node/i2c_dummy_enable').exists() and
             read(I2C/'7-0010/name')=='e850-dvs-cis','DVS device type')
        csi()
    else:
        need(not (I2C/'7-0010').exists(),'unexpected DVS client')
    paths={SENSOR:'fimc_is',CORE:'fimc_is'}
    if dvs:
        paths.update({PLATFORM/'e850-dvs-port':'fimc_is',I2C/'7-0010':'is_cis_s5krc1s'})
    else:
        paths[I2C/'7-0036']='is_cis_ov5647'
    for path,module in paths.items():
        need((path/'driver/module').resolve(strict=True)==MODULE/module,'device driver '+path.name)


def cpu_times(text):
    values={}
    for row in text.splitlines():
        cols=row.split()
        if cols and re.fullmatch(r'cpu\d+',cols[0]):
            items=list(map(int,cols[1:9]))
            need(len(items)==8 and min(items)>=0,'CPU counters')
            values[int(cols[0][3:])]=(sum(items),items[3]+items[4])
    need(set(values)==set(range(8)),'per-core counters')
    return [values[i] for i in range(8)]


def cpu_load(prev,now):
    values=[]
    for (a,idle1),(b,idle2) in zip(prev,now):
        dt=b-a
        need(dt>=0,'CPU time reversed')
        values.append(None if not dt else min(100,max(0,round(100*(dt-idle2+idle1)/dt))))
    return values


class Meter:
    def __init__(self):
        self.previous=cpu_times(read('/proc/stat'))
        self.last=time.monotonic()
        self.cores=[None]*8
        self.max_gpu=0
        self.max_clock=0
        self.missing_gpu=0
        self.pm=None
        self.active=None
        self.observations=0
        self.value={}

    def sample(self,temps):
        now=time.monotonic()
        if now-self.last>=.45:
            currents=cpu_times(read('/proc/stat'))
            self.cores=cpu_load(self.previous,currents)
            self.last,self.previous=now,currents
        freq=[int(read(CPU/p/'scaling_cur_freq')) for p in ('policy0','policy4')]
        clock=int(read(MALI/'clock'))
        need(all(0<v<=max(device.FREQUENCIES) for v in freq),'CPU clock '+str(freq))
        need(0<=clock<=1001000,'GPU clock '+str(clock))
        # Runtime PM residency measures powered time, including idle periods.
        # It is independent of the vendor's cached shader utilization.
        if self.pm is None or now-self.pm[0]>=.45:
            active,suspended=(int(read(MALI/'power'/name)) for name in
                              ('runtime_active_time','runtime_suspended_time'))
            need(min(active,suspended)>=0,'negative GPU PM time')
            if self.pm is not None:
                da,ds=active-self.pm[1],suspended-self.pm[2]
                need(min(da,ds)>=0 and da+ds>0,'invalid GPU PM interval')
                self.active=round(100*da/(da+ds))
                self.max_gpu=max(self.max_gpu,self.active)
            self.pm=(now,active,suspended)
        if self.active is None:
            self.missing_gpu+=1
        self.max_clock=max(self.max_clock,clock)
        self.observations+=1
        self.value=dict(load=self.cores,khz=freq,gpu=self.active,gpu_khz=clock,temps=temps)


def match_tail(archive,first,pull,fault,benign):
    """Compare every saved post-checkpoint record before accepting new records."""
    previous=-1
    checked=extra=rotated=0
    deadline=time.monotonic()+5
    for _ in range(20000):
        try:
            row=pull()
        except BlockingIOError:
            break
        except BrokenPipeError:
            # SEEK_SET may land before the current oldest record. No part of
            # the archived interval or the live suffix may be skipped.
            rotated+=1
            need(not checked and rotated<=8,'kernel rotation during handover')
            continue
        m=KMSG.match(row)
        need(m and row.endswith(b'\n') and time.monotonic()<deadline,'checkpoint framing or time')
        seq=int(m[2])
        need((not checked and previous<seq<=first) or seq==previous+1,'checkpoint gap')
        previous=seq
        if seq<first:
            continue
        text=m[4].decode(errors='replace')
        need(int(m[1])%8>2 and not device.EXTRA.search(text) and
             not (fault.search(text) and not benign.search(text)),'checkpoint protection '+str(seq))
        if checked<len(archive):
            need(row==archive[checked],'changed kernel overlap '+str(seq))
            checked+=1
        else:
            # The two outstanding errors in this particular past teardown were
            # reviewed against the independently archived dmesg before recovery.
            known={3561:'[@][0][G:SS1][F984][ERR] NDONE(6, EF)',
                   3586:'[@][1][V114][WRN]stream off : queued buffer is not empty(R0, P0, C7)',
                   3592:'E850_DVS_POWER enabled=0',3596:'[@][0][SS1:V] is_ssx_video_close(0):0'}
            if seq in known:
                need(text==known[seq],'different teardown '+str(seq))
            else:
                need(not BAD.search(text) and not re.search(r'E850_DVS_| DMA (?:on|off) ',text),
                     'unreviewed kernel event '+str(seq))
            extra+=len(row)
    else:
        raise RuntimeError('checkpoint rate')
    need(checked==len(archive) and previous>=3596,'no complete kernel overlap')
    return previous,extra


def retained_history(folder,files,boot,fault,benign):
    """One attended same-boot handover. A new boot always scans from sequence 0."""
    def frozen(name):
        path=folder/name
        need(path.resolve(strict=True)==path and path.stat().st_uid==0 and
             not path.stat().st_mode&0o022 and path.stat().st_size<=4194304,'checkpoint file')
        data=path.read_bytes()
        need(device.digest(data)==files[name],'checkpoint digest')
        return data
    checkpoint='stopped-42/status.json'
    report=json.loads(frozen(checkpoint))
    need(files[checkpoint]=='45ac594e97c0da40ecf24ee39ccd3be06cf259da1f0fe212ff1f38c61bfedf0c'
         and report['boot']==boot==device.boot_id() and report['state']=='STOPPED'
         and report['protection']['history']==[0,3168,283331,4] and report['protection']['done']
         and read('/sys/class/net/wlan0/carrier')=='1','prior verified history')
    raw=b''.join(frozen(p+'events.kmsg') for p in
                 ('stopped-39/','stopped-42/','stopped-45/','stopped-48/',''))
    rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',raw)[1:]
    need(len(rows)==392 and b''.join(rows)==raw and all(int(KMSG.match(r)[2])==i
         for i,r in enumerate(rows,3169)),'discontinuous session logs')
    fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        os.lseek(fd,0,os.SEEK_SET)
        last,extra=match_tail(rows,3169,lambda:os.read(fd,65536),fault,benign)
        return [0,last,283331+len(raw)+extra,4]
    finally:
        os.close(fd)


class Records:
    def __init__(self,policy,out,register=False):
        self.last=None
        self.fault=re.compile(policy['fault'],re.I)
        self.benign=re.compile(policy['benign'])
        self.output=out
        self.saved=0
        self.total=0
        self.checksum=hashlib.sha256()
        self.dma=[]
        self.transitions=[]
        self.format=None
        self.settle=None
        self.group=False
        self.draining=False
        self.prime=False
        self.shot_gaps=0
        self.combined_irqs=0
        self.power=[]
        self.recent=collections.deque(maxlen=96)
        self.binding=[]
        self.register=register
        self.deferred={}
        self.probe_rows=[]

    def early(self,priority,text):
        if 'is_resource_open is fail' not in text:
            return False
        m=PROBE_OPEN.fullmatch(text)
        need(self.register and m and priority==3 and self.binding and not self.power
             and not self.transitions and not self.dma and not self.format and not self.settle and
             self.binding[0].startswith('E850_DVS_PROFILE sha256='),'resource open outside probe')
        key=m[1]
        core=key in CORE_OPEN
        gate=CORE_OPEN if core else SS_OPEN
        need(key in gate and int(m[2])==gate[key][0] and bool(m[3])==(key=='ssx') and
             self.binding[1:]==([] if core else ['E850_CAMERA_CORE_READY']),
             'unmatched probe or resource open after ready')
        count=self.deferred.get(key,0)+1
        need(count<=gate[key][1],'excess resource probes')
        self.deferred[key]=count
        self.probe_rows.append(text)
        return True

    def accept(self,row):
        m=KMSG.match(row)
        need(m and row.endswith(b'\n'),'kernel log framing')
        seq=int(m[2])
        need(seq==self.last+1,'kernel gap '+str(seq))
        self.last=seq
        text=m[4].decode(errors='replace')
        self.recent.append(row)
        self.total+=len(row)
        self.checksum.update(row)
        if self.saved+len(row)<=4*1024*1024:
            need(self.output.write(row)==len(row),'kernel evidence write')
            self.saved+=len(row)
        early=self.early(int(m[1]),text)
        # is_isr_csi(): both VC0 bits were latched. The v4 ISR services both
        # in sw_checker order. Lost interrupts and CSI errors use other paths.
        combined=(m[1]==b'4' and text=='[@][WRN][CSIS1] start/end overlapped' and
                  row.endswith(b';[@][WRN][CSIS1] start/end overlapped\n') and
                  self.format==1 and self.settle and self.group and self.power==[1] and
                  self.transitions==[[0,1],[1,2],[2,3],[3,4]] and
                  len(self.dma)==1 and self.dma[0][1]=='on')
        need(int(m[1])%8>2 and not device.EXTRA.search(text) and not device.STORAGE_FAULT.search(text) and
             (early or combined or not BAD.search(text)) and
             not (self.fault.search(text) and not self.benign.search(text)),
             'kernel stop at '+str(seq))
        if combined:
            # Keep every record. VC0 tags, paired slots, packet sequence,
            # CRC, and the independent DMA frame count remain mandatory.
            self.combined_irqs+=1
        match=DMA.search(text)
        if match:
            change=match[3]
            count=tuple(map(int,match.groups()[3:]))
            need(match[1]=='1' and sum(count)<=8 and count[1]<=2,'VC0 DMA source or queue depth')
            if change=='on':
                need(not self.dma and count[1]==1 and int(match[2]) in (2,3),'unexpected DMA start')
                self.dma.append([int(match[2]),change])
            elif self.dma:
                need(self.draining and len(self.dma)==1,'premature or duplicate DMA off')
                self.dma.append([int(match[2]),change])
            else:
                need(not self.prime and match[2]=='1' and not count[1],'unexpected initial DMA off')
                self.prime=True
        elif ' DMA on ' in text or ' DMA off ' in text:
            raise RuntimeError('unrecognized DMA source')
        match=FORMAT.search(text)
        if match:
            need(match[1]=='1' and (int(match[2],16),int(match[3]),int(match[4]))==
                 (0x2a,8192,128),'CSI RAW8 mode')
            self.format=int(match[1])
        match=LINK.search(text)
        if match:
            channel,w,h,fps,settle,mbps,lanes,potf,batch=map(int,match.groups())
            need((channel,w,h,fps,mbps,lanes,potf,batch)==(1,8192,128,30,1600,2,0,1)
                 and 0<settle<256,'CSI PHY settings')
            self.settle=settle
        if '[G:SS1]bufs:' in text:
            need(text.endswith('[G:SS1]bufs: 08, init : 1, asyn: 0, skip: 1, sync : 3'),
                 'SS1 group settings')
            self.group=True
        if 'shot mismatch' in text:
            # Keep the original line. The independent VC tag, clock step and
            # 8-bit frame-end number decide whether the stream has a gap.
            need(re.search(r'\[G:SS1\]\[WRN\]shot mismatch\(\d+ != \d+\)$',text),
                 'unknown shot mismatch')
            self.shot_gaps+=1
        for marker in ('E850_DVS_PROFILE ', 'E850_CAMERA_CORE_READY',
                       'E850_CAMERA_SENSOR_READY device_id=1', 'E850_DVS_PORT_READY ',
                       'E850_DVS_CIS_BOUND '):
            if marker in text:
                self.binding.append(text[text.index(marker):])
                need(len(self.binding)<=5,'duplicate binding')
        match=re.search(r'E850_DVS_CIS op=(\d+) state=(\d+)',text)
        if match and match[1]!='5':
            self.transitions.append([int(match[1]),int(match[2])])
            need(self.transitions==[[i,i+1] for i in range(len(self.transitions))] and
                 len(self.transitions)<=5,'CIS state order')
        match=re.search(r'E850_DVS_POWER enabled=([01])',text)
        if match:
            self.power.append(int(match[1]))
            need(self.power in ([1],[1,0]),'rail transition')

    def summary(self):
        return dict(last=self.last,bytes=self.total,saved=self.saved,hash=self.checksum.hexdigest(),
                    format=self.format,dma=list(self.dma),power=list(self.power),
                    cis=list(self.transitions),settle=self.settle,group=self.group,
                    shot_warnings=self.shot_gaps,combined_irqs=self.combined_irqs,binding=list(self.binding),
                    early_core=sum(self.deferred.get(k,0) for k in CORE_OPEN),
                    early_sensor=sum(self.deferred.get(k,0) for k in SS_OPEN))

class Guard:
    """One watchdog per run. The first failure is latched through cleanup."""
    def __init__(self,boot,policy,folder,profile,review=None,continuity=None):
        need(profile in ('OV','STANDBY','LIVE','REGISTER','RETAINED'),'guard profile')
        need(review is None or profile=='REGISTER','recovery profile')
        self.review=review
        need(continuity is None or profile=='RETAINED','unexpected archive handover')
        self.continuity=continuity
        self.profile=profile
        self.boot=boot
        self.policy=policy
        self.folder=folder
        self.lock=threading.Lock()
        self.done=threading.Event()
        self.error=None
        self.incident=None
        self.incident_lock=threading.Lock()
        self.peak={}
        self.phase='idle'
        self.samples=0
        self.last_at=0.
        self.max_delay=0.
        self.stages=[]
        self.done_stream=False
        self.rest=5 if profile=='RETAINED' else 0

    def __enter__(self):
        self.out=(self.folder/'events.kmsg').open('xb',buffering=0)
        try:
            self.records=Records(self.policy,self.out,self.profile=='REGISTER')
            self.wire=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)
            try:
                os.lseek(self.wire,0,os.SEEK_END)
                device.hardware(self.boot,device.OV_ARGS)
                irq()
                self.rail=rail_path()
                if self.profile=='REGISTER':
                    self.phase='register'
                    rail(self.rail,False)
                    actual={n for n in CAMERA_MODULES if (MODULE/n).exists()}
                    need(actual==({'fimc_is','e850_dvs_ports'} if self.review else set()),
                         'camera loaded before selection')
                else:
                    idle(self.rail)
                unowned()
                if self.profile!='REGISTER':
                    modules(self.policy['notes'],self.profile!='OV')
                self.startup={}
                if self.continuity is None:
                    self.history=device.kmsg(self.records.fault,self.records.benign,self.startup)
                else:
                    folder,files=self.continuity
                    self.history=retained_history(folder,files,self.boot,self.records.fault,self.records.benign)
                    self.overlap=dict(verified_to=3168,matched=[3169,3560])
                need(self.history[3]==4,'missing protection marker')
                # Our live fd predates the history scan. Discard the duplicate
                # prefix only. The first new line must follow the exact tail.
                if self.review:
                    self.reconstruct()
                else:
                    self.records.last=self.history[1]
                self.sample()
                self.watch=threading.Thread(target=self.watchdog,name='DVS protection',daemon=True)
                self.watch.start()
                return self
            except BaseException:
                os.close(self.wire)
                raise
        except BaseException:
            self.out.close()
            raise

    def reconstruct(self):
        # This branch is permitted only by a same-boot review of a passive
        # partial registration. Reparse the actual records including the stop.
        meta=self.review
        log=self.records
        log.last=meta['initial']
        need(meta['boot']==self.boot and 0<log.last<meta['stop']<self.history[1],
             'review boot or range')
        os.lseek(self.wire,0,os.SEEK_SET)
        deadline=time.monotonic()+4
        checked=False
        source=Path('/run/e850-platform-startup.kmsg').read_bytes()
        need(device.digest(source)==self.startup['startup_sha'],'changed startup history')
        archive=device.archived_rows(source)
        need(len(archive)<=meta['initial']+1,'registration history origin')
        self.overlap={'rotated':[]}
        for row in device.join_records(archive,lambda:os.read(self.wire,65536),self.overlap):
            m=KMSG.match(row)
            need(m and time.monotonic()<deadline,'registration history read')
            if int(m[2])<=meta['initial']:
                continue
            log.accept(row)
            if log.last==meta['stop']:
                need(log.checksum.hexdigest()==meta['hash'],'changed registration prefix')
                checked=True
            if log.last==self.history[1]:
                break
        need(checked and log.last==self.history[1] and len(log.binding)==4 and
             device.digest('\n'.join(log.probe_rows).encode())==meta['uart'] and
             len(log.probe_rows)==28 and not log.power and not log.transitions and not log.dma,
             'registration or UART mismatch')

    def drain(self):
        for _ in range(8192):
            try:
                row=os.read(self.wire,65536)
            except BlockingIOError:
                return
            m=KMSG.match(row)
            need(m,'live kernel header')
            if int(m[2])<=self.history[1] and self.records.last==self.history[1]:
                continue
            self.records.accept(row)
        raise RuntimeError('kernel rate limit')

    def sample(self):
        with self.lock:
            self.drain()
            temps=state(self.boot)
            if self.profile=='REGISTER':
                rail(self.rail,False)
                need(not self.records.power and not self.records.transitions and
                     not (MODULE/'is_cis_ov5647').exists() and
                     not os.path.lexists(I2C/'7-0036/driver'),'access during registration')
            elif self.profile!='OV':
                csi()
                current=cis()
                if not self.stages or self.stages[-1]!=current:
                    self.stages.append(current)
                if self.phase=='live':
                    need(current==4,'DVS stopped during capture')
                    rail(self.rail,True)
                elif self.phase=='idle':
                    need(current==(5 if self.done_stream else self.rest),'DVS unexpected I2C activity')
            if self.phase=='idle':
                idle(self.rail)
            if not self.samples:
                self.meter=Meter()
            self.meter.sample(temps)
            for name,value in temps.items():
                self.peak[name]=max(self.peak.get(name,0),value)
            now=time.monotonic()
            if self.last_at:
                self.max_delay=max(self.max_delay,now-self.last_at)
                need(self.max_delay<.8,'protection sample overdue')
            self.last_at=now
            self.samples+=1

    def remember(self,stage,error,**detail):
        # This must run before STREAMOFF and worker cleanup can raise other errors.
        with self.incident_lock:
            if self.incident is None:
                self.incident=dict(stage=stage,phase=self.phase,at_ns=time.monotonic_ns(),
                                   error=type(error).__name__+': '+str(error)[:160],**detail)
            elif detail:
                self.incident.setdefault('context',{}).setdefault(stage,detail)

    def watchdog(self):
        try:
            while not self.done.wait(.09):
                self.sample()
        except BaseException as e:
            self.remember('watchdog',e)
            self.error=e

    def check(self):
        if self.error is not None:
            raise RuntimeError('watchdog '+str(self.error)) from self.error
        need(self.watch.is_alive() and time.monotonic()-self.last_at<.8,'protection unavailable')

    def checkpoint(self):
        self.check()
        self.sample()
        self.check()

    def restart(self,generation):
        """Keep the original kmsg fd and sequence across explicitly requested runs."""
        self.checkpoint()
        unowned()
        modules(self.policy['notes'],True)
        idle(self.rail)
        need(self.phase=='idle' and self.profile=='LIVE' and self.done_stream and cis()==5,
             'previous capture not stopped')
        space=os.statvfs(self.folder)
        need(space.f_frsize*space.f_bavail>32*1024*1024,'log space')
        archive=self.folder/('stopped-'+str(generation))
        archive.mkdir(mode=0o700)
        with self.lock:
            self.drain()
            old=self.records
            need(len(old.binding)==5,'prior binding')
            self.out.close()
            for name in ('events.kmsg','status.json'):
                path=self.folder/name
                if path.exists():
                    path.rename(archive/name)
            self.out=(self.folder/'events.kmsg').open('xb',buffering=0)
            self.records=Records(self.policy,self.out)
            self.records.last=old.last
            self.records.binding.extend(old.binding)
            self.done_stream=False
            self.rest=5
            self.stages=[5]
        self.checkpoint()

    def start_capture(self):
        need(self.profile=='LIVE' and self.phase=='idle' and not self.done_stream,
             'physical capture not enabled')
        self.checkpoint()
        unowned(allow_gpu=True)
        modules(self.policy['notes'],True)
        idle(self.rail)
        need(not self.records.power and not self.records.transitions,'unexpected previous access')
        with self.lock:
            self.phase='input'

    def identified(self):
        self.checkpoint()
        need(cis() in (1,2) and read(SENSOR/'power/runtime_status')=='active','reset signature')
        rail(self.rail,True)
        need(self.records.power==[1] and self.records.transitions[:1]==[[0,1]],'power/ID records')

    def configured(self):
        # The format operation schedules a work item. Only observe completion.
        deadline=time.monotonic()+2
        while cis() in (1,2):
            self.check()
            need(time.monotonic()<deadline,'sensor mode timeout')
            time.sleep(.005)
        self.checkpoint()
        need(cis()==3 and self.records.transitions==[[0,1],[1,2],[2,3]],'readback not confirmed')

    def before_stream(self):
        self.checkpoint()
        need(self.records.group and cis()==3,'SS1 or CIS not ready')
        rail(self.rail,True)

    def streaming(self):
        self.checkpoint()
        need(cis()==4 and self.records.settle and self.records.format==1 and
             self.records.transitions[-1:]==[[3,4]],'stream start missing')
        self.phase='live'

    def draining(self):
        self.records.draining=True

    def finish_stream(self,pairs):
        self.draining()
        limit=time.monotonic()+.5
        while len(self.records.dma)<2:
            self.checkpoint()
            need(time.monotonic()<limit,'DMA off missing')
            time.sleep(.005)
        start,end=(row[0] for row in self.records.dma)
        need((end-start)&0xffffffff==pairs,'DMA slots versus DQBUF pairs')
        self.done_stream=True

    def closing(self):
        with self.lock:
            self.phase='stopping'
            self.draining()

    def after_capture(self):
        self.phase='stopping'
        self.checkpoint()
        limit=time.monotonic()+2
        while not all(read(p/'power/runtime_status')=='suspended' for p in (SENSOR,CORE)):
            self.check()
            need(time.monotonic()<limit,'post-stream runtime PM')
            time.sleep(.02)
        idle(self.rail)
        self.checkpoint()
        if self.done_stream:
            need(cis()==5 and self.records.transitions[-1:]==[[4,5]] and self.records.power==[1,0],
                 'CIS or rail stop confirmation')
            self.phase='idle'

    def summary(self):
        return dict(profile=self.profile,peak=self.peak,samples=self.samples,
                    max_gap_ms=round(self.max_delay*1000,2),history=self.history,
                    overlap=getattr(self,'overlap',None),
                    kernel=self.records.summary(),states=self.stages,done=self.done_stream,
                    gpu_metric='runtime_pm',max_gpu=self.meter.max_gpu,max_gpu_khz=self.meter.max_clock,
                    missing_gpu=getattr(self.meter,'missing_gpu',0))

    def __exit__(self,typ,value,tb):
        if value is not None:
            self.remember('service',value)
        self.done.set()
        self.watch.join(3)
        try:
            need(not self.watch.is_alive(),'watchdog did not stop')
            self.sample()
            if self.error is not None:
                raise self.error
            device.hardware(self.boot,device.OV_ARGS)
            if self.profile=='REGISTER':
                rail(self.rail,False)
                need(typ is not None,'incomplete registration')
            else:
                idle(self.rail)
                modules(self.policy['notes'],self.profile!='OV')
            unowned()
            if typ is None and self.profile=='LIVE':
                need(self.done_stream and self.phase=='idle','incomplete physical capture')
        finally:
            os.close(self.wire)
            self.out.close()
            if typ or self.error:
                (self.folder/'last.kmsg').write_bytes(b''.join(self.records.recent))
            (self.folder/'protection.json').write_text(json.dumps(self.summary(),sort_keys=True)+'\n')
