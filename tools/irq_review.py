"""Attended review of CSIS1 and the records of this specific DVS session."""
import base64
import secrets
import json

import acm
import baseline
import digit_update
import hardware_trial as trial
import field_repair as repair
import staging
from profile_dtb import need
from staging import values

BOOT='042f2a9e260e194599e610da4ef823d73935a7a91199784faf9d672aea7994db'
OLD='ed7b97c9fcd4591abf34755e75209fdc68403207ccc781518f583a7f4538b733'

AUDIT=r'''
def audit(result):
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    passive()
    app=trusted_application()
    sel,run=app.selector,app.RUN
    current=app.installed(RELEASE)
    result.update(current)
    need(current==dict(phase='FAILED',generation=94,boot=EXPECTED_BOOT,release=RELEASE),'failure state')
    app.original(app.ROOT)
    storage()
    modules(json.loads((app.ROOT/'policy.json').read_bytes())['notes'],True)
    unowned()
    sel.safe(run,0o700)
    props=app.props(app.SERVICE)
    need(props['ActiveState']=='failed' and props['MainPID']=='0','DVS not idle')
    files={}
    for path in sorted(run.iterdir()):
        if path.is_dir():
            sel.safe(path,0o700)
            for child in sorted(path.iterdir()):
                sel.trusted(child)
                files[path.name+'/'+child.name]=actual(child)
        else:
            sel.trusted(path)
            files[path.name]=actual(path)
    result['files']=files
    err=json.loads(read(run/'failure.json'))
    result['failure']=[err['at'],err['first'],err['reason']]
    need(err['boot']==EXPECTED_BOOT and err['at']=='LIVE' and
         err['first']=='RuntimeError: kernel stop at 2892','first failure changed')
    doc=json.loads(read(run/'status.json'))
    g=json.loads(read(run/'protection.json'))
    k=g['kernel']
    result['last']=[doc['start'],doc['state'],doc['stats']['counters']['buffers'],
                    doc['stats']['counters']['elapsed_us'],doc['screen']['shown'],
                    doc['screen']['renderer']['compared']]
    result['incident']=str(err['incident'])[:320]
    result.update(stages=g['states'],peak=g['peak'],gap=g['max_gap_ms'],history=g['history'],
        kernel={n:k[n] for n in ('last','hash','power','cis','dma','bytes','saved')})
    need(doc['start']==92 and doc['state']=='LIVE' and doc['boot']==EXPECTED_BOOT and
         doc['release']==RELEASE and doc['stats']['verified'] and not doc['stats']['counters']['error']
         and k['hash']==files['events.kmsg'] and k['saved']==k['bytes'] and len(k['binding'])==5 and
         g['history'][3]==4 and max(g['peak'].values())<76000 and g['max_gap_ms']<800,'stream evidence')
    rows=[]
    fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        os.lseek(fd,0,os.SEEK_SET)
        for _ in range(20000):
            try: b=os.read(fd,65536)
            except BrokenPipeError:
                need(not rows,'lost overlap')
                continue
            except BlockingIOError: break
            m=KMSG.match(b)
            s=int(m[2])
            if s<2892: continue
            need(s==2892+len(rows),'kernel gap')
            rows.append(b)
            t=m[4].decode(errors='replace')
            if s==2892: result['trigger']=[int(m[1]),t[:140]]
            if BAD.search(t) or re.search('E850_DVS_| DMA (on|off) |is_ssx_video_close',t):
                result.setdefault('events',[]).append([s,t[:96]])
            if 'is_ssx_video_close(0):0' in t: break
        result['suffix']=[2891+len(rows),digest(b''.join(rows))]
    finally:
        os.close(fd)
    passive()
    result['end']=state(EXPECTED_BOOT)
    result['full']=kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),{})
    need(result['full'][3]==4,'kernel protection')
    return app
'''


def source():
    return trial.telemetry()+values(RELEASE=OLD)+trial.TRUST+digit_update.CHECK+AUDIT


def inspect(check):
    if not check:
        last=json.loads(baseline.check_file(acm.ROOT/'evidence-private/dvs-link-status-flz6i2b6/result.json',
            'ea358da956dc1de5db0d71d78b7f1a03f9b25fd9cfa45dbf83328628bef3beb5'))
        need(last['ok'] and last['selection']==dict(phase='FAILED',boot=BOOT,release=OLD,generation=94)
             and last['rail']==['disabled','0'] and last['crc']=='0','J1 evidence')
    return acm.console(source()+'\nrun_checked(audit,EXPECTED_BOOT)\n',BOOT,'dvs-digit-status',
                       check=check,timeout=42,j1_only=True)


RESTORE=r'''
def restore(result):
    os.umask(0o077)
    app=audit(result)
    sel=app.selector
    root,base,run=app.ROOT,app.STATE,app.RUN
    current=app.installed(RELEASE)
    need(result['files']==FILES and result['suffix']==SUFFIX and result['events']==EVENTS and
         result['trigger']==[4,'[@][WRN][CSIS1] start/end overlapped'] and
         result['history']==[0,2141,176350,4] and result['failure']==[
          'LIVE','RuntimeError: kernel stop at 2892','kernel stop at 2914'] and
         max(result['end'].values())<60000 and result['gap']<800,'reviewed records')
    failure=json.loads(read(run/'failure.json'))['incident']
    need(failure['stage']=='watchdog' and failure['phase']=='live' and
         failure['context']['acquisition']==dict(ss1=428,vc0=428,tag=429) and
         failure['context']['stream']['completed']==428,'capture accounting')
    k=json.loads(read(run/'protection.json'))['kernel']
    need(k['last']==2914 and k['dma']==[[2,'on']] and k['cis']==[[i,i+1] for i in range(5)]
         and k['power']==[1],'failed teardown')
    for n in ('files','events','kernel','incident'):
        del result[n]
    notes=json.loads(read(root/'policy.json'))['notes']
    def prop(name):
        return command('systemctl','show',app.SERVICE,'-p',name,'--value')
    need(prop('Restart')=='no' and prop('SendSIGKILL')=='no' and
         not app.props(app.SERVICE)['DropInPaths'] and prop('Result')=='exit-code' and
         not command('loginctl','list-sessions','--no-legend','--no-pager') and
         not command('systemctl','list-jobs','--no-legend','--no-pager') and
         [row.split()[0] for row in command('systemctl','--failed','--plain','--no-legend',
          '--no-pager').splitlines()]==[app.SERVICE],'other failures or jobs')
    folders=['stopped-85','stopped-88','stopped-91']
    result['completed']=[]
    for generation,name in zip((85,88,91),folders):
        path=run/name
        sel.safe(path,0o700)
        need({p.name for p in path.iterdir()}=={'events.kmsg','status.json'},'earlier files')
        prior=json.loads(read(path/'status.json'))
        g=prior['protection']
        events=g['kernel']
        raw=(path/'events.kmsg').read_bytes()
        c=prior['stats']['counters']
        need(prior['state']=='STOPPED' and prior['boot']==EXPECTED_BOOT and prior['release']==RELEASE
             and prior['start']==generation-2 and prior['source']==('power' if generation==85 else 'icon')
             and prior['stats']['verified'] and not c['error'] and c['buffers']*128==c['rows']
             and g['done'] and events['power']==[1,0] and g['max_gap_ms']<800 and max(g['peak'].values())<76000
             and len(events['dma'])==2 and events['dma'][1][0]-events['dma'][0][0]==c['buffers']
             and events['binding']==k['binding'] and len(raw)>=events['saved']==events['bytes']>0
             and digest(raw[:events['saved']])==events['hash'],'earlier session')
        result['completed'].append([generation,c['buffers'],c['elapsed_us'],prior.get('cooling')])
        if generation==85:
            need([m for row in raw.splitlines() for m in events['binding']
                  if row.endswith(m.encode())]==events['binding'],'registration')
            retained=digest(raw)
    candidate=root.with_name('.e850-dvs-before-'+RELEASE[:16])
    prev=base/'failure-94'
    archived=run.with_name('.e850-dvs-failure-94')
    approval=base/'desktop-review-95.json'
    for path in (candidate,prev,archived,approval,base/'desktop-consumed-95.json'):
        need(not os.path.lexists(path),'previous installation')
'''+repair.READ+r'''
    temp=run.parent/('e850-dvs-csis-'+TOKEN)
    unpack(data,temp,'install',NEW)
    need(sel.manifest(temp)==NEW,'new release')
    old=json.loads(read(root/'manifest.json'))['files']
    new=json.loads(read(temp/'manifest.json'))['files']
    need(old.keys()==new.keys() and {n for n in new if old[n]!=new[n]}=={'protection.py','boot.py'},
         'update scope')
    import types
    candidate_boot=types.ModuleType('candidate_boot')
    candidate_boot.__file__=str(temp/'boot.py')
    exec(compile((temp/'boot.py').read_bytes(),'candidate_boot','exec'),candidate_boot.__dict__)
    passive()
    result['peer_modes']=[oct(stat.S_IMODE(p.lstat().st_mode)) for p in
                          (Path('/opt/e850-remote'),Path('/opt/e850-remote/access-pair'))]
    result['peer']=candidate_boot.registered_peer()
    need(result['peer'] in ('reply','connected'),'registered PC transport')
    passive()
'''+digit_update.COPY+r'''
    files=FILES
    pending=dict(current,phase='STOPPED',generation=95,release=NEW)
    with app.capture.exclusive(),sel.locked():
        passive()
        unowned()
        modules(notes,True)
        need(app.installed(RELEASE)==current and prop('ActiveState')=='failed' and prop('MainPID')=='0'
             and {p.name for p in run.iterdir()}=={n.split('/')[0] for n in files},'service changed')
        app.new_directory(prev,0o700)
        for name in folders:
            app.new_directory(prev/name,0o700)
        sel.atomic(prev/'selection.json',current)
        for name,want in files.items():
            passive()
            sel.trusted(run/name)
            app.create(prev/name,(run/name).read_bytes(),0o600)
            need(actual(prev/name)==actual(run/name)==want,'incident archive')
        sel.atomic(approval,dict(selection=pending,retained=retained,files=files))
        passive()
        swap(candidate,root)
        sel.directory_sync(root.parent)
        need(sel.manifest()==NEW and actual(candidate/'manifest.json')==RELEASE,'exchange')
        os.rename(run,archived)
        sel.directory_sync(run.parent)
        sel.atomic(base/'selection.json',pending)
        need(app.installed(NEW)==pending,'idle selection')
'''+digit_update.LAUNCH+r'''
run_checked(restore,EXPECTED_BOOT)
'''


def deploy(board,package,receipt,check,user_code,ssh,remote,cfg=None,out=None):
    data,digest,release=package('install')
    token=secrets.token_hex(8)
    send=user_code(repair.RETAIN_SEND,BOOT,TOKEN=token,SIZE=len(data),SHA=digest)
    remote(send)
    review={}
    if not check:
        review=json.loads(baseline.check_file(acm.ROOT/'evidence-private/dvs-digit-status-7v9ovxfp/result.json',
            '5f082c0cba18f24231c06d4985258e846496882d2fda97aa8c29aa0024321afa'))
        seen=receipt('icon-sample',BOOT,OLD)
        need(board['boot']==review['boot']==BOOT and review['release']==OLD and review['ok'] and
             review['phase']=='FAILED' and review['generation']==94 and seen['generation']==90 and
             review['full'][3]==4 and review['suffix'][0]==2965 and
             set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'} and release!=OLD and
             board['active']['e850-dvs']=='failed' and
             all(v=='active' for k,v in board['active'].items() if k!='e850-dvs'),'review state')
        need(ssh(cfg,out,'send',send,base64.b64encode(data)).strip()==digest.encode(),'transfer')
    code=(source()+values(NEW=release,TOKEN=token,SIZE=len(data),SHA=digest,FILES=review.get('files',{}),
          EVENTS=review.get('events',[]),SUFFIX=review.get('suffix',[]))+staging.UNPACK+repair.SWAP+RESTORE)
    return acm.console(code,BOOT,'dvs-digit-install',check=check,timeout=110,j1_only=True)
