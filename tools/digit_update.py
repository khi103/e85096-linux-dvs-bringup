"""Attended desktop-only update for the fitted DVS, without a boot transition."""
import acm
import hardware_trial as trial
from staging import values

BOOT='5846fb9593cd5f75bed80fa57ccb73693cb5380b6f438ce3852bd0783e65ba39'
OLD='66f96960fa07ffc2efb5816a7a895449d11e86895ed0f9e1e88ff3b932d4af61'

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
