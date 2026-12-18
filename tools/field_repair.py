"""Attended recovery of one identified, fitted DVS after the VC0 startup stop."""
import base64
import json
import secrets

import acm
import baseline
import hardware_trial as trial
import recovery
import registration
import staging
from profile_dtb import need

BOOT='192e7f50bd4d5c7d18d7e5b885c4531a727c34993ba854598255449480d2dd82'
OLD='c4613aa1747520c250988b77881a53beb0b257e33c54b3131b03b9ad06d84f75'
BLOCKED='c8cabc45e36fe214d71be9e915ebb67428aab29df829955b894b09c748107ddf'
HOLD='c6eaf0453d48918f6d7763b7935005491fe89fac4e6513d9cdc91614c890c937'


def origin(receipt):
    root=acm.ROOT/'evidence-private'
    blocked=json.loads(baseline.check_file(root/'dvs-blocked-z30kk86x/result.json',BLOCKED))
    held=json.loads(baseline.check_file(root/'run-status-_vxgxb0w/success.json',HOLD))
    ready=receipt('confirm',recovery.CURRENT,OLD)
    receipt('observe-off',recovery.CURRENT,OLD)
    need(ready['phase']=='READY' and ready['generation']==11 and blocked['ok'] and
         blocked['selector']==dict(boot=recovery.FAULT_BOOT,phase='STARTING',generation=13,release=OLD)
         and blocked['crc']=='0' and blocked['cis']=='5 0 0000 0' and
         blocked['threads'][0][1:3]==['D','kthread_stop'] and held['boot']==BOOT and
         held['recorded_release']==OLD and held['phase']=='HOLD' and held['generation']==14 and
         not held['loaded'] and held['rail']==['disabled','0'],'field origin')
    return held


SEND=staging.SEND[:staging.SEND.index("need(Path('/sys/module/is_cis_ov5647')")]+r'''
need(not any(Path('/sys/module',m).exists() for m in
    ('fimc_is','is_cis_s5krc1s','is_cis_ov5647','e850_dvs_ports')),'camera already registered')
'''+staging.SEND[staging.SEND.index('data=base64.b64decode'):]

# Reuse exactly the reviewed bounded tmpfs reader and atomic directory exchange.
READ=staging.DEPLOY[staging.DEPLOY.index('    desktop='):staging.DEPLOY.index("    kind='replay'")]
SWAP=registration.CORRECT[:registration.CORRECT.index('def correct(result):')]

PREPARE=r'''
def prepare(result):
    os.umask(0o077)
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    def check():
        state(EXPECTED_BOOT)
        rail(rail_path(),False)
        need(not any((MODULE/m).exists() for m in CAMERA_MODULES),'camera already present')
    check()
    unowned()
    app=trusted_application()
    sel=app.selector
    current=dict(phase='HOLD',boot=EXPECTED_BOOT,generation=14,release=RELEASE)
    need(EXPECTED_BOOT==FIELD_BOOT!=PREVIOUS and app.installed(RELEASE)==current,
         'unexpected hold')
    app.original(app.ROOT)
    app.no_sessions()
    storage()
    import boot
    need(boot.HERE==app.ROOT,'application root')
    boot.gate(None)
    sel.safe(app.RUN,0o700)
    need(not list(app.RUN.iterdir()),'prior attempt')
    result['history']=kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),{})
    need(result['history'][3]==4,'protection markers')
    p=app.props(app.SERVICE)
    need(p['ActiveState']=='inactive' and p['SubState']=='dead' and p['MainPID']=='0' and
         p['FragmentPath']==str(app.UNIT/app.SERVICE) and not p['DropInPaths'] and
         command('systemctl','show',app.SERVICE,'-p','Restart','--value')=='no','service busy')
    check()
'''+READ+r'''
    root=app.ROOT
    temp=app.RUN.parent/('e850-dvs-field-'+TOKEN)
    unpack(data,temp,'install',NEW)
    need(sel.manifest(temp)==NEW,'unpack verification')
    table=lambda path: json.loads((path/'manifest.json').read_bytes())['files']
    old=table(root)
    new=table(temp)
    need(new.keys()==old.keys() and {k for k in old if new[k]!=old[k]}==
         {'boot.py','selector.py','policy.json','e850-dvs-ports.ko','is-cis-s5krc1s.ko','fimc-is.ko'},
         'unreviewed change')
    a,b=[json.loads((path/'policy.json').read_bytes()) for path in (root,temp)]
    need(a.keys()==b.keys() and {k for k in a if a[k]!=b[k]}=={'modules','notes'},'protection policy')
    candidate=root.with_name('.e850-dvs-before-'+RELEASE[:16])
    backup=sel.STATE/('hold-'+RELEASE[:16]+'.json')
    need(not os.path.lexists(candidate) and not os.path.lexists(backup),'prior exchange')
    sel.safe(root.parent,0o755)
    space=os.statvfs(root.parent)
    need(space.f_frsize*space.f_bavail>96*1024*1024,'disk space')
    pending=dict(phase='TRIAL',boot=PREVIOUS,release=NEW,generation=15)
    need(sel.choose(pending,EXPECTED_BOOT,NEW)=='TESTING','not a trial')
    with app.capture.exclusive(),sel.locked():
        check()
        unowned()
        app.new_directory(candidate,0o755)
        for name in sorted(set(new)|{'manifest.json'}):
            check()
            blob=(temp/name).read_bytes()
            if name.endswith('.py'):
                compile(blob,name,'exec')
            app.create(candidate/name,blob,0o644 if name in app.PUBLIC else 0o600)
            need(actual(candidate/name)==(NEW if name=='manifest.json' else new[name]),'copy changed')
        sel.atomic(backup,current)
        app.no_sessions()
        need(app.installed(RELEASE)==current,'selection race')
        check()
        unowned()
        swap(candidate,root)
        sel.directory_sync(root.parent)
        need(sel.manifest()==NEW and actual(candidate/'manifest.json')==RELEASE,'exchange mismatch')
        check()
        sel.atomic(sel.STATE/'selection.json',pending)
        need(app.installed(NEW)==pending,'trial verification')
    app.original(app.ROOT)
    check()
    result.update(prior=RELEASE,release=NEW)
    subprocess.run(['/usr/bin/systemctl','start',app.SERVICE],check=True,timeout=15)
    until=time.monotonic()+50
    while True:
        state(EXPECTED_BOOT)
        rail(rail_path(),False)
        now=sel.load()
        result['phase']=now['phase']
        if now==dict(phase='TESTED',boot=EXPECTED_BOOT,generation=17,release=NEW):
            break
        need((now==pending or now==dict(phase='TESTING',boot=EXPECTED_BOOT,generation=16,
             release=NEW)) and time.monotonic()<until,'passive trial stopped')
        time.sleep(.2)
    while not (app.RUN/'heartbeat.json').is_file():
        state(EXPECTED_BOOT)
        rail(rail_path(),False)
        need(sel.load()==now and time.monotonic()<until,'standby heartbeat missing')
        time.sleep(.1)
    sel.check_heartbeat(now)
    idle(rail_path())
    csi()
    need(cis()==0,'unexpected transfer')
    result.update(end=state(EXPECTED_BOOT),generation=now['generation'])


run_checked(prepare,EXPECTED_BOOT)
'''

START=r'''
def start(result):
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    state(EXPECTED_BOOT)
    app=trusted_application()
    sel=app.selector
    ready=dict(phase='READY',generation=18,release=RELEASE,boot=EXPECTED_BOOT)
    need(EXPECTED_BOOT==FIELD_BOOT and app.installed(RELEASE)==ready,'approved ready only')
    sel.safe(sel.RUN,0o700)
    sel.check_heartbeat(ready)
    app.original(app.ROOT)
    app.no_sessions()
    app.units(True,False)
    app.check_shutdown(app.ROOT)
    storage()
    need(kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),{})[3]==4,'protection markers')
    modules(json.loads((app.ROOT/'policy.json').read_bytes())['notes'],True)
    unowned()
    idle(rail_path())
    need(cis()==0 and actual(sel.RUN/'status.json')==STATUS and not (sel.RUN/'failure.json').exists(),
         'untested profile')
    previous=sel.STATE/('hold-'+OLD[:16]+'.json')
    sel.trusted(previous)
    need(json.loads(previous.read_bytes())==dict(phase='HOLD',boot=EXPECTED_BOOT,release=OLD,
         generation=14) and actual(app.ROOT.with_name('.e850-dvs-before-'+OLD[:16])/'manifest.json')==OLD,
         'missing retained release')
    ticket=sel.RUN/'field.json'
    with sel.locked():
        need(sel.load()==ready and not os.path.lexists(ticket),'changed selection or duplicate')
        sel.check_heartbeat(ready)
        state(EXPECTED_BOOT)
        idle(rail_path())
        sel.atomic(ticket,dict(ready=ready,time=time.monotonic(),status=STATUS))
    deadline=time.monotonic()+33
    while True:
        state(EXPECTED_BOOT)
        csi()
        now=sel.load()
        result['phase']=now['phase']
        result['generation']=now['generation']
        if now==dict(ready,phase='LIVE',generation=20):
            break
        need(time.monotonic()<deadline and (now==ready or now==dict(ready,phase='STARTING',
             generation=19)),'acquisition stopped')
        time.sleep(.2)
    need(cis()==4 and not os.path.lexists(ticket),'unconfirmed start')
    rail(rail_path(),True)
    result.update(release=RELEASE,end=state(EXPECTED_BOOT))


run_checked(start,EXPECTED_BOOT)
'''


def programs(data,digest,release,token,code):
    send=code(SEND,BOOT,TOKEN=token,SIZE=len(data),SHA=digest)
    config=staging.values(RELEASE=OLD,NEW=release,FIELD_BOOT=BOOT,PREVIOUS=recovery.FAULT_BOOT,
                          SIZE=len(data),SHA=digest,TOKEN=token)
    return send,trial.telemetry()+config+trial.TRUST+staging.UNPACK+SWAP+PREPARE


def live(release,status):
    return (trial.telemetry()+staging.values(FIELD_BOOT=BOOT,RELEASE=release,STATUS=status,OLD=OLD)
            +trial.TRUST+START)


AUDIT=r'''
def audit(result):
    import zlib
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    state(EXPECTED_BOOT)
    app=trusted_application()
    sel=app.selector
    current=app.installed(RELEASE)
    need(current['phase']=='FAILED' and current['boot']==EXPECTED_BOOT and
         app.props(app.SERVICE)['ActiveState']=='failed','expected a stopped attempt')
    sel.safe(sel.RUN,0o700)
    modules(json.loads((app.ROOT/'policy.json').read_bytes())['notes'],True)
    idle(rail_path())
    unowned()
    need(cis()==5,'CIS not stopped')
    record={}
    past={}
    for path in sorted(sel.RUN.iterdir()):
        if re.fullmatch(r'stopped-\d+',path.name):
            sel.safe(path,0o700)
            for child in sorted(path.iterdir()):
                sel.trusted(child)
                need(child.name in ('events.kmsg','status.json'),'archive inventory')
                record[path.name+'/'+child.name]=actual(child)
                if child.name=='status.json':
                    previous=json.loads(child.read_bytes())
                    need(previous['boot']==EXPECTED_BOOT and previous['release']==RELEASE and
                         previous['state']=='STOPPED' and previous['protection']['done'],
                         'unexpected previous session')
                    past[path.name]=[previous['stats']['counters']['buffers'],
                                     max(previous['protection']['peak'].values())]
            continue
        sel.trusted(path)
        record[path.name]=actual(path)
    result.update(files=record,selection=current,past=past)
    log=command('journalctl','-b','-u',app.SERVICE,'--no-pager','-n','360','-o','cat')
    last=log.rsplit('E850_DVS_PASSIVE_TEST_PASS',1)[-1].rsplit('E850_DVS_STREAM_STOPPED',1)[-1]
    errors=[s[:130] for s in last.splitlines() if re.match(
        r'^(?:[a-zA-Z.]+(?:Error|Exception):|queue\.(?:Empty|Full)|_queue\.|OSError:|AssertionError)',s)]
    result['causes']=list(dict.fromkeys(errors))[:6]
    result['locations']=[s.strip().replace('/opt/e850-dvs/','')[:72] for s in last.splitlines()
                         if 'File "/opt/e850-dvs/' in s and 'device_health.py' not in s][:10]
    result['journal']=digest(log.encode())
    result['failure']=json.loads((sel.RUN/'failure.json').read_bytes())
    doc=json.loads((sel.RUN/'status.json').read_bytes())
    need(doc['boot']==EXPECTED_BOOT and doc['release']==RELEASE,'wrong snapshot')
    result['state']=doc['state']
    result['preview']=doc.get('preview')
    if doc['state']=='LIVE':
        result['stats']=doc['stats']
        result['display']=doc['screen']['shown']
        result['queue']=doc.get('queue')
        result['peak']=doc['protection']['peak']
    result['end']=state(EXPECTED_BOOT)
    if len(json.dumps(result))>4300:
        result['root_digest']=digest(json.dumps(record,sort_keys=True).encode())
        del result['files']


run_checked(audit,EXPECTED_BOOT)
'''


def audit(boot,release,check):
    code=trial.telemetry()+staging.values(RELEASE=release)+trial.TRUST+AUDIT
    return acm.console(code,boot,'dvs-field-audit',check=check,timeout=45)


def execute(action,board,cfg,out,package,receipt,ssh,code,remote,check=False):
    data,digest,release=package('install')
    token=secrets.token_hex(8)
    if check:
        send,full=programs(data,digest,release,token,code)
        remote(send)
        acm.console(full,BOOT,'dvs-field-prepare',check=True,timeout=110)
        acm.console(live(release,'0'*64),BOOT,'dvs-field-start',check=True,timeout=70)
        return
    origin(receipt)
    need(board['boot']==BOOT and release!=OLD,'field boot changed')
    if action=='field-prepare':
        need(not board['modules'] and board['active']['e850-dvs']=='inactive' and
             all(v=='active' for k,v in board['active'].items() if k!='e850-dvs'),'unexpected profile')
        send,full=programs(data,digest,release,token,code)
        need(ssh(cfg,out,'send',send,base64.b64encode(data)).strip()==digest.encode(),'field transfer')
        result=acm.console(full,BOOT,'dvs-field-prepare',check=False,timeout=110)
    else:
        need(action=='field-start' and all(v=='active' for v in board['active'].values()) and
             set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'},'field services')
        reviewed=receipt('confirm',BOOT,release)
        need(reviewed['phase']=='READY' and reviewed['generation']==18,'reviewed standby')
        need(not list(out.parent.glob('dvs-field-start-*/request.json')),'prior field start')
        result=acm.console(live(release,reviewed['status']),BOOT,'dvs-field-start',check=False,timeout=70)
    acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
    print(result,flush=True)
    need(result['ok'] and result['release']==release and
         (result['generation'],result['phase'])==((17,'TESTED') if action=='field-prepare' else (20,'LIVE')),
         'field review required')
    return result

TRANSFER='df539ced12f57e53df2f19f334ecff906c73ea334cffdfa38e557ed53532c55e'
REVIEW='b76168339e7fb03b85b2712155e8fde93f9e219fdad7091a7ec8231aec200806'
RETAIN_SEND=SEND.replace('need(not any(', 'need(all(').replace("'is_cis_ov5647',","").replace(
    "'camera already registered'","'expected retained DVS')\nneed(not Path('/sys/module/is_cis_ov5647').exists(),'OV conflict'")

QUEUE=r'''
def replace_consumer(result):
    os.umask(0o077)
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    state(EXPECTED_BOOT)
    app=trusted_application()
    sel=app.selector
    root,base,run=app.ROOT,app.STATE,app.RUN
    failed=60 if PASSIVE else 28
    current=dict(phase='FAILED',generation=failed,boot=EXPECTED_BOOT,release=RELEASE)
    need(EXPECTED_BOOT==FIELD_BOOT and app.installed(RELEASE)==current,'unexpected state')
    app.original(root)
    storage()
    note=json.loads((root/'policy.json').read_bytes())['notes']
    def check():
        state(EXPECTED_BOOT)
        idle(rail_path())
        csi()
        need(cis()==(0 if PASSIVE else 5),'prior CIS not stopped')
    check()
    modules(note,True)
    unowned()
    sel.safe(run,0o700)
    need({p.name for p in run.iterdir()}==set(FILES),'runtime changed')
    for name,want in FILES.items():
        sel.trusted(run/name)
        need(actual(run/name)==want,'old record changed')
    if PASSIVE:
        last=json.loads((run/'failure.json').read_bytes())
        need(last['first']=='RuntimeError: GPU utilization 29508' and
             last['at']=='TESTING' and last['boot']==EXPECTED_BOOT,'prior passive stop')
    else:
        last=json.loads((run/'status.json').read_bytes())
        need(last['state']=='LIVE' and last['release']==RELEASE and last['boot']==EXPECTED_BOOT and
             last['stats']['verified'] and last['stats']['counters']['buffers']==202,'previous capture')
    result['history']=kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),{})
    need(result['history'][3]==4,'protection markers')
    p=app.props(app.SERVICE)
    need(p['ActiveState']=='failed' and p['MainPID']=='0' and not p['DropInPaths']
         and p['FragmentPath']==str(app.UNIT/app.SERVICE) and
         command('systemctl','show',app.SERVICE,'-p','Restart','--value')=='no','service changed')
    need(not command('loginctl','list-sessions','--no-legend','--no-pager') and
         not command('systemctl','list-jobs','--no-legend','--no-pager') and
         [s.split()[0] for s in command('systemctl','--failed','--plain','--no-legend',
         '--no-pager').splitlines()]==[app.SERVICE],'foreign jobs or failures')
    prev=base/f'failure-{failed}'
    archived=run.with_name(f'.e850-dvs-failure-{failed}')
    candidate=root.with_name('.e850-dvs-before-'+RELEASE[:16])
    approval=base/f'review-{failed+1}.json'
    for path in (prev,archived,candidate,approval):
        need(not os.path.lexists(path),'existing repair')
    if not PASSIVE:
        need(actual(base/'failure-21/events.kmsg')=='3cba1b2be0ebc450acce1ab046c2fb2de2efc773ecb678c0ef1dcd28353fabc0',
         'original binding log')
'''+READ+r'''
    temp=run.parent/('e850-dvs-bands-'+TOKEN)
    unpack(data,temp,'install',NEW)
    need(sel.manifest(temp)==NEW,'band release')
    MANIFEST=(temp/'manifest.json').read_bytes()
    old=json.loads((root/'manifest.json').read_bytes())['files']
    new=json.loads(MANIFEST)['files']
    changed=({'boot.py','panel.py','protection.py'} if PASSIVE else
             {'boot.py','pipeline.py','decoder.py','selector.py','events.so'})
    need(digest(MANIFEST)==NEW and old.keys()==new.keys() and
         {n for n in old if new[n]!=old[n]}==changed,'unreviewed changes')
    space=os.statvfs(root.parent)
    need(space.f_frsize*space.f_bavail>96*1024*1024,'disk space')
    with app.capture.exclusive(),sel.locked():
        check()
        unowned()
        app.new_directory(candidate,0o755)
        for n,want in new.items():
            check()
            blob=(temp/n).read_bytes()
            need(digest(blob)==want,'file digest')
            if n.endswith('.py'):
                compile(blob,n,'exec')
            app.create(candidate/n,blob,0o644 if n in app.PUBLIC else 0o600)
        app.create(candidate/'manifest.json',MANIFEST,0o600)
        app.new_directory(prev,0o700)
        for name,want in FILES.items():
            check()
            app.create(prev/name,(run/name).read_bytes(),0o600)
            need(actual(prev/name)==want,'archive verification')
        sel.atomic(prev/'selection.json',current)
        earlier=prev if PASSIVE else base/'failure-21'
        sel.atomic(approval,dict(boot=EXPECTED_BOOT,release=NEW,failed=failed,retained=actual(earlier/'events.kmsg')))
        need(app.installed(RELEASE)==current,'selection race')
        modules(note,True)
        check()
        unowned()
        swap(candidate,root)
        sel.directory_sync(root.parent)
        need(sel.manifest()==NEW and actual(candidate/'manifest.json')==RELEASE,'exchange')
        os.rename(run,archived)
        sel.directory_sync(run.parent)
        check()
        pending=dict(current,phase='REVIEWED',generation=failed+1,release=NEW)
        sel.atomic(base/'selection.json',pending)
        need(app.installed(NEW)==pending,'review verification')
    app.original(root)
    check()
    result.update(prior=RELEASE,release=NEW)
    subprocess.run(['/usr/bin/systemctl','start',app.SERVICE],check=True,timeout=15)
    limit=time.monotonic()+55
    while True:
        check()
        now=sel.load()
        result['phase']=now['phase']
        if now==dict(pending,phase='TESTED',generation=failed+3) and (run/'heartbeat.json').is_file():
            break
        need(now in (pending,dict(pending,phase='TESTING',generation=failed+2),
             dict(pending,phase='TESTED',generation=failed+3)) and time.monotonic()<limit,
             'queue test stopped')
        time.sleep(.2)
    sel.check_heartbeat(now)
    check()
    result.update(end=state(EXPECTED_BOOT),generation=failed+3,
                  queue=json.loads((run/'status.json').read_bytes())['result']['queue_test'])


run_checked(replace_consumer,EXPECTED_BOOT)
'''


def queue_step(mode,board,package,receipt,check,user_code,ssh,remote,cfg=None,out=None):
    data,digest,release=package('install')
    prepare=mode=='bands-test'
    files={}
    status='0'*64
    if not check:
        origin(receipt)
        receipt('queue-start',BOOT,TRANSFER)
        prev=json.loads(baseline.check_file(acm.ROOT/'evidence-private/dvs-field-audit-1hr7gkgu/result.json',
                                           REVIEW))
        need(prev['ok'] and prev['selection']==dict(phase='FAILED',boot=BOOT,release=TRANSFER,
             generation=28) and prev['stats']['counters']['buffers']==202 and prev['queue']['peak']==29,
             'prior stop unconfirmed')
        files=prev['files']
        need(board['boot']==BOOT and set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'}
             and board['active']['e850-dvs']==('failed' if prepare else 'active') and
             all(v=='active' for k,v in board['active'].items() if k!='e850-dvs'),'field services')
        if not prepare:
            tested=receipt('confirm',BOOT,release)
            need(tested['phase']=='READY' and tested['generation']==32 and
                 tested['queue_test']['words']==8388608,'queue stage')
            need(not list((acm.ROOT/'evidence-private').glob('dvs-bands-start-*/request.json')),
                 'previous queue launch')
            status=tested['status']
    if prepare:
        token=secrets.token_hex(8)
        send=user_code(RETAIN_SEND,BOOT,TOKEN=token,SIZE=len(data),SHA=digest)
        remote(send)
        if not check:
            need(ssh(cfg,out,'send',send,base64.b64encode(data)).strip()==digest.encode(),'transfer')
        code=(trial.telemetry()+staging.values(FIELD_BOOT=BOOT,RELEASE=TRANSFER,NEW=release,
              TOKEN=token,SIZE=len(data),SHA=digest,FILES=files,PASSIVE=False)+trial.TRUST+staging.UNPACK+SWAP+QUEUE)
    else:
        start=START.replace("generation=18","generation=32").replace("generation=19","generation=33")
        start=start.replace("generation=20","generation=34").replace("need(cis()==0","need(cis()==5")
        start=start.replace("sel.STATE/('hold-'+OLD[:16]+'.json')","sel.STATE/'failure-28/selection.json'")
        start=start.replace("phase='HOLD'","phase='FAILED'").replace('generation=14','generation=28')
        code=trial.telemetry()+staging.values(FIELD_BOOT=BOOT,RELEASE=release,STATUS=status,
             OLD=TRANSFER)+trial.TRUST+start
    return acm.console(code,BOOT,'dvs-'+mode,check=check,timeout=110)

BANDS='2c5df0e597462229b5fec88f53ba5bb04502de8fd47b5928b68e7bca87cae798'
FIRST_UI='88de9d832cc52c857bb8f295c2171270d5fe053ebc1cc61d8bdedd3872e71022'
STOPPED='79939a7599167e210312dceabc3789bdab0e73ecb063777b4408cd19c6ece4a9'
ICON_RELEASE='d4eef9696fe5980367a381a0210d13de111326b87f512b79a9fc4ae83db9d79b'
AUDIT_51='29e2cb689e6d9f59b9bcf15f1cbd0b35102b45104eaa185feccb89836ff61c7f'

DESKTOP=r'''
def desktop_upgrade(result):
    os.umask(0o077)
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    def check():
        state(EXPECTED_BOOT)
        idle(rail_path())
        csi()
        need(cis()==5,'sensor not stopped')
    check()
    app=trusted_application()
    sel=app.selector
    root,base,run=app.ROOT,app.STATE,app.RUN
    current=dict(boot=EXPECTED_BOOT,release=RELEASE,generation=51,phase='FAILED')
    need(EXPECTED_BOOT==FIELD_BOOT and app.installed(RELEASE)==current,'unexpected selection')
    app.original(root)
    storage()
    notes=json.loads((root/'policy.json').read_bytes())['notes']
    modules(notes,True)
    unowned()
    sel.safe(run,0o700)
    need(app.props(app.SERVICE)['ActiveState']=='failed' and app.props(app.SERVICE)['MainPID']=='0'
         and not command('loginctl','list-sessions','--no-legend','--no-pager') and
         not command('systemctl','list-jobs','--no-legend','--no-pager') and
         [l.split()[0] for l in command('systemctl','--failed','--plain','--no-legend',
         '--no-pager').splitlines()]==[app.SERVICE],'foreign jobs or failures')
    dirs={'stopped-39','stopped-42','stopped-45','stopped-48'}
    def inventory():
        found={}
        for path in run.iterdir():
            if path.name in dirs:
                sel.safe(path,0o700)
                for child in path.iterdir():
                    sel.trusted(child)
                    found[path.name+'/'+child.name]=actual(child)
            else:
                sel.trusted(path)
                found[path.name]=actual(path)
        need(found==FILES,'changed capture archive')
    inventory()
    prior=json.loads((run/'failure.json').read_bytes())
    observed=json.loads((run/'protection.json').read_bytes())
    record=observed['kernel']
    result.update(previous_error=prior['first'],previous_power=record['power'],
                  previous_cis=record['cis'],previous_dma=record['dma'],prior_phase=prior['at'])
    snapshot=json.loads((run/'status.json').read_bytes())
    need(prior['at']=='LIVE' and prior['boot']==EXPECTED_BOOT and
         prior['first']=='RuntimeError: kernel stop at 3559' and prior['reason']=='kernel stop at 3560'
         and record['last']==3560 and record['power']==[1] and record['dma']==[[2,'on']]
         and record['cis']==[[i,i+1] for i in range(5)] and not observed['done']
         and max(observed['peak'].values())<76000 and observed['max_gap_ms']<800
         and snapshot['source']=='icon' and snapshot['start']==49 and snapshot['state']=='LIVE'
         and snapshot['stats']['counters']['buffers']==808 and snapshot['stats']['verified']
         and actual(base/'stopped-35/status.json')==STATUS,'unreviewed failure or sensor activity')
    rows=(run/'last.kmsg').read_bytes().splitlines()
    for n,marker in enumerate((b'Sensor Stream Off',b'E850_DVS_CIS op=4 state=5',
              b'is_sensor_front_stop():0',b'queued buffer is not empty',b'NDONE(5, EF)'),3556):
        need(b','+str(n).encode()+b',' in rows[n-3561] and marker in rows[n-3561],
             'unexpected stop sequence')
    flags=[]
    for _ in range(6):
        check()
        cpus=[int(read(Path('/sys/devices/system/cpu/cpufreq')/x/'scaling_cur_freq')) for x in ('policy0','policy4')]
        clock,load=(int(read(Path('/sys/devices/platform/11500000.mali')/x)) for x in ('clock','utilization'))
        flags.append(cpus+[clock,load])
        need(all(0<v<=2002000 for v in cpus) and 0<=clock<=1001000 and -1<=load<=100,
             'clock range '+str(flags[-1]))
        time.sleep(.055)
    result['samples']=flags
    log=base/'failure-21/events.kmsg'
    sel.trusted(log)
    need(actual(log)=='3cba1b2be0ebc450acce1ab046c2fb2de2efc773ecb678c0ef1dcd28353fabc0',
         'registration proof')
    result['history']=retained_history(run,FILES,EXPECTED_BOOT,re.compile(FAULT,re.I),re.compile(BENIGN))
    need(command('systemctl','show',app.SERVICE,'-p','Restart','--value')=='no' and
         command('systemctl','show',app.SERVICE,'-p','SendSIGKILL','--value')=='no','stop policy')
    candidate=root.with_name('.e850-dvs-before-'+RELEASE[:16])
    archived=run.with_name('.e850-dvs-failure-51')
    approval=base/'desktop-review-52.json'
    prev=base/'failure-51'
    for path in (candidate,archived,approval,base/'desktop-consumed-52.json',prev):
        need(not os.path.lexists(path),'prior desktop update')
'''+READ+r'''
    temp=run.parent/('e850-dvs-desktop-'+TOKEN)
    unpack(data,temp,'install',NEW)
    need(sel.manifest(temp)==NEW,'unpack verification')
    old=json.loads((root/'manifest.json').read_bytes())['files']
    new=json.loads((temp/'manifest.json').read_bytes())['files']
    need(old.keys()==new.keys() and {n for n in old if new[n]!=old[n]}==
         {'boot.py','panel.py','protection.py','capture.py','motion.py','pipeline.py'},
         'desktop change boundary')
    space=os.statvfs(root.parent)
    need(space.f_frsize*space.f_bavail>96*1024*1024,'disk space')
    app.new_directory(candidate,0o755)
    for name,want in dict(new,**{'manifest.json':NEW}).items():
        check()
        blob=(temp/name).read_bytes()
        need(digest(blob)==want,'package digest')
        if name.endswith('.py'):
            compile(blob,name,'exec')
        app.create(candidate/name,blob,0o644 if name in app.PUBLIC else 0o600)
    pending=dict(current,phase='STOPPED',generation=52,release=NEW)
    with app.capture.exclusive(),sel.locked():
        check()
        unowned()
        need(app.installed(RELEASE)==current and app.props(app.SERVICE)['ActiveState']=='failed'
             and app.props(app.SERVICE)['MainPID']=='0','failed service changed')
        result['phase']='archiving'
        inventory()
        app.new_directory(prev,0o700)
        sel.atomic(prev/'selection.json',current)
        for name in sorted(dirs):
            app.new_directory(prev/name,0o700)
        for name,want in FILES.items():
            check()
            sel.trusted(run/name)
            app.create(prev/name,(run/name).read_bytes(),0o600)
            need(actual(run/name)==actual(prev/name)==want,'prior record')
        sel.atomic(approval,dict(selection=pending,retained=actual(log),files=FILES))
        check()
        swap(candidate,root)
        sel.directory_sync(root.parent)
        need(sel.manifest()==NEW and actual(candidate/'manifest.json')==RELEASE,'exchange')
        os.rename(run,archived)
        sel.directory_sync(run.parent)
        sel.atomic(base/'selection.json',pending)
        need(app.installed(NEW)==pending,'pending selection')
    result.update(prior=RELEASE,release=NEW,phase='install')
    check()
    subprocess.run(['/usr/bin/systemctl','start',app.SERVICE],check=True,timeout=15)
    deadline=time.monotonic()+30
    while not (run/'heartbeat.json').is_file():
        check()
        need(sel.load()==pending and time.monotonic()<deadline,'standby did not return')
        time.sleep(.2)
    sel.check_heartbeat(pending)
    check()
    need(sel.load()==pending,'unexpected selection')
    app.units(True,False)
    preview=json.loads((run/'display.json').read_bytes())
    need(preview['screen']['renderer']['compared']==6 and preview['screen']['shown']==1 and
         not preview['protection']['kernel']['power'],'passive desktop check')
    need(preview['queue']['words']==8388608 and preview['queue']['bands']==4 and
         preview['queue']['peak']<56 and not preview['protection']['kernel']['dma'],'queue proof')
    result.update(missing=preview['protection']['missing_gpu'],pairs=6,queue=preview['queue'])
    app.original(root)
    modules(notes,True)
    unowned()
    result.update(end=state(EXPECTED_BOOT),phase='STOPPED',generation=52)


run_checked(desktop_upgrade,EXPECTED_BOOT)
'''


def desktop_upgrade(board,package,receipt,check,user_code,ssh,remote,cfg=None,out=None):
    data,digest,release=package('install')
    token=secrets.token_hex(8)
    send=user_code(RETAIN_SEND,BOOT,TOKEN=token,SIZE=len(data),SHA=digest)
    remote(send)
    files={'entry'+str(i):'0'*64 for i in range(14)}
    if not check:
        audit=json.loads(baseline.check_file(acm.ROOT/'evidence-private/dvs-field-audit-4__zonxr/result.json',
                                            AUDIT_51))
        files=audit['files']
        installed=receipt('repair-icon',BOOT,ICON_RELEASE)
        failed=receipt('status',BOOT)
        need(installed['generation']==39 and installed['prior']==FIRST_UI and
             (failed['phase'],failed['generation'],failed['recorded_release'])==('FAILED',51,ICON_RELEASE)
             and failed['failure']==audit['failure'] and failed['rail']==['disabled','0'] and
             audit['ok'] and len(files)==14 and audit['selection']==dict(boot=BOOT,phase='FAILED',
             generation=51,release=ICON_RELEASE),'failed stream report')
        need(board['boot']==BOOT and release!=ICON_RELEASE and
             set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'} and
             board['active']['e850-dvs']=='failed' and all(v=='active' for k,v in board['active'].items() if k!='e850-dvs'),'unverified idle')
        need(ssh(cfg,out,'send',send,base64.b64encode(data)).strip()==digest.encode(),'transfer')
    code=(trial.telemetry()+staging.values(FIELD_BOOT=BOOT,RELEASE=ICON_RELEASE,NEW=release,FILES=files,
         TOKEN=token,SIZE=len(data),SHA=digest,STATUS=STOPPED)+trial.TRUST+staging.UNPACK+SWAP+DESKTOP)
    return acm.console(code,BOOT,'dvs-repair-stream',check=check,timeout=110)
