"""E850-96 single-board commissioning. No shell, payload or endpoint arguments."""
import base64
import fcntl
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import subprocess
import sys
import time
import zipfile
import io

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(HERE),str(HERE/'runtime')]
import acm
import baseline
from baseline import REL,sha
import bundle
import check_board
import decoder
import desktop_evidence as desktop
import device_health
import field_check as field
import field_repair as repair
import hardware_trial as trial
import observe_ov
import pipeline
import registration
import recovery
import sensor_report
import shutdown_observer
from profile_dtb import need
import staging

PINS={
    'replay':('bb852b3c0da34926efabfb12ca89a4fda3bd9f1dd8231c1346adbd144c74eb33',
              'f857c71c5e77cd93b60aa8c8194dd6081440863eb645e81267b31a0932f440a2'),
    'install':('c3f881919a1b27cd73795a4910b9cc0e94b663160db8ad837b554a932beb0935',
               '2c5df0e597462229b5fec88f53ba5bb04502de8fd47b5928b68e7bca87cae798'),
}
LIBS={'host.so':'c0396bdf14f2089a2d214412f8f214420dc59d5e592ca89068c4282f2a1832dd',
      'mock.so':'5c9641121f9594e8f5d3ab68e5c7a9d84facd185a78642b2d86c82c018850760'}
STANDBY=('panel','power-check','power-dry')
ACTIONS=('check','replay','rx','prepare','withdraw','rehearse','status','confirm','review','correct',
         'continue-review','observe-off','sensor-report','diagnose','offline-status','listen-only',
         'listen-boot','history','fault-log','blocked','orderly','recover-passive','standby-span',
         'resume-viewer','field-prepare','field-start','field-audit','bands-test','bands-start',*STANDBY,*field.VIEWS)
SHARED=(*bundle.COMMON,'events.so','samples.gz','device_health.py')


def package(kind):
    digest,release=PINS[kind]
    for path in sorted((ROOT/'build').glob('delivery-*/'+kind+'.zip')):
        if (not path.is_file() or path.resolve()!=path or path.stat().st_size>5000000 or
                path.stat().st_uid!=os.getuid() or path.stat().st_mode&0o077):
            continue
        data=path.read_bytes()
        if sha(data)!=digest:
            continue
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            need(sha(z.read('manifest.json'))==release,'package receipt')
            info=json.loads(z.read('manifest.json'))
            need(info['kind']==kind and not z.testzip(),'selected package')
            for name in (*bundle.COMMON,*(['trial.py'] if kind=='replay' else bundle.PERSIST)):
                need(z.read(name)==(bundle.RUNTIME/name).read_bytes(),'rebuild required '+name)
            need(z.read('device_health.py')==(HERE/'device_health.py').read_bytes(),
                 'update device health')
        return data,digest,release
    raise ValueError('no pinned '+kind+' package')


def preflight(out):
    for name,digest in LIBS.items():
        baseline.check_file(ROOT/'build/exercises'/name,digest)
    p=subprocess.run(['python3','-IB','tests/test_gpu.py'],cwd=ROOT,capture_output=True,timeout=25)
    acm.save(out,'socket.out',p.stdout)
    acm.save(out,'socket.err',p.stderr)
    need(p.returncode==0 and not p.stderr and
         b'OPENCL_ABI_MOCK_PASS transport=socketpair' in p.stdout and
         decoder.CALIBRATION.encode() in p.stdout and b'OPENCL_ABI_FAULTS_PASS cases=6' in p.stdout,
         'socket preflight')
    print(p.stdout.decode().strip(),flush=True)


def options(required=True,*,network=False):
    ps=observe_ov.local_script()
    cfg,com,viewer,terminals=subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive',
                                     '-Command',ps],text=True,timeout=18).splitlines()
    need(cfg.endswith(r'\E850Remote\ssh_config') and (com=='ACM=1' or network and com=='ACM=0') and
         (viewer=='VIEWERS=1' or (not required and viewer=='VIEWERS=0')) and
         terminals=='TERMINALS=0' and (network or Path('/dev/ttyUSB0').is_char_device()),
         'PC console/viewer state')
    print('PC',com,viewer,terminals,flush=True)
    return ['ssh.exe','-F',cfg,'-T','-o','ConnectTimeout=8','-o','BatchMode=yes',
            '-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850']


def user_code(body,boot='',**kwargs):
    return (staging.values(KERNEL=REL,CMDLINE=device_health.OV_ARGS,BOOT=boot,
                           PROTECT=device_health.PROTECTION,**kwargs)+staging.USER+body).encode('ascii')


def remote(code):
    compile(code,'ssh-target','exec')
    cmd=("import base64;exec(compile(base64.b64decode('"+base64.b64encode(code).decode()+
         "'),'ssh-target','exec'))")
    line='python3 -IB -c '+shlex.quote(cmd)
    need(len(line)<14000,'Windows SSH command length')
    return line


def ssh(cfg,out,stem,code,body=None):
    cmd='python3 -IB -' if body is None else remote(code)
    compile(code,stem,'exec')
    acm.save(out,stem+'.py',code)
    p=subprocess.run([*cfg,cmd],input=code if body is None else body,capture_output=True,timeout=70)
    acm.save(out,stem+'.out',p.stdout)
    acm.save(out,stem+'.err',p.stderr)
    need(not p.returncode and not p.stderr,'SSH '+stem+' receipt')
    return p.stdout


def current(cfg,out,ov):
    code=(('RELEASE='+repr(REL)+'\n'+observe_ov.TARGET).encode() if ov else user_code(staging.STATUS))
    row=json.loads(ssh(cfg,out,'identity',code))
    need(re.fullmatch('[0-9a-f]{64}',row['boot']),'boot digest')
    if ov:
        check_board.snapshot(out/'identity.out')
    else:
        print('BOOT',row['boot'][:8],row['uptime'],row['modules'],row['active'],flush=True)
    return row


def receipt(action,boot=None,release=None):
    candidates=sorted((ROOT/'evidence-private').glob('run-'+action+'-*/success.json'),
                      key=lambda p:p.stat().st_mtime_ns,reverse=True)
    for path in candidates:
        need(path.resolve()==path and path.stat().st_uid==os.getuid() and not path.stat().st_mode&0o077,
             'local evidence')
        data=json.loads(path.read_bytes())
        if ((boot is None or data['boot']==boot) and (release is None or data['release']==release)
                and data['action']==action and data['ok']):
            return data
    raise ValueError('no matching '+action+' receipt')


def server(mode,token,raw,digest,release,previous):
    args=staging.values(MODE=mode,TOKEN=token,SIZE=len(raw),SHA=digest,RELEASE=release,
                        PREVIOUS=previous['token'],PROOF=previous['proof'],SHARED=SHARED)
    return trial.telemetry()+args+staging.UNPACK+staging.DEPLOY


def evidence(row):
    protection=row['protection']
    kernel=protection['kernel']
    need(protection['profile']=='OV' and protection['max_gap_ms']<800 and protection['samples']>0
         and max(protection['peak'].values())<76000 and not kernel['dma'] and not kernel['cis']
         and not kernel['power'] and not kernel['binding'],'guard result')
    if row['mode']=='replay':
        screen=row['screen']
        need(all(row['samples'][k]==v for k,v in pipeline.REPLAY_TOTALS.items())
             and row['windows']==screen['shown']==192 and row['inferences']==56
             and len(set(screen['proofs']))==8 and screen['benchmark']['sha256']==decoder.CALIBRATION
             and screen['renderer']['compared']==18 and screen['renderer']['gpu']>=18
             and screen['benchmark']['kernel_ns']>0 and row['gpu']['type']==4,
             'CPU, GPU, X11 or packet evidence')


def transfer(mode,cfg,out,boot,check):
    kind='replay' if mode=='replay' else 'install'
    data,digest,release=package(kind)
    token=secrets.token_hex(8)
    previous=dict(token='0'*16,proof='a'*64)
    if mode=='prepare' and not check:
        previous=receipt('replay',boot,PINS['replay'][1])
        receipt('rx',boot)
    send=user_code(staging.SEND,boot,TOKEN=token,SIZE=len(data),SHA=digest)
    body=server(mode,token,data,digest,release,previous)
    if check:
        remote(send)
        remote(user_code(staging.FETCH,boot,TOKEN=token,SHA=digest))
        acm.console(body,boot,'dvs-'+mode,check=True,timeout=120)
        return
    print('SEND',kind,len(data),digest,flush=True)
    acm.save(out,'transfer.json',(json.dumps(dict(mode=mode,sha256=digest,release=release,
                                                 token=token,boot=boot))+'\n').encode())
    need(ssh(cfg,out,'send',send,base64.b64encode(data)).strip()==digest.encode(),'tmpfs transfer')
    result=acm.console(body,boot,'dvs-'+mode,check=False,timeout=120)
    acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
    print({k:v for k,v in result.items() if k not in ('tail','last','boot','screen','token')},flush=True)
    need(result['ok'] and result['rc']==0 and result['mode']==mode and result['token']==token
         and result['release']==release,'review '+mode+' result')
    evidence(result)
    if mode=='replay':
        screen=result['screen']
        print('DISPLAY',screen['benchmark'],screen['renderer'],screen['image'],flush=True)
        capture=user_code(staging.FETCH,boot,TOKEN=token,SHA=screen['image'])
        image=base64.b64decode(ssh(cfg,out,'frame',capture),validate=True)
        need(sha(image)==screen['image'] and image.startswith(b'\x89PNG\r\n\x1a\n') and
             len(image)<=1200000,'X11 image')
        acm.save(out,'simulated.png',image)
    return result


def viewer_files():
    paths=(HERE/'device_health.py',HERE/'runtime/gpu.py',HERE/'runtime/panel.py')
    return {p.name:sha(p.read_bytes()) for p in paths}


def panel_code(boot):
    return user_code(desktop.PANEL,boot,CODES=viewer_files(),ICON=desktop.ICON)


def field_code(boot,previous,stage):
    import capture
    data,_,_=package('install')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        notes=json.loads(z.read('policy.json'))['notes']
    names={'video'+str(k):v for k,v in capture.NAMES.items()}
    return user_code(field.program(stage),boot,PREVIOUS=previous,STAGE=stage,NOTES=notes,
                     NAMES=names,CODES=viewer_files(),ICON=desktop.ICON)


def observe(action,board,release,cfg,out):
    boot=board['boot']
    span=action=='standby-span'
    stage=0 if span else field.VIEWS[action]
    previous=receipt('confirm',release=release)
    if stage and previous['boot']==repair.BOOT:
        receipt('bands-start',repair.BOOT,release)
        previous=dict(previous,boot=recovery.FAULT_BOOT)
    need(previous['phase']=='READY' and (boot==previous['boot'])==(stage==0) and
         all(v=='active' for k,v in board['active'].items() if k!='serial-getty@ttyGS0') and
         set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'},
         'check the new boot, services and sensor selection')
    if span:
        reference=ROOT/'evidence-private/run-view-ready-vxc30yy_/view.out'
        earlier=json.loads(baseline.check_file(reference,
            'b377a597978d39cb38aab37b24b46031bcd09880761b7a0d8ac02c94fc518100'))
        field.accepted(earlier,0,boot,boot)
        info=diagnose(board,cfg,out)
        need(info['unit']['ActiveState']=='active' and info['unit']['SubState']=='running' and
             info['unit']['Result']=='success' and info['cis']=='0 0 0000 0' and
             info['rail']['state']=='disabled','standby service or sensor')
    code=field_code(boot,previous['boot'],stage)
    data=json.loads(ssh(cfg,out,'view',code))
    summary=(field.continuity(earlier,data,info,boot) if span else
             field.accepted(data,stage,boot,previous['boot']))
    print('SSH_OBSERVED',summary,flush=True)
    return dict(boot=boot,ok=True,release=release,summary=summary)


def diagnose(board,cfg,out):
    code=user_code(field.readers()+field.DIAGNOSTIC,board['boot'])
    data=json.loads(ssh(cfg,out,'diagnostic',code))
    summary=field.diagnostic(data,board)
    print('DIAGNOSTIC_ONLY',summary,flush=True)
    return data


def read_report(board,release,out):
    boot=board['boot']
    prior=receipt('confirm',release=release)
    field_run=prior['boot']==repair.BOOT
    previous=prior['boot']
    if field_run:
        receipt('bands-start',repair.BOOT,release)
        previous=recovery.FAULT_BOOT
    need(boot!=previous and prior['phase']=='READY' and
         all(v=='active' for v in board['active'].values()) and
         set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'},
         'no new sensor acquisition')
    package_bytes,_,_=package('install')
    with zipfile.ZipFile(io.BytesIO(package_bytes)) as z:
        dtb=sha(z.read('ports.dtb'))
    row=sensor_report.probe(boot,previous,release,False)
    if not row['ok']:
        print('SENSOR_REPORT_STOP',row.get('phase'),row.get('error'),flush=True)
    need(prior['generation']==(32 if field_run else 11 if prior['boot']==recovery.CURRENT else 6),'standby origin')
    raw,summary=sensor_report.verify(row,boot,previous,release,dtb,
                                     ready_generation=prior['generation'])
    acm.save(out,'status.json',raw)
    print('SENSOR_REPORT',summary,flush=True)
    return dict(boot=boot,ok=True,release=release,summary=summary,sha256=sha(raw))


def standby(action,board,release,cfg,out):
    boot=board['boot']
    confirm=receipt('confirm',boot,release)
    need(action in STANDBY and confirm['phase']=='READY' and
         confirm['generation']==(11 if boot==recovery.CURRENT else 6) and
         all(v=='active' for v in board['active'].values()) and
         set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'},'unverified standby')
    if action=='panel':
        data=ssh(cfg,out,'panel',panel_code(boot))
        result=dict(boot=boot,ok=True,phase='READY',image=desktop.save_panel(out,data))
    else:
        result=desktop.probe(boot,release,action,False)
    acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
    print({k:v for k,v in result.items() if k!='boot'},flush=True)
    need(result['ok'] and result['phase']=='READY' and
         (action=='panel' or result['generation']==confirm['generation']),'standby diagnostic')
    result['release']=release
    return result


OFFLINE=r'''
def inspect(result):
    result['temperatures']=hardware(EXPECTED_BOOT,OV_ARGS)
    state(EXPECTED_BOOT)
    csi()
    result['cis']=cis()
    result['uptime']=int(float(read('/proc/uptime').split()[0]))
    idle(rail_path())
    result['rail']='disabled'
    units=('e850-dvs','e850-wifi','e850-tailscaled','e850-access','e850-xfce@e850',
           'e850-desktop@e850','e850-poweroff.socket','e850-platform')
    for unit in units:
        result[unit]=command('systemctl','show',unit,'-p','ActiveState','--value')
    for name in ('wlan0','tailscale0'):
        net=Path('/sys/class/net')/name
        if net.exists():
            result[name]=[read(net/'operstate'),read(net/'flags')]
            if int(result[name][1],16)&1:
                result[name].append(read(net/'carrier'))
    result['routes']=[r.split()[0] for r in read('/proc/net/route').splitlines()[1:]
                      if r.split()[1]=='00000000']
    result['listeners']=sorted({int(r.split()[1].split(':')[1],16)
        for n in ('tcp','tcp6') for r in read('/proc/net/'+n).splitlines()[1:]
        if r.split()[3]=='0A' and int(r.split()[1].split(':')[1],16) in (2222,5900,5901)})
    store=Path('/var/lib/e850-dvs/selection.json')
    selection=json.loads(store.read_bytes())
    result['phase']=selection['phase']
    result['generation']=selection['generation']
    failure=Path('/run/e850-dvs/failure.json')
    if failure.is_file():
        result['failure']=failure.read_text()[:500]
    state(EXPECTED_BOOT)
    need(selection==dict(boot=EXPECTED_BOOT,phase='READY',generation=6,release=RELEASE)
         and result['cis']==0 and not failure.exists(),'standby lost')
    trusted_application().selector.check_heartbeat(selection)
    state(EXPECTED_BOOT)
    csi()


run_checked(inspect,EXPECTED_BOOT)
'''


def offline(boot,release,check):
    code=trial.telemetry()+staging.values(RELEASE=release)+trial.TRUST+OFFLINE
    return acm.console(code,boot,'dvs-offline',check=check,timeout=30)


FAULT_LOG=r'''
import subprocess,re
need(os.getuid()==1000 and os.uname().release==KERNEL and read('/proc/1/comm')=='systemd','host')
boot=digest(read('/proc/sys/kernel/random/boot_id').encode())
need(boot!=PRIOR,'rehearsal boot')
result={'boot':boot,'uptime':read('/proc/uptime').split()[0],
        'errors':read('/sys/fs/ext4/mmcblk0p24/errors_count'),
        'ro':read('/sys/block/mmcblk0boot1/force_ro'),
        'taint':read('/proc/sys/kernel/tainted'),'args':digest(read('/proc/cmdline').encode()),
        'thermal':{read(z/'type'):[read(z/'temp'),read(z/'mode')]
                   for z in Path('/sys/class/thermal').glob('thermal_zone*')},
        'missing':[n for n in PROTECT if not Path('/sys/module',n).is_dir()],
        'modules':[n for n in ('fimc_is','is_cis_ov5647','is_cis_s5krc1s','e850_dvs_ports')
                   if Path('/sys/module',n).is_dir()]}
for p in ('is_cis_s5krc1s/parameters/dvs_status','fimc_is/parameters/e850_csi_crc_count'):
    path=Path('/sys/module')/p
    if path.is_file(): result[path.name]=read(path)
for p in Path('/sys/class/regulator').glob('regulator.*'):
    if read(p/'name')=='vdd_ldo32':
        result['sensor']=[read(p/'state'),read(p/'num_users')]
print(json.dumps(result),flush=True)
need(all(5000<=int(t)<76000 and int(t)!=10000 for t,m in result['thermal'].values()),'TMU stop')
for unit in ('e850-dvs','e850-platform','e850-access','e850-xfce@e850','e850-desktop@e850',
             'e850-wifi','e850-debug-kinfo','e850-poweroff.socket'):
    state=subprocess.check_output(['systemctl','show',unit,'-p','ActiveState,SubState,Result,ExecMainStatus'],
                                  text=True,timeout=5)
    print(json.dumps([unit,state.splitlines()]),flush=True)
for args in (['dmesg','--color=never'],['journalctl','-b','-u','e850-dvs','-u','e850-platform',
          '-u','e850-desktop@e850','--no-pager','-n','60','-o','cat']):
    p=subprocess.run(args,capture_output=True,timeout=7)
    print(json.dumps([args[0],p.returncode,p.stderr[:600].decode(errors='replace'),
                      p.stdout[-2097152:].decode(errors='replace')]),flush=True)
need(digest(read('/proc/sys/kernel/random/boot_id').encode())==boot,'boot changed')
'''

HISTORY=r'''
need(identity()==BOOT and BOOT!=PRIOR,'new boot required')
with open('/proc/last_kmsg','rb') as src:
    payload=src.read(2097153)
need(len(payload)==2097152 and identity()==BOOT,'DSS length or identity')
sys.stdout.buffer.write(digest(payload).encode()+b'\n'+payload)
'''


def checkall():
    boot='1'*64
    previous={'token':'0'*16,'proof':'0'*64}
    release=PINS['install'][1]
    repair.execute(None,None,None,None,package,receipt,ssh,user_code,remote,True)
    repair.audit(boot,release,True)
    for mode in ('bands-test','bands-start'):
        repair.queue_step(mode,None,package,receipt,True,user_code,ssh,remote)
    offline(boot,release,True)
    recovery.probe(release,True)
    recovery.blocked(True)
    recovery.orderly(None,release,True)
    for mode in ('replay','prepare','withdraw'):
        transfer(mode,None,None,boot,True)
    trial.receiver_test(None,boot,True)
    trial.rehearse(None,boot,release,previous,True)
    for mode in (True,False):
        trial.postboot('2'*64,boot,release,decoder.CALIBRATION,mode,True)
    for action in STANDBY:
        if action=='panel':
            compile(panel_code(boot),'ssh-panel','exec')
        else:
            desktop.probe(boot,release,action,True)
    compile(user_code(staging.STATUS),'ssh-status','exec')
    compile(user_code(field.readers()+field.DIAGNOSTIC,boot),'ssh-diagnostic','exec')
    for stage in field.VIEWS.values():
        compile(field_code(boot,boot if stage==0 else '2'*64,stage),'ssh-display','exec')
    sensor_report.probe('2'*64,boot,release,True)
    print('STATIC_ONLY no device or shell invocation on target')


def resume_viewer(out):
    # Use the enrolled user's existing launcher, with its own singleton and host-key checks.
    ps='\n'.join(observe_ov.local_script().splitlines()[:6])+r'''
$target=Join-Path $d "Open-E850-Auto.ps1"
if((Get-Item $target).Attributes -band [IO.FileAttributes]::ReparsePoint){throw "path"}
if((Get-FileHash $target).Hash -ne "5bbf2897a9e4420625ffacde8d850c9e5fd141ed175be22af3cdf8849ac26d10"){throw "auto"}
function Get-E850ViewerCount {
    return @(Get-Process -Name vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
}
if((Get-E850ViewerCount) -ne 0){throw "viewer already active"}
$lock=[IO.File]::Open((Join-Path $d "auto.lock"),"Open","Read","None")
$lock.Dispose()
$exe=Join-Path $env:WINDIR "System32\WindowsPowerShell\v1.0\powershell.exe"
$launchArgs='-NoLogo -NoProfile -NonInteractive -File "'+$target+'" -AutoConnect'
$job=Start-Process -FilePath $exe -ArgumentList $launchArgs -WindowStyle Minimized -WorkingDirectory $d -PassThru
for($i=0;$i -lt 52;$i++){
    if($job.WaitForExit(1000)){throw "launcher exited"}
    if((Get-E850ViewerCount) -eq 1){ "VIEWER_RUNNING"; exit 0 }
}
throw "no viewer"
'''
    acm.save(out,'resume.ps1',ps.encode())
    result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],
                          capture_output=True,timeout=65)
    acm.save(out,'out',result.stdout)
    acm.save(out,'err',result.stderr)
    need(result.returncode==0 and result.stdout.strip()==b'VIEWER_RUNNING','PC viewer unavailable')
    print('PC_VIEWER_RUNNING')


def run(action,out):
    if action=='resume-viewer':
        options(False)
        resume_viewer(out)
        return
    if action=='orderly':
        options(False)
        recovery.orderly(out,PINS['install'][1],False)
        return
    if action=='blocked':
        options(False)
        record=recovery.blocked(False)
        print('DIAGNOSTIC_ONLY',{k:v for k,v in record.items() if k not in
              ('boot','tail','selector','journal','threads')},flush=True)
        need(record['ok'],'inspect diagnostic result')
        return
    if action=='fault-log':
        cfg=options(False,network=True)
        before=receipt('confirm',recovery.CURRENT,repair.OLD)
        receipt('observe-off',before['boot'],before['release'])
        rows=ssh(cfg,out,'fault',user_code(FAULT_LOG,PRIOR=before['boot'])).splitlines()
        print('DIAGNOSTIC_ONLY',json.loads(rows[0]))
        for row in rows[1:9]:
            print(json.loads(row))
        return
    if action in ('listen-only','listen-boot'):
        options(False,network=True)
        with (out.parent/'board.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with trial.receive(out) as data:
                print('PASSIVE_RX_ONLY',flush=True)
                if action=='listen-only':
                    time.sleep(10)
                else:
                    end=time.monotonic()+170
                    seen=False
                    while time.monotonic()<end:
                        if not seen and b'U-Boot 2026.01-dirty' in data:
                            seen=True
                            end=time.monotonic()+56
                            print('BOOT_OBSERVED',flush=True)
                        time.sleep(.25)
        if action=='listen-boot':
            trial.uart_proof(bytes(data))
            print('BOOT_UART_VERIFIED',flush=True)
            return
        print('DIAGNOSTIC_ONLY',len(data),'bad',bool(shutdown_observer.BAD.search(data)),
              'down',bool(shutdown_observer.MARKERS[-1].search(data)),flush=True)
        return
    if action=='offline-status':
        options(False)
        release=PINS['install'][1]
        prior=receipt('confirm',release=release)
        need(prior['phase']=='READY' and prior['generation']==6,'expected standby receipt')
        result=offline(prior['boot'],release,False)
        acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
        print({k:v for k,v in result.items() if k not in ('boot','failure')},flush=True)
        need(result['ok'],'standby lost, inspect private record')
        return
    if action=='replay':
        preflight(out)
    ov=action in ('replay','prepare','withdraw','rx','rehearse')
    cfg=options(action not in ('status','diagnose','history','field-audit'),
                network=action in (*field.VIEWS,'diagnose','standby-span'))
    board=current(cfg,out,ov)
    if action=='history':
        prior=receipt('confirm',recovery.CURRENT,repair.OLD)['boot']
        need(board['boot']!=prior and not board['modules'],'expected camera hold')
        record=ssh(cfg,out,'previous',user_code(HISTORY,board['boot'],PRIOR=prior))
        digest,raw=record.split(b'\n',1)
        need(len(raw)==2097152 and sha(raw).encode()==digest,'history receipt')
        acm.save(out,'last.kmsg',raw)
        print('DSS_READ_ONLY',sha(raw),len(raw),flush=True)
        return
    if action=='diagnose':
        diagnose(board,cfg,out)
        return  # Never publish a success receipt or change the state on a diagnostic read.
    boot=board['boot']
    release=PINS['install'][1]
    result=dict(boot=boot,ok=True,release=release)
    if action=='field-audit':
        result=repair.audit(boot,release,False)
        print({k:v for k,v in result.items() if k not in ('files','boot','selection')},flush=True)
        need(result['ok'],'stopped-state audit incomplete')
        return
    if action in ('bands-test','bands-start'):
        result=repair.queue_step(action,board,package,receipt,False,user_code,ssh,remote,cfg,out)
        acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
        print(result,flush=True)
        need(result['ok'] and result['release']==release and (result['phase'],result['generation'])==
             (('TESTED',31) if action=='bands-test' else ('LIVE',34)),'inspect field receipt')
    elif action in ('field-prepare','field-start'):
        result=repair.execute(action,board,cfg,out,package,receipt,ssh,user_code,remote)
    elif action=='recover-passive':
        recovery.evidence(board,receipt('confirm',recovery.PREVIOUS,release),
                          receipt('status',boot),release)
        result=recovery.probe(release,False)
        acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
        print(result,flush=True)
        need(result['ok'] and result['phase']=='TESTED','passive recovery incomplete')
        result['release']=release
    elif action=='observe-off':
        for source in ('confirm','power-check','power-dry','view-ready'):
            receipt(source,boot,release)
        need(all(v=='active' for v in board['active'].values()) and
             set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'},'expected standby')
        result['shutdown']=shutdown_observer.listen(out,board['uptime'])
        print('ORDERLY_SHUTDOWN_OBSERVED',result['shutdown'],flush=True)
    elif action=='sensor-report':
        result=read_report(board,release,out)
    elif action in field.VIEWS or action=='standby-span':
        result=observe(action,board,release,cfg,out)
    elif action in STANDBY:
        result=standby(action,board,release,cfg,out)
    elif action in ('replay','prepare','withdraw'):
        result=transfer(action,cfg,out,boot,False)
    elif action=='rx':
        trial.receiver_test(out,boot,False)
    elif action=='rehearse':
        receipt('rx',boot)
        previous=receipt('prepare',boot,release)
        trial.rehearse(out,boot,release,previous,False)
    elif action=='review':
        original=receipt('rehearse',release=registration.INITIAL)['boot']
        result=registration.review(boot,original,False)
        result['release']=registration.INITIAL
        acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
        print({k:v for k,v in result.items() if k not in ('boot','files')})
        need(result['ok'],'registration review incomplete')
    elif action in ('correct','continue-review'):
        original=receipt('rehearse',release=registration.INITIAL)['boot']
        review=receipt('review',boot,registration.INITIAL)
        data,_,updated=package('install')
        if action=='correct':
            result=registration.correct(boot,original,review,data,updated,False)
        else:
            result=registration.activate(boot,original,review,updated,False)
        acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
        print({k:v for k,v in result.items() if k!='boot'})
        need(result['ok'] and result['release']==release,'review correction result')
    else:
        confirm=action=='confirm'
        original=''
        corrected=False
        recovered=confirm and boot==recovery.CURRENT
        fitted=confirm and boot==repair.BOOT
        if fitted:
            record=receipt('bands-test',boot,release)
            need(record['phase']=='TESTED' and record['generation']==31,'fresh field trial required')
            original=recovery.FAULT_BOOT
        elif recovered:
            replay=receipt('recover-passive',boot,release)
            need(replay['phase']=='TESTED' and replay['generation']==10,'fresh trial needed')
            original=recovery.PREVIOUS
        elif confirm:
            try:
                original=receipt('rehearse',release=release)['boot']
            except ValueError:
                change=receipt('continue-review',boot,release)
                need(change['prior']==registration.INITIAL,'repair origin')
                original=receipt('rehearse',release=change['prior'])['boot']
                corrected=True
        if confirm:
            need(boot!=original and all(v=='active' for v in board['active'].values()) and
                 set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'},
                 'unexpected postboot profile')
        result=trial.postboot(boot,original,release,decoder.CALIBRATION,confirm,False,corrected,recovered,fitted,retained=fitted)
        if confirm:
            result['release']=release
        acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
        print({k:v for k,v in result.items() if k not in ('boot','journal','last')},flush=True)
        need(result['ok'] and (not confirm or result['phase']=='READY'),'review postboot results')
    result.update(action=action,at_ns=time.time_ns())
    acm.save(out,'success.json',(json.dumps(result,sort_keys=True)+'\n').encode())
    print('DVS_STEP_PASS',action,boot[:8],out.name,flush=True)


def main():
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and Path.cwd()==ROOT and
         len(sys.argv)==2 and sys.argv[1] in ('--'+s for s in ACTIONS),'use --'+'|--'.join(ACTIONS))
    action=sys.argv[1][2:]
    if action=='check':
        checkall()
        return
    def git(*a):
        return subprocess.check_output(['git','--no-optional-locks',*a],timeout=8,text=True).strip()
    need(git('remote','get-url','origin')=='https://github.com/khi103/e85096-linux-dvs-bringup.git'
         and git('branch','--show-current')=='main' and git('rev-parse','HEAD')==git('rev-parse','origin/main')
         and not git('status','--porcelain','--','tools','tests'),'unpublished controller')
    out=acm.evidence('run-'+action)
    print('PRIVATE',out.name,'HEAD',git('rev-parse','HEAD'),flush=True)
    acm.save(out,'revision',git('rev-parse','HEAD').encode())
    with (out.parent/'operation.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run(action,out)


if __name__=='__main__':
    main()
