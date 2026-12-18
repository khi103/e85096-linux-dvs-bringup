"""One attended passive correction following failed cold display calibration."""
import acm
import hardware_trial as trial
import recovery
from staging import values

PRIOR='d2945cae7efb9877811940bebdf87bc810bd6f80d7860c2f762a207c32abb835'

INSPECT=r'''
def inspect_idle(result):
    def check():
        state(EXPECTED_BOOT)
        csi()
        idle(rail_path())
        need(cis()==0,'unexpected CIS activity')
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    check()
    app=trusted_application()
    sel=app.selector
    current=app.installed(RELEASE)
    need(current==dict(boot=EXPECTED_BOOT,phase='FAILED',generation=60,release=RELEASE),
         'not failed passive trial')
    app.original(app.ROOT)
    storage()
    modules(json.loads((app.ROOT/'policy.json').read_bytes())['notes'],True)
    unowned()
    sel.safe(app.RUN,0o700)
    props=app.props(app.SERVICE)
    need(props['ActiveState']=='failed' and props['MainPID']=='0','unit active')
    files={}
    for path in app.RUN.iterdir():
        sel.trusted(path)
        files[path.name]=actual(path)
    result['files']=files
    failure=json.loads((app.RUN/'failure.json').read_bytes())
    result['failure']=failure
    need(failure['at']=='TESTING' and failure['boot']==EXPECTED_BOOT and
         failure['first']=='RuntimeError: GPU utilization 29508','unexpected previous failure')
    proof=json.loads((app.RUN/'protection.json').read_bytes())
    result['protection']=proof
    k=proof['kernel']
    need(not k['power'] and not k['cis'] and not k['dma'] and k['saved']==k['bytes']
         and files['events.kmsg']==k['hash'] and len(k['binding'])==5 and proof['states']==[0]
         and max(proof['peak'].values())<76000 and proof['max_gap_ms']<800,'registration or guard')
    result['history']=kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),{})
    need(result['history'][3]==4,'protection markers')
    result['pm']=[]
    for i in range(6):
        check()
        result['pm'].append([read(MALI/n) for n in ('clock','power_state','power/runtime_status',
            'power/runtime_active_time','power/runtime_suspended_time','utilization') if (MALI/n).is_file()])
        time.sleep(.08)
    check()
    result['end']=state(EXPECTED_BOOT)

run_checked(inspect_idle,EXPECTED_BOOT)
'''


def inspect(check):
    code=trial.telemetry()+values(RELEASE=PRIOR)+trial.TRUST+INSPECT
    return acm.console(code,recovery.COLD,'dvs-gpu-inspect',check=check,timeout=45)
