"""Host-only boot/stream/stop exercise. Synthetic events never certify a physical sensor."""
import base64
from contextlib import contextmanager,ExitStack,nullcontext
import gzip
import io
import json
import mmap
import os
from pathlib import Path
import struct
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch
import zipfile
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/runtime'),str(ROOT/'tests')]
import rollout
import boot
import capture
import decoder
import device_health as device
import gpu
import panel
import pipeline
import protection as p
import sensor_report as report
from test_capture import Device
from test_pipeline import Driver
from test_protection import GOOD
from test_selector import fake_files

B0='e'*64
B1='f'*64
TEMP=dict(G3D=43000,LITTLE0=45000,LITTLE1=44000)


class Source(p.Guard):
    """Inject hardware observations. Keep the service-side stream gates and report writer."""
    def __enter__(self):
        assert self.profile=='REGISTER' and self.review is None
        self.out=(self.folder/'events.kmsg').open('xb',buffering=0)
        self.records=p.Records(self.policy,self.out,True)
        self.records.last=12
        self.rail='SIMULATED'
        self.history=[0,12,600,4]
        self.peak=TEMP.copy()
        self.max_delay=.105
        self.meter=SimpleNamespace(value=dict(temps=TEMP.copy()),max_gpu=7,max_clock=377000)
        self.stages=[0]
        assert not self.load_order
        return self

    def observe(self,msg):
        number=self.records.last+1
        priority,text=msg if isinstance(msg,tuple) else (6,msg)
        self.records.accept(f'{priority},{number},{number*100},-;{text}\n'.encode())

    def check(self):
        self.samples+=1

    checkpoint=check

    def __exit__(self,*args):
        self.out.close()


class Link:
    def __init__(self):
        self.stopped=False
        self.saved=None
        self.proofs=set()
        self.sequence=0
        self.modes=[]
    def show(self,data,rgb,verify,snapshot):
        assert not verify and not snapshot and len(rgb)==518400
        assert data['mode'] in ('CHECK','LIVE')
        self.modes.append(data['mode'])
        self.sequence+=1


class Stream(Device):
    def __init__(self,fault,guard,source):
        super().__init__(fault)
        self.monitor=guard
        self.source=source
        self.mode=0
        self.stop=None
        self.streaming=False
        self.powered=False

    def allocate(self,stack,heap,size):
        fd,area=super().allocate(stack,heap,size)
        if size==decoder.DMA:
            self.maps[fd]=area=stack.enter_context(mmap.mmap(-1,2*size))
        return fd,area

    def descriptor(self,stack,path,flags,sys_dev):
        fd=super().descriptor(stack,path,flags,sys_dev)
        if fd==102:
            stack.callback(self.poweroff)
        return fd

    def poweroff(self):
        assert not self.streaming
        if self.powered:
            self.monitor.observe(GOOD[-1])
            self.powered=False

    def stage(self,n):
        self.mode=n
        self.monitor.stages.append(n)
        self.monitor.observe(f'E850_DVS_CIS op={n-1} state={n}')

    def ioctl(self,fd,op,data):
        take=fd==214 and op==0xc0585611
        if take:
            # Yield an accelerated frame period to the independent decoder.
            # A zero-time producer is exercised separately as an overload.
            time.sleep(.010)
            index,image,meta=self.fds[fd][0]
        super().ioctl(fd,op,data)
        mon=self.monitor
        if fd==102 and op==0xc0045627:
            self.powered=True
            mon.observe(GOOD[0])
            if self.fault=='signature':
                mon.observe('E850_DVS_STOP cis op=0 reg=3915 ret=-19')
            self.stage(1)
        elif fd==102 and op==0xc0d05605:
            self.stage(2)
            self.stage(3)
        elif fd==102 and op==0x40045612:
            mon.observe(GOOD[4])
        elif fd==102 and op==0xc008561c and struct.unpack_from('<I',data)[0]==0x009a100e:
            if struct.unpack_from('<I',data,4)[0]:
                mon.observe(GOOD[5])
                mon.observe(GOOD[6])
                self.streaming=True
                self.stage(4)
                mon.observe(GOOD[8])
                mon.observe(GOOD[9])
            else:
                self.streaming=False
                self.stage(5)
        elif take:
            assert self.streaming and self.powered
            payload=self.source.read(decoder.DMA)
            assert len(payload)==decoder.DMA
            self.maps[image][:decoder.DMA]=payload
            struct.pack_into('<4xI4xI',self.maps[meta],0,self.count+1,index)
            if self.count==23:
                if self.fault=='crc':
                    mon.observe('CSIS_ERR_CRC')
                if self.fault=='last_row':
                    offset=127*8192
                    self.maps[image][offset:offset+4]=bytes(4)
                if self.fault=='first_tag':
                    raise AssertionError('start mismatch should stop before here')
            if self.fault=='first_tag':
                struct.pack_into('<I',self.maps[meta],4,self.count+2)
            if self.count==176:
                if self.fault=='warm':
                    mon.meter.value['temps']['LITTLE1']=72000
                else:
                    self.stop.set()
            if self.count==183:
                mon.observe('[@][0][CSI1][VC0][F185] DMA off [0/0/0]')


def prepare(folder,content,release,armed):
    sel=fake_files(folder)
    sel.ROOT.mkdir(mode=0o755)
    sel.RUN.mkdir(mode=0o700)
    sel.STATE.mkdir(mode=0o700)
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        for item in z.namelist():
            assert '/' not in item
            (sel.ROOT/item).write_bytes(z.read(item))
    assert sel.manifest()==release
    sel.atomic(sel.STATE/'selection.json',dict(phase='ARMED' if armed else 'READY',
               generation=7 if armed else 6,release=release,boot=B0))
    return sel


def exercise(folder,package,release,lib,fault,*,startup=None):
    sel=prepare(folder,package,release,startup is None and fault!='no_confirmation')
    policy=json.loads((sel.ROOT/'policy.json').read_bytes())
    guard=Source(B1,policy,sel.RUN,'REGISTER')
    guard.load_order=[]
    board=Stream(fault,guard,None)
    view=Link()
    states=[]
    recorded=[]
    dtb=device.actual(sel.ROOT/'ports.dtb')
    events=[['E850_DVS_PROFILE sha256='+dtb+' devices=1'],
            ['[@]E850_CAMERA_CORE_READY','[@]E850_CAMERA_SENSOR_READY device_id=1',
             'E850_DVS_PORT_READY device_id=1 sensor=42'],
            ['E850_DVS_CIS_BOUND port=1 addr=10 no transfer']]
    roots={key:folder/key for key in ('MODULE','PLATFORM','SENSOR','CORE','I2C')}
    if startup:
        startup.prepare(sel,roots,events)
    def fake_load(active,name,module,path,parameters):
        assert active is guard and (name,module,parameters)==boot.COMMANDS[len(guard.load_order)]
        assert path==sel.ROOT/name and device.actual(path)==policy['modules'][name]
        (roots['MODULE']/module).mkdir(parents=True)
        if module=='e850_dvs_ports':
            (roots['I2C']/'7-0010').mkdir(parents=True)
            (roots['PLATFORM']/'e850-dvs-port').mkdir(parents=True)
        if module=='fimc_is':
            for key in ('CORE','SENSOR','PLATFORM/e850-dvs-port'):
                endpoint=folder/key/'driver'
                endpoint.mkdir(parents=True)
                (endpoint/'module').symlink_to(roots['MODULE']/'fimc_is')
        for message in events[len(guard.load_order)]:
            guard.observe(message)
        guard.load_order.append(module)
    def actual(path):
        if path.name=='.note.gnu.build-id':
            return policy['notes'][path.parent.parent.name]
        return device.actual(path)
    def read(path):
        path=Path(path)
        if path.name=='name' and path.parent.name in ('video102','video214'):
            return capture.NAMES[int(path.parent.name[5:])]
        if path.name=='name' and path.parent.name=='7-0010':return 'e850-dvs-cis'
        if path.name=='register_devices':return 'Y'
        if path.name=='runtime_status':return 'active' if board.powered else 'suspended'
        if path.name=='errors_count':return '0'
        raise AssertionError(path)
    def node(prefix,name):
        assert prefix=='/dev' and name in ('video102','video214')
        return SimpleNamespace(is_char_device=lambda:True)
    def modules(notes,dvs):
        assert dvs and notes==policy['notes'] and set(guard.load_order)==set(notes)
    def idle(_):
        assert not board.powered and not board.streaming
    def rail(_,enabled):
        assert enabled==board.powered
    def atomic(path,obj):
        if path.name=='selection.json':
            states.append(obj['phase'])
        write(path,obj)
        if path.name=='status.json':
            assert sel.load()['phase'] in ('LIVE','STARTING')
            recorded.append((path.read_bytes(),(sel.RUN/'events.kmsg').read_bytes()))
    def standby(m,shutdown,trial):
        assert m is guard and not trial and not shutdown.is_set()
        assert sel.load()['phase']=='STOPPED' and guard.done_stream
    def capture_run(g,l,screen,stop,save):
        board.stop=stop
        return physical(g,l,screen,stop,save)
    write=sel.atomic
    physical=pipeline.physical
    sel.atomic=atomic
    errors={'signature':'kernel stop','last_row':'packet empty-row','crc':'kernel stop',
            'first_tag':'first frame versus CSI start'}
    with ExitStack() as stack:
        use=stack.enter_context
        board.source=use(gzip.open(sel.ROOT/'samples.gz','rb'))
        phase=(startup.actions(sel,read,node) if startup else
               dict(gate=lambda review:None,sleep_until_network=lambda stop:None,read=read,Path=node))
        use(patch.multiple(boot,selector=sel,ROOT=sel.ROOT,HERE=sel.ROOT,STATE=sel.STATE,RUN=sel.RUN,
               os=SimpleNamespace(geteuid=lambda:0,umask=lambda mask:None,path=os.path),
               sys=SimpleNamespace(flags=sys.flags,argv=['boot.py','--run']),
               signal=SimpleNamespace(SIGINT=2,SIGTERM=15,signal=lambda *a:None),
               boot_id=lambda:B1,load=fake_load,actual=actual,standby=standby,
               registered_peer=lambda:'simulation',Switch=lambda *a:nullcontext(),**phase))
        use(patch.multiple(device,hardware=lambda *a:TEMP.copy(),storage=lambda:None,
                           thermal=lambda:TEMP.copy()))
        use(patch.multiple(p,**roots,Guard=lambda *a:guard,idle=idle,rail=rail,read=read,
              irq=lambda:None,unowned=lambda **kw:None,cis=lambda:board.mode,
              modules=modules,csi=lambda:None))
        use(patch.multiple(capture,exclusive=nullcontext,console=nullcontext,descriptor=board.descriptor,
                           read=read,allocate=board.allocate,preview=lambda stack:None))
        use(patch.object(capture.fcntl,'ioctl',board.ioctl))
        use(patch.object(decoder,'native',lambda:lib))
        use(patch.multiple(gpu,OPENCL=str(ROOT/'build/digits/mock.so'),mapped=lambda *a:None))
        use(patch.object(gpu,'service',lambda _:nullcontext(Driver(stack))))
        use(patch.object(panel,'window',lambda _:nullcontext(view)))
        use(patch.object(pipeline,'physical',capture_run))
        use(patch.object(boot,'traceback',SimpleNamespace(print_exc=lambda:None)))
        try:
            boot.main()
        except RuntimeError as exc:
            assert fault in errors and errors[fault] in str(exc),(fault,str(exc))
        else:
            assert fault not in errors
    assert not board.powered and not board.streaming and not board.maps and not board.pending
    assert len(guard.load_order)==(0 if fault=='no_confirmation' else 3)
    if fault=='no_confirmation':
        assert states==['HOLD'] and not board.calls
    elif fault and fault!='warm':
        expected=['STARTING']+(['LIVE'] if fault in ('crc','last_row') else [])+['FAILED']
        assert states==expected and (sel.RUN/'failure.json').is_file()
        if fault=='signature':
            assert board.mode==0 and not any(name=='sensor' for name,_ in board.calls)
    else:
        assert states==['STARTING','LIVE','STOPPED'] and board.count==183
        assert all(not q for q in board.fds.values()) and view.modes[0]=='CHECK' and view.modes[-1]=='LIVE'
        assert board.calls.count(('sensor',1))==board.calls.count(('sensor',0))==1
        assert len(recorded)==2 and sel.load()['generation']==10
        assert json.loads(recorded[-1][0])['cooling'] is (fault=='warm')
        return recorded,dtb
    return None

def transport(folder,release,raw,log,broken=None):
    """Run the actual serial reader against the service fixture in a separate directory."""
    doc=json.loads(raw)
    stopped=doc['state']=='STOPPED'
    current=dict(boot=B1,release=release,phase=doc['state'],generation=10 if stopped else 9)
    sel=fake_files(folder)
    for d in (sel.STATE,sel.ROOT,sel.RUN):
        d.mkdir(mode=0o700)
    sel.atomic(sel.STATE/'selection.json',current)
    sel.atomic(sel.RUN/'status.json',doc)
    # Anchor the fixture to the file clock, independent of host clock corrections.
    now=(sel.RUN/'status.json').stat().st_mtime+1
    sel.atomic(sel.RUN/'heartbeat.json',dict(selection=current,clock=time.monotonic()))
    assert (sel.RUN/'status.json').read_bytes()==raw
    (sel.ROOT/'policy.json').write_bytes(b'{"notes":{}}')
    (sel.RUN/'events.kmsg').write_bytes(log+(b'6,550,99,-;after report\n'))
    if broken=='failure':
        sel.atomic(sel.RUN/'failure.json',{})
    if broken=='stale':
        os.utime(sel.RUN/'status.json',(1,1))
    if broken=='heartbeat':
        sel.atomic(sel.RUN/'heartbeat.json',dict(selection=current,clock=0))
    if broken=='log':
        (sel.RUN/'events.kmsg').write_bytes(b'X'+log[1:])
    if broken=='cropped':
        (sel.RUN/'events.kmsg').write_bytes(log[:8])
    if broken=='boot':
        current['boot']=B0
    result=dict(boot=B1,ok=False)
    def task(callback,expected):
        assert expected==B1
        callback(result)
        result['ok']=True
    def command(*args):
        assert args[:3]==('systemctl','show','e850-dvs.service')
        return 'ActiveState=active\nSubState=running\nNRestarts=0\nResult=success'
    def read(path):
        if path.name=='runtime_status':return 'active'
        if path.name=='carrier':return '1'
        assert path.name=='e850_csi_crc_count'
        return '0'
    def units(value):
        assert value==release
        return current
    def app():
        return SimpleNamespace(selector=sel,installed=units)
    def noop(*args): pass
    env=dict(PREVIOUS=B0,EXPECTED_BOOT=B1,RELEASE=release,OV_ARGS='',
             boot_id=lambda:B1,hardware=lambda *a:TEMP.copy(),state=lambda b:TEMP.copy(),
             trusted_application=app,modules=noop,unowned=noop,read=lambda q:read(Path(q)),
             cis=lambda:5 if stopped else 4,rail_path=noop,rail=noop,idle=noop,command=command,
             run_checked=task,digest=device.digest,need=device.need,os=os,
             time=SimpleNamespace(time=lambda:now),json=json,
             MODULE=folder/'MODULE',SENSOR=folder/'SENSOR',stat=device.stat,base64=base64)
    exec(report.READ,env)
    assert len(base64.b64encode(json.dumps(result,sort_keys=True,separators=(',',':')).encode()))<=6000
    return result


def reject(fn,match):
    try:
        fn()
    except (ValueError,RuntimeError) as exc:
        assert match in str(exc),(match,exc)
    else:
        raise AssertionError('accepted '+match)


def checks(rows,dtb,release):
    rejected=0
    for raw,log in rows:
        tmp=lambda:tempfile.TemporaryDirectory(dir=ROOT/'build')
        with tmp() as t:
            result=transport(Path(t),release,raw,log)
        decode=lambda row:report.verify(row,B1,B0,release,dtb)
        data,stats=decode(result)
        recovered=dict(result,generation=result['generation']+5)
        assert report.verify(recovered,B1,B0,release,dtb,ready_generation=11)[0]==raw
        reject(lambda:decode(recovered),'generation')
        reject(lambda:report.verify(result,B1,B0,release,dtb,ready_generation=11),'generation')
        rejected+=2
        assert data==raw and stats['average_scan_us']==494 and stats['full_log_checked']
        phase=stats['state']
        live=phase=='LIVE'
        if live:
            assert stats['buffers']==stats['first_live']==16
        else:
            assert stats['buffers']==183 and stats['windows']==192 and stats['inferences']==56
            assert stats['on']+stats['off']==949704 and stats['not_presented']>=8
            # 175 active buffers, then the simulated user stops on return 176.
            # The first half-window has no completed analysis to display.
            assert json.loads(raw)['stats']['view_us']==30000
            slots=(175*128-1)*494//30000-1
            assert stats['shown']+stats['display_skips']==slots,stats
        print('MOCK_REPORT',phase,'wire',len(result['packed']),'shown',stats['shown'],
              'skips',stats['display_skips'],'pairs',stats['buffers'],'matches',stats['matches'])
        for broken,reason in [('failure','failed'),('log','kernel record'),('cropped','incomplete'),
                              ('boot','physical result'),
                              ('stale','stale') if live else ('heartbeat','heartbeat')]:
            with tmp() as t:
                reject(lambda:transport(Path(t),release,raw,log,broken),reason)
            rejected+=1
        for key,value,reason in [('boot',B0,'reader'),('crc',1,'reader'),('generation',8,'generation'),
                                 ('ok',False,'reader'),('hash','0'*64,'integrity'),
                                 ('end',dict(TEMP,G3D=76000),'reader'),('prefix','4'*64,'kernel evidence')]:
            reject(lambda:decode(dict(result,**{key:value})),reason)
            rejected+=1
        for bad in (zlib.compress(bytes(32769)),zlib.compress(raw)+b'extra',zlib.compress(raw)[:-1]):
            reject(lambda:report.unpack(dict(result,packed=base64.b64encode(bad).decode())), 'integrity')
            rejected+=1
        for path,value,reason in [
                ('state','TESTED','profile'),('release','0'*64,'profile'),('stats.last',9999,'sequence'),
                ('stats.first_live',15,'validity'),('stats.counters.rows',127,'validity'),
                ('stats.counters.max_step',985,'step'),('stats.counters.elapsed_us',1,'sensor time'),
                ('stats.counters.on',0,'population'),('stats.labels',{},'analysis windows'),
                ('protection.max_gap_ms',800,'protection'),('protection.peak.LITTLE1',76000,'protection'),
                ('protection.profile','STANDBY','protection'),('protection.kernel.binding',[],'binding'),
                ('protection.kernel.power',[],'lifecycle'),('protection.kernel.cis',[],'lifecycle'),
                ('protection.kernel.dma',[],'DMA versus'),
                ('screen.image','REPLAY','simulated'),('screen.benchmark.pairs',0,'calibration'),
                ('screen.renderer.gpu',0,'render accounting'),('screen.renderer.compared',0,'render accounting')]:
            doc=json.loads(raw)
            parent=doc
            for part in path.split('.')[:-1]:
                parent=parent[part]
            parent[path.split('.')[-1]]=value
            modified=json.dumps(doc).encode()
            row=dict(result,packed=base64.b64encode(zlib.compress(modified)).decode(),hash=device.digest(modified))
            reject(lambda:decode(row),reason)
            rejected+=1
    return rejected


def main():
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__
    import threading
    fifo=pipeline.Analysis(None,threading.Event())
    packet=bytes(decoder.DMA)
    for i in range(64):
        fifo.submit(packet,i,False)
        assert fifo.stopping()==(i>=55)
    reject(lambda:fifo.submit(packet,64,False),'queue full')
    reject(lambda:fifo.submit(bytearray(packet),33,False),'independent DMA copy')
    data,_,release=rollout.package('install')
    for name,wanted in rollout.LIBS.items():
        rollout.baseline.check_file(ROOT/'build/digits'/name,wanted)
    lib=decoder.native(ROOT/'build/digits/host.so')
    for fault in (None,'warm','no_confirmation','signature','crc','last_row','first_tag'):
        print('SIMULATION_ONLY',fault or 'full_cycle',flush=True)
        with tempfile.TemporaryDirectory(dir=ROOT/'build') as t:
            output=exercise(Path(t),data,release,lib,fault)
            if fault is None:
                rows,dtb=output
    failures=checks(rows,dtb,release)
    with patch.object(report.acm,'console',side_effect=AssertionError('unexpected serial access')):
        reject(lambda:report.probe(B0,B0,release,False),'passive boot')
    print('DVS_INTEGRATION_MOCK_PASS cycle=1 launch_faults=5 invalid_reports='+str(failures),'serial=0')


if __name__=='__main__':
    main()
