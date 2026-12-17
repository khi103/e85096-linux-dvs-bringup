"""Check the approved standby interface and cancellation path. Never request poweroff."""
import base64
import struct
import zlib

import acm
from baseline import sha
import hardware_trial as trial
from profile_dtb import need
from staging import values

ICON='278fcdba27a949d9ea6f3ba2e8da6feba973b99f0032502eaea1bce78cb678d8'

# Only the exact named application window on the existing e850 display is eligible.
# No X11 root-window image, other window title or authentication file is exported.
ELIGIBLE=r'''
def eligible():
    need(identity()==BOOT and
         read('/sys/module/is_cis_s5krc1s/parameters/dvs_status')=='0 0 0000 0',
         'not in passive rehearsal')
    for name in ('14410000.is_sensor1','14430000.exynos_is'):
        need(read(Path('/sys/bus/platform/devices')/name/'power/runtime_status')=='suspended',
             'camera not idle')
eligible()
'''

DISPLAY=r'''
import ctypes as C
root=Path('/opt/e850-dvs')
for name,expected in CODES.items():
    f=root/name
    need(f.resolve(strict=True)==f and f.stat().st_uid==0 and not f.stat().st_mode&0o022 and
         digest(f.read_bytes())==expected,'viewer identity')
base=Path('/run/e850-desktop-e850')
home=base/'workspace'
icons=home/'Desktop'
power=icons/'PowerOff.desktop'
need(power.resolve(strict=True)==power and power.stat().st_uid==1000 and
     stat.S_IMODE(power.stat().st_mode)==0o700 and digest(power.read_bytes())==ICON and
     not list(icons.glob('OV5647*.desktop')),'desktop power or camera shortcuts')
os.environ.update(DISPLAY=':90',XAUTHORITY=str(base/'Xauthority'),HOME=str(home),XDG_RUNTIME_DIR=str(base))
sys.path.insert(0,str(root))
import panel
x=C.CDLL('libX11.so.6')
V,U,I,N=C.c_void_p,C.c_ulong,C.c_int,C.c_uint
P=C.POINTER
def api(name,result,*args):
    fn=getattr(x,name)
    fn.restype=result
    fn.argtypes=args
    return fn
display=api('XOpenDisplay',V,C.c_char_p)(None)
need(display,'X11 connection')
tree=api('XQueryTree',I,V,U,P(U),P(U),P(P(U)),P(N))
fetch=api('XFetchName',I,V,U,P(V))
geometry=api('XGetGeometry',I,V,U,P(U),P(I),P(I),P(N),P(N),P(N),P(N))
free=api('XFree',I,V)
def children(window):
    parent,top,ptr,count=U(),U(),P(U)(),N()
    need(tree(display,window,C.byref(top),C.byref(parent),C.byref(ptr),C.byref(count)) and
         count.value<1500,'X window tree')
    try:
        return list(ptr[:count.value]) if count.value else []
    finally:
        if ptr:free(ptr)
def title(window):
    name=V()
    if not fetch(display,window,C.byref(name)) or not name:
        return False
    try:
        return C.string_at(name)==b'E850-96    /    DVS monitor'
    finally:
        free(name)
def matches(window):
    top,a,b,w,h,border,d=U(),I(),I(),N(),N(),N(),N()
    need(geometry(display,window,*[C.byref(v) for v in (top,a,b,w,h,border,d)]),'X geometry')
    return (w.value,h.value,d.value)==(panel.WIDTH,panel.HEIGHT,24)
class Surface:
    def winfo_id(self):return canvas
    def update_idletasks(self):return None
    def winfo_pointerxy(self):return None
    def winfo_rootx(self):return 0
    def winfo_rooty(self):return 0
def app_canvas():
    screen=api('XDefaultRootWindow',U,V)(display)
    first=children(screen)
    windows=first+[w for v in first for w in children(v)]
    apps=[w for w in windows if title(w) and matches(w)]
    need(len(apps)==1,'DVS application window')
    child=children(apps[0])
    cells=child+[k for w in child for k in children(w)]
    targets=[w for w in cells if matches(w) and not children(w)]
    need(len(targets)==1,'application canvas')
    return targets[0]
'''

PANEL=ELIGIBLE+DISPLAY+r'''
try:
    canvas=app_canvas()
    rgb=panel.pixels(Surface(),0,0,panel.WIDTH,panel.HEIGHT,own=True)
finally:
    api('XCloseDisplay',I,V)(display)
cyan=bytes.fromhex(panel.CYAN[1:])
paper=bytes.fromhex(panel.PAPER[1:])
def count(x,y,w,h,tonal):
    return sum(rgb[3*((y+i)*panel.WIDTH+x):3*((y+i)*panel.WIDTH+x+w)].count(tonal)
               for i in range(h))
need(count(364,8,126,37,cyan)>15 and count(60,158,400,60,cyan)>100 and
     count(16,66,464,70,paper)==464*70 and count(16,310,464,108,paper)==464*108,
     'not the unobscured READY canvas')
eligible()
sys.stdout.buffer.write(base64.b64encode(panel.png(rgb,panel.WIDTH,panel.HEIGHT)))
'''

# The genuine socket gets a readiness request and EOF. The token never leaves the device.
CLIENT=r'''
import os,socket,re
if os.geteuid()!=1000:
    raise SystemExit(3)
with socket.socket(socket.AF_UNIX) as s:
    s.settimeout(12)
    s.connect('/run/e850-poweroff.sock')
    s.sendall(b'CHECK\n')
    reply=b''
    while len(reply)<200 and not reply.endswith(b'\n'):
        data=s.recv(200)
        if not data:break
        reply+=data
    if not re.fullmatch(b'READY [0-9a-f]{32}\n',reply):
        if reply.startswith(b'HOLD '):
            print(reply[:140].decode(errors='replace'))
        raise SystemExit(4)
    s.shutdown(socket.SHUT_WR)
    if s.recv(1):
        raise SystemExit(5)
print('CHECK_CANCELLED')
'''

# Exercise the real pre-shutdown checks in a fresh interpreter and private
# tmpfs selection. Its only callback examines the isolated state; there is
# no desktop request or systemctl invocation in this child.
DRY=r'''
import json,os,sys,tempfile
from pathlib import Path
sys.path.insert(0,'/opt/e850-dvs')
import selector as s
from device_health import need
state=s.load()
need(state['phase']=='READY' and state['boot']==s.boot_id() and state['release']==RELEASE,'standby identity')
with tempfile.TemporaryDirectory() as d:
    local=Path(d)
    need(local.parent==Path('/tmp') and local.resolve(strict=True)==local,'test state')
    s.atomic(local/'selection.json',state)
    update=s.update
    def redirect(before,after,boot):
        need(before==state and after=='ARMED' and boot==state['boot'],'transition')
        return update(before,after,boot,path=local)
    s.update=redirect
    def observe():
        need(s.load(local)==dict(state,phase='ARMED',generation=state['generation']+1),'test authorization')
        return 'TEMPORARY_ONLY'
    need(s.poweroff_confirmed(observe)=='TEMPORARY_ONLY' and s.load()==state,'durable selection changed')
print('PRIVATE_STATE_OK')
'''

CHECK=r'''
def check(result):
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    state(EXPECTED_BOOT)
    unowned()
    idle(rail_path())
    app=trusted_application()
    sel=app.selector
    current=app.installed(RELEASE)
    need(current['phase']=='READY' and current['boot']==EXPECTED_BOOT and cis()==0,'standby')
    sel.check_heartbeat(current)
    result['generation']=current['generation']
    app.units(True,False)
    app.no_sessions()
    app.original(sel.ROOT)
    props=command('systemctl','show',app.instance(app.POWER),'-p',
                  'ProtectSystem,ProtectHome,PrivateTmp,NoNewPrivileges,ReadWritePaths,RestrictAddressFamilies')
    result['service']=props
    need('ProtectSystem=strict' in props and 'PrivateTmp=yes' in props and 'NoNewPrivileges=yes' in props
         and '/var/lib/e850-dvs' in props and 'AF_UNIX' in props,'desktop restrictions')
    result['ledger']=actual(sel.STATE/'selection.json')
    before=command('systemctl','show','e850-poweroff.socket','-p','NAccepted','--value')
    need(before.isdigit(),'counter')
    if MODE=='power-check':
        import pwd
        account=pwd.getpwnam('e850')
        need(account.pw_uid==1000,'viewer owner')
        client=subprocess.run(['/usr/bin/python3','-IB','-c',CLIENT],input=b'',capture_output=True,
                              user=account.pw_uid,group=account.pw_gid,extra_groups=(),timeout=18,cwd='/')
        result['check']=client.stdout.decode(errors='replace')[:160]
        need(client.returncode==0 and client.stdout==b'CHECK_CANCELLED\n' and not client.stderr,'socket readiness')
    else:
        need(MODE=='power-dry','unexpected request')
        sim=subprocess.run(['/usr/bin/systemd-run','--quiet','--pipe','--wait','--collect',
                            '-p','NoNewPrivileges=yes','-p','PrivateTmp=yes','-p','ProtectHome=yes',
                            '-p','ProtectSystem=strict','-p','RestrictAddressFamilies=AF_UNIX',
                            '-p','ReadOnlyPaths=/var/lib/e850-dvs','-p','UMask=0077',
                            '/usr/bin/python3','-IB','-'],input=DRY.encode(),capture_output=True,timeout=24)
        result['dry']=sim.stdout.decode(errors='replace')[:80]
        result['err']=sim.stderr.decode(errors='replace')[-600:]
        need(sim.returncode==0 and sim.stdout==b'PRIVATE_STATE_OK\n' and not sim.stderr,'temporary state check')
    after=command('systemctl','show','e850-poweroff.socket','-p','NAccepted','--value')
    need(int(after)==int(before)+(MODE=='power-check') and not Path('/run/systemd/shutdown/scheduled').exists(),
         'unexpected desktop request')
    need(app.installed(RELEASE)==current and actual(sel.STATE/'selection.json')==result['ledger'] and
         command('systemctl','show','e850-poweroff.socket','-p','NAccepted','--value')==after,
         'unchanged active selection and requests')
    sel.check_heartbeat(current)
    app.no_sessions()
    app.units(True,False)
    result['end']=state(EXPECTED_BOOT)
    result['phase']=current['phase']
    idle(rail_path())
    need(cis()==0,'CIS no longer idle')


run_checked(check,EXPECTED_BOOT)
'''


def standby_program(release,mode):
    need(mode in ('power-dry','power-check'),'diagnostic scope')
    args=values(RELEASE=release,MODE=mode,CLIENT=CLIENT if mode=='power-check' else '',
                DRY=values(RELEASE=release)+DRY if mode=='power-dry' else '')
    return trial.telemetry()+args+trial.TRUST+CHECK


def probe(boot,release,mode,static):
    for s in (CLIENT,DRY,PANEL):
        compile(s,'component','exec')
    need(CLIENT.count('s.sendall(')==1 and 'OFF ' not in CLIENT and 'systemctl' not in DRY and
         'path=local' in DRY and 's.update=redirect' in DRY,'non-destructive check')
    return acm.console(standby_program(release,mode),boot,'dvs-'+mode,check=static,timeout=65)


def save_panel(out,data):
    raw=base64.b64decode(data,validate=True)
    need(raw.startswith(b'\x89PNG\r\n\x1a\n') and len(raw)<=700000,'standby PNG')
    pos=8
    for tag in (b'IHDR',b'IDAT',b'IEND'):
        need(len(raw)-pos>=12 and raw[pos+4:pos+8]==tag,'unexpected PNG chunk')
        n=struct.unpack_from('>I',raw,pos)[0]
        body=raw[pos+8:pos+8+n]
        need(pos+12+n<=len(raw) and zlib.crc32(tag+body)==struct.unpack_from('>I',raw,pos+8+n)[0],
             'PNG checksum')
        if tag==b'IHDR':
            need(body==struct.pack('>IIBBBBB',766,500,8,2,0,0,0),'wrong canvas')
        if tag==b'IEND':
            need(n==0,'PNG trailer')
        pos+=n+12
    need(len(raw)==pos,'extraneous PNG data')
    acm.save(out,'ready.png',raw)
    return sha(raw)
