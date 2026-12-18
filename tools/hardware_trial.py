"""OV-only readiness checks, passive UART proof and one orderly trial boot."""
import base64
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import secrets
import select
import subprocess
import sys
import threading
import time

import acm
import check_board
import device_health
from baseline import sha
from profile_dtb import need,once
from staging import values

HERE=Path(__file__).resolve().parent


@contextmanager
def receive(out,*,attended=False):
    """Child opens only ttyUSB0 O_RDONLY. The WSL root identity is for fuser and FTDI."""
    helper=HERE/'uart_receive.py'
    need(helper.resolve(strict=True)==helper and os.environ.get('WSL_DISTRO_NAME')=='Ubuntu-24.04',
         'local WSL receiver identity')
    cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/python3',
         '-IB',str(helper),'--attended' if attended else '--listen']
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    data=bytearray()
    errors=[]
    ended=[]
    def pump():
        try:
            for line in proc.stdout:
                row=line.strip()
                if row.startswith(b'E850_RX_END '):
                    ended.append(int(row.split()[1]))
                    return
                data.extend(base64.b64decode(row,validate=True))
                need(len(data)<=4000000,'UART size')
        except BaseException as exc:
            errors.append(exc)
    thread=threading.Thread(target=pump,daemon=True)
    started=False
    try:
        need(select.select([proc.stdout],[],[],18)[0] and
             proc.stdout.readline().strip()==b'E850_RX_READY','FTDI admission')
        thread.start()
        started=True
        yield (data,thread.is_alive) if attended else data
    finally:
        try:
            if proc.poll() is None:
                proc.stdin.write(b'Q')
                proc.stdin.flush()
        except BrokenPipeError:
            errors.append(RuntimeError('listener closed early'))
        finally:
            proc.stdin.close()
        if started:
            thread.join(timeout=12)
        rc=proc.wait(timeout=12)
        err=proc.stderr.read()
        acm.save(out,'receiver.err',err)
        acm.save(out,'serial.uart',bytes(data))
        print('RX',rc,len(data),sha(data),sha(err),flush=True)
        need(rc==0 and not err and not thread.is_alive() and not errors and
             ended==[len(data)],'FTDI receipt')


def telemetry():
    return check_board.platform()+check_board.guard_inspection().split('def inspect(result):')[0]


RX_CHECK=r'''
def prove(result):
    state(EXPECTED_BOOT)
    hardware(EXPECTED_BOOT,OV_ARGS)
    modules(NOTES,False)
    idle(rail_path())
    unowned()
    need(kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),{})[3]==4,'protection markers')
    need(read('/proc/sys/kernel/printk').split()==['8','4','1','7'],'serial logging')
    # A userspace notification to the kernel log, not a write to the FTDI.
    marker=PROBE.encode('ascii')
    with open('/dev/kmsg','wb',buffering=0) as stream:
        need(stream.write(b'<6>'+marker+b'\n')==4+len(marker),'kernel marker')
    result['peak']=max(state(EXPECTED_BOOT).values())
    result['rx']=PROBE


run_checked(prove,EXPECTED_BOOT)
'''


def receiver_test(out,boot,check):
    marker='E850_DVS_RX_'+secrets.token_hex(10)
    body=telemetry()+values(PROBE=marker)+RX_CHECK
    if check:
        acm.console(body,boot,'dvs-rx',check=True,timeout=30)
        return
    with receive(out) as data:
        result=acm.console(body,boot,'dvs-rx',check=False,timeout=30)
        need(result['ok'] and result['rx']==marker,'no UART proof request')
        limit=time.monotonic()+4
        while marker.encode() not in data and time.monotonic()<limit:
            time.sleep(.04)
    need(data.count(marker.encode())==1,'no unique receive-only UART proof')
    acm.save(out,'receiver.json',(json.dumps(result)+'\n').encode())


TRUST=r'''
def trusted_application():
    import sys
    root=Path('/opt/e850-dvs')
    info=root.lstat()
    need(root.resolve(strict=True)==root and info.st_uid==0 and stat.S_IMODE(info.st_mode)==0o755,
         'package folder')
    path=root/'manifest.json'
    need(actual(path)==RELEASE and path.stat().st_uid==0 and not path.stat().st_mode&0o022,
         'manifest ID')
    files=json.loads(path.read_bytes())['files']
    need(set(p.name for p in root.iterdir())==set(files)|{'manifest.json'},'application inventory')
    for name,want in files.items():
        f=root/name
        need(actual(f)==want and f.stat().st_uid==0 and not f.stat().st_mode&0o022,
             'application file '+name)
    sys.path.insert(0,str(root))
    import installer
    need(installer.HERE==root,'installer module location')
    return installer
'''

PREBOOT=r'''
def preboot():
    need(EXPECTED_BOOT==boot_id(),'boot ID')
    hardware(EXPECTED_BOOT,OV_ARGS)
    state(EXPECTED_BOOT)
    modules(NOTES,False)
    idle(rail_path())
    unowned()
    app=trusted_application()
    previous=Path('/run')/('e850-dvs-stage-'+STAGE)/'private/receipt.json'
    need(actual(previous)==RECEIPT and previous.stat().st_uid==0,'preparation receipt')
    entry=json.loads(previous.read_bytes())
    need(entry['mode']=='--prepare' and entry['boot']==EXPECTED_BOOT and
         entry['release']==RELEASE,'receipt mismatch')
    with app.capture.exclusive():
        need(app.installed(RELEASE)==dict(phase='TRIAL',release=RELEASE,boot=EXPECTED_BOOT,generation=0),
             'not the pending OV rehearsal')
        app.original(app.ROOT)
        app.units(True,True)
        app.check_shutdown(app.ROOT)
        need(command('systemctl','is-enabled',app.SERVICE)=='enabled' and
             command('systemctl','is-active','serial-getty@ttyGS0')=='active','recovery services')
        need(command('systemctl','show','serial-getty@ttyGS0','-p','ExecStart','--value').find(
             '--autologin')>=0 and read('/sys/class/udc/13600000.dwc3/state')=='configured',
             'USB recovery unavailable')
        storage()
        state(EXPECTED_BOOT)
        app.no_sessions()
        os.sync()
        need(kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),{})[3]==4,'protection markers')
        app.check_shutdown(app.ROOT)
        state(EXPECTED_BOOT)
        modules(NOTES,False)
        idle(rail_path())
        unowned()
    report(PERMIT)


try:
    preboot()
except Exception as exc:
    report(dict(boot=boot_id(),ok=False,error=str(exc)[:200]))
    raise SystemExit(74)
'''

POSTBOOT=r'''
def postboot(result):
    result['temperatures']=hardware(EXPECTED_BOOT,OV_ARGS)
    state(EXPECTED_BOOT)
    result['loaded']=sorted(n for n in CAMERA_MODULES if (MODULE/n).exists())
    result['phase']='unknown'
    run=Path('/run/e850-dvs')
    folder=Path('/var/lib/e850-dvs')
    if (folder/'selection.json').is_file():
        record=json.loads((folder/'selection.json').read_bytes())
        result['phase']=record['phase']
        result['recorded_release']=record['release']
        result['generation']=record['generation']
    result['service']=command('systemctl','show','e850-dvs','-p','ActiveState,SubState,Result')
    if (run/'failure.json').is_file():
        result['failure']=json.loads((run/'failure.json').read_bytes())
    if not CONFIRM:
        result['rail']=[read(rail_path()/k) for k in ('state','num_users')]
        result['journal']=command('journalctl','-b','-u','e850-dvs','-o','cat',
                                  '--no-pager','-n','18')[-1180:]
        if result['phase']=='TESTED' and (run/'status.json').is_file():
            item=json.loads((run/'status.json').read_bytes())
            result['replay']={k:item['result'][k] for k in ('windows','inferences','seconds','gpu')}
            result['guard']=item['protection']
        elif (run/'last.kmsg').is_file():
            result['last']=base64.b64encode((run/'last.kmsg').read_bytes()[-930:]).decode()
        return
    need(boot_id()!=ORIGINAL,'OV boot unchanged')
    app=trusted_application()
    sel=app.selector
    current=app.installed(RELEASE)
    need(current==dict(phase='TESTED',generation=111 if HELD_TRIAL else 63 if COLD_TRIAL else 31 if RETAINED else 17 if FIELD else 10 if RECOVERED else 5 if CORRECTED else 2,
                       boot=EXPECTED_BOOT,release=RELEASE),
         'trial incomplete')
    sel.safe(run,0o700)
    sel.check_heartbeat(current)
    app.units(True,False)
    app.original(app.ROOT)
    app.no_sessions()
    app.check_shutdown(app.ROOT)
    storage()
    state(EXPECTED_BOOT)
    idle(rail_path())
    unowned()
    policy=json.loads((app.ROOT/'policy.json').read_bytes())
    modules(policy['notes'],True)
    rest=5 if RETAINED else 0
    need(cis()==rest and command('systemctl','is-active','serial-getty@ttyGS0')=='active',
         'nonpassive binding or no recovery')
    need(kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),{})[3]==4,'protection markers')
    status=run/'status.json'
    sel.trusted(status)
    body=json.loads(status.read_bytes())
    need(body['state']=='TESTED' and body['release']==RELEASE and body['boot']==EXPECTED_BOOT,
         'replay evidence')
    guard=body['protection']
    logs=guard['kernel']
    if CORRECTED:
        need((logs['early_core'],logs['early_sensor'])==(23,5),'reconstructed registration history')
    need(guard['states']==[rest] and not logs['power'] and not logs['cis'] and not logs['dma'] and
         len(logs['binding'])==5 and guard['profile']=='STANDBY' and guard['max_gap_ms']<800 and
         max(guard['peak'].values())<76000,'passive proof')
    row=body['result']
    if COLD_TRIAL:
        need(guard['gpu_metric']=='runtime_pm' and guard['samples']>guard['missing_gpu'],'GPU PM sampling')
    if RETAINED or COLD_TRIAL:
        test=row['queue_test']
        need(test['words']==8388608 and test['bands']==4 and 0<=test['peak']<=32 and 1<=test['seconds']<4,'dense test')
        result['queue_test']=test
    screen=row['screen']
    need(row['source']=='generated' and row['windows']==screen['shown']==192 and row['inferences']==56
         and len(screen['proofs'])==8 and screen['renderer']['compared']==18 and
         screen['renderer']['gpu']>=18 and actual(run/'simulated.png')==screen['image'] and
         screen['benchmark']['sha256']==CALIBRATION and row['gpu']['type']==4,'replay proof')
    result.update(status=actual(status),seconds=row['seconds'],gpu=row['gpu'],protection=guard,
                  render=screen['renderer'],benchmark=screen['benchmark'],image=screen['image'])
    sel.check_heartbeat(current)
    state(EXPECTED_BOOT)
    modules(policy['notes'],True)
    idle(rail_path())
    need(cis()==rest,'unexpected access')
    ready=sel.update(current,'READY',EXPECTED_BOOT)
    time.sleep(1.5)
    sel.check_heartbeat(ready)
    result['phase']=ready['phase']
    result['generation']=ready['generation']
    result['end']=state(EXPECTED_BOOT)


run_checked(postboot,EXPECTED_BOOT)
'''


def serial_console(boot,permit,script,out,check):
    """Only a successful response for this boot and this release permits one reboot."""
    payload=(values(EXPECTED_BOOT=boot)+script).encode()
    lines,marks=acm.make_lines(payload,boot,secrets.token_hex(8))
    expected=base64.b64encode(json.dumps(permit,sort_keys=True,separators=(',',':')).encode()).decode()
    ps=acm.ps_transport(55)
    ps=once(ps,"    $phase='OPEN'","    $agreed=0\n    $phase='OPEN'")
    ps=once(ps,'                [Console]::WriteLine($row)',
            '                [Console]::WriteLine($row)\n'
            "                if($i -eq $commands.Count-2 -and $row -ceq 'DVS_DATA "+expected+
            "'){$agreed++}else{throw [IO.InvalidDataException]::new()}")
    ps=once(ps,"    [Console]::WriteLine('PHASE=COMPLETE')",
            "    if($agreed -ne 1){throw [IO.InvalidDataException]::new()}\n"
            '    $p.Write(" systemctl reboot'+chr(96)+'r")\n'
            "    [Console]::WriteLine('PHASE=COMPLETE')")
    args=['powershell.exe','-NoProfile','-NonInteractive','-EncodedCommand',
          base64.b64encode(ps.encode('utf-16-le')).decode()]
    need(len(subprocess.list2cmdline(args))<27000 and ps.count('systemctl reboot')==1,
         'reboot transport size')
    if check:
        print('STATIC_ONLY one-rehearsal',len(lines),sha(payload),sha(ps.encode()))
        return
    data=(json.dumps(dict(commands=lines,marks=marks))+'\n').encode('ascii')
    acm.save(out,'before.py',payload)
    acm.save(out,'reboot.ps1',ps.encode())
    acm.save(out,'commands.json',data)
    reply=subprocess.run(args,input=data,capture_output=True,timeout=124)
    acm.save(out,'out',reply.stdout)
    acm.save(out,'err',reply.stderr)
    need(acm.parse(reply,len(lines))==permit,'reboot receipt')


STREAM_MARKERS=(
    b'E850_DVS_PROFILE sha256=3367578bdbf5843861af19d22320011261f5dc3e2b25265cde857d8c26110a99 devices=1',
    b'E850_CAMERA_CORE_READY',b'E850_CAMERA_SENSOR_READY device_id=1',
    b'E850_DVS_PORT_READY device_id=1 sensor=42',
    b'E850_DVS_CIS_BOUND port=1 addr=10 no transfer',
    b'E850_DVS_POWER enabled=1',
    b'E850_DVS_CIS op=0 state=1',b'E850_DVS_CIS op=1 state=2',
    b'E850_DVS_CIS op=2 state=3',b'E850_DVS_CIS op=3 state=4',
)
DMA_START=re.compile(rb'\[CSI1\]\[VC0\]\[F[23]\] DMA on \[([0-8])/1/([0-8])\]$')


def stream_stamps(capture):
    """Return complete, increasing kernel timestamps only for one ordered start."""
    expected=iter(STREAM_MARKERS)
    pending=next(expected)
    found=[]
    for row in capture.split(b'\n')[:-1]:
        line=row.removesuffix(b'\r')
        dma=DMA_START.search(line)
        if not line.endswith(STREAM_MARKERS) and not dma:
            continue
        stamp=re.match(rb'^\[ *(\d+\.\d{6})\][ I]\[\d+:[^]\r\n]{1,64}\] ',line)
        if not stamp or (found and float(stamp[1])<=found[-1]):
            return []
        if dma:
            if pending or len(found)!=len(STREAM_MARKERS) or int(dma[1])+int(dma[2])>7:
                return []
        elif not pending or not line.endswith(pending):
            return []
        found.append(float(stamp[1]))
        pending=next(expected,None)
    return found if len(found)==len(STREAM_MARKERS)+1 else []


def console_finish(*,shutdown=False):
    if not select.select([sys.stdin],[],[],.25)[0]:
        return False
    line=sys.stdin.readline()
    need(line,'local terminal disconnected')
    need(line.strip()!='cancel','user cancelled recording')
    if line.strip()=='finish' and shutdown:
        print('KEEP_RECEIVING waiting for power-off tail or local cancel',flush=True)
        return False
    return line.strip()=='finish'


def power_tail(data):
    pos=data.find(b'reboot: Power down')
    return pos>=0 and any(marker in data[pos:] for marker in
                         (b's2mpu12_read_pwron_status :',b'exynos-reboot 11860000.reboot: Power off('))


def wait_for_boot(data,alive,finish=console_finish):
    """An attended log ends on a local command, never on elapsed boot time."""
    previous=-1
    announced=set()
    while True:
        need(alive(),'receiver ended unexpectedly')
        if len(data)!=previous:
            capture=bytes(data)
            previous=len(capture)
            need(previous<=4000000 and capture.count(b'U-Boot 2026.01-dirty')<=1,
                 'oversize or repeated boot')
            for tag,needle in (('BOOT',b'U-Boot 2026.01-dirty'),('KERNEL',b'Starting kernel ...'),
                               ('TMU',b'E850_TMU_INIT COMPLETE read-only'),
                               ('PORT',STREAM_MARKERS[3]),('CIS',STREAM_MARKERS[4]),
                               ('STREAM',STREAM_MARKERS[-1]),('DMA',b' DMA on ['),
                               ('POWER_DOWN',b'reboot: Power down')):
                if tag not in announced and needle in capture:
                    announced.add(tag)
                    print('RX_SEEN',tag,previous,flush=True)
            if 'POWER_TAIL' not in announced and power_tail(capture):
                announced.add('POWER_TAIL')
                print('RX_SEEN POWER_TAIL',previous,flush=True)
            if 'DMA' in announced and 'ORDER' not in announced:
                stamps=stream_stamps(capture)
                if stamps:
                    announced.add('ORDER')
                    print('DVS_DMA_ON_OBSERVED',stamps[-1],flush=True)
        if finish():
            return


def uart_proof(capture):
    rows=re.findall(rb'(?m)^\[ *\d+\.\d+\].*?Kernel command line: ([^\r\n]+)',capture)
    need(len(rows)==1 and sha(rows[0].strip())==device_health.OV_ARGS and
         capture.count(b'U-Boot 2026.01-dirty')==1,'saved profile UART evidence')
    need(capture.count(b'E850_TMU_INIT COMPLETE read-only')==1 and
         not any(x in capture for x in (b'Kernel panic',b'E850_CORE STOP',b'EXT4-fs error',
                                         b'Internal error: Oops',b'E850_DVS_STOP')),
         'review UART record before proceeding')
    probes=re.findall(rb'E850_TMU_INIT zone=(\w+) [^\n]*?cached_temp=(\d+)',capture)
    need(len(probes)==3 and {k for k,v in probes}=={b'LITTLE0',b'LITTLE1',b'G3D'}
         and all(5<=int(v)<76 and int(v)!=10 for k,v in probes),'thermal startup evidence')


def rehearse(out,boot,release,previous,check):
    permit=dict(boot=boot,ok=True,release=release,action='passive-registration',nonce=secrets.token_hex(10))
    script=telemetry()+values(STAGE=previous['token'],RECEIPT=previous['proof'],RELEASE=release,
                             PERMIT=permit)+TRUST+PREBOOT
    if check:
        serial_console(boot,permit,script,None,True)
        return
    import fcntl
    with (out.parent/'board.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with receive(out) as data:
            serial_console(boot,permit,script,out,False)
            print('ORDERLY_REQUEST_SENT serial receive only',flush=True)
            limit=time.monotonic()+126
            while time.monotonic()<limit:
                if data and any(s in data for s in (b'Kernel panic',b'Internal error: Oops',b'E850_CORE STOP')):
                    raise RuntimeError('UART failure, no retry')
                time.sleep(.5)
    uart_proof(data)
    acm.save(out,'requested.json',(json.dumps(permit)+'\n').encode())


def postboot(boot,original,release,calibration,confirm,check,corrected=False,recovered=False,field=False,
             retained=False,cold_trial=False,held_trial=False):
    need(not held_trial or (cold_trial and confirm and not (corrected or recovered or field or retained)),
         'independent cold trial')
    script=telemetry()+values(RELEASE=release,ORIGINAL=original,CONFIRM=confirm,
                              CALIBRATION=calibration,COLD_TRIAL=cold_trial,HELD_TRIAL=held_trial,
                              CORRECTED=corrected,RECOVERED=recovered,FIELD=field,RETAINED=retained)+TRUST+POSTBOOT
    return acm.console(script,boot,'dvs-confirm' if confirm else 'dvs-status',check=check,timeout=60)
