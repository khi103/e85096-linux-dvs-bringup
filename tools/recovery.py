"""One attended, passive registration after the reviewed WLBT stall."""
import acm
import baseline
import fcntl
import secrets
import time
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
    held=dict(phase='HOLD',boot=EXPECTED_BOOT,generation=HELD+0,release=RELEASE)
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
    pending=dict(phase='TRIAL',generation=HELD+1,boot=PREVIOUS,release=RELEASE)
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
        if now==dict(phase='TESTED',boot=EXPECTED_BOOT,generation=HELD+3,release=RELEASE):
            break
        need((now==pending or now==dict(phase='TESTING',boot=EXPECTED_BOOT,generation=HELD+2,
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
    source=trial.telemetry()+values(PREVIOUS=PREVIOUS,RECOVERY=CURRENT,DSS=DSS,RELEASE=release,HELD=7)
    return acm.console(source+trial.TRUST+PASSIVE,CURRENT,'dvs-recover',check=check,timeout=70)


FAULT_BOOT='ea885225467e8d6f598860cdef37bd605c71b9d83aaaf56f519bab1a369c40eb'
BLOCKED=r'''
def snapshot(row):
    row['temperatures']=thermal()
    irq()
    need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','TMU')
    need(digest(read('/proc/cmdline').encode())==OV_ARGS and
         all((MODULE/name).is_dir() for name in PROTECTION),'profile or protection')
    for name in ('policy0','policy4'):
        need(read(CPU/name/'scaling_governor')=='schedutil' and
             tuple(map(int,read(CPU/name/'scaling_available_frequencies').split()))==FREQUENCIES,'DVFS')
    row['taint']=read('/proc/sys/kernel/tainted')
    row['cis']=read(CIS)
    row['crc']=read(MODULE/'fimc_is/parameters/e850_csi_crc_count')
    row['ldo']=[read(rail_path()/k) for k in ('state','num_users')]
    row['pm']=[read(p/'power'/k) for p in (CORE,SENSOR) for k in ('runtime_status','runtime_usage')]
    row['selector']=json.loads(read('/var/lib/e850-dvs/selection.json'))
    root=Path('/run/e850-dvs')
    row['runtime']={p.name:p.stat().st_size for p in root.iterdir()}
    if (root/'failure.json').exists():
        row['reason']=read(root/'failure.json')[:260]
    if (root/'events.kmsg').exists():
        tail=(root/'events.kmsg').read_bytes()[-480:]
        row['tail']=tail.decode(errors='replace')
    pid=command('systemctl','show','e850-dvs','-p','MainPID','--value')
    need(pid.isdigit(),'pid')
    row['pid']=pid
    row['threads']=[]
    if int(pid)>1:
        proc=Path('/proc')/pid
        need(b'/opt/e850-dvs/boot.py' in (proc/'cmdline').read_bytes().split(b'\0'),'wrong process')
        row['tasks']=len(list((proc/'task').iterdir()))
        for task in sorted((proc/'task').iterdir()):
            detail=[task.name,read(task/'stat').split(') ')[1].split()[0],read(task/'wchan')]
            if detail[0]==pid or detail[1]=='D':
                detail.append(read(task/'stack')[:1000])
            row['threads'].append(detail)
            if len(row['threads'])>=8:break
        row['nodes']=[p.name for p in (proc/'fd').iterdir() if os.readlink(p).startswith('/dev/video')]
    row['journal']=command('journalctl','-b','-u','e850-dvs','-n','12','-o','cat','--no-pager')[-580:]
    row['end']=thermal()
    irq()


run_checked(snapshot,EXPECTED_BOOT)
'''

def blocked(check):
    return acm.console(trial.telemetry()+BLOCKED,FAULT_BOOT,'dvs-blocked',check=check,timeout=24)


ORDERLY=r'''
def check_stall():
    need(boot_id()==EXPECTED_BOOT and digest(read('/proc/cmdline').encode())==OV_ARGS
         and read('/proc/sys/kernel/tainted')=='12800' and read('/sys/devices/system/cpu/online')=='0-7',
         'changed incident')
    thermal()
    irq()
    csi()
    need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0' and
         all((MODULE/n).is_dir() for n in PROTECTION),'TMU or protection')
    for n in ('policy0','policy4'):
        need(read(CPU/n/'scaling_governor')=='schedutil' and
             tuple(map(int,read(CPU/n/'scaling_available_frequencies').split()))==FREQUENCIES,'DVFS')
    need(all(read(MODULE/'ems/parameters'/n)==v for n,v in
             [('scheduler_ready','Y'),('tables_ready','Y'),('provider_ready','Y'),('policy_failed','N')]),
         'EMS')
    need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and
         read('/sys/block/mmcblk0boot1/force_ro')=='1' and cis()==5 and
         read('/sys/class/udc/13600000.dwc3/state')=='configured','storage, stream or console')
    rail(rail_path(),True)
    need(command('systemctl','show','e850-dvs','-p','MainPID','--value')=='1183' and
         read('/proc/1183/wchan')=='kthread_stop' and
         'is_group_task_stop' in read('/proc/1183/stack'),'stall changed')
    need(not any(os.readlink(p).startswith('/dev/video') for p in Path('/proc/1183/fd').iterdir()),
         'open video descriptor')


try:
    check_stall()
    app=trusted_application()
    need(app.installed(RELEASE)==dict(boot=EXPECTED_BOOT,generation=13,phase='STARTING',release=RELEASE)
         and app.selector.choose(app.selector.load(),'0'*64,RELEASE)=='HOLD','no new capture allowed')
    app.original(app.ROOT)
    app.no_sessions()
    app.units(True,False)
    storage()
    log=command('dmesg','--color=never')
    need(log.count('WARNING: CPU:')==1 and 'videobuf2-core.c:1956 __vb2_queue_cancel' in log
         and 'E850_DVS_CIS op=4 state=5' in log and
         not re.search(r'EXT4-fs error|I/O error|Kernel panic|Oops:|CSIS_ERR_|ITMON Report|DTP detected',log,re.I),
         'new fault')
    os.sync()
    check_stall()
    report(PERMIT)
except Exception as exc:
    report(dict(boot=boot_id(),ok=False,error=str(exc)[:180]))
    raise SystemExit(74)
'''

def orderly(out,release,check):
    permit=dict(boot=FAULT_BOOT,ok=True,release=release,action='stop-blocked-stream',nonce=secrets.token_hex(10))
    script=trial.telemetry()+values(RELEASE=release,PERMIT=permit)+trial.TRUST+ORDERLY
    if check:
        return trial.serial_console(FAULT_BOOT,permit,script,None,True)
    with (out.parent/'board.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        need(not list(out.parent.glob('run-orderly-*/commands.json')),'prior reboot attempt')
        with trial.receive(out) as data:
            trial.serial_console(FAULT_BOOT,permit,script,out,False)
            print('ORDERLY_REQUEST_SENT',flush=True)
            deadline=time.monotonic()+220
            seen=False
            while time.monotonic()<deadline:
                if not seen and b'U-Boot 2026.01-dirty' in data:
                    seen=True
                    deadline=time.monotonic()+53
                    print('BOOT_OBSERVED',flush=True)
                time.sleep(.25)
    trial.uart_proof(bytes(data))
    print('BOOT_UART_VERIFIED',flush=True)

# This observer cannot change selection, arm a device, or request poweroff.
# Every normal start retains the strict 12288 taint check.
WIFI_OFF=r'''
def diagnostic(out):
    def boundary():
        need(boot_id()==EXPECTED_BOOT and digest(read('/proc/cmdline').encode())==OV_ARGS
             and read('/proc/sys/kernel/tainted')=='12800' and read('/sys/devices/system/cpu/online')=='0-7',
             'unexpected incident')
        temps=thermal()
        irq()
        csi()
        need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0' and
             all((MODULE/n).is_dir() for n in PROTECTION),'TMU or protection')
        for n in ('policy0','policy4'):
            need(read(CPU/n/'scaling_governor')=='schedutil' and
                 tuple(map(int,read(CPU/n/'scaling_available_frequencies').split()))==FREQUENCIES,'DVFS')
        need(all(read(MODULE/'ems/parameters'/n)==v for n,v in
                 [('scheduler_ready','Y'),('tables_ready','Y'),('provider_ready','Y'),('policy_failed','N')]),
             'EMS')
        need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and
             read('/sys/block/mmcblk0boot1/force_ro')=='1' and cis()==5 and
             read('/sys/class/udc/13600000.dwc3/state')=='configured','storage, stream or console')
        idle(rail_path())
        unowned()
        return temps
    out['start']=boundary()
    app=trusted_application()
    current=app.installed(RELEASE)
    out['selection']=current
    need(current==dict(phase='FAILED',boot=EXPECTED_BOOT,generation=56,release=RELEASE) and
         app.selector.choose(current,'0'*64,RELEASE)=='HOLD','not a failed standby')
    app.original(app.ROOT)
    storage()
    modules(json.loads((app.ROOT/'policy.json').read_bytes())['notes'],True)
    need(actual(app.RUN/'status.json')==STATUS,'stopped acquisition changed')
    for name in ('failure.json','status.json','protection.json','events.kmsg','last.kmsg'):
        app.selector.trusted(app.RUN/name)
    failure=json.loads((app.RUN/'failure.json').read_bytes())
    out.update(failure=failure,files={p.name:actual(p) for p in app.RUN.iterdir() if p.is_file()})
    need(failure['at']=='STOPPED' and failure['boot']==EXPECTED_BOOT,'not an idle failure')
    log=command('dmesg','--color=never')
    need(log.count('WARNING: CPU:')==1 and 'sch_generic.c:468 dev_watchdog+' in log and
         'NETDEV WATCHDOG: wlan0 (scsc_wlbt): transmit queue 8 timed out' in log and
         not re.search(r'EXT4-fs error|I/O error|Kernel panic|Oops:|CSIS_ERR_|ITMON Report|DTP detected|'
                       r'BUCK(?:\[\d+\]|BOOST) (?:OCP|OI) IRQ|PMIC thermal|firmware panic',log,re.I),
         'unreviewed kernel incident')
    out.update(wifi_timeouts=log.count('slsi_net_tx_timeout:'),kernel=digest(log.encode()))
    props=app.props(app.SERVICE)
    need(props['ActiveState']=='failed' and props['MainPID']=='0'
         and command('systemctl','is-active','e850-poweroff.socket')=='active' and
         command('systemctl','is-active','e850-xfce@e850.service')=='active'
         and read('/sys/class/net/wlan0/carrier')=='1','desktop unavailable')
    app.check_shutdown(app.ROOT)
    out.update(end=boundary(),uptime=int(float(read('/proc/uptime').split()[0])))

run_checked(diagnostic,EXPECTED_BOOT)
'''


def wifi_off(boot,release,status,check):
    code=trial.telemetry()+values(RELEASE=release,STATUS=status)+trial.TRUST+WIFI_OFF
    return acm.console(code,boot,'dvs-wifi-off',check=check,timeout=45)


COLD='daced62d72e11ee0b594ed343d48a725a3496999c20c75a0973f4854beb7cf4d'
COLD_DSS='5647f05ec18958947d32874eeb788fa396a05d0bab7c1b71f112ceb7e9b31eee'


def cold_trial(previous,boot,release,check):
    need(boot==COLD and previous!=boot,'unexpected cold trial')
    source=trial.telemetry()+values(PREVIOUS=previous,RECOVERY=boot,DSS=COLD_DSS,RELEASE=release,HELD=57)
    return acm.console(source+trial.TRUST+PASSIVE,boot,'dvs-wifi-trial',check=check,timeout=70)
