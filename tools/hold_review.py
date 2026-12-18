"""Examine the attended HOLD after the second power cycle. No state changes."""
import acm
import baseline
import hardware_trial as trial
import irq_review
from profile_dtb import need
from staging import values


BOOT='6a273020729ce2de6ee13326c8436baf99d911c2670a542798532d62badf89fa'
OLD='36e4d5c4bd3351bb211e2d061ad45d5eb83bb01a4daf59e785a16f50dbe46de1'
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
