"""Exercise the one-shot state and a file-only dry installation in a disposable tree."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import ModuleType,SimpleNamespace
from unittest.mock import patch
import zipfile

ROOT=Path(__file__).resolve().parents[1]
RUNTIME=ROOT/'tools/runtime'
sys.path[:0]=[str(ROOT/'tools'),str(RUNTIME)]
import protection
import selector as real_selector

B0='0'*64
B1='1'*64
B2='2'*64
B3='3'*64


def reject(fn,why):
    try:
        fn()
    except (RuntimeError,OSError) as e:
        assert why in str(e),(why,e)
    else:
        raise AssertionError('accepted '+why)


def fake_files(base):
    # Only fixture substitutions are absolute roots and the unprivileged owner's UID.
    data=(RUNTIME/'selector.py').read_text()
    for path in (real_selector.ROOT,real_selector.RUN,real_selector.UNIT,real_selector.STATE):
        new=base/path.relative_to('/')
        new.parent.mkdir(parents=True,exist_ok=True)
        assert data.count(str(path))==1
        data=data.replace(str(path),str(new))
    data=data.replace('.st_uid==0','.st_uid==os.getuid()')
    s=ModuleType('selector')
    exec(compile(data,'selector-fixture','exec'),s.__dict__)
    return s


def test_state(s):
    s.STATE.mkdir(mode=0o700)
    s.RUN.mkdir(mode=0o700)
    rc='f'*64
    start=dict(phase='TRIAL',release=rc,boot=B0,generation=0)
    s.atomic(s.STATE/'selection.json',start)
    assert s.load()==start
    reject(lambda:s.choose(start,B0,rc),'new boot')
    reject(lambda:s.choose(start,B1,B3),'matching profile')
    assert s.choose(start,B1,rc)=='TESTING'
    with s.locked():
        try:
            with s.locked():
                raise AssertionError('second owner')
        except BlockingIOError:
            pass
    active=s.update(start,'TESTING',B1,new_boot=True)
    reject(lambda:s.update(start,'TESTING',B1,new_boot=True),'stale')
    reject(lambda:s.update(active,'ARMED',B1),'forbidden')
    reject(lambda:s.update(active,'STARTING',B2,new_boot=True),'cold transition')
    tested=s.update(active,'TESTED',B1)
    sent=[]
    s.boot_id=lambda:B1
    def off():
        sent.append(s.load()['phase'])
    s.poweroff_confirmed(off)
    assert s.load()==tested and sent==['TESTED']
    ready=s.update(tested,'READY',B1)
    reject(lambda:s.update(ready,'LIVE',B1),'forbidden')
    s.manifest=lambda:rc
    pulse=s.RUN/'heartbeat.json'
    s.atomic(pulse,dict(selection=ready,clock=s.time.monotonic()-9))
    reject(lambda:s.poweroff_confirmed(off),'heartbeat')
    s.ROOT.mkdir()
    s.atomic(s.ROOT/'policy.json',dict(notes={}))
    s.atomic(pulse,dict(selection=ready,clock=s.time.monotonic()))
    with patch.multiple(protection,state=lambda _:None,unowned=lambda:None,modules=lambda *_:None,
                        idle=lambda _:None,rail_path=lambda:None,cis=lambda:0),patch.object(s.os,'sync'):
        with patch.object(protection,'cis',lambda:1):
            reject(lambda:s.poweroff_confirmed(off),'CIS not at rest')
        assert s.load()==ready
        s.poweroff_confirmed(off)
        armed=s.load()
        assert sent==['TESTED','ARMED'] and s.choose(armed,B2,rc)=='STARTING'
        live=s.update(s.update(armed,'STARTING',B2,new_boot=True),'LIVE',B2)
        assert s.choose(live,B3,rc)=='HOLD'
        stopped=s.update(live,'STOPPED',B2)
        s.boot_id=lambda:B2
        s.atomic(pulse,dict(selection=stopped,clock=s.time.monotonic()))
        def fail():
            raise OSError('power request failed')
        with patch.object(protection,'cis',lambda:5):
            reject(lambda:s.poweroff_confirmed(fail),'power request failed')
        assert s.load()['phase']=='HOLD'
    for phase in s.PHASES-{'ARMED','TRIAL'}:
        assert s.choose(dict(start,phase=phase),B2,rc)=='HOLD'
    s.atomic(s.STATE/'selection.json',dict(start,generation=2**32))
    reject(s.load,'selection data')
    (s.RUN/'link').symlink_to(pulse)
    reject(lambda:s.trusted(s.RUN/'link'),'trusted file')


def fake_installer(s,stage):
    m=ModuleType('installer')
    m.__file__=str(stage/'installer.py')
    data=(RUNTIME/'installer.py').read_text().replace('.st_uid==0','.st_uid==os.getuid()')
    with patch.dict(sys.modules,selector=s):
        exec(compile(data,'installer-fixture','exec'),m.__dict__)
    m.original=lambda _:None
    m.reload_system=lambda:None
    m.units=lambda *_:None
    m.device=SimpleNamespace(storage=lambda:None)
    return m


def test_field(s):
    s.STATE.mkdir(mode=0o700)
    s.RUN.mkdir(mode=0o700)
    ready=dict(phase='READY',boot=B1,generation=18,release=B2)
    s.manifest=lambda:B2
    s.boot_id=lambda:B1
    s.atomic(s.STATE/'selection.json',ready)
    s.atomic(s.RUN/'status.json',dict(state='TESTED'))
    ticket=s.RUN/'field.json'
    s.atomic(s.RUN/'heartbeat.json',dict(selection=ready,clock=s.time.monotonic()))
    proof=dict(ready=ready,status=s.actual(s.RUN/'status.json'),time=s.time.monotonic())
    for bad in (dict(proof,status=B0),dict(proof,time=0),dict(proof,ready=dict(ready,boot=B3))):
        s.atomic(ticket,bad)
        reject(lambda:s.reviewed_start(ready),'stale field')
        assert s.load()==ready
    s.atomic(ticket,proof)
    for phase in ('HOLD','FAILED','TESTED','ARMED','STOPPED'):
        wrong=dict(ready,phase=phase)
        s.atomic(s.STATE/'selection.json',wrong)
        reject(lambda:s.reviewed_start(wrong),'stale field')
    s.atomic(s.STATE/'selection.json',ready)
    start=s.reviewed_start(ready)
    assert start==dict(ready,generation=19,phase='STARTING') and not ticket.exists()
    assert s.choose(start,B3,B2)=='HOLD'
    s.atomic(ticket,proof)
    reject(lambda:s.reviewed_start(ready),'stale field')
    live=s.update(start,'LIVE',B1)
    assert s.update(live,'STOPPED',B1)['generation']==21


def verify_host(m,s):
    # Only systemd's local parser. No daemon, bus calls, system unit installation or startup.
    for unit in ('e850-access.service','e850-debug-kinfo.service','e850-wifi.service',
                 'e850-xfce@.service',m.POWER,m.BASE,*m.BLOCKED):
        (s.UNIT/unit).write_text('[Service]\nExecStart=/usr/bin/true\n')
    (s.UNIT/'e850-poweroff.socket').write_text('[Socket]\nListenStream=/run/fixture.sock\nAccept=yes\n')
    env=dict(os.environ,SYSTEMD_UNIT_PATH=str(s.UNIT)+':')
    args=['systemd-analyze','verify','--man=no','--generators=no',m.SERVICE,m.BASE,
          m.instance(m.POWER),*[m.instance(unit) for unit in m.BLOCKED]]
    p=subprocess.run(args,env=env,timeout=10,capture_output=True)
    assert not p.returncode and not p.stdout and not p.stderr,(p.stdout,p.stderr)


def test_install(s,base,z,interrupt=False):
    stage=base/'stage'
    stage.mkdir()
    (stage/'private').mkdir(mode=0o700)
    for entry in z.infolist():
        assert Path(entry.filename).name==entry.filename
        (stage/entry.filename).write_bytes(z.read(entry))
    m=fake_installer(s,stage)
    (s.UNIT/m.TARGET).mkdir(parents=True)
    rc=s.manifest(stage)
    start=dict(phase='TRIAL',release=rc,boot=B0,generation=0)
    original=(s.UNIT/'existing.service')
    original.write_bytes(b'keep')
    def check():
        assert not m.GATE.exists()
        if interrupt and m.GATE.with_suffix('.pending').exists():
            raise RuntimeError('interrupted')
    if interrupt:
        reject(lambda:m.install_files(stage,start,check),'interrupted')
        assert not m.GATE.exists() and m.LINK.is_symlink()
        return
    m.install_files(stage,start,check)
    assert m.installed(rc)==start
    assert not (s.ROOT/'trial.py').exists()
    assert len(json.loads((s.ROOT/'startup-plan.json').read_bytes())['modules'])==19
    power=(s.ROOT/'power.py').read_text()
    assert power.count('    hold = reason()')==2 and power.index('poweroff_confirmed')>power.index('OFF ')
    assert '7-0036' not in (s.ROOT/'common.py').read_text()
    assert 'E850_DVS_COMMON_PASS' in (s.ROOT/'common.py').read_text()
    assert all('ConditionPathExists=!'+str(m.GATE) in (s.UNIT/(unit+'.d')/s.DROPIN).read_text()
               for unit in s.BLOCKED)
    verify_host(m,s)
    old=(s.ROOT/'motion.json').read_bytes()
    (s.ROOT/'motion.json').write_bytes(b'X')
    reject(lambda:m.installed(rc),'release digest')
    (s.ROOT/'motion.json').write_bytes(old)
    extra=m.GATE.with_name('foreign.conf')
    extra.write_bytes(b'keep')
    reject(lambda:m.installed(rc),'additional service settings')
    extra.rename(base/'foreign.conf')
    guard=SimpleNamespace(checkpoint=lambda:None)
    reject(lambda:m.withdraw(rc,B1,guard),'past initial OV boot')
    m.withdraw(rc,B0,guard)
    assert original.read_bytes()==b'keep' and not m.GATE.exists() and not m.LINK.is_symlink()
    assert not (s.UNIT/m.SERVICE).exists() and not s.ROOT.exists() and not s.STATE.exists()


def main():
    folder=Path(sys.argv[1])
    with tempfile.TemporaryDirectory() as d:
        test_field(fake_files(Path(d)))
    with tempfile.TemporaryDirectory() as d:
        test_state(fake_files(Path(d)))
    with zipfile.ZipFile(folder/'install.zip') as z:
        for interrupt in (True,False):
            with tempfile.TemporaryDirectory() as d:
                base=Path(d)
                test_install(fake_files(base),base,z,interrupt)
    with zipfile.ZipFile(folder/'replay.zip') as z:
        assert not any(p.endswith(('.ko','.dtb','.service')) for p in z.namelist())
        assert 'trial.py' in z.namelist() and 'installer.py' not in z.namelist()
    print('SELECTOR_FIXTURES_PASS phases=11 activation=last recovery=retained systemd=parsed')


if __name__=='__main__':
    main()
