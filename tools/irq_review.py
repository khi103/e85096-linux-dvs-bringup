"""Attended review of CSIS1 and the records of this specific DVS session."""
import json

import acm
import baseline
import digit_update
import hardware_trial as trial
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
