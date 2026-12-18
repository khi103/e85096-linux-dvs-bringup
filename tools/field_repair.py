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
    for path in sorted(sel.RUN.iterdir()):
        sel.trusted(path)
        record[path.name]=actual(path)
    result.update(files=record,selection=current)
    log=command('journalctl','-b','-u',app.SERVICE,'--no-pager','-n','180','-o','cat')
    errors=[s for s in log.splitlines() if re.match(r'^[a-zA-Z.]+(?:Error|Exception):',s)]
    result['causes']=errors[-10:]
    result['journal']=digest(log.encode())
    result['failure']=json.loads((sel.RUN/'failure.json').read_bytes())
    doc=json.loads((sel.RUN/'status.json').read_bytes())
    need(doc['boot']==EXPECTED_BOOT and doc['release']==RELEASE,'wrong snapshot')
    result['state']=doc['state']
    if doc['state']=='LIVE':
        result['stats']=doc['stats']
        result['display']=doc['screen']['shown']
        result['peak']=doc['protection']['peak']
    result['end']=state(EXPECTED_BOOT)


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
