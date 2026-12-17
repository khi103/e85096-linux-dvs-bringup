"""Verify the stopped passive registration against kmsg, UART and both real module notes."""
from pathlib import Path
import re

import acm
from baseline import sha
import hardware_trial as trial
from profile_dtb import need
from staging import values

INITIAL='9eb953ddeca5d3e5f537a3db949f5f34ccefbdca826700fb27a35ec8c257a43c'
UART='a0516744e5f379592438147e83561ceeda07e8e0aa42bbd9e7bde5d5d4e3590e'
STOP='[@][ERR]is_ssxvc0_video_open:149:is_resource_open is fail(-11)'


def correlate(data):
    trial.uart_proof(data)
    before=data.index(b'E850_DVS_PROFILE ')
    core=data.index(b'E850_CAMERA_CORE_READY',before)
    start=data.index(b'exynos-is-ssdevice_idvc0(214) is created.',core)
    error=data.index(STOP.encode(),start)
    sensor=data.index(b'E850_CAMERA_SENSOR_READY device_id=1',error)
    port=data.index(b'E850_DVS_PORT_READY device_id=1 sensor=42',sensor)
    need(before<core<start<error<sensor<port and
         data.count(b'E850_DVS_PROFILE ')==data.count(STOP.encode())==1,
         'UART registration sequence')
    messages=[line.strip() for line in data[before:].splitlines() if b'is_resource_open is fail' in line]
    need(len(messages)==28 and all(re.search(rb'\bv4l_id:\s*\d+\] ',l) and
         l.endswith(b'is_resource_open is fail(-11)') for l in messages) and
         data[before:core].count(b'is_resource_open is fail(-11)')==23 and
         data[core:sensor].count(b'is_resource_open is fail(-11)')==5 and
         not any(w in data[before:] for w in (b'E850_DVS_POWER',b'E850_DVS_CIS',b' DMA on ')),
         'UART actor, date or result')
    return sha(b'\n'.join(line.split(b'] ',2)[-1] for line in messages))


REVIEW=r'''
def stopped(result,updated=False):
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    state(EXPECTED_BOOT)
    idle(rail_path())
    unowned()
    need(EXPECTED_BOOT!=ORIGINAL and boot_id()==EXPECTED_BOOT,'new boot')
    app=trusted_application()
    sel=app.selector
    current=app.installed(RELEASE)
    need(current==dict(phase='REVIEWED' if updated else 'FAILED',generation=3 if updated else 2,
                       boot=EXPECTED_BOOT,release=RELEASE),
         'expected early registration stop')
    app.original(app.ROOT)
    storage()
    state(EXPECTED_BOOT)
    folder=app.RUN.with_name('.e850-dvs-registered-'+PREVIOUS[:16]) if updated else app.RUN
    sel.safe(folder,0o700)
    fail=json.loads((folder/'failure.json').read_bytes())
    need(fail==dict(at='TESTING',boot=EXPECTED_BOOT,reason='kernel stop at 2386'),'failure boundary')
    result['dir']=sorted(p.name for p in folder.iterdir())
    info=json.loads((folder/'protection.json').read_bytes())
    result['initial']=info
    saved=folder/'events.kmsg'
    need(info['profile']=='REGISTER' and info['kernel']['last']==2386 and
         actual(saved)==info['kernel']['hash'] and not info['kernel']['power'] and
         not info['kernel']['cis'] and not info['kernel']['dma'],'failed log')
    names={'fimc_is','e850_dvs_ports'}
    need({n for n in CAMERA_MODULES if (MODULE/n).exists()}==names,'partial driver set')
    notes=json.loads((app.ROOT/'policy.json').read_bytes())['notes']
    for name in names:
        need(read(MODULE/name/'initstate')=='live' and
             digest((MODULE/name/'notes/.note.gnu.build-id').read_bytes())==notes[name],
             'incomplete insmod '+name)
    for path in (SENSOR,CORE,PLATFORM/'e850-dvs-port'):
        need((path/'driver/module').resolve(strict=True)==MODULE/'fimc_is','bound provider '+path.name)
    need(not os.path.lexists(I2C/'7-0036/driver') and not os.path.lexists(I2C/'7-0010/driver')
         and read(I2C/'7-0010/name')=='e850-dvs-cis','client already active')
    csi()
    result['bindings']=True
    result['system']=command('systemctl','--failed','--no-legend','--plain','--no-pager')[:360]
    need(re.fullmatch(r'e850-dvs\.service\s+loaded\s+failed\s+failed\s+.*',result['system']),
         'other failed services')
    need(not command('loginctl','list-sessions','--no-legend','--no-pager') and
         not command('systemctl','list-jobs','--no-legend','--no-pager'),'other sessions')
    trace={}
    result['history']=kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),trace)
    need(result['history'][3]==4,'protection evidence')
    last=info['history'][1]
    wire=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)
    accepted=[]
    early=[]
    stages=[]
    try:
        os.lseek(wire,0,os.SEEK_SET)
        deadline=time.monotonic()+5
        source=Path('/run/e850-platform-startup.kmsg').read_bytes()
        need(digest(source)==trace['startup_sha'],'startup source drift')
        archive=archived_rows(source)
        need(len(archive)<=info['history'][1]+1,'registration history origin')
        result['overlap']={'rotated':[]}
        for row in join_records(archive,lambda:os.read(wire,65536),result['overlap']):
            need(time.monotonic()<deadline,'kmsg duration')
            header,body=row.split(b';',1)
            level,seq,us,flags=header.split(b',',3)
            n=int(seq)
            if n<=info['history'][1]:
                continue
            need(n==last+1,'missing new kernel record')
            last=n
            msg=body.split(b'\n',1)[0].decode(errors='replace')
            if n<=2386:
                accepted.append(row)
            if 'is_resource_open is fail' in msg:
                need(int(level)==3 and msg.endswith('is_resource_open is fail(-11)'),'resource error')
                early.append(msg)
            if 'E850_DVS_' in msg or 'E850_CAMERA_' in msg or ' DMA on ' in msg:
                stages.append([n,msg])
            if BAD.search(msg):
                need(n==2386 and msg==STOP,'other kernel stop '+str(n))
    finally:
        os.close(wire)
    need(last>=result['history'][1] and b''.join(accepted)==saved.read_bytes(),'saved records mismatch')
    result.update(stages=stages,early=len(early),uart=digest('\n'.join(early).encode()),last=last)
    need(len(early)==28 and result['uart']==MATCH and len(stages)==4 and
         stages[0][1]=='E850_DVS_PROFILE sha256='+actual(app.ROOT/'ports.dtb')+' devices=1' and
         stages[1][1]=='[@]E850_CAMERA_CORE_READY' and stages[1][0]<2386<stages[2][0] and
         stages[2][1]=='[@]E850_CAMERA_SENSOR_READY device_id=1' and
         stages[3][1]=='E850_DVS_PORT_READY device_id=1 sensor=42','different early access history')
    result['files']={p.name:actual(p) for p in folder.iterdir()}
    result['end']=state(EXPECTED_BOOT)
    unowned()
    idle(rail_path())
    return app


run_checked(stopped,EXPECTED_BOOT)
'''


def review(boot,original,check):
    data=next(p.read_bytes() for p in (acm.ROOT/'evidence-private').glob('run-rehearse-*/serial.uart')
              if p.is_file() and p.resolve()==p and sha(p.read_bytes())==UART)
    match=correlate(data)
    program=trial.telemetry()+values(ORIGINAL=original,RELEASE=INITIAL,MATCH=match,STOP=STOP)
    return acm.console(program+trial.TRUST+REVIEW,boot,'dvs-review',check=check,timeout=42)

CHANGES={'boot.py','panel.py','protection.py','selector.py'}


CORRECT=r'''
def swap(a,b):
    import ctypes
    # Keep common.py available under its active name throughout the exchange.
    libc=ctypes.CDLL(None,use_errno=True)
    rename=libc.renameat2
    rename.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
    rename.restype=ctypes.c_int
    if rename(-100,os.fsencode(a),-100,os.fsencode(b),2):
        value=ctypes.get_errno()
        raise OSError(value,os.strerror(value))


def correct(result):
    os.umask(0o077)
    need(EXPECTED_BOOT==REVIEW_BOOT and RELEASE!=NEW,'unapproved boot or revision')
    details={}
    try:
        app=stopped(details)
    finally:
        result['admission']={k:details[k] for k in ('bindings','history','overlap','last') if k in details}
    sel=app.selector
    current=app.installed(RELEASE)
    need(details['files']==OLD_LOGS and details['uart']==MATCH and
         details['initial']['kernel']['last']==2386,'new evidence must be reviewed')
    need(command('systemctl','show','e850-dvs','-p','ActiveState','--value')=='failed' and
         command('systemctl','show','e850-dvs','-p','MainPID','--value')=='0' and
         command('systemctl','show','e850-dvs','-p','Restart','--value')=='no',
         'service still running')
    root=sel.ROOT
    base=sel.STATE
    run=sel.RUN
    previous=base/('registered-'+RELEASE[:16])
    archived=run.with_name('.e850-dvs-registered-'+RELEASE[:16])
    candidate=root.with_name('.e850-dvs-registered-'+RELEASE[:16])
    for f in (candidate,previous,archived,base/'registration.json'):
        need(not os.path.lexists(f),'existing review state')
    old=json.loads((root/'manifest.json').read_bytes())
    nxt=json.loads(MANIFEST)
    need(digest(MANIFEST)==NEW and old['kind']==nxt['kind']=='install' and
         nxt['version']==old['version']==1 and nxt['files'].keys()==old['files'].keys() and
         {k for k,v in old['files'].items() if nxt['files'][k]!=v}==FIXES.keys()==
         {'boot.py','protection.py','selector.py','panel.py'},'non-controller modification')
    def check():
        state(EXPECTED_BOOT)
        idle(rail_path())
        csi()
        need(not (MODULE/'is_cis_s5krc1s').exists() and not os.path.lexists(I2C/'7-0010/driver')
             and not os.path.lexists(I2C/'7-0036/driver'),'sensor activation')
    check()
    with app.capture.exclusive(),sel.locked():
        need(sel.load()==current,'selection race')
        app.check_shutdown(root)
        unowned()
        app.new_directory(candidate,0o755)
        for name,target in nxt['files'].items():
            check()
            data=FIXES[name] if name in FIXES else (root/name).read_bytes()
            need(digest(data)==target,'staged digest '+name)
            if name.endswith('.py'):
                compile(data,name,'exec')
            app.create(candidate/name,data,0o644 if name in app.PUBLIC else 0o600)
        app.create(candidate/'manifest.json',MANIFEST,0o600)
        app.new_directory(previous,0o700)
        for name,want in OLD_LOGS.items():
            check()
            need(actual(run/name)==want,'changed prior log')
            app.create(previous/name,(run/name).read_bytes(),0o600)
        app.create(previous/'selection.json',(base/'selection.json').read_bytes(),0o600)
        receipt=dict(boot=EXPECTED_BOOT,release=NEW,initial=details['initial']['history'][1],
                     stop=2386,hash=OLD_LOGS['events.kmsg'],uart=MATCH)
        sel.atomic(base/'registration.json',receipt)
        check()
        unowned()
        need(app.installed(RELEASE)==current,'selection changed')
        swap(candidate,root)
        sel.directory_sync(root.parent)
        need(sel.manifest()==NEW and actual(candidate/'manifest.json')==RELEASE,'revision exchange')
        check()
        os.rename(run,archived)
        sel.directory_sync(run.parent)
        next_state=dict(current,phase='REVIEWED',release=NEW,generation=3)
        sel.atomic(base/'selection.json',next_state)
        # The interpreter still contains the old enum. Inspect the raw
        # transaction here and use a new process before service activation.
        need(json.loads((base/'selection.json').read_bytes())==next_state,'new profile readback')
        check()
        app.original(root)
        result.update(retained=['e850_dvs_ports','fimc_is'],prior=RELEASE,release=NEW,
                      uart=MATCH,check=actual(base/'registration.json'),start=details['start'])
    check()
    unowned()
    result['end']=state(EXPECTED_BOOT)


run_checked(correct,EXPECTED_BOOT)
'''


CONTINUE=r'''
def activate(result):
    need(EXPECTED_BOOT==REVIEW_BOOT and RELEASE!=PREVIOUS,'review identity')
    details={}
    try:
        app=stopped(details,True)
    finally:
        result['admission']={k:details[k] for k in ('bindings','history','overlap','last') if k in details}
    sel=app.selector
    current=app.installed(RELEASE)
    need('REVIEWED' in sel.PHASES and not os.path.lexists(sel.RUN) and
         details['files']==OLD_LOGS and details['uart']==MATCH,'preflight identity')
    info=sel.STATE/'registration.json'
    sel.trusted(info)
    need(json.loads(info.read_bytes())==dict(boot=EXPECTED_BOOT,release=RELEASE,
         initial=details['initial']['history'][1],stop=2386,hash=OLD_LOGS['events.kmsg'],uart=MATCH),
         'registration identity')
    with sel.locked(),app.capture.exclusive():
        keep=sel.ROOT.with_name('.e850-dvs-registered-'+PREVIOUS[:16])
        old=keep/'manifest.json'
        need(actual(old)==PREVIOUS,'retained manifest')
        for k,want in json.loads(old.read_bytes())['files'].items():
            need(actual(keep/k)==want,'retained file '+k)
        previous=sel.STATE/('registered-'+PREVIOUS[:16])
        need(sel.load(previous)==dict(phase='FAILED',generation=2,release=PREVIOUS,
                                      boot=EXPECTED_BOOT),'old state')
        for name,want in OLD_LOGS.items():
            need(actual(previous/name)==want,'retained evidence')
        need(command('systemctl','show','e850-dvs','-p','ActiveState','--value')=='failed' and
             command('systemctl','show','e850-dvs','-p','MainPID','--value')=='0' and
             command('systemctl','show','e850-dvs','-p','Restart','--value')=='no',
             'service state')
        app.check_shutdown(sel.ROOT)
        state(EXPECTED_BOOT)
        unowned()
        idle(rail_path())
        csi()
        need(sel.load()==current and not (MODULE/'is_cis_s5krc1s').exists()
             and not os.path.lexists(I2C/'7-0010/driver'),'state or binding changed')
        result.update(prior=PREVIOUS,release=RELEASE,uart=MATCH,check=actual(info),start=details['start'])
    # One explicit continuation, no action on the bootloader or already loaded drivers.
    subprocess.run(['/usr/bin/systemctl','start','e850-dvs.service'],check=True,timeout=15)
    result['service']=command('systemctl','show','e850-dvs','-p','ActiveState,SubState,MainPID')
    result['end']=state(EXPECTED_BOOT)
    rail(rail_path(),False)


run_checked(activate,EXPECTED_BOOT)
'''


def correct(boot,original,previous,data,release,check):
    import io
    import zipfile
    need(previous['boot']==boot and previous['ok'] and previous['release']==INITIAL and
         previous['early']==28 and previous['bindings'],'missing partial registration evidence')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        manifest=archive.read('manifest.json')
        need(sha(manifest)==release,'repair inventory')
        fixes={k:archive.read(k) for k in sorted(CHANGES)}
    program=trial.telemetry()+values(ORIGINAL=original,RELEASE=INITIAL,MATCH=previous['uart'],
        STOP=STOP,REVIEW_BOOT=previous['boot'],NEW=release,MANIFEST=manifest,
        FIXES=fixes,OLD_LOGS=previous['files'])
    program+=trial.TRUST+REVIEW[:REVIEW.index('run_checked(stopped,EXPECTED_BOOT)')]+CORRECT
    return acm.console(program,boot,'dvs-correction',check=check,timeout=65)


def activate(boot,original,review,release,check):
    need(review['boot']==boot and review['ok'] and review['release']==INITIAL and
         review['early']==28 and review['bindings'],'missing partial registration review')
    program=trial.telemetry()+values(ORIGINAL=original,RELEASE=release,MATCH=review['uart'],
             STOP=STOP,REVIEW_BOOT=review['boot'],PREVIOUS=INITIAL,OLD_LOGS=review['files'])
    program+=trial.TRUST+REVIEW[:REVIEW.index('run_checked(stopped,EXPECTED_BOOT)')]+CONTINUE
    return acm.console(program,boot,'dvs-continued',check=check,timeout=65)
