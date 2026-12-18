"""Durable, single-use sensor selection. No bootloader or firmware variables."""
import fcntl
import json
import os
from pathlib import Path
import re
import stat
from contextlib import contextmanager
import time

from device_health import actual,boot_id,need

ROOT=Path('/opt/e850-dvs')
STATE=Path('/var/lib/e850-dvs')
RUN=Path('/run/e850-dvs')
UNIT=Path('/etc/systemd/system')
BLOCKED=('e850-camera@.service','e850-camera-icon@.service',
         'e850-isp@.service','e850-isp-icon@.service','e850-hdmi-init.service','e850-hdmi.service')
DROPIN='90-e850-dvs.conf'
PHASES={'TRIAL','REVIEWED','TESTING','TESTED','READY','ARMED','STARTING','LIVE','STOPPED','FAILED','HOLD'}


def safe(path,mode):
    st=path.lstat()
    need(path.resolve(strict=True)==path and stat.S_ISDIR(st.st_mode) and st.st_uid==0
         and stat.S_IMODE(st.st_mode)==mode,'directory '+path.name)


def trusted(path):
    st=path.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==0 and
         not st.st_mode & 0o022 and path.resolve(strict=True)==path,'trusted file '+path.name)


def directory_sync(path):
    fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic(path,obj):
    data=(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
    need(len(data)<=32768,'state size')
    if os.path.lexists(path):
        trusted(path)
    tmp=path.with_name('.'+path.name+'.'+os.urandom(8).hex())
    with tmp.open('xb') as f:
        os.fchmod(f.fileno(),0o600)
        need(f.write(data)==len(data),'state write')
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp,path)
    directory_sync(path.parent)
    trusted(path)
    need(path.read_bytes()==data,'state readback')


def manifest(root=ROOT):
    path=root/'manifest.json'
    trusted(path)
    body=json.loads(path.read_bytes())
    need(body['version']==1 and body['kind']=='install' and 15<len(body['files'])<64,
         'profile table')
    names=set(body['files'])|{'manifest.json'}
    if root!=ROOT:
        safe(root/'private',0o700)
        names.add('private')
    need({p.name for p in root.iterdir()}==names,'unexpected package contents')
    for key,value in body['files'].items():
        need(re.fullmatch(r'[A-Za-z0-9._@-]+',key) and not key.startswith('.'),'profile key')
        trusted(root/key)
        need(actual(root/key)==value,'release digest '+key)
    return actual(path)


def load(path=STATE):
    safe(path,0o700)
    file=path/'selection.json'
    trusted(file)
    need(file.stat().st_size<4096,'selection length')
    data=json.loads(file.read_bytes())
    need(set(data)=={'phase','boot','release','generation'} and data['phase'] in PHASES and
         all(re.fullmatch('[0-9a-f]{64}',data[k]) for k in ('boot','release')) and
         type(data['generation']) is int and 0<=data['generation']<2**32,'selection data')
    return data


@contextmanager
def locked(path=STATE):
    safe(path,0o700)
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def choose(data,boot,release):
    need(data['release']==release and data['boot']!=boot,'new boot and matching profile required')
    if data['phase']=='TRIAL':
        return 'TESTING'
    if data['phase']=='ARMED':
        return 'STARTING'
    return 'HOLD'


def update(before,after,boot,*,new_boot=False,path=STATE):
    with locked(path):
        old=load(path)
        need(old==before and (old['boot']!=boot)==new_boot and after in PHASES and
             re.fullmatch('[0-9a-f]{64}',boot) and old['generation']<2**32-1,'stale transition')
        if new_boot:
            need(choose(old,boot,old['release'])==after,'wrong cold transition')
        else:
            allowed={'REVIEWED':{'TESTING'},'TESTING':{'TESTED'},'TESTED':{'READY'},'READY':{'ARMED'},
                     'STARTING':{'LIVE'},'LIVE':{'STOPPED'},'STOPPED':{'ARMED'},
                     'ARMED':{'HOLD'}}
            need(after=='FAILED' or after in allowed.get(old['phase'],set()),'forbidden transition')
        current=dict(old,boot=boot,phase=after,generation=old['generation']+1)
        atomic(path/'selection.json',current)
        return current


def check_heartbeat(before):
    path=RUN/'heartbeat.json'
    trusted(path)
    tick=json.loads(path.read_bytes())
    need(tick['selection']==before and 0<=time.monotonic()-tick['clock']<4,'standby heartbeat')


def manual_start(before,request):
    """Consume only the live service's in-memory, single-use desktop request."""
    with locked():
        safe(RUN,0o700)
        need(before==load() and before['phase']=='STOPPED' and before['boot']==boot_id() and
             before['release']==manifest() and before['generation']<2**32-3 and
             request[0]==before and 0<=time.monotonic()-request[1]<4 and
             not os.path.lexists(RUN/'failure.json'),'invalid desktop request')
        check_heartbeat(before)
        current=dict(before,phase='STARTING',generation=before['generation']+1)
        atomic(STATE/'selection.json',current)
        return current


def reviewed_start(before):
    """Consume a short-lived local approval for an already fitted, tested sensor."""
    request=RUN/'field.json'
    with locked():
        safe(RUN,0o700)
        trusted(request)
        approval=json.loads(request.read_bytes())
        need(before==load() and before['phase']=='READY' and before['boot']==boot_id() and
             before['release']==manifest() and before['generation'] in (18,25,32) and
             approval['ready']==before and approval['status']==actual(RUN/'status.json') and
             0<=time.monotonic()-approval['time']<10 and not (RUN/'failure.json').exists(),
             'stale field approval')
        check_heartbeat(before)
        # A loss of power at either step leaves no ARMED state for another boot.
        request.unlink()
        directory_sync(RUN)
        current=dict(before,phase='STARTING',generation=before['generation']+1)
        atomic(STATE/'selection.json',current)
        return current


def poweroff_confirmed(poweroff):
    """Called only after both checks and the authenticated desktop OFF token."""
    from protection import cis, idle, modules, rail_path, state, unowned
    data=load()
    boot=boot_id()
    if data['phase'] not in ('READY','STOPPED') or data['boot']!=boot:
        # An ordinary shutdown outside the verified standby cannot enable DVS.
        return poweroff()
    need(manifest()==data['release'],'unverified release')
    safe(RUN,0o700)
    check_heartbeat(data)
    state(boot)
    unowned()
    modules(json.loads((ROOT/'policy.json').read_bytes())['notes'],True)
    idle(rail_path())
    need(cis()==(0 if data['phase']=='READY' and data['generation'] not in (25,32) else 5),'CIS not at rest')
    check_heartbeat(data)
    armed=update(data,'ARMED',boot)
    try:
        os.sync()
        return poweroff()
    except BaseException:
        update(armed,'HOLD',boot)
        raise
