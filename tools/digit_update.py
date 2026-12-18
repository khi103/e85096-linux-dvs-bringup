"""Attended desktop-only update for the fitted DVS, without a boot transition."""
import base64
import secrets
import json

import acm
import baseline
import field_repair as repair
import hardware_trial as trial
import staging
from profile_dtb import need
from staging import values

BOOT='5846fb9593cd5f75bed80fa57ccb73693cb5380b6f438ce3852bd0783e65ba39'
OLD='66f96960fa07ffc2efb5816a7a895449d11e86895ed0f9e1e88ff3b932d4af61'
STATUS='72d90cc557cb2dbeec3659fa3866fa48032eb2556925468354d8045cee36bbd8'

CHECK=r'''
def passive():
    state(EXPECTED_BOOT)
    csi()
    idle(rail_path())
    need(cis()==5,'DVS not stopped')

def stopped(result):
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    passive()
    app=trusted_application()
    app.original(app.ROOT)
    app.check_shutdown(app.ROOT)
    storage()
    current=app.installed(RELEASE)
    need(current==dict(phase='STOPPED',boot=EXPECTED_BOOT,generation=71,release=RELEASE),'selection')
    app.selector.check_heartbeat(current)
    notes=json.loads((app.ROOT/'policy.json').read_bytes())['notes']
    modules(notes,True)
    unowned()
    run=app.RUN
    app.selector.safe(run,0o700)
    need(app.props(app.SERVICE)['ActiveState']=='active' and not (run/'failure.json').exists(),
         'application unavailable')
    status=run/'status.json'
    app.selector.trusted(status)
    row=json.loads(status.read_bytes())
    g=row['protection']
    k=g['kernel']
    c=row['stats']['counters']
    need(row['boot']==EXPECTED_BOOT and row['release']==RELEASE and row['state']=='STOPPED'
         and row['start']==69 and row['source']=='icon' and row['stats']['verified']
         and not c['error'] and c['rows']==128*c['buffers'] and c['buffers']>=10305 and
         max(g['peak'].values())<76000 and g['max_gap_ms']<800 and g['done'] and
         k['power']==[1,0] and len(k['dma'])==2 and k['dma'][1][0]-k['dma'][0][0]==c['buffers']
         and k['cis']==[[i,i+1] for i in range(5)],'last stream')
    result.update(phase='STOPPED',generation=71,status=actual(status),
                  inventory=sorted(p.name for p in run.iterdir()),buffers=c['buffers'],
                  elapsed_us=c['elapsed_us'],shown=row['screen']['shown'],peak=max(g['peak'].values()),
                  compared=row['screen']['renderer']['compared'],raw=k['bytes'],prior=g['history'])
    result['history']=kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),{})
    need(result['history'][3]==4,'protection history')
    app.selector.check_heartbeat(current)
    passive()
    result['end']=state(EXPECTED_BOOT)
    return app
'''


def ready(check=False):
    code=trial.telemetry()+values(RELEASE=OLD)+trial.TRUST+CHECK+'\nrun_checked(stopped,EXPECTED_BOOT)\n'
    return acm.console(code,BOOT,'dvs-digit-ready',check=check,timeout=42,j1_only=True)


COPY=r'''
    for path in (root.parent,base,run):
        space=os.statvfs(path)
        need(space.f_frsize*space.f_bavail>96*1024*1024,'disk space')
    passive()
    app.new_directory(candidate,0o755)
    for name,want in dict(new,**{'manifest.json':NEW}).items():
        passive()
        blob=(temp/name).read_bytes()
        need(digest(blob)==want,'payload digest')
        if name.endswith('.py'):
            compile(blob,name,'exec')
        app.create(candidate/name,blob,0o644 if name in app.PUBLIC else 0o600)
'''

LAUNCH=r'''
    passive()
    result.update(prior=RELEASE,release=NEW,phase='standby',archive=files)
    subprocess.run(['/usr/bin/systemctl','start',app.SERVICE],timeout=15,check=True)
    deadline=time.monotonic()+45
    while not (run/'heartbeat.json').is_file():
        passive()
        need(time.monotonic()<deadline and sel.load()==pending and prop('ActiveState')=='active',
             'new standby did not return')
        time.sleep(.2)
    app.units(True,False)
    app.original(root)
    app.check_shutdown(root)
    sel.check_heartbeat(pending)
    passive()
    modules(notes,True)
    unowned()
    sel.trusted(run/'display.json')
    preview=json.loads((run/'display.json').read_bytes())
    g=preview['protection']
    kernel=g['kernel']
    q=preview['queue']
    need(sel.load()==pending and not (run/'failure.json').exists() and g['done'] and
         g['states']==[5] and max(g['peak'].values())<76000 and g['max_gap_ms']<800 and
         g['history'][3]==4 and kernel['binding']==k['binding'] and not
         (kernel['power'] or kernel['cis'] or kernel['dma']),'passive sensor check')
    need(preview['screen']['renderer']['compared']==6 and preview['screen']['shown']==1 and
         q['words']==8388608 and q['bands']==4 and q['peak']<56,'passive display and queue')
    result.update(phase='STOPPED',generation=pending['generation'],display=actual(run/'display.json'),pairs=6,
                  queue=q,standby_peak=max(g['peak'].values()),end=state(EXPECTED_BOOT))
'''

INSTALL=r'''
def install(result):
    os.umask(0o077)
    app=stopped(result)
    sel=app.selector
    root,base,run=app.ROOT,app.STATE,app.RUN
    current=app.installed(RELEASE)
    need(result['status']==STATUS and result['inventory']==
         ['events.kmsg','heartbeat.json','status.json','stopped-68'],'unreviewed desktop')
    app.units(True,False)
    app.no_sessions()
    def prop(name):
        return command('systemctl','show',app.SERVICE,'-p',name,'--value')
    need(all(prop(k)=='no' for k in ('Restart','SendSIGKILL')) and
         prop('RuntimeDirectoryPreserve')=='yes' and prop('Result')=='success','service policy')
    notes=json.loads((root/'policy.json').read_bytes())['notes']
    before=run/'stopped-68'
    sel.safe(before,0o700)
    need({p.name for p in before.iterdir()}=={'events.kmsg','status.json'},'earlier files')
    for p in before.iterdir():
        sel.trusted(p)
    first=json.loads((before/'status.json').read_bytes())
    k=first['protection']['kernel']
    raw=(before/'events.kmsg').read_bytes()
    need(first['state']=='STOPPED' and first['start']==66 and first['source']=='power'
         and first['boot']==EXPECTED_BOOT and first['release']==RELEASE and first['stats']['verified']
         and first['stats']['counters']['buffers']==1920 and first['protection']['done']
         and k['power']==[1,0] and len(k['binding'])==5 and
         len(raw)>=k['saved']==k['bytes']>0 and digest(raw[:k['saved']])==k['hash'] and
         [m for row in raw.splitlines() for m in k['binding'] if row.endswith(m.encode())]==k['binding'],
         'earlier binding and shutdown')
    retained=digest(raw)
    candidate=root.with_name('.e850-dvs-before-'+RELEASE[:16])
    prev=base/'desktop-71'
    archived=run.with_name('.e850-dvs-desktop-71')
    approval=base/'desktop-review-72.json'
    for path in (candidate,prev,archived,approval,base/'desktop-consumed-72.json'):
        need(not os.path.lexists(path),'prior deployment')
'''+repair.READ+r'''
    temp=run.parent/('e850-dvs-digits-'+TOKEN)
    unpack(data,temp,'install',NEW)
    need(sel.manifest(temp)==NEW,'unpack verification')
    old=json.loads((root/'manifest.json').read_bytes())['files']
    new=json.loads((temp/'manifest.json').read_bytes())['files']
    need(old.keys()==new.keys() and {name for name in new if old[name]!=new[name]}==
         {'boot.py','decoder.py','events.so','motion.py','panel.py','pipeline.py'},'change boundary')
'''+COPY+r'''
    pending=dict(current,generation=72,release=NEW)
    with app.capture.exclusive():
        passive()
        unowned()
        sel.check_heartbeat(current)
        need(app.installed(RELEASE)==current and actual(run/'status.json')==STATUS and
             prop('ActiveState')=='active','desktop changed')
        result['phase']='stopping service'
        subprocess.run(['/usr/bin/systemctl','stop',app.SERVICE],timeout=35,check=True)
        passive()
        need(prop('ActiveState')=='inactive' and prop('Result')=='success' and prop('MainPID')=='0'
             and {p.name for p in run.iterdir()}==set(result['inventory'])|{'protection.json'},
             'service shutdown')
        with sel.locked():
            need(app.installed(RELEASE)==current and actual(run/'status.json')==STATUS,'selection race')
            result['phase']='archive'
            app.new_directory(prev,0o700)
            app.new_directory(prev/before.name,0o700)
            sel.atomic(prev/'selection.json',current)
            files={}
            for p in [*before.iterdir(),*(p for p in run.iterdir() if p!=before)]:
                passive()
                sel.trusted(p)
                name=str(p.relative_to(run))
                files[name]=actual(p)
                app.create(prev/name,p.read_bytes(),0o600)
                need(actual(prev/name)==files[name],'archive changed')
            g=json.loads((prev/'protection.json').read_bytes())
            final=g['kernel']
            need(g['done'] and g['states'][-1]==5 and max(g['peak'].values())<76000 and
                 g['max_gap_ms']<800 and final['binding']==k['binding'] and final['power']==[1,0]
                 and final['cis']==[[i,i+1] for i in range(5)] and len(final['dma'])==2
                 and final['hash']==files['events.kmsg'] and files['stopped-68/events.kmsg']==retained,
                 'shutdown records')
            modules(notes,True)
            passive()
            unowned()
            sel.atomic(approval,dict(selection=pending,retained=retained,files=files))
            result['phase']='exchange'
            swap(candidate,root)
            sel.directory_sync(root.parent)
            need(sel.manifest()==NEW and actual(candidate/'manifest.json')==RELEASE,'exchange')
            os.rename(run,archived)
            sel.directory_sync(run.parent)
            sel.atomic(base/'selection.json',pending)
            need(app.installed(NEW)==pending,'new selection')
'''+LAUNCH+r'''


run_checked(install,EXPECTED_BOOT)
'''


def deploy(board,package,receipt,check,user_code,ssh,remote,cfg=None,out=None):
    data,digest,release=package('install')
    token=secrets.token_hex(8)
    send=user_code(repair.RETAIN_SEND,BOOT,TOKEN=token,SIZE=len(data),SHA=digest)
    remote(send)
    if not check:
        prior=receipt('digit-ready',BOOT,OLD)
        need(board['boot']==BOOT and all(v=='active' for v in board['active'].values()) and
             set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'} and
             prior['phase']=='STOPPED' and prior['generation']==71 and prior['status']==STATUS and
             prior['buffers']==10650 and release!=OLD,'wrong update source')
        need(ssh(cfg,out,'send',send,base64.b64encode(data)).strip()==digest.encode(),'transfer')
    code=(trial.telemetry()+values(RELEASE=OLD,NEW=release,STATUS=STATUS,TOKEN=token,
          SIZE=len(data),SHA=digest)+trial.TRUST+CHECK+staging.UNPACK+repair.SWAP+INSTALL)
    return acm.console(code,BOOT,'dvs-digit-install',check=check,timeout=110,j1_only=True)


FIRST='afa54b8c5cd0ff42b3a9eb56536f96b42638893de30a604974fbd4c862148a0f'

INSPECT=r'''
def inspect(result):
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    passive()
    app=trusted_application()
    sel=app.selector
    current=app.installed(RELEASE)
    result.update(current)
    need(current==dict(phase='FAILED',generation=73,release=RELEASE,boot=EXPECTED_BOOT),'desktop state')
    app.original(app.ROOT)
    storage()
    modules(json.loads((app.ROOT/'policy.json').read_bytes())['notes'],True)
    unowned()
    sel.safe(app.RUN,0o700)
    p=app.props(app.SERVICE)
    need(p['ActiveState']=='failed' and p['MainPID']=='0','service not idle')
    result['files']={}
    for path in app.RUN.iterdir():
        sel.trusted(path)
        result['files'][path.name]=actual(path)
    journal=command('journalctl','-b','-u',app.SERVICE,'-o','cat','--no-pager','-n','110')
    trace=journal.split('Traceback (most recent call last):')
    matches=[part for part in trace if 'View(tk,sock)' in part or 'in layout' in part or 'TclError:' in part]
    result['viewer']=(matches[-1] if matches else trace[-3])[-1300:]
    err=json.loads((app.RUN/'failure.json').read_bytes())
    need(err['at']=='STOPPED' and err['boot']==EXPECTED_BOOT and
         err['first']=='RuntimeError: X11 panel IPC closed','unexpected failure')
    g=json.loads((app.RUN/'protection.json').read_bytes())
    result['protection']=g
    k=g['kernel']
    need(not k['power'] and not k['cis'] and not k['dma'] and k['saved']==k['bytes'] and
         result['files']['events.kmsg']==k['hash'] and len(k['binding'])==5 and g['states']==[5]
         and max(g['peak'].values())<76000 and g['max_gap_ms']<800,'registration or guard')
    result['history']=kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),{})
    need(result['history'][3]==4,'protection markers')
    passive()
    result['end']=state(EXPECTED_BOOT)
    return app
'''


def status(release,check=False):
    code=trial.telemetry()+values(RELEASE=release,CONFIRM=False)+trial.TRUST
    if release==FIRST:
        code+=CHECK+INSPECT+'\nrun_checked(inspect,EXPECTED_BOOT)\n'
    else:
        code+=trial.POSTBOOT
    return acm.console(code,BOOT,'dvs-digit-status',check=check,timeout=42,j1_only=True)

CORRECT=r'''
def fix_window(result):
    os.umask(0o077)
    app=inspect(result)
    sel=app.selector
    root,base,run=app.ROOT,app.STATE,app.RUN
    current=app.installed(RELEASE)
    k=result.pop('protection')['kernel']
    need(result.pop('files')==FILES and 'RuntimeError: E850 X11 geometry' in result.pop('viewer'),
         'new failure records')
    notes=json.loads((root/'policy.json').read_bytes())['notes']
    def prop(name):
        return command('systemctl','show',app.SERVICE,'-p',name,'--value')
    need(prop('Restart')=='no' and prop('SendSIGKILL')=='no' and
         not app.props(app.SERVICE)['DropInPaths'] and prop('Result')=='exit-code' and
         not command('loginctl','list-sessions','--no-legend','--no-pager') and
         not command('systemctl','list-jobs','--no-legend','--no-pager') and
         [row.split()[0] for row in command('systemctl','--failed','--plain','--no-legend',
          '--no-pager').splitlines()]==[app.SERVICE],'other failures or jobs')
    original=base/'desktop-71'
    sel.safe(original,0o700)
    sel.safe(original/'stopped-68',0o700)
    for name,want in ARCHIVE.items():
        sel.trusted(original/name)
        need(actual(original/name)==want,'earlier archive')
    retained=ARCHIVE['stopped-68/events.kmsg']
    sel.trusted(base/'desktop-consumed-72.json')
    last=json.loads((base/'desktop-consumed-72.json').read_bytes())
    need(last==dict(selection=dict(current,phase='STOPPED',generation=72),retained=retained,
                    files=ARCHIVE),'desktop approval')
    candidate=root.with_name('.e850-dvs-before-'+RELEASE[:16])
    prev=base/'failure-73'
    archived=run.with_name('.e850-dvs-failure-73')
    approval=base/'desktop-review-74.json'
    for path in (candidate,prev,archived,approval,base/'desktop-consumed-74.json'):
        need(not os.path.lexists(path),'prior display fix')
'''+repair.READ+r'''
    temp=run.parent/('e850-dvs-window-'+TOKEN)
    unpack(data,temp,'install',NEW)
    need(sel.manifest(temp)==NEW,'window release')
    old=json.loads((root/'manifest.json').read_bytes())['files']
    new=json.loads((temp/'manifest.json').read_bytes())['files']
    need(old.keys()==new.keys() and {n for n in old if old[n]!=new[n]}=={'panel.py','boot.py'}
         and new['panel.py']==PANEL,'display change boundary')
'''+COPY+r'''
    files=FILES
    pending=dict(current,phase='STOPPED',generation=74,release=NEW)
    with app.capture.exclusive(),sel.locked():
        passive()
        unowned()
        modules(notes,True)
        need(app.installed(RELEASE)==current and prop('ActiveState')=='failed' and prop('MainPID')=='0'
             and {p.name for p in run.iterdir()}==set(files),'failed application changed')
        app.new_directory(prev,0o700)
        sel.atomic(prev/'selection.json',current)
        for name,want in files.items():
            passive()
            sel.trusted(run/name)
            app.create(prev/name,(run/name).read_bytes(),0o600)
            need(actual(prev/name)==actual(run/name)==want,'failure archive')
        sel.atomic(approval,dict(selection=pending,retained=retained,files=files))
        passive()
        swap(candidate,root)
        sel.directory_sync(root.parent)
        need(sel.manifest()==NEW and actual(candidate/'manifest.json')==RELEASE,'exchange')
        os.rename(run,archived)
        sel.directory_sync(run.parent)
        sel.atomic(base/'selection.json',pending)
        need(app.installed(NEW)==pending,'display selection')
'''+LAUNCH+r'''
run_checked(fix_window,EXPECTED_BOOT)
'''


def correct(board,package,receipt,check,user_code,ssh,remote,cfg=None,out=None):
    data,digest,release=package('install')
    token=secrets.token_hex(8)
    send=user_code(repair.RETAIN_SEND,BOOT,TOKEN=token,SIZE=len(data),SHA=digest)
    remote(send)
    panel='6e9612500a516f86f9767e6ae458fa4d57911c532ed82c5882d421ab61428c93'
    files,archive={},{}
    if not check:
        src=acm.ROOT/'evidence-private'
        audit=json.loads(baseline.check_file(src/'dvs-digit-status-vk_5phu4/result.json',
                 '495a18a74157125e3724b5b1a439415ac3adee6abf53bfe0f878abac83e7166d'))
        first=json.loads(baseline.check_file(src/'run-digit-install-bh6hcxvb/outcome.json',
                 'c87292cae42e6d3b86e2fa1b7d55380588c0d9d09c5ec8ab5c8db698a588c72f'))
        view=receipt('digit-panel',BOOT,release)
        need(first['boot']==audit['boot']==board['boot']==BOOT and first['release']==audit['release']==FIRST
             and not first['ok'] and first['phase']=='standby' and first['prior']==OLD and audit['ok']
             and audit['phase']==view['phase']=='FAILED' and audit['generation']==view['generation']==73
             and audit['protection']['states']==[5] and 'RuntimeError: E850 X11 geometry' in audit['viewer']
             and view['panel']==panel and view['geometry']==[[766,500,15,63,801,600]],'display review')
        need(set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'}
             and board['active']['e850-dvs']=='failed' and release!=FIRST and
             all(v=='active' for k,v in board['active'].items() if k!='e850-dvs'),'service selection')
        files,archive=audit['files'],first['archive']
        need(ssh(cfg,out,'send',send,base64.b64encode(data)).strip()==digest.encode(),'transfer')
    code=(trial.telemetry()+values(RELEASE=FIRST,NEW=release,PANEL=panel,TOKEN=token,SIZE=len(data),
          SHA=digest,FILES=files,ARCHIVE=archive)+trial.TRUST+CHECK+INSPECT+staging.UNPACK+repair.SWAP+CORRECT)
    return acm.console(code,BOOT,'dvs-digit-install',check=check,timeout=110,j1_only=True)

WINDOW='35ffdaadcac14c78b65dd57a632af3f7c2bc4b21a9441aecb55d94c236808ac2'
HEAT_AUDIT=r'''
def heat_audit(result):
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    passive()
    app=trusted_application()
    sel=app.selector
    run=app.RUN
    current=app.installed(RELEASE)
    result.update(current)
    need(current==dict(phase='FAILED',generation=77,release=RELEASE,boot=EXPECTED_BOOT),'stop selection')
    app.original(app.ROOT)
    storage()
    modules(json.loads((app.ROOT/'policy.json').read_bytes())['notes'],True)
    unowned()
    sel.safe(run,0o700)
    p=app.props(app.SERVICE)
    need(p['ActiveState']=='failed' and p['MainPID']=='0','service not idle')
    files={}
    for path in run.iterdir():
        if path.name=='stopped-74':
            sel.safe(path,0o700)
            for child in path.iterdir():
                sel.trusted(child)
                files[path.name+'/'+child.name]=actual(child)
        else:
            sel.trusted(path)
            files[path.name]=actual(path)
    result['files']=files
    err=json.loads((run/'failure.json').read_bytes())
    need(err['at']=='LIVE' and err['boot']==EXPECTED_BOOT and
         err['first']=='RuntimeError: temperature STOP LITTLE1' and
         err['reason']=='kernel stop at 3046','unknown failure')
    doc=json.loads((run/'status.json').read_bytes())
    g=json.loads((run/'protection.json').read_bytes())
    k=g['kernel']
    result.update(stages=g['states'],peak=g['peak'],gap=g['max_gap_ms'],history=g['history'],
        kernel={n:k[n] for n in ('last','hash','power','cis','dma','bytes','saved')},
        buffers=doc['stats']['counters']['buffers'],view=doc['preview'],shown=doc['screen']['shown'],
        elapsed_us=doc['stats']['counters']['elapsed_us'],compared=doc['screen']['renderer']['compared'],
        card=doc['stats']['card'])
    need(doc['start']==75 and doc['state']=='LIVE' and doc['boot']==EXPECTED_BOOT and
         doc['release']==RELEASE and doc['stats']['verified'] and not doc['stats']['counters']['error']
         and g['states'][-1] in (4,5) and k['last']==3046 and k['hash']==files['events.kmsg'] and
         k['saved']==k['bytes'] and len(k['binding'])==5 and g['history'][3]==4,'last valid report')
    fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        os.lseek(fd,0,os.SEEK_SET)
        last=0
        rows=[]
        for _ in range(20000):
            try:
                b=os.read(fd,65536)
            except BrokenPipeError:
                need(not rows,'lost overlap')
                continue
            except BlockingIOError:
                break
            m=KMSG.match(b)
            s=int(m[2])
            if s<3043:continue
            need(s==3043+len(rows),'sequence')
            t=m[4].decode(errors='replace')
            if s<=3090:rows.append(b)
            if s>3090:break
            if BAD.search(t) or re.search('E850_DVS_|DMA off|is_ssx_video_close|NDONE|is_sensor_front_stop',t):
                result.setdefault('tail',[]).append([s,t[:108]])
            last=s
        result['suffix']=[last,digest(b''.join(rows))]
    finally:
        os.close(fd)
    passive()
    result['end']=state(EXPECTED_BOOT)
    result['full']=kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),{})
    need(result['full'][3]==4,'protection history')
    return app
'''


def audit_heat(check=False):
    code=trial.telemetry()+values(RELEASE=WINDOW)+trial.TRUST+CHECK+HEAT_AUDIT+'\nrun_checked(heat_audit,EXPECTED_BOOT)\n'
    return acm.console(code,BOOT,'dvs-digit-status',check=check,timeout=46,j1_only=True)

COOL=r'''
def cool(result):
    os.umask(0o077)
    app=heat_audit(result)
    sel=app.selector
    root,base,run=app.ROOT,app.STATE,app.RUN
    current=app.installed(RELEASE)
    need(result['files']==FILES and result['suffix']==SUFFIX and result['tail']==TAIL
         and result['kernel']['cis']==[[i,i+1] for i in range(5)]
         and result['kernel']['dma']==[[2,'on']] and result['kernel']['power']==[1]
         and max(result['end'].values())<60000 and result['history']==[0,2970,255342,4],
         'unreviewed incident or still hot')
    k=json.loads((run/'protection.json').read_bytes())['kernel']
    for n in ('files','card','kernel','tail'):
        del result[n]
'''+CORRECT[CORRECT.index('    notes='):CORRECT.index("    sel.trusted(base/'desktop-consumed-72.json')")]+r'''
    proof=base/'desktop-consumed-74.json'
    sel.trusted(proof)
    need(json.loads(proof.read_bytes())==dict(selection=dict(current,phase='STOPPED',generation=74),
         retained=retained,files=PREVIOUS),'desktop approval')
    candidate=root.with_name('.e850-dvs-before-'+RELEASE[:16])
    prev=base/'failure-77'
    archived=run.with_name('.e850-dvs-failure-77')
    approval=base/'desktop-review-78.json'
    for path in (candidate,prev,archived,approval,base/'desktop-consumed-78.json'):
        need(not os.path.lexists(path),'prior thermal fix')
'''+repair.READ+r'''
    temp=run.parent/('e850-dvs-cooling-'+TOKEN)
    unpack(data,temp,'install',NEW)
    need(sel.manifest(temp)==NEW,'cooling release')
    old=json.loads((root/'manifest.json').read_bytes())['files']
    new=json.loads((temp/'manifest.json').read_bytes())['files']
    need(old.keys()==new.keys() and {n for n in old if old[n]!=new[n]}=={'boot.py','panel.py','pipeline.py'},
         'cooling boundary')
'''+COPY+r'''
    files=FILES
    pending=dict(current,phase='STOPPED',generation=78,release=NEW)
    with app.capture.exclusive(),sel.locked():
        passive()
        unowned()
        modules(notes,True)
        need(app.installed(RELEASE)==current and prop('ActiveState')=='failed' and prop('MainPID')=='0'
             and {p.name for p in run.iterdir()}=={n.split('/')[0] for n in files},'failed service changed')
        app.new_directory(prev,0o700)
        app.new_directory(prev/'stopped-74',0o700)
        sel.atomic(prev/'selection.json',current)
        for name,want in files.items():
            passive()
            sel.trusted(run/name)
            app.create(prev/name,(run/name).read_bytes(),0o600)
            need(actual(prev/name)==actual(run/name)==want,'failure archive')
        sel.atomic(approval,dict(selection=pending,retained=retained,files=files))
        passive()
        swap(candidate,root)
        sel.directory_sync(root.parent)
        need(sel.manifest()==NEW and actual(candidate/'manifest.json')==RELEASE,'exchange')
        os.rename(run,archived)
        sel.directory_sync(run.parent)
        sel.atomic(base/'selection.json',pending)
        need(app.installed(NEW)==pending,'cooling selection')
'''+LAUNCH+r'''
run_checked(cool,EXPECTED_BOOT)
'''


def restore(board,package,receipt,check,user_code,ssh,remote,cfg=None,out=None):
    data,digest,release=package('install')
    token=secrets.token_hex(8)
    send=user_code(repair.RETAIN_SEND,BOOT,TOKEN=token,SIZE=len(data),SHA=digest)
    remote(send)
    audit,archive,prior={},{},{}
    if not check:
        src=acm.ROOT/'evidence-private'
        audit=json.loads(baseline.check_file(src/'dvs-digit-status-3hjtg4vs/result.json',
                 'e9e423a2fb2d7cfdb2f2f5f7113fcdcf049b421bcb2656cfa77aa34b40d1f02f'))
        archive=json.loads(baseline.check_file(src/'run-digit-install-bh6hcxvb/outcome.json',
                 'c87292cae42e6d3b86e2fa1b7d55380588c0d9d09c5ec8ab5c8db698a588c72f'))['archive']
        previous=receipt('digit-correct',BOOT,WINDOW)
        prior=previous['archive']
        need(audit['ok'] and audit['boot']==board['boot']==BOOT and audit['release']==WINDOW and
             previous['generation']==74 and previous['display']==audit['files']['display.json'] and
             audit['phase']=='FAILED' and audit['generation']==77 and audit['full'][3]==4 and
             audit['tail'][-2:]==[[3079,'E850_DVS_POWER enabled=0'],[3083,'[@][0][SS1:V] is_ssx_video_close(0):0']]
             and set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'}
             and board['active']['e850-dvs']=='failed' and release!=WINDOW and
             all(v=='active' for k,v in board['active'].items() if k!='e850-dvs'),'review cooling stop')
        need(ssh(cfg,out,'send',send,base64.b64encode(data)).strip()==digest.encode(),'transfer')
    code=(trial.telemetry()+values(RELEASE=WINDOW,NEW=release,TOKEN=token,SIZE=len(data),
          SHA=digest,FILES=audit.get('files',{}),TAIL=audit.get('tail',[]),SUFFIX=audit.get('suffix',[]),
          ARCHIVE=archive,PREVIOUS=prior)+trial.TRUST+CHECK+HEAT_AUDIT+staging.UNPACK+repair.SWAP+COOL)
    return acm.console(code,BOOT,'dvs-digit-install',check=check,timeout=110,j1_only=True)
