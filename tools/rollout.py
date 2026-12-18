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
import dc_check
import desktop_evidence as desktop
import device_health
import digit_update
import field_check as field
import field_repair as repair
import hardware_trial as trial
import hold_review
import irq_review
import gpu_recovery as grepair
import observe_ov
import pipeline
import registration
import recovery
import sensor_report
import shutdown_observer
from profile_dtb import need
import staging

PINS={
    'replay':('6ca4c6c8c9d2a83f916eb2fcdc2f78fe448047671c75a9fba08ca627cfb68983',
              '5aebf1eb1ca3cb90d5faaf4dbf223376b995a92a0376e83556645f619ff57e3a'),
    'install':('ef7b6d5d4e5eb81de37640130f39f4a49bdfac02d97851bba0ba32bad1342ed7',
              'd8880f1ab2d03e32020088fda110d9c5a792299ba98a761b38abeb43b76b6c03'),
}
LIBS={'host.so':'c54ee502d0d0b26d644a1987d5ebe4b321f6c8cb89406fe4c1c0539fc4ab26bf',
      'mock.so':'5c9641121f9594e8f5d3ab68e5c7a9d84facd185a78642b2d86c82c018850760'}
STANDBY=('panel','power-check','power-dry')
ICON_ACTIONS=('icon-status','icon-on','icon-off','icon-preview','icon-click-off','icon-click-on','icon-sample')
ACTIONS=('check','replay','rx','prepare','withdraw','rehearse','status','confirm','review','correct','hold-review',
         'repair-stream','dc-preflight','dc-live','dc-session','wifi-reference','dc-power','digit-ready','digit-install','digit-status','digit-panel',
         'digit-correct','digit-heat','digit-cool','j1-link','j1-vpn','irq-review','irq-restore','hold-prepare',*ICON_ACTIONS,
         'continue-review','gpu-inspect','gpu-repair','wifi-off','wifi-trial','observe-off','sensor-report','diagnose','offline-status','listen-only',
         'listen-boot','listen-session','history','fault-log','blocked','orderly','recover-passive','standby-span',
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
        baseline.check_file(ROOT/'build/digits'/name,digest)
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


ICON_CHECK=r'''
import time,subprocess
need(identity()==BOOT,'desktop identity')
path=root/'panel.py'
def read_state():
    answer=panel.control('status').split()
    need(len(answer)==2 and answer[1].isdigit(),'control response')
    return answer[0],int(answer[1])
phase,generation=read_state()
proof={}
if ACTION=='preview':
    import tkinter as tk
    from types import SimpleNamespace
    need(phase in ('LIVE','STOPPED'),'camera transition')
    window=tk.Tk()
    window.withdraw()
    try:
        packets=[]
        v=panel.View.__new__(panel.View)
        v.window=window
        v.sock=SimpleNamespace(sendall=packets.append)
        v.canvas=tk.Canvas(window,width=panel.WIDTH,height=panel.HEIGHT)
        v.picture=tk.PhotoImage(width=panel.W,height=panel.H)
        v.magnified=tk.PhotoImage(width=panel.W,height=panel.H)
        v.image=v.canvas.create_image(panel.X,panel.Y,anchor='nw',image=v.picture)
        v.items,v.buttons,v.choice,v.live,v.ended={},{},1,False,False
        v.layout()
        rgb=bytearray(bytes((9,21,34))*panel.W*panel.H)
        dots=[(120,90),(225,210),(359,269)]
        for i,(x,y) in enumerate(dots):
            offset=3*(y*panel.W+x)
            rgb[offset:offset+3]=bytes((249,109,90) if i==1 else (37,233,222))
        d=dict(mode='LIVE',hint='',link='fixture',buffers_s=0,fps=0,on=0,off=0,kept=100,label='',
               direction='right',zone=5,polarity='off',on_percent=40,
               hw=dict(load=[None]*8,khz=[546000]*2,gpu=None,gpu_khz=0,
                       temps=dict(LITTLE0=40000,LITTLE1=40000,G3D=40000)),
               renderer=dict(backend='test',gpu=0,kernel_us=0,gpu_us=0))
        v.draw(d,bytes(rgb))
        need(v.canvas.itemcget(v.items['direction'],'text')=='Move   Right' and
             v.canvas.itemcget(v.zones[5],'fill')==panel.GOLD and
             v.canvas.bbox(v.items['direction'])[2]<370 and v.canvas.bbox(v.items['kept'])[0]>290 and
             v.canvas.itemcget(v.items['kept'],'text').startswith('OFF+'),'classification panel')
        for choice in (0,2,1):
            v.choose(choice)
            v.draw(d,bytes(rgb))
            need(not window.winfo_ismapped() and v.canvas.itemcget(v.buttons[choice][0],'fill')==panel.CYAN,
                 'hidden canvas or selected mode')
            if choice==2:
                need(not v.zoom and all(v.picture.get(x,y)==(245,)*3 for x,y in dots)
                     and v.canvas.itemcget(v.image,'image')==str(v.picture),'full focus')
                v.toggle_zoom()
                v.draw(d,bytes(rgb))
                for x,y in dots:
                    for dx in range(2):
                        for dy in range(2):
                            need(v.magnified.get(2*(x-120)+dx,2*(y-90)+dy)==(245,)*3,'focus pixels')
                need(v.magnified.get(2,2)==(0,)*3 and v.magnified.width()==480 and
                     v.magnified.height()==360,'focus geometry')
            else:
                need(v.picture.get(225,210)==(249,109,90) and
                     v.picture.get(120,90)==(37,233,222),'color polarity')
                if choice==0:
                    need(v.canvas.itemcget(v.items['span'],'text').startswith('30 ms'),'raw interval')
        d['card']=dict(number=7,move='right',position=[80,60,35])
        v.draw(d,bytes(rgb))
        need(v.canvas.itemcget(v.items['action'],'text')=='7     \u2192  Right' and
             v.canvas.bbox(v.items['action'])[2]<panel.WIDTH and v.canvas.find_withtag('marker'),
             'digit display')
        v.toggle_task()
        v.draw(d,bytes(rgb))
        need(v.canvas.itemcget(v.items['task'],'text')=='MOTION CANDIDATE','motion toggle')
        need(packets==[b'0',b'2',b'1'] and (phase,generation)==read_state(),'mode protocol')
        proof=dict(synthetic=True,zoom_pixels=12,choices=3,full=True,raw_ms=30,tasks=2)
    finally:
        window.destroy()
if ACTION in ('on','off','click-on','click-off'):
    start=ACTION in ('on','click-on')
    need(phase==('STOPPED' if start else 'LIVE') and generation>=52,'wrong start state')
    expected=('LIVE',generation+2) if start else ('STOPPED',generation+1)
    click=ACTION.startswith('click-')
    command=['/usr/bin/python3','-IB',str(path),'--toggle' if click else '--'+ACTION]
    if click:
        panel.launcher()
        need([l[5:] for l in panel.ICON.decode().splitlines() if l.startswith('Exec=')]==
             [' '.join(command)],'desktop command')
    response=subprocess.check_output(command,timeout=6,text=True).strip()
    need(response==('' if click else 'STARTING' if start else 'STOPPING'),'desktop action rejected')
    deadline=time.monotonic()+24
    while True:
        time.sleep(.25)
        next_state=read_state()
        if next_state==expected:
            phase,generation=next_state
            break
        need(next_state in ((phase,generation),('STARTING',generation+1)) and
             time.monotonic()<deadline and identity()==BOOT,'desktop action incomplete')
if ACTION in ('click-off','sample'):
    row=json.loads(panel.control('counters'))
    need(row['boot']==BOOT and (row['phase'],row['generation'])==(phase,generation) and
         (phase,generation)==read_state(),'wrong counter session')
    proof['counters']=row
need(identity()==BOOT,'desktop changed')
print(json.dumps(dict(phase=phase,generation=generation,icon=digest(panel.ICON),**proof)))
'''


def icon_code(boot,action):
    need(action in ICON_ACTIONS,'icon action')
    return user_code(desktop.DISPLAY.split("x=C.CDLL(")[0]+ICON_CHECK,boot,CODES=viewer_files(),
                     ICON=desktop.ICON,ACTION=action.split('-',1)[1])


def isolated_panel(boot):
    # Load the exact candidate panel in memory as the desktop user. No service
    # control messages or event inputs and only one Tk interpreter.
    body=desktop.DISPLAY.split('import panel')[0]+r'''
import types,tkinter as tk,subprocess,time
def idle():
    need(identity()==BOOT and read('/sys/module/is_cis_s5krc1s/parameters/dvs_status')=='5 0 0000 0'
         and read('/sys/module/fimc_is/parameters/e850_csi_crc_count')=='0' and
         subprocess.check_output(['systemctl','show','e850-dvs.service','-p','ActiveState',
                                  '--value'],text=True,timeout=4).strip()=='failed','failed service only')
idle()
need(digest(PANEL)==HASH,'candidate panel')
panel=types.ModuleType('panel')
panel.__file__=str(root/'panel.py')
exec(compile(PANEL,'candidate-panel','exec'),panel.__dict__)
sent=[]
v=panel.View(tk,types.SimpleNamespace(sendall=sent.append))
try:
    c=v.canvas
    c.create_text(250,245,text='Display check    /    Sensor off',fill=panel.CYAN)
    rows=[]
    for i in range(10):
        v.window.update()
        panel.check_geometry(c)
        row=[c.winfo_width(),c.winfo_height(),c.winfo_rootx(),c.winfo_rooty(),
             c.winfo_screenwidth(),c.winfo_screenheight()]
        if not rows or rows[-1]!=row:
            rows.append(row)
        time.sleep(.05)
    need(not sent,'unexpected interaction')
finally:
    v.window.destroy()
idle()
print(json.dumps(dict(phase='FAILED',generation=73,geometry=rows,panel=HASH)))
'''
    codes=viewer_files()
    digest=codes['panel.py']
    codes['panel.py']='eff990a2f371fa9fcaf116503a7525ece8ad513ae1d859b90b8b8febf60987b3'
    return user_code(body,boot,CODES=codes,ICON=desktop.ICON,HASH=digest,
                     PANEL=(HERE/'runtime/panel.py').read_bytes())


def desktop_origin(boot,release):
    if release==hold_review.NEW:
        ready=receipt('confirm',hold_review.BOOT,release)
        need(ready['phase']=='READY' and ready['generation']==112,'power qualification')
        return hold_review.BOOT
    if release==hold_review.OLD:
        origin=receipt('irq-restore',irq_review.BOOT,release)
        need(origin.get('prior')==irq_review.OLD and origin['phase']=='STOPPED' and
             origin['generation']==95,'missing CSIS review')
        return digit_update.BOOT if boot==irq_review.BOOT else irq_review.BOOT
    if release==irq_review.OLD:
        origin=receipt('digit-cool',digit_update.BOOT,release)
        need(origin.get('prior')==digit_update.WINDOW and origin['phase']=='STOPPED' and
             origin['generation']==78,'missing digit update evidence')
        return recovery.COLD if boot==digit_update.BOOT else digit_update.BOOT
    if release!=grepair.PRIOR:
        origin=receipt('gpu-repair',recovery.COLD,release)
        need(origin.get('prior')==grepair.PRIOR and origin['phase']=='TESTED' and
             origin['generation']==63,'missing passive repair evidence')
        return recovery.COLD
    origin=receipt('repair-stream',repair.BOOT,release)
    need(origin.get('prior')==repair.ICON_RELEASE and origin['phase']=='STOPPED' and origin['generation']==52,
         'new boot and desktop deployment required')
    return recovery.FAULT_BOOT if boot==repair.BOOT else repair.BOOT


def observe(action,board,release,cfg,out):
    boot=board['boot']
    span=action=='standby-span'
    stage=0 if span else field.VIEWS[action]
    if stage:
        previous=desktop_origin(boot,release)
    else:
        ready=receipt('confirm',release=release)
        need(ready['phase']=='READY','standby state')
        previous=ready['boot']
    need((boot==previous)==(stage==0) and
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
    code=field_code(boot,previous,stage)
    data=json.loads(ssh(cfg,out,'view',code))
    summary=(field.continuity(earlier,data,info,boot) if span else
             field.accepted(data,stage,boot,previous))
    print('SSH_OBSERVED',summary,flush=True)
    return dict(boot=boot,ok=True,release=release,summary=summary)


def wireless(action,board,release,cfg,out):
    dc=action in ('dc-live','dc-session','wifi-reference','dc-power')
    boot=board['boot']
    desktop_origin(boot,release)
    wired=boot==dc_check.WIRED_BOOT and release==hold_review.NEW
    need((boot!=repair.BOOT and not wired)==dc and
         all(v=='active' for k,v in board['active'].items() if k!='serial-getty@ttyGS0') and
         set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'},'power-test profile')
    if action=='wifi-reference':
        pc=dc_check.host(out,True)
        code=user_code(dc_check.REFERENCE,boot,CODES=viewer_files(),ICON=desktop.ICON)
        data=json.loads(ssh(cfg,out,'wifi',code))
        counts=dc_check.wireless_counts(data,boot,release)
        print('WIFI_REFERENCE_ONLY',data['usb'],data['speed'],data['crc'],counts['phase'],
              counts['generation'],counts['buffers'],flush=True)
        need(data['usb'] in ('configured','suspended','not attached') and data['crc']=='0','USB or CRC')
        return dict(boot=boot,ok=True,release=release,generation=counts['generation'],pc=pc,
                    route=data['route'],usb=data['usb'],speed=data['speed'],crc=data['crc'],counts=counts)
    if action=='dc-session':
        pc=dc_check.host(out,True)
        code=user_code(dc_check.READ,boot,CODES=viewer_files(),ICON=desktop.ICON,DC=True)
        data=json.loads(ssh(cfg,out,'wifi',code))
        counts=dc_check.current_session(data,boot,release)
        print('WIRELESS_SESSION',counts['source'],counts['phase'],counts['generation'],
              counts['buffers'],counts['elapsed_us'],counts['peak'],flush=True)
        return dict(boot=boot,ok=True,release=release,generation=counts['generation'],pc=pc,
                    route=data['route'],usb=data['usb'],counts=counts)
    if action=='dc-power':
        before=receipt('wifi-reference',release=release)
        generation=dc_check.next_power(before,boot,release)
    elif dc:
        shutdown=receipt('observe-off',release=release)
        if shutdown['boot'] in (recovery.COLD,hold_review.BOOT):
            expected=112 if shutdown['boot']==hold_review.BOOT else 64
            need((expected==112)==(release==hold_review.NEW),'shutdown release')
            before=receipt('confirm',shutdown['boot'],release)
            need(before['phase']=='READY' and before['generation']==expected,'invalid passive generation')
            before['pc']=shutdown['pc']
        else:
            prior=shutdown['boot']
            need(prior==repair.BOOT or (prior==dc_check.WIRED_BOOT and release==hold_review.NEW),
                 'unknown shutdown origin')
            before=receipt('dc-preflight',prior,release)
            if prior==dc_check.WIRED_BOOT:
                generation=before['generation']
                dc_check.session(before['counts'],prior,release,generation,'STOPPED',
                                 dc_check.wired_source(generation))
        need(boot!=shutdown['boot'] and before['at_ns']<shutdown['at_ns'] and shutdown['shutdown']['markers']==7
             and before['generation']==shutdown['generation'],'orderly shutdown required')
        generation=before['generation']+3
    else:
        stopped=receipt('sensor-report',boot,release)
        need(stopped['summary']['state']=='STOPPED' and
             receipt('view-stopped',boot,release)['summary']['mode']=='IDLE_AFTER_STREAM',
             'normal stop required')
        generation=stopped['summary']['generation']
        if wired:
            need(stopped['summary']['source']==dc_check.wired_source(generation) and
                 stopped['summary']['crc']==0 and stopped['summary']['full_log_checked'] is True,
                 'wired session proof')
    pc=dc_check.host(out,dc)
    if dc:
        dc_check.reconnected(before['pc'],pc)
    code=user_code(dc_check.READ,boot,CODES=viewer_files(),ICON=desktop.ICON,DC=dc)
    def sample(stem):
        data=json.loads(ssh(cfg,out,stem,code))
        if action=='dc-power':
            dc_check.current_session(data,boot,release)
        return dc_check.validate(data,boot,release,generation,dc)
    counts=sample('wifi')
    if dc:
        view=observe('view-live',board,release,cfg,out)['summary']
        later=sample('wifi-end')
        if counts['buffers']==later['buffers']:
            time.sleep(3)
            later=sample('wifi-next')
        dc_check.progress(counts,later)
        counts=later
    else:
        for key in ('buffers','rows','on','off','windows','directions','polarities','zones'):
            need(counts[key]==stopped['summary'][key],'cable and network reports differ')
        view=None
    print('WIRELESS',dict(auto=pc['auto'],usb=pc['usb'],uart=pc['uart'],state=counts['phase'],
          source=counts['source'],buffers=counts['buffers'],peak=counts['peak'],directions=counts['directions'],
          polarities=counts['polarities'],compared=counts['compared']),flush=True)
    return dict(boot=boot,ok=True,release=release,generation=generation,pc=pc,counts=counts,view=view)


def diagnose(board,cfg,out):
    code=user_code(field.readers()+field.DIAGNOSTIC,board['boot'])
    data=json.loads(ssh(cfg,out,'diagnostic',code))
    summary=field.diagnostic(data,board)
    print('DIAGNOSTIC_ONLY',summary,flush=True)
    return data


def read_report(board,release,out):
    boot=board['boot']
    previous=desktop_origin(boot,release)
    need(boot!=previous and
         all(v=='active' for v in board['active'].values()) and
         set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'},
         'no new sensor acquisition')
    package_bytes,_,_=package('install')
    with zipfile.ZipFile(io.BytesIO(package_bytes)) as z:
        dtb=sha(z.read('ports.dtb'))
    row=sensor_report.probe(boot,previous,release,False)
    if not row['ok']:
        print('SENSOR_REPORT_STOP',row.get('phase'),row.get('error'),flush=True)
    raw,summary=sensor_report.verify(row,boot,previous,release,dtb,ready_generation=52)
    if boot==repair.BOOT:
        need(summary['source']=='icon' and
             (summary['generation']-54)%3==int(summary['state']=='STOPPED'),'desktop sequence')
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


LINK_STATUS=r'''
def link_status(result):
    result['temp']=thermal()
    result['taint']=read('/proc/sys/kernel/tainted')
    result['uptime']=int(float(read('/proc/uptime').split()[0]))
    hardware(EXPECTED_BOOT,OV_ARGS)
    state(EXPECTED_BOOT)
    need(actual('/opt/e850-dvs/manifest.json')==RELEASE,'installation')
    result['selection']=json.loads(read('/var/lib/e850-dvs/selection.json'))
    need(result['selection']['release']==RELEASE,'different selection')
    mods=sorted(n for n in CAMERA_MODULES if (MODULE/n).is_dir())
    result['modules']=mods
    if mods:
        need(set(mods)=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'},'camera modules')
        result['crc']=read(MODULE/'fimc_is/parameters/e850_csi_crc_count')
        result['cis']=read(CIS)
        csi()
        cis()
    supply=rail_path()
    result['rail']=[read(supply/f) for f in ('state','num_users')]
    result['unit']={}
    for u in ('e850-dvs','e850-platform','e850-wifi','e850-tailscaled','e850-access',
              'e850-xfce@e850','e850-desktop@e850','e850-poweroff.socket'):
        result['unit'][u]=command('systemctl','show',u,'-p','ActiveState,SubState,Result,ExecMainStatus',
                                  '--value').splitlines()
    for n in ('wlan0','tailscale0'):
        p=Path('/sys/class/net')/n
        if p.exists():
            result[n]=[read(p/'operstate'),read(p/'flags')]
            if int(result[n][1],16)&1:
                result[n].append(read(p/'carrier'))
    result['routes']=[r.split()[0] for r in read('/proc/net/route').splitlines()[1:]
                      if r.split()[1]=='00000000']
    result['ports']=sorted({int(r.split()[1].split(':')[1],16) for net in ('tcp','tcp6')
                    for r in read('/proc/net/'+net).splitlines()[1:]
                    if r.split()[3]=='0A' and int(r.split()[1].split(':')[1],16) in (2222,15990)})
    for name in ('failure','status'):
        p=Path('/run/e850-dvs')/(name+'.json')
        if p.is_file():
            row=json.loads(read(p))
            result[name]={k:str(row[k])[:110] for k in ('state','start','source','cooling','error','first')
                          if k in row}
    result['end']=state(EXPECTED_BOOT)
    if mods:
        csi()
        cis()
run_checked(link_status,EXPECTED_BOOT)
'''


def j1_link(release,check):
    if not check:
        options(False,network=True)
        desktop_origin(irq_review.BOOT,release)
    boot=acm.identify_dvs(release,check=check)
    if not check:
        print('J1_BOOT',boot[:8],flush=True)
    return acm.console(trial.telemetry()+staging.values(RELEASE=release)+LINK_STATUS,
                       '1'*64 if check else boot,'dvs-link-status',check=check,timeout=23,j1_only=True)


VPN_STATUS=r'''
def vpn_status(result):
    import ipaddress,time
    result['temp']=thermal()
    result['taint']=read('/proc/sys/kernel/tainted')
    hardware(EXPECTED_BOOT,OV_ARGS)
    state(EXPECTED_BOOT)
    csi()
    result['cis']=cis()
    need(actual('/opt/e850-dvs/manifest.json')==RELEASE,'application')
    selector=json.loads(read('/var/lib/e850-dvs/selection.json'))
    need(selector['boot']==EXPECTED_BOOT and selector['release']==RELEASE,'state')
    result['phase']=selector['phase']
    result['generation']=selector['generation']
    need(selector['phase'] in ('LIVE','STOPPED'),'check sensor status')
    rail(rail_path(),selector['phase']=='LIVE')
    status=json.loads(read('/run/e850-dvs/status.json'))
    result['stream']={k:status.get(k) for k in ('state','source','start','cooling')}
    result['stream'].update({k:status['stats']['counters'][k] for k in ('buffers','elapsed_us','on','off')})
    result['stream']['peak']=max(status['protection']['peak'].values())
    result['stream']['shown']=status['screen']['shown']
    result['stream']['compared']=status['screen']['renderer']['compared']
    result['ports']=sorted({int(r.split()[1].split(':')[1],16) for net in ('tcp','tcp6')
                    for r in read('/proc/net/'+net).splitlines()[1:]
                    if r.split()[3]=='0A' and int(r.split()[1].split(':')[1],16) in (2222,15990)})
    result['utc']=int(time.time())
    result['up']=int(time.monotonic())
    root=Path('/opt/e850-remote')
    ts=str(root/'tailscale')
    need(actual(ts)=='d260234fea46a964294aa893207d5b1ad8c38e04f5a025a70487ffc3ad53967b','client')
    local,peer=read(root/'access-pair').split()
    need(local!=peer and all(ipaddress.ip_address(x) in ipaddress.ip_network('100.64.0.0/10')
                             for x in (local,peer)),'enrolled pair')
    info=json.loads(command(ts,'status','--json'))
    result['backend']=info['BackendState']
    result['health']=[re.sub(r'[A-Za-z0-9_.-]+\.[A-Za-z0-9_.-]+','host',s)[:115]
                      for s in (info.get('Health') or [])[:3]]
    peers=[p for p in (info.get('Peer') or {}).values() if peer in p.get('TailscaleIPs',[])]
    result['pair']=len(peers)
    for k,item in [('self',info['Self']),('pc',peers[0] if peers else {})]:
        result[k]={v:item.get(v) for v in ('Online','Active','LastHandshake','TxBytes','RxBytes','Relay')}
    journal=command('journalctl','-b','-u','e850-tailscaled','-n','160','--no-pager','-o','cat')
    result['diagnostics']={s:journal.lower().count(s) for s in ('timeout','dns','x509','refused',
             'unreachable','error','connectivity','derp','tls','reset by peer','no route','rebind')}
    result['wlan']={k:read('/sys/class/net/wlan0/statistics/'+k)
                    for k in ('rx_packets','tx_packets','rx_errors','tx_errors','tx_dropped','rx_dropped')}
    state(EXPECTED_BOOT)
    csi()
    need(info['BackendState']=='Running' and local in info['TailscaleIPs'] and len(peers)==1 and
         peers[0]['UserID']==info['Self']['UserID'],'enrolled endpoint')
    p=subprocess.run([ts,'ping','--c=1','--timeout=4s','--until-direct=false',peer],
                     capture_output=True,timeout=7)
    result['reply']=[p.returncode,p.stdout.startswith(b'pong from '),b'DERP' in p.stdout,
                     b'timed out' in p.stdout,len(p.stderr)]
    result['end']=state(EXPECTED_BOOT)
    csi()
    cis()
run_checked(vpn_status,EXPECTED_BOOT)
'''


def j1_vpn(release,check):
    boot='1'*64
    if not check:
        options(False,network=True)
        last=json.loads(baseline.check_file(ROOT/'evidence-private/dvs-link-status-baipmoq8/result.json',
            'cc21c30e50ead5fd1a0fd9aef4921d14c3674801d3c48cbb2724bf0e57544a1f'))
        boot=last['boot']
        need(last['ok'] and last['selection']==dict(boot=boot,release=release,phase='LIVE',generation=84),
             'J1 diagnosis')
    return acm.console(trial.telemetry()+staging.values(RELEASE=release)+VPN_STATUS,
                       boot,'dvs-vpn-status',check=check,timeout=30,j1_only=True)


def checkall():
    boot='1'*64
    previous={'token':'0'*16,'proof':'0'*64}
    release=PINS['install'][1]
    j1_link(release,True)
    j1_vpn(release,True)
    hold_review.inspect(None,receipt,True)
    hold_review.deploy(None,package,receipt,True,user_code,ssh,remote)
    trial.postboot(hold_review.BOOT,irq_review.BOOT,hold_review.NEW,decoder.CALIBRATION,True,True,
                   cold_trial=True,held_trial=True)
    irq_review.inspect(True)
    irq_review.deploy(None,package,receipt,True,user_code,ssh,remote)
    repair.execute(None,None,None,None,package,receipt,ssh,user_code,remote,True)
    repair.audit(boot,release,True)
    repair.desktop_upgrade(None,package,receipt,True,user_code,ssh,remote)
    compile(user_code(dc_check.READ,boot,CODES=viewer_files(),ICON=desktop.ICON,DC=True),'wifi','exec')
    compile(user_code(dc_check.REFERENCE,boot,CODES=viewer_files(),ICON=desktop.ICON),'reference','exec')
    for mode in ICON_ACTIONS:
        compile(icon_code(boot,mode),'desktop-action','exec')
    for mode in ('bands-test','bands-start'):
        repair.queue_step(mode,None,package,receipt,True,user_code,ssh,remote)
    offline(boot,release,True)
    recovery.probe(release,True)
    recovery.blocked(True)
    grepair.inspect(True)
    digit_update.ready(True)
    digit_update.deploy(None,package,receipt,True,user_code,ssh,remote)
    digit_update.correct(None,package,receipt,True,user_code,ssh,remote)
    digit_update.status(release,True)
    digit_update.audit_heat(True)
    digit_update.restore(None,package,receipt,True,user_code,ssh,remote)
    compile(isolated_panel(boot),'hidden-panel','exec')
    grepair.deploy(None,package,receipt,True,user_code,ssh,remote)
    compile(user_code(dc_check.READY,boot,CODES=viewer_files(),ICON=desktop.ICON,DC=False),'ready','exec')
    recovery_trial(recovery.COLD,release,True)
    recovery.wifi_off(boot,release,'0'*64,True)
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


def recovery_trial(boot,release,check=False):
    # Enforce the exact prior STOPPED and FAILED incident, and an entirely
    # new boot. The entry point can issue only a passive registration.
    origin=repair.BOOT
    if not check:
        down=receipt('wifi-off',origin,release)
        hold=receipt('status',boot)
        need(down['generation']==56 and down['shutdown']['markers']==7 and
             hold['at_ns']>down['at_ns'] and hold['phase']=='HOLD' and hold['generation']==57 and
             hold['recorded_release']==release and not hold['loaded'] and
             hold['rail']==['disabled','0'] and 'E850_DVS_HOLD no start permit' in hold['journal'],
             'expected a new inactive boot')
        wire=baseline.check_file(ROOT/'evidence-private/run-listen-boot-jr9zmcsx/serial.uart',
                                 '5b6412c2d4d456026b27883108509b8e7ad3b02ec9d88582597605259a69d29d')
        baseline.check_file(ROOT/'evidence-private/run-history-pplzgq4d/last.kmsg',recovery.COLD_DSS)
        trial.uart_proof(wire)
        need(b'E850_DVS_PROFILE' not in wire,'unexpected camera bind')
    need(boot!=origin,'new boot required')
    return recovery.cold_trial(origin,boot,release,check)



def run(action,out):
    if action=='irq-review':
        options(False,network=True)
        data=irq_review.inspect(False)
        print('DIAGNOSTIC_ONLY',{k:v for k,v in data.items() if k not in ('boot','files','release')},flush=True)
        need(data['ok'],'review CSIS evidence')
        return
    if action=='j1-vpn':
        data=j1_vpn(PINS['install'][1],False)
        print('DIAGNOSTIC_ONLY',{k:v for k,v in data.items() if k not in ('boot','health')},flush=True)
        need(data['ok'],'review network and sensor status')
        return
    if action=='j1-link':
        data=j1_link(PINS['install'][1],False)
        print('DIAGNOSTIC_ONLY',{k:v for k,v in data.items() if k not in ('boot','selection','failure')},
              data.get('selection',{}).get('phase'),data.get('selection',{}).get('generation'),flush=True)
        need(data['ok'],'review J1 diagnosis')
        return
    if action=='resume-viewer':
        options(False)
        resume_viewer(out)
        return
    if action=='wifi-off':
        options()
        boot=repair.BOOT
        release=PINS['install'][1]
        before=receipt('sensor-report',boot,release)
        need(before['summary']['state']=='STOPPED' and before['summary']['generation']==55
             and before['summary']['crc']==0 and receipt('dc-preflight',boot,release)['generation']==55,
             'missing stopped session')
        info=recovery.wifi_off(boot,release,before['sha256'],False)
        print('IDLE_INCIDENT',{k:v for k,v in info.items() if k not in ('boot','selection','files')},flush=True)
        need(info['ok'],'inspect incident before shutdown')
        shutdown=shutdown_observer.listen(out,info['uptime'])
        result=dict(boot=boot,release=release,ok=True,shutdown=shutdown,action=action,at_ns=time.time_ns(),
                    generation=info['selection']['generation'])
        acm.save(out,'success.json',(json.dumps(result,sort_keys=True)+'\n').encode())
        print('ORDERLY_SHUTDOWN_OBSERVED',shutdown,flush=True)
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
    if action in ('listen-only','listen-boot','listen-session'):
        options(False,network=True)
        with (out.parent/'board.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            if action=='listen-only':
                with trial.receive(out) as data:
                    print('PASSIVE_RX_ONLY',flush=True)
                    time.sleep(10)
            else:
                need(sys.stdin.isatty(),'attended local terminal required')
                with trial.receive(out,attended=True) as (data,alive):
                    print('PASSIVE_RX_ONLY waiting for local finish',flush=True)
                    if action=='listen-session':
                        trial.wait_for_boot(data,alive,lambda:trial.console_finish(
                            shutdown=not trial.power_tail(data)))
                    else:
                        trial.wait_for_boot(data,alive)
        if action=='listen-session':
            shutdown_observer.session(bytes(data))
            print('J5_RECEIVED_THROUGH_SHUTDOWN',len(data),sha(data),flush=True)
            return
        if action=='listen-boot':
            trial.uart_proof(bytes(data))
            times=trial.stream_stamps(bytes(data))
            need(times,'NO_COMPLETE_STREAM_RECORD')
            print('BOOT_UART_VERIFIED DVS_DMA_ON',times[-1],flush=True)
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
                network=action in (*field.VIEWS,*ICON_ACTIONS,'diagnose','standby-span','dc-live','dc-session','wifi-reference','dc-power',
                                   'digit-ready','digit-install','digit-status','digit-panel','digit-correct','digit-heat','digit-cool','irq-restore'))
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
    if action=='gpu-inspect':
        need(boot==recovery.COLD and board['active']['e850-dvs']=='failed','expected passive failure')
        result=grepair.inspect(False)
        print({k:v for k,v in result.items() if k not in ('boot','files','protection')},flush=True)
        need(result['ok'],'review GPU diagnostic')
        return
    if action=='digit-panel':
        need(boot==digit_update.BOOT and board['active']['e850-dvs']=='failed','idle desktop')
        row=json.loads(ssh(cfg,out,'panel',isolated_panel(boot)))
        need(row['panel']==viewer_files()['panel.py'] and row['geometry'] and
             all(w==766 and h==500 and 0<=x<=sw-w and 0<=y<=sh-h
                 for w,h,x,y,sw,sh in row['geometry']),'candidate geometry')
        print(row,flush=True)
        result.update(row)
        acm.save(out,'success.json',(json.dumps(dict(result,action=action,at_ns=time.time_ns()))+'\n').encode())
        return
    if action=='digit-heat':
        need(boot==digit_update.BOOT and board['active']['e850-dvs']=='failed','unexpected service')
        result=digit_update.audit_heat()
        print({k:v for k,v in result.items() if k not in ('boot','files','card','kernel')},flush=True)
        need(result['ok'],'review protection audit')
        return
    if action=='digit-status':
        need(boot==digit_update.BOOT,'unexpected boot')
        result=digit_update.status(release)
        print({k:v for k,v in result.items() if k not in ('boot','journal','last')},flush=True)
        need(result['ok'],'review diagnostic')
        return
    if action=='hold-review':
        result=hold_review.inspect(board,receipt,False)
        acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
        print('HOLD_REVIEW',{k:v for k,v in result.items() if k not in ('boot','journal')},flush=True)
        need(result['ok'],'inspect power hold evidence')
    elif action=='hold-prepare':
        result=hold_review.deploy(board,package,receipt,False,user_code,ssh,remote,cfg,out)
        acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
        print('BACKLOG_TRIAL',result,flush=True)
        need(result['ok'] and result['phase']=='TESTED' and result['generation']==111 and
             result['release']==hold_review.NEW and result['prior']==hold_review.OLD,
             'review passive result')
    elif action=='irq-restore':
        result=irq_review.deploy(board,package,receipt,False,user_code,ssh,remote,cfg,out)
        acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
        print('CSIS_STANDBY',{k:v for k,v in result.items() if k not in ('boot','archive')},flush=True)
        need(result['ok'] and result['phase']=='STOPPED' and result['generation']==95 and
             result['release']==release and result['prior']==irq_review.OLD,'review CSIS result')
    elif action=='digit-cool':
        result=digit_update.restore(board,package,receipt,False,user_code,ssh,remote,cfg,out)
        acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
        print('DIGIT_STANDBY',{k:v for k,v in result.items() if k not in ('boot','archive')},flush=True)
        need(result['ok'] and result['phase']=='STOPPED' and result['generation']==78 and
             result['release']==release and result['prior']==digit_update.WINDOW,'review cooling result')
    elif action=='digit-correct':
        result=digit_update.correct(board,package,receipt,False,user_code,ssh,remote,cfg,out)
        acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
        print('DIGIT_DISPLAY',{k:v for k,v in result.items() if k not in ('boot','archive')},flush=True)
        need(result['ok'] and result['phase']=='STOPPED' and result['generation']==74 and
             result['release']==release and result['prior']==digit_update.FIRST,'review display repair')
    elif action=='digit-install':
        result=digit_update.deploy(board,package,receipt,False,user_code,ssh,remote,cfg,out)
        acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
        print('DIGIT_UPDATE',{k:v for k,v in result.items() if k not in ('boot','archive')},flush=True)
        need(result['ok'] and result['phase']=='STOPPED' and result['generation']==72 and
             result['release']==release and result['prior']==digit_update.OLD,'review desktop upgrade')
    elif action=='digit-ready':
        need(boot==digit_update.BOOT and all(v=='active' for v in board['active'].values())
             and set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'}
             and receipt('icon-off',boot,digit_update.OLD)['generation']==71
             and receipt('view-stopped',boot,digit_update.OLD)['summary']['mode']=='IDLE_AFTER_STREAM',
             'expected stopped desktop')
        result=digit_update.ready()
        print('DIGIT_PRECHECK',result,flush=True)
        need(result['ok'],'incomplete desktop review')
        result['release']=digit_update.OLD
    elif action=='gpu-repair':
        result=grepair.deploy(board,package,receipt,False,user_code,ssh,remote,cfg,out)
        acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
        print('PASSIVE_REPAIR',result,flush=True)
        need(result['ok'] and result['phase']=='TESTED' and result['generation']==63 and
             result['release']==release,'passive repair incomplete')
    elif action=='wifi-trial':
        need(boot==recovery.COLD and board['active']['e850-dvs']=='inactive' and not board['modules']
             and all(v=='active' for k,v in board['active'].items() if k!='e850-dvs'),'fresh idle boot')
        result=recovery_trial(boot,release)
        acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
        print('COLD_TRIAL',result,flush=True)
        need(result['ok'] and result['phase']=='TESTED' and result['generation']==60,'passive test stopped')
        result['release']=release
    elif action=='repair-stream':
        result=repair.desktop_upgrade(board,package,receipt,False,user_code,ssh,remote,cfg,out)
        acm.save(out,'outcome.json',(json.dumps(result,sort_keys=True)+'\n').encode())
        print(result,flush=True)
        need(result['ok'] and result['phase']=='STOPPED' and result['generation']==52 and
             result['release']==release,'desktop repair incomplete')
    elif action in ICON_ACTIONS:
        desktop_origin(boot,release)
        need(all(v=='active' for k,v in board['active'].items() if k!='serial-getty@ttyGS0') and
             set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'},'service or driver')
        summary=json.loads(ssh(cfg,out,'control',icon_code(boot,action)))
        if action in ('icon-click-off','icon-sample'):
            dc_check.session(summary['counters'],boot,release,summary['generation'],
                             summary['phase'],summary['counters']['source'])
        print('DESKTOP',summary,flush=True)
        result.update(summary)
    elif action in ('bands-test','bands-start'):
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
    elif action in ('dc-live','dc-preflight','dc-session','wifi-reference','dc-power'):
        result=wireless(action,board,release,cfg,out)
    elif action=='observe-off' and boot in (recovery.COLD,hold_review.BOOT):
        expected=112 if boot==hold_review.BOOT else 64
        need((expected==112)==(release==hold_review.NEW),'prepared shutdown release')
        ready=receipt('confirm',boot,release)
        display=receipt('view-ready',boot,release)
        need(display['at_ns']>ready['at_ns'] and display['summary']['mode']=='READY_VIEW' and
             ready['phase']=='READY' and ready['generation']==expected and
             all(v=='active' for v in board['active'].values()) and
             set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'},'passive recovery')
        result['pc']=dc_check.host(out,False)
        code=user_code(dc_check.READY,boot,CODES=viewer_files(),ICON=desktop.ICON,DC=False)
        result['network']=json.loads(ssh(cfg,out,'wifi',code))
        uptime=result['network'].pop('uptime')
        need(result['network']==dict(route=['wlan0'],usb='configured') and
             board['uptime']<=uptime<=board['uptime']+35,'preflight network')
        result['generation']=ready['generation']
        result['shutdown']=shutdown_observer.listen(out,uptime)
        print('ORDERLY_SHUTDOWN_OBSERVED',result['shutdown'],flush=True)
    elif action=='observe-off':
        desktop_origin(boot,release)
        stopped=receipt('sensor-report',boot,release)
        need(stopped['summary']['state']=='STOPPED' and
             receipt('view-stopped',boot,release)['summary']['mode']=='IDLE_AFTER_STREAM',
             'verify normal stop first')
        current_icon=json.loads(ssh(cfg,out,'control',icon_code(boot,'icon-status')))
        need(current_icon['phase']=='STOPPED' and
             current_icon['generation']==stopped['summary']['generation'],'changed after stop')
        need(all(v=='active' for v in board['active'].values()) and
             set(board['modules'])=={'fimc_is','is_cis_s5krc1s','e850_dvs_ports'},'expected standby')
        result['generation']=current_icon['generation']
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
        held_trial=confirm and boot==hold_review.BOOT
        cold_trial=confirm and boot in (recovery.COLD,hold_review.BOOT)
        if held_trial:
            record=receipt('hold-prepare',boot,release)
            need(release==hold_review.NEW and record['phase']=='TESTED' and record['generation']==111
                 and record['prior']==hold_review.OLD,'missing backlog preflight')
            original=irq_review.BOOT
        elif cold_trial:
            record=receipt('gpu-repair',boot,release)
            need(record['phase']=='TESTED' and record['generation']==63,'passive PM recovery evidence')
            original=repair.BOOT
        elif fitted:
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
        result=trial.postboot(boot,original,release,decoder.CALIBRATION,confirm,False,corrected,recovered,fitted,
                              retained=fitted,cold_trial=cold_trial,held_trial=held_trial)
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
