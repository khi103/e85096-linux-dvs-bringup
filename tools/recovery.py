"""One attended, passive registration after the reviewed WLBT stall."""
import acm
import baseline
import hardware_trial as trial
from profile_dtb import need
from staging import values

PREVIOUS='b0a48e4dd563946fc8b686d246b9d63f45990135a8d78df3ef1cf87d4f93c367'
CURRENT='d4b6839e51caee02fcf2274ab24d03e2d91ceb3e630ce7cb6f9704d5eca898ae'
DSS='517663dd3b6634f167d18805d71e2033d0f6d36d8c915a72c1dd94fb2cb4d788'
UART='d6a5510db096e3d774786e27abc199621d7e050f83eff4b3bd057460ba6f2452'

def evidence(board,old,hold,release):
    need(board['boot']==CURRENT and not board['modules'] and
         board['active']['e850-dvs']=='inactive' and
         all(s=='active' for u,s in board['active'].items() if u!='e850-dvs'),'inactive profile')
    need(old['boot']==PREVIOUS and old['phase']=='READY' and old['generation']==6 and
         hold['boot']==CURRENT and hold['phase']=='HOLD' and hold['generation']==7 and
         hold['recorded_release']==old['release']==release and hold['rail']==['disabled','0']
         and not hold['loaded'] and 'E850_DVS_HOLD no start permit' in hold['journal'],'hold origin')
    base=acm.ROOT/'evidence-private'
    data=baseline.check_file(base/'run-listen-boot-d4jr1qph/serial.uart',UART)
    trial.uart_proof(data)
    need(b'recovery complete' in data and b'E850_DVS_PROFILE' not in data,'hold UART')
    baseline.check_file(base/'run-history-ppj98j_w/last.kmsg',DSS)


PASSIVE=r'''
def recover(result):
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    state(EXPECTED_BOOT)
    rail(rail_path(),False)
    unowned()
    app=trusted_application()
    sel=app.selector
    held=dict(phase='HOLD',boot=EXPECTED_BOOT,generation=7,release=RELEASE)
    need(EXPECTED_BOOT==RECOVERY and EXPECTED_BOOT!=PREVIOUS and app.installed(RELEASE)==held,
         'unexpected recovery record')
    app.original(app.ROOT)
    app.no_sessions()
    storage()
    state(EXPECTED_BOOT)
    import boot
    need(boot.HERE==app.ROOT,'service location')
    boot.gate(None)
    sel.safe(app.RUN,0o700)
    need(not list(app.RUN.iterdir()),'existing run evidence')
    need(actual('/proc/last_kmsg')==DSS,'prior event changed')
    result['history']=kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),{})
    need(result['history'][3]==4,'new boot history')
    props=app.props(app.SERVICE)
    need(props['ActiveState']=='inactive' and props['SubState']=='dead' and
         props['MainPID']=='0' and props['FragmentPath']==str(app.UNIT/app.SERVICE) and
         not props['DropInPaths'] and command('systemctl','show',app.SERVICE,'-p',
         'Restart','--value')=='no','service changed')
    # Reissue ONLY a passive rehearsal from the verified pre-fault boot.
    # The consuming service stamps the actual new boot before loading modules.
    pending=dict(phase='TRIAL',generation=8,boot=PREVIOUS,release=RELEASE)
    need(sel.choose(pending,EXPECTED_BOOT,RELEASE)=='TESTING','not a passive trial')
    with sel.locked():
        need(sel.load()==held,'stale hold')
        state(EXPECTED_BOOT)
        rail(rail_path(),False)
        unowned()
        sel.atomic(sel.STATE/'selection.json',pending)
    need(app.installed(RELEASE)==pending,'trial readback')
    subprocess.run(['/usr/bin/systemctl','start',app.SERVICE],check=True,timeout=15)
    until=time.monotonic()+46
    while True:
        state(EXPECTED_BOOT)
        rail(rail_path(),False)
        now=sel.load()
        result['phase']=now['phase']
        if now==dict(phase='TESTED',boot=EXPECTED_BOOT,generation=10,release=RELEASE):
            break
        need((now==pending or now==dict(phase='TESTING',boot=EXPECTED_BOOT,generation=9,
             release=RELEASE)) and time.monotonic()<until,'passive trial stopped')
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
    result['end']=state(EXPECTED_BOOT)
    result['generation']=now['generation']


run_checked(recover,EXPECTED_BOOT)
'''

def probe(release,check):
    source=trial.telemetry()+values(PREVIOUS=PREVIOUS,RECOVERY=CURRENT,DSS=DSS,RELEASE=release)
    return acm.console(source+trial.TRUST+PASSIVE,CURRENT,'dvs-recover',check=check,timeout=70)
