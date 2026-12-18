"""One attended passive correction following failed cold display calibration."""
import base64
import json
import secrets

import acm
import baseline
import field_repair as repair
import hardware_trial as trial
import recovery
from profile_dtb import need
from staging import UNPACK,values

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


def deploy(board,package,receipt,check,user_code,ssh,remote,cfg=None,out=None):
    boot=recovery.COLD
    data,digest,release=package('install')
    files={}
    if not check:
        prior=receipt('status',boot)
        audit=json.loads(baseline.check_file(acm.ROOT/'evidence-private/dvs-gpu-inspect-5xv9p3fi/result.json',
                         'cfd999839cab76ad56a1c8ad0d2d71e22484a4809f81bc31fbc08dd6ac5144e9'))
        need(audit['ok'] and audit['boot']==boot and prior['generation']==60 and prior['phase']=='FAILED'
             and prior['recorded_release']==PRIOR and audit['failure']==prior['failure'] and
             prior['rail']==['disabled','0'] and audit['protection']['states']==[0],'unreviewed stop')
        files=audit['files']
        need(board['boot']==boot and set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'}
             and board['active']['e850-dvs']=='failed' and release!=PRIOR and
             all(v=='active' for k,v in board['active'].items() if k!='e850-dvs'),'wrong boot or service')
    token=secrets.token_hex(8)
    send=user_code(repair.RETAIN_SEND,boot,TOKEN=token,SIZE=len(data),SHA=digest)
    remote(send)
    if not check:
        need(ssh(cfg,out,'send',send,base64.b64encode(data)).strip()==digest.encode(),'transfer')
    code=(trial.telemetry()+values(FIELD_BOOT=boot,RELEASE=PRIOR,NEW=release,TOKEN=token,
          SIZE=len(data),SHA=digest,FILES=files,PASSIVE=True)+trial.TRUST+UNPACK+repair.SWAP+repair.QUEUE)
    return acm.console(code,boot,'dvs-gpu-repair',check=check,timeout=110)
