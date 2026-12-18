"""Review a single HOLD, then independently stage a camera-off validation."""
import base64
import secrets
import acm
import baseline
import field_repair as repair
import hardware_trial as trial
import irq_review
import staging
from profile_dtb import need,once
from staging import values


BOOT='6a273020729ce2de6ee13326c8436baf99d911c2670a542798532d62badf89fa'
OLD='36e4d5c4bd3351bb211e2d061ad45d5eb83bb01a4daf59e785a16f50dbe46de1'
NEW='d8880f1ab2d03e32020088fda110d9c5a792299ba98a761b38abeb43b76b6c03'
JOURNAL='a54eaa892438edade5a7ec5e19aa0af10937514a0d6d18f30ebf1ac97dd2417b'
WIRE='3ec72477615043949c8b5ce7f3c31c9ac7841170da73f16ff5559d9a14673ca5'
EMPTY='5647f05ec18958947d32874eeb788fa396a05d0bab7c1b71f112ceb7e9b31eee'


def evidence(board,receipt):
    need(board['boot']==BOOT and not board['modules'] and board['active']['e850-dvs']=='inactive'
         and all(v=='active' for k,v in board['active'].items() if k!='e850-dvs'),'inactive DVS boot')
    last=receipt('wifi-reference',irq_review.BOOT,OLD)
    now=receipt('status',BOOT)
    need(last['generation']==104 and last['counts']['phase']=='STOPPED' and last['crc']=='0'
         and now['at_ns']>last['at_ns'] and now['recorded_release']==OLD and now['phase']=='HOLD'
         and now['generation']==108 and not now['loaded'] and now['rail']==['disabled','0']
         and 'E850_DVS_HOLD no start permit' in now['journal'],'unexpected HOLD')
    base=acm.ROOT/'evidence-private'
    wire=baseline.check_file(base/'run-listen-boot-i65qxp2e/serial.uart',WIRE)
    trial.uart_proof(wire)
    need(b'E850_DVS_PROFILE' not in wire and baseline.check_file(
        base/'run-history-qi55xys2/last.kmsg',EMPTY)==bytes(2097152),'review startup history')


REVIEW=r'''
def review(result):
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    state(EXPECTED_BOOT)
    rail(rail_path(),False)
    unowned()
    app=trusted_application()
    current=app.installed(RELEASE)
    result.update(current)
    need(current==dict(phase='HOLD',generation=108,boot=EXPECTED_BOOT,release=RELEASE),'HOLD changed')
    boots=command('journalctl','--list-boots','--no-pager')
    ids={idx: digest(('-'.join((u[:8],u[8:12],u[12:16],u[16:20],u[20:]))).encode())
         for idx,u in re.findall(r'(?m)^\s*(-?\d+)\s+([a-f0-9]{32})\s+',boots)}
    need(ids.get('0')==EXPECTED_BOOT,'journal boot identity')
    result.update(boots=len(ids),prior=ids.get('-1')==PRIOR,persistent=Path('/var/log/journal').exists())
    if result['prior']:
        data=command('journalctl','-b','-1','-u','e850-dvs','-u','e850-poweroff@*.service',
                     '-o','cat','--no-pager','-n','60')
        result['journal']=data[-1760:]
        result['journal_sha256']=digest(data.encode())
    result['dss']=actual('/proc/last_kmsg')
    need(result['dss']==EMPTY,'different DSS history')
    app.original(app.ROOT)
    storage()
    import boot
    need(boot.HERE==app.ROOT,'service location')
    boot.gate(None)
    app.selector.safe(app.RUN,0o700)
    need(not list(app.RUN.iterdir()),'unexpected service data')
    app.no_sessions()
    trace={}
    result['trace']=trace
    result['kernel']=kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),trace)
    need(result['kernel'][3]==4,'hardware protection markers')
    rail(rail_path(),False)
    result['end']=state(EXPECTED_BOOT)


run_checked(review,EXPECTED_BOOT)
'''


def inspect(board,receipt,check):
    if not check:
        evidence(board,receipt)
    code=trial.telemetry()+values(RELEASE=OLD,PRIOR=irq_review.BOOT,EMPTY=EMPTY)+trial.TRUST+REVIEW
    return acm.console(code,BOOT,'dvs-hold-review',check=check,timeout=40)


def standby_code():
    # The original commissioning script exchanges two directories and preserves
    # the old selection. Keep its post-exchange path restricted to TRIAL.
    body=repair.PREPARE
    for prev,new in ((14,108),(15,109),(16,110),(17,111)):
        body=once(body,'generation='+str(prev),'generation='+str(new))
    body=once(body,"{'boot.py','selector.py','policy.json','e850-dvs-ports.ko','is-cis-s5krc1s.ko','fimc-is.ko'}",
              "{'boot.py','device_health.py','pipeline.py','protection.py'}")
    body=once(body,"a.keys()==b.keys() and {k for k in a if a[k]!=b[k]}=={'modules','notes'}","a==b")
    return once(body,"    result['history']=kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),{})",r"""
    need(actual('/proc/last_kmsg')==EMPTY,'DSS changed')
    prior=command('journalctl','-b','-1','-u','e850-dvs','-u','e850-poweroff@*.service',
                  '-o','cat','--no-pager','-n','60')
    need(digest(prior.encode())==JOURNAL,'prior shutdown changed')
    trace={}
    result['history']=kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),trace)
    need(trace.get('early_mmc')==EARLY and trace['startup_sha']==ARCHIVE and
         max(state(EXPECTED_BOOT).values())<62000,'storage evidence or temperature')""")


def deploy(board,package,receipt,check,user_code,ssh,remote,cfg=None,out=None):
    data,digest,release=package('install')
    need(release==NEW,'reviewed release only')
    token=secrets.token_hex(8)
    send=user_code(repair.SEND,BOOT,TOKEN=token,SIZE=len(data),SHA=digest)
    remote(send)
    if not check:
        evidence(board,receipt)
        audit=receipt('hold-review',BOOT,OLD)
        need(audit['prior'] and audit['journal_sha256']==JOURNAL and audit['kernel'][3]==4 and
             audit['generation']==108 and audit['trace']['early_mmc']['seq']==1217 and
             'RuntimeError: analysis backlog, device queue drained' in audit['journal'] and
             'Confirmed local E850 poweroff' in audit['journal'],'unreviewed service stop')
        need(not list(out.parent.glob('dvs-hold-prepare-*/request.json')),'previous preparation')
    source=trial.telemetry()+values(FIELD_BOOT=BOOT,PREVIOUS=irq_review.BOOT,RELEASE=OLD,
        TOKEN=token,SHA=digest,SIZE=len(data),NEW=NEW,EMPTY=EMPTY,JOURNAL=JOURNAL,
        ARCHIVE='926a7559731c1a26e9943fbca7fe3d31672793987269c9cd3433e57d7ac9a95a',
        EARLY={'seq':1217,'sha256':'d95db07e935d0deec4abc2912de57ea78ba0804834875e81462b8feb35eca983'})
    code=source+trial.TRUST+staging.UNPACK+repair.SWAP+standby_code()
    compile(code,'camera-off only','exec')
    if not check:
        need(ssh(cfg,out,'send',send,base64.b64encode(data)).strip()==digest.encode(),'transfer')
    return acm.console(code,BOOT,'dvs-hold-prepare',check=check,timeout=110)
