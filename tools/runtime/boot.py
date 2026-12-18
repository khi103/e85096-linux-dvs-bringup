"""The DVS application loads only its private profile, after the common platform is up."""
import json
import os
from pathlib import Path
import signal
import socket
import struct
import subprocess
import sys
import threading
import time
import traceback

HERE=Path(__file__).resolve().parent
if __name__=='__main__':
    sys.path.insert(0,str(HERE))
import capture
import decoder
import device_health as device
from device_health import actual,boot_id,command,need,read
import panel
import pipeline
import protection as protect
import selector
from selector import ROOT,STATE,RUN

COMMANDS=(
    ('e850-dvs-ports.ko','e850_dvs_ports',('register_devices=1',)),
    ('fimc-is.ko','fimc_is',()),
    ('is-cis-s5krc1s.ko','is_cis_s5krc1s',()),
)


def gate(review):
    marker=selector.UNIT/'e850-platform.service.d'/selector.DROPIN
    selector.trusted(marker)
    for template in selector.BLOCKED:
        unit=template.replace('@.service','@e850.service')
        row=command('systemctl','show',unit,'-p','ActiveState,DropInPaths,SubState,LoadState')
        data=dict(s.split('=',1) for s in row.splitlines())
        expected=str(selector.UNIT/(template+'.d')/selector.DROPIN)
        need(data['DropInPaths']==expected and data['LoadState']=='loaded' and
             data['ActiveState']=='inactive' and data['SubState']=='dead','OV conflict '+unit)
    for name in ('platform','desktop@e850','access','xfce@e850','debug-kinfo','wifi'):
        need(command('systemctl','is-active','e850-'+name+'.service')=='active','inactive '+name)
    need(command('systemctl','is-active','e850-poweroff.socket')=='active','poweroff socket')
    actual={n for n in protect.CAMERA_MODULES if (protect.MODULE/n).exists()}
    expected={'fimc_is','e850_dvs_ports'} if review else set()
    if review and review.get('retained'):
        expected.add('is_cis_s5krc1s')
    need(actual==expected,'pre-existing camera')
    need(not os.path.lexists(protect.I2C/'7-0036/driver') and
         (protect.I2C/'7-0010').exists()==bool(review) and
         (protect.PLATFORM/'e850-dvs-port').exists()==bool(review) and
         not (protect.SENSOR/'of_node/i2c_dummy_enable').exists(),'port or nonpassive probe')
    need((protect.SENSOR/'of_node').resolve(strict=True).name=='is_sensor1@14410000' and
         (protect.CORE/'of_node').resolve(strict=True).name=='exynos_is@14440000','board CSI wiring')
    need(read('/proc/sys/kernel/modules_disabled')=='0','module loading unavailable')
    need(read('/run/e850-platform-startup.log').count('E850_DVS_COMMON_PASS')==1,
         'common platform completion')


def load(guard,name,module,path,extra):
    need(not (protect.MODULE/module).exists(),'second load prohibited')
    process=subprocess.Popen(['/usr/sbin/insmod',str(path),*extra],stdin=subprocess.DEVNULL)
    limit=time.monotonic()+30
    try:
        while process.poll() is None:
            guard.check()
            need(time.monotonic()<limit,'registration timeout '+module)
            time.sleep(.03)
    finally:
        # A stopped monitor must not leave a still-running insmod unaccounted for.
        if process.poll() is None:
            process.wait(timeout=30)
        print('E850_DVS_INSMOD',name,process.returncode,flush=True)
    need(process.returncode==0 and (protect.MODULE/module).is_dir(),'load failed '+module)


def links(guard):
    dtb=actual(ROOT/'ports.dtb')
    stages=(
        ('E850_DVS_PROFILE sha256='+dtb+' devices=1',),
        ('E850_CAMERA_CORE_READY','E850_CAMERA_SENSOR_READY device_id=1',
         'E850_DVS_PORT_READY device_id=1 sensor=42'),
        ('E850_DVS_CIS_BOUND port=1 addr=10 no transfer',),
    )
    required=[]
    for i,(name,module,extra) in enumerate(COMMANDS):
        guard.checkpoint()
        path=ROOT/name
        need(actual(path)==guard.policy['modules'][name],'module changed')
        retained=bool(guard.review) and i<2
        if not retained:
            load(guard,name,module,path,extra)
        else:
            need(read(protect.MODULE/module/'initstate')=='live','previous module inactive')
        guard.checkpoint()
        note=actual(protect.MODULE/module/'notes/.note.gnu.build-id')
        need(note==guard.policy['notes'][module],'module identity '+module)
        limit=time.monotonic()+15
        required.extend(stages[i])
        if retained and i==0:
            continue
        while not set(required)<=set(guard.records.binding):
            guard.checkpoint()
            need(time.monotonic()<limit,'driver readiness '+module)
            time.sleep(.025)
        need(sorted(required)==sorted(guard.records.binding),'unexpected driver registration')
        if i<=1:
            need(not os.path.lexists(protect.I2C/'7-0010/driver') and
                 read(protect.I2C/'7-0010/name')=='e850-dvs-cis','DVS client already bound')
        if i==1:
            for p in (protect.CORE,protect.SENSOR,protect.PLATFORM/'e850-dvs-port'):
                need((p/'driver/module').resolve(strict=True)==protect.MODULE/'fimc_is',
                     'provider binding '+p.name)
            protect.csi()
        print('E850_DVS_RETAINED' if retained else 'E850_DVS_REGISTERED',module,flush=True)
    guard.checkpoint()
    protect.modules(guard.policy['notes'],True)
    protect.idle(guard.rail)
    need(protect.cis()==0 and len(guard.records.binding)==5 and not guard.records.power and
         not guard.records.transitions and not guard.records.dma,'nonpassive bind')
    for number,name in capture.NAMES.items():
        node='video'+str(number)
        need(read(capture.VIDEO/node/'name')==name and Path('/dev',node).is_char_device(),'video node')
    need(read('/sys/module/e850_dvs_ports/parameters/register_devices')=='Y','registration flag')


def retained_links(guard,review):
    # Recover registration evidence from this same boot. The new live log
    # contains only the events after the application was replaced.
    if review.get('selection',{}).get('generation')==95:
        prior=STATE/'failure-94'/'stopped-85'
    elif review.get('selection',{}).get('generation') in (72,74,78):
        prior=STATE/'desktop-71'/'stopped-68'
    else:
        prior=STATE/('failure-60' if guard.rest==0 else 'failure-21')
    selector.safe(prior,0o700)
    path=prior/'events.kmsg'
    selector.trusted(path)
    need(actual(path)==review['retained'] and protect.cis()==guard.rest,'changed earlier evidence')
    markers=('E850_DVS_PROFILE sha256='+actual(ROOT/'ports.dtb')+' devices=1',
             'E850_CAMERA_CORE_READY','E850_CAMERA_SENSOR_READY device_id=1',
             'E850_DVS_PORT_READY device_id=1 sensor=42','E850_DVS_CIS_BOUND port=1 addr=10 no transfer')
    rows=path.read_bytes().splitlines()
    observed=[m for row in rows for m in markers if row.endswith(m.encode())]
    need(observed==list(markers),'registration evidence')
    protect.modules(guard.policy['notes'],True)
    protect.idle(guard.rail)
    for path in (protect.CORE,protect.SENSOR,protect.PLATFORM/'e850-dvs-port'):
        need((path/'driver/module').resolve(strict=True)==protect.MODULE/'fimc_is','retained provider')
    need((protect.I2C/'7-0010/driver/module').resolve(strict=True)==protect.MODULE/'is_cis_s5krc1s',
         'retained client')
    for number,name in capture.NAMES.items():
        node='video'+str(number)
        need(read(capture.VIDEO/node/'name')==name and Path('/dev',node).is_char_device(),'video node')
    with guard.lock:
        need(not guard.records.binding and not guard.records.transitions and not guard.records.power,
             'unexpected activation')
        guard.records.binding.extend(observed)
    guard.checkpoint()


def registered_peer():
    """A single bounded Tailscale path check with the already enrolled PC."""
    import ipaddress
    root=Path('/opt/e850-remote')
    # dpkg-deb extraction can restore the package's directory permissions.
    # Keep the endpoint file private and require a root-owned, immutable path
    # from the desktop account's point of view.
    mode=root.lstat().st_mode & 0o7777
    need(mode in (0o700,0o750,0o755),'remote directory permissions')
    selector.safe(root,mode)
    ts=root/'tailscale'
    selector.trusted(ts)
    selector.trusted(root/'access-pair')
    need((root/'access-pair').lstat().st_mode & 0o7777==0o600,'private endpoint file')
    need(actual(ts)=='d260234fea46a964294aa893207d5b1ad8c38e04f5a025a70487ffc3ad53967b',
         'remote client identity')
    local,peer=read(root/'access-pair').split()
    need(local!=peer and all(ipaddress.ip_address(x) in ipaddress.ip_network('100.64.0.0/10')
                            for x in (local,peer)),'registered endpoints')
    try:
        status=subprocess.run([str(ts),'status','--json'],timeout=4,capture_output=True)
        if status.returncode or status.stderr:
            return 'status-unavailable'
        info=json.loads(status.stdout)
        peers=[p for p in (info.get('Peer') or {}).values() if peer in p.get('TailscaleIPs',[])]
        if (info['BackendState']!='Running' or local not in info['TailscaleIPs'] or len(peers)!=1 or
                not info['Self']['UserID'] or peers[0]['UserID']!=info['Self']['UserID']):
            return 'peer-unavailable'
        if peers[0].get('Online') is not True:
            return 'pc-offline'
        if peers[0].get('Active') and peers[0].get('RxBytes',0)>0:
            return 'connected'
        response=subprocess.run([str(ts),'ping','--c=1','--timeout=4s','--until-direct=false',peer],
                                capture_output=True,timeout=7)
        if not response.returncode and response.stdout.startswith(b'pong from ') and not response.stderr:
            return 'reply'
        return 'no-reply'
    except (subprocess.TimeoutExpired,ValueError,KeyError,TypeError):
        return 'unavailable'


def sleep_until_network(stop):
    # systemd starts wlan before the association and address are complete.
    deadline=time.monotonic()+90
    while True:
        device.thermal()
        protect.irq()
        carrier=Path('/sys/class/net/wlan0/carrier')
        if carrier.is_file() and read(carrier)=='1':
            return
        need(not stop.wait(.2) and time.monotonic()<deadline,'wireless not ready')


class Switch:
    """A local desktop can request one change. Only the capture owner starts a stream."""
    def __init__(self,guard,stop,shutdown):
        self.guard=guard
        self.shutdown=shutdown
        self.stop=stop
        self.finished=threading.Event()
        self.lock=threading.Lock()
        self.pending=None
        self.last=-10.

    def counters(self,data):
        """Read only aggregate counters from one atomic sample. No scene data."""
        path=RUN/'status.json'
        if (data['phase'] not in ('LIVE','STOPPED') or self.pending or
                not path.exists() or (RUN/'failure.json').exists()):
            return 'UNAVAILABLE'
        selector.trusted(path)
        with path.open('rb') as src:
            st=os.fstat(src.fileno())
            need(0<st.st_size<=32768,'counter size')
            doc=json.loads(src.read(32769))
        live=data['phase']=='LIVE'
        if (doc['state']!=data['phase'] or doc['boot']!=data['boot'] or
                doc['release']!=data['release'] or doc['start']+(1 if live else 2)!=data['generation'] or
                live and (self.stop.is_set() or not 0<=time.time()-st.st_mtime<=15)):
            return 'UNAVAILABLE'
        stats,view,g=doc['stats'],doc['screen'],doc['protection']
        r,k,c=view['renderer'],g['kernel'],stats['counters']
        need(stats['verified'] and not c['error'] and g['done'] is (not live) and
             k['power']==([1] if live else [1,0]) and len(k['dma'])==(1 if live else 2),
             'incomplete stream counters')
        answer=dict(data,source=doc['source'],start=doc['start'],buffers=c['buffers'],rows=c['rows'],
                    elapsed_us=c['elapsed_us'],on=c['on'],off=c['off'],windows=stats['windows'],
                    directions=stats['directions'],polarities=stats['polarities'],zones=stats['zones'],
                    shown=view['shown'],preferred=r['preferred'],gpu=r['gpu'],compared=r['compared'],
                    peak=max(g['peak'].values()),gap=g['max_gap_ms'],queue=doc['queue']['peak'])
        if 'card' in stats:
            answer.update(view_us=stats['view_us'],card=stats['card'])
        if not live:
            answer.update(cooling=doc['cooling'],backlog_pause=doc.get('backlog_pause',False))
        self.guard.check()
        need(selector.load()==data,'changed counters')
        return json.dumps(answer,separators=(',',':'))

    def request(self,op):
        with self.lock:
            self.guard.check()
            data=selector.load()
            phase=data['phase']
            if self.shutdown.is_set() or data['boot']!=self.guard.boot:
                return 'UNAVAILABLE'
            if op==b'status':
                return phase+' '+str(data['generation'])
            if op==b'counters':
                return self.counters(data)
            if op not in (b'on',b'off',b'toggle'):
                return 'UNKNOWN'
            now=time.monotonic()
            if self.pending or (op==b'toggle' and now-self.last<1):
                return 'BUSY'
            if phase=='LIVE' and op!=b'on' and not self.stop.is_set():
                self.stop.set()
                self.last=now
                return 'STOPPING'
            if phase=='STOPPED' and op!=b'off':
                selector.check_heartbeat(data)
                if pipeline.hottest(self.guard)>=62000:
                    return 'COOLING'
                self.pending=(data,now)
                self.last=now
                return 'STARTING'
            return 'BUSY'

    def take(self):
        with self.lock:
            current,self.pending=self.pending,None
            return current

    def serve(self):
        while not self.finished.is_set():
            try:
                conn,_=self.sock.accept()
            except TimeoutError:
                continue
            with conn:
                try:
                    conn.settimeout(.3)
                    peer=struct.unpack('3i',conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
                    if peer[1]==1000:
                        conn.sendall(self.request(conn.recv(32)).encode())
                except (OSError,RuntimeError,ValueError,KeyError,TypeError) as exc:
                    print('E850_DVS_CONTROL',str(exc)[:120],flush=True)

    def __enter__(self):
        self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        try:
            self.sock.bind(panel.ENDPOINT)
            self.sock.listen(4)
            self.sock.settimeout(.2)
            panel.install()
            self.guard.checkpoint()
            self.worker=threading.Thread(target=self.serve,name='DVS desktop',daemon=True)
            self.worker.start()
            self.guard.switch=self
            return self
        except BaseException:
            self.sock.close()
            raise

    def __exit__(self,*_):
        self.finished.set()
        self.worker.join(2)
        self.sock.close()
        need(not self.worker.is_alive(),'desktop control busy')


def standby(guard,shutdown,screen_ready):
    class Idle:
        @staticmethod
        def stats():
            return dict(backend='Idle',gpu=0,gpu_us=0,kernel_us=0)

    def pulse():
        guard.check()
        data=selector.load()
        if data['phase']=='ARMED':
            return data
        need(data['phase'] in ('TESTED','READY','STOPPED') and data['boot']==guard.boot,
             'standby selection changed')
        selector.atomic(RUN/'heartbeat.json',dict(selection=data,clock=time.monotonic()))
        if data['phase']=='STOPPED' and not shutdown.is_set():
            ticket=guard.switch.take()
            if ticket:
                guard.checkpoint()
                protect.idle(guard.rail)
                protect.unowned()
                need(protect.cis()==5 and guard.done_stream,'prior capture incomplete')
                return selector.manual_start(data,ticket)
        if data['phase']=='READY' and (RUN/'field.json').exists() and not shutdown.is_set():
            guard.checkpoint()
            protect.idle(guard.rail)
            protect.unowned()
            need(protect.cis()==guard.rest,'prior transfer')
            return selector.reviewed_start(data)
        return data

    if screen_ready and not shutdown.is_set():
        with panel.window(RUN) as link:
            screen=pipeline.Screen(Idle(),link,guard)
            while not shutdown.is_set() and not link.stopped:
                data=pulse()
                if data['phase']=='STARTING':
                    return data
                if data['phase']=='ARMED':
                    break
                approved=data['phase']=='READY'
                hint=('Close this window, then use Xfce Power Off' if approved else
                      'Waiting for the host verification')
                screen.message('READY' if approved else 'STANDBY',hint)
                shutdown.wait(1)
    while not shutdown.is_set():
        data=pulse()
        if data['phase']=='STARTING':
            return data
        shutdown.wait(.25 if data['phase']=='STOPPED' else 1)


def main():
    need(HERE==ROOT and sys.flags.isolated and sys.argv[1:]==['--run'] and os.geteuid()==0,
         'expected service')
    os.umask(0o077)
    selector.safe(RUN,0o700)
    data=selector.load()
    boot=boot_id()
    release=selector.manifest()
    review=None
    retained=False
    if data['phase']=='STOPPED' and data['boot']==boot:
        suffix=str(data['generation'])
        proof=STATE/('desktop-review-'+suffix+'.json')
        selector.trusted(proof)
        review=json.loads(proof.read_bytes())
        used=STATE/('desktop-consumed-'+suffix+'.json')
        need(data['generation'] in (52,72,74,78,95) and data['release']==release and review['selection']==data
             and review['retained'] and not os.path.lexists(used),'invalid desktop upgrade')
        proof.rename(used)
        selector.directory_sync(STATE)
        retained=True
        current=data
        phase='STOPPED'
    elif data['phase']=='REVIEWED' and data['boot']==boot:
        retained=data['generation'] in (22,29,61)
        proof=STATE/(f"review-{data['generation']}.json" if retained else 'registration.json')
        selector.trusted(proof)
        review=json.loads(proof.read_bytes())
        need(data['release']==review['release']==release and review['boot']==boot and
             (data['generation']==3 or retained and review['failed']==data['generation']-1 and review['retained']),
             'invalid registration approval')
        phase='TESTING'
        current=selector.update(data,phase,boot)
    else:
        phase=selector.choose(data,boot,release)
        current=selector.update(data,phase,boot,new_boot=True)
    if phase=='HOLD':
        print('E850_DVS_HOLD no start permit',flush=True)
        return
    shutdown=threading.Event()
    stop=threading.Event()

    def ending(*_):
        shutdown.set()
        stop.set()

    signal.signal(signal.SIGTERM,ending)
    signal.signal(signal.SIGINT,ending)

    def save(report):
        selector.atomic(RUN/'status.json',dict(boot=boot,release=release,**report))

    def change(phase):
        nonlocal current
        current=selector.update(current,phase,boot)

    monitor=None
    try:
        device.hardware(boot,device.OV_ARGS)
        protect.irq()
        gate(review)
        sleep_until_network(shutdown)
        device.storage()
        policy=json.loads((ROOT/'policy.json').read_bytes())
        lib=decoder.native()
        trial=phase=='TESTING'
        continuity=((STATE/'failure-51',review['files']) if phase=='STOPPED' and
                    data['generation']==52 else None)
        monitor=(protect.Guard(boot,policy,RUN,'RETAINED',continuity=continuity) if retained else
                 protect.Guard(boot,policy,RUN,'REGISTER',review))
        if retained and trial and data['generation']==61:
            monitor.rest=0
        with monitor as guard:
            with capture.exclusive():
                if retained:
                    retained_links(guard,review)
                else:
                    links(guard)
                with guard.lock:
                    guard.profile='STANDBY' if trial else 'LIVE'
                    guard.phase='idle'
                guard.checkpoint()
            need(not shutdown.is_set(),'cancelled before launch')
            if phase=='STARTING':
                # Only the cold power path, with the sensor still off and
                # the service watchdog running. Never restart a network unit.
                guard.checkpoint()
                protect.idle(guard.rail)
                path_state=registered_peer()
                guard.checkpoint()
                protect.idle(guard.rail)
                print('E850_DVS_PC',path_state,flush=True)
                need(not shutdown.is_set(),'shutdown during connection check')
            if trial:
                with capture.exclusive(), pipeline.ready(guard,RUN,lib) as screen:
                    result=pipeline.simulated(lib,guard,screen,ROOT/'samples.gz',stop)
                result['queue_test']=pipeline.test_queue(guard,lib,stop)
                guard.checkpoint()
                protect.unowned()
                protect.idle(guard.rail)
                save(dict(state='TESTED',result=result,protection=guard.summary()))
                change('TESTED')
                print('E850_DVS_PASSIVE_TEST_PASS',flush=True)
                resumed=standby(guard,shutdown,True)
                if resumed is None:
                    return
                current=resumed
                phase='STARTING'
                need(not stop.is_set() and current['phase']=='STARTING','field cancelled')
                with guard.lock:
                    guard.profile='LIVE'
                guard.checkpoint()
            if phase=='STOPPED':
                guard.done_stream=True
                with capture.exclusive(),pipeline.ready(guard,RUN,lib) as screen:
                    screen.message('STANDBY','Checking display   /   Sensor off')
                    guard.checkpoint()
                queue_test=pipeline.test_queue(guard,lib,stop)
                guard.checkpoint()
                protect.idle(guard.rail)
                protect.unowned()
                need(not guard.records.power and not guard.records.transitions and
                     not guard.records.dma and protect.cis()==5,'desktop preflight sensor activity')
                selector.atomic(RUN/'display.json',dict(screen=screen.summary(),protection=guard.summary(),
                                                        queue=queue_test))
            with Switch(guard,stop,shutdown):
                source='field' if trial else 'power'
                while True:
                    if current['phase']=='STARTING':
                        start=current['generation']
                        def publish(report):
                            if current['phase']=='STARTING':
                                change('LIVE')
                            save(dict(report,source=source,start=start))
                        with pipeline.ready(guard,RUN,lib) as screen:
                            result=pipeline.physical(guard,lib,screen,stop,publish)
                        guard.checkpoint()
                        protect.idle(guard.rail)
                        protect.unowned()
                        save(dict(result,source=source,start=start))
                        change('STOPPED')
                        print('E850_DVS_STREAM_STOPPED', 'cooling',int(result['cooling']),
                              'backlog_pause',int(result['backlog_pause']),
                              'peak_queue',result['queue']['peak'],
                              'buffers',result['stats']['counters']['buffers'],flush=True)
                    resumed=standby(guard,shutdown,False)
                    if resumed is None:
                        break
                    need(resumed==dict(current,phase='STARTING',generation=current['generation']+1),
                         'desktop generation')
                    stop.clear()
                    need(not shutdown.is_set(),'shutdown before desktop start')
                    guard.restart(current['generation'])
                    current=resumed
                    source='icon'
    except BaseException as e:
        traceback.print_exc()
        previous=selector.load()
        if previous['boot']==boot and previous['phase']!='ARMED':
            selector.update(previous,'FAILED',boot)
        if read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0':
            chain=[]
            first=e
            while first is not None and len(chain)<20:
                chain.append(type(first).__name__+': '+str(first)[:160])
                first=first.__cause__ or first.__context__
            incident=monitor.incident if monitor else None
            selector.atomic(RUN/'failure.json',dict(boot=boot,at=current['phase'],reason=str(e)[:240],
                                                    first=incident['error'] if incident else chain[-1],
                                                    incident=incident,chain=chain))
        raise


if __name__=='__main__':
    main()
