"""Fault injection, offline systemd checks and optional ARM64 synthetic replay."""
import argparse
import copy
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import from_ext4
import image_setup as setup
import install_kit as kit
from release_image import CONTROL, BOARD_DTB, selector
from profile_dtb import need
import decoder


def refuse(func):
    try:
        func()
    except (ValueError,RuntimeError,OSError):
        return
    raise AssertionError('unsafe input accepted')


def passive_fixture():
    guard=dict(kernel=dict(power=[],cis=[],dma=[],binding=list(range(5))),states=[0],
               profile='STANDBY',gpu_metric='runtime_pm',samples=80,missing_gpu=0,max_gap_ms=799,
               peak=dict(G3D=48000,LITTLE0=75999,LITTLE1=52000))
    screen=dict(shown=192,proofs=list(range(8)),renderer=dict(compared=18,gpu=18),
                benchmark=dict(sha256=decoder.CALIBRATION),image='d'*64)
    result=dict(screen=screen,source='generated',windows=192,inferences=56,gpu=dict(type=4),
                queue_test=dict(words=8388608,bands=4,peak=32,seconds=1.5))
    return dict(boot='a'*64,release='b'*64,state='TESTED',protection=guard,result=result)


def fixture():
    for signed in (from_ext4.LAB_IMAGE,from_ext4.RELEASE_IMAGE):
        assert from_ext4.approved(signed,None)
        assert not from_ext4.approved(signed,'0'*64)
    assert not from_ext4.approved('0'*64,None)
    assert from_ext4.approved('1'*64,'1'*64)
    # A local sudo process may allocate a PTY. The parent's kernel tty_nr
    # must still identify J1. A remote PTY with no J1 ancestor is insufficient.
    with patch.object(setup.os,'getpid',return_value=42), \
         patch.object(Path,'stat',return_value=SimpleNamespace(st_mode=stat.S_IFCHR,st_rdev=1234)):
        for tty,expected in ((1234,True),(981,False)):
            chain=['42 (command ) name) S 32 32 32 981 0',f'32 (sudo) S 1 1 1 {tty} 0']
            with patch.object(Path,'read_text',side_effect=chain):
                assert setup.on_console() is expected
    row=passive_fixture()
    def verify(r):
        return setup.passive(r,'b'*64,'a'*64,decoder.CALIBRATION)
    assert verify(row)=='d'*64
    bad=[('state','READY'),('release','c'*64),('boot','c'*64),('protection.states',[1]),
         ('protection.kernel.cis',[[0,1]]),('protection.kernel.power',[1]),
         ('protection.kernel.dma',[[1]]),('protection.kernel.binding',[]),
         ('protection.max_gap_ms',800),('protection.peak.G3D',76000),
         ('protection.peak.LITTLE0',10000),('protection.peak.LITTLE1',4999),
         ('protection.missing_gpu',80),('result.queue_test.seconds',4),
         ('result.queue_test.peak',33),('result.screen.renderer.gpu',17),
         ('result.screen.proofs',[0]*8),('result.screen.benchmark.sha256',''),
         ('result.screen.shown',191),('result.inferences',55),('result.gpu.type',2)]
    for path,value in bad:
        r=copy.deepcopy(row)
        keys=path.split('.')
        node=r
        for k in keys[:-1]:
            node=node[k]
        node[keys[-1]]=value
        refuse(lambda:verify(r))
    with tempfile.TemporaryDirectory() as d:
        base=Path(d)
        path=base/'bad'
        path.write_bytes(b'not an image')
        refuse(lambda:from_ext4.check_input(path,from_ext4.LAB_IMAGE))
        # A correctly sized sparse host file still cannot be a symlink.
        with path.open('wb') as f:
            f.truncate(from_ext4.SIZE)
        alias=base/'link'
        alias.symlink_to(path)
        refuse(lambda:from_ext4.check_input(alias,from_ext4.LAB_IMAGE))
        refuse(lambda:from_ext4.check_input(path,''))
        sums=base/'SHA256SUMS'
        for name in ('../login','/absolute','ok\n'+'a'*64+'  ok'):
            sums.write_text('a'*64+'  '+name+'\n')
            refuse(lambda:kit.catalog(sums))
        state=base/'state'
        state.mkdir(mode=0o700)
        app=base/'app'
        app.mkdir()
        (app/'policy.json').write_text('{"notes":{}}')
        wants=base/'multi-user.target.wants'
        wants.mkdir()
        (base/'e850-dvs.service').touch()
        link=wants/'e850-dvs.service'
        dev=SimpleNamespace(BOOT_FILES={},environment=lambda:'c'*64,storage=lambda:None,
                            command=lambda *args:('enabled' if 'is-enabled' in args else
                                                 'active' if 'is-active' in args else 'inactive'))
        def noop(*args):
            pass
        guard=SimpleNamespace(MODULE=base,CAMERA_MODULES=('camera',),unowned=noop,state=noop,
                              rail=noop,rail_path=lambda:None,modules=noop,idle=noop,cis=lambda:0)
        run=base/'run'
        run.mkdir()
        (run/'status.json').write_text(json.dumps(row))
        (run/'simulated.png').touch()
        # The real selector's locking/atomic update is exercised in the temp
        # directory. Replace only root ownership, the board and heartbeat.
        def local_update(before,after,boot):
            result=selector.update(before,after,boot,path=state)
            selector.atomic(run/'heartbeat.json',dict(selection=result))
            return result
        sel=SimpleNamespace(STATE=state,RUN=run,locked=lambda:selector.locked(state),
                            atomic=selector.atomic,directory_sync=selector.directory_sync,
                            safe=noop,check_heartbeat=noop,update=local_update,load=lambda:selector.load(state))
        with patch.multiple(setup,ROOT=app,WANTS=wants,LINK=link,RELEASE='b'*64,platform=noop), \
             patch.multiple(selector,safe=noop,trusted=noop), \
             patch('builtins.input',side_effect=['e'*64,'S5KRC1S','c'*64,'S5KRC1S','c'*64,'S5KRC1S']):
            refuse(lambda:setup.prepare('1'*64,dev,guard,sel))
            assert not list(state.iterdir()) and not link.is_symlink()
            setup.prepare('1'*64,dev,guard,sel)
            refuse(lambda:setup.prepare('1'*64,dev,guard,sel))
            pending=sel.load()
            assert pending['phase']=='TRIAL' and pending['generation']==0
            first=selector.update(pending,'TESTING','a'*64,path=state,new_boot=True)
            tested=selector.update(first,'TESTED','a'*64,path=state)
            assert selector.choose(tested,'2'*64,'b'*64)=='HOLD'
            with patch.object(setup,'verify',return_value='d'*64):
                setup.confirm('a'*64,dev,guard,sel)
                refuse(lambda:setup.confirm('a'*64,dev,guard,sel))
            ready=sel.load()
            assert ready['phase']=='READY' and selector.choose(ready,'2'*64,'b'*64)=='HOLD'
            armed=selector.update(ready,'ARMED','a'*64,path=state)
            assert selector.choose(armed,'2'*64,'b'*64)=='STARTING'
    print('HOST_MOCK_ONLY',len(bad),'PASSIVE_REJECTIONS_AND_ENROLMENT_OK',flush=True)


def check(folder,tree):
    folder,pins=kit.inventory(folder)
    meta=json.loads((folder/'build.json').read_bytes())
    assert kit.digest(ROOT/'tools/release_image.py')==meta['assembler_sha256']
    assert kit.digest(ROOT/'tools/image_setup.py')==meta['setup_template_sha256']
    for k in (kit.RAW,kit.SPARSE):
        assert kit.digest(folder/k)==pins[k]
    for mode in ('verify','boot'):
        script=(folder/('u-boot-'+mode+'.txt')).read_text()
        assert 'e850.storage='+mode+' ' in script and script.count('ext4load mmc 0:18 ')==3
        assert all(line.startswith('setenv ') and len(line)<240 for line in script.splitlines())
        assert 'saveenv' not in script and 'env save' not in script and 'mmc write' not in script
    print('IMAGE_AND_TRANSFER_HASHES_OK',len(pins),flush=True)
    if not tree:
        return
    tree=tree.resolve(strict=True)
    need(tree.name=='tree' and tree.parent.parent==folder.parent,'image tree pairing')
    entries=json.loads((folder/'installed-files.json').read_bytes())
    for name,(kind,mode,value) in entries.items():
        p=tree/name
        assert p.is_relative_to(tree) and '..' not in p.parts
        assert stat.S_IMODE(p.lstat().st_mode)==mode,name
        if kind=='link':
            assert os.readlink(p)==value,name
        elif kind=='file':
            assert kit.digest(p)==value,name
        else:
            assert kind=='dir' and not p.is_symlink() and p.is_dir(),name
    app=tree/'opt/e850-dvs'
    table=json.loads((app/'manifest.json').read_bytes())['files']
    assert set(p.name for p in app.iterdir())==set(table)|{'manifest.json'}
    assert all(kit.digest(app/n)==v for n,v in table.items())
    binding=json.loads((app/'platform.json').read_bytes())
    assert all(kit.digest(tree/n[1:])==pin for n,pin in binding.items())
    assert binding['/'+from_ext4.BOOT[1]]==BOARD_DTB
    assert not list((tree/'var/lib/e850-dvs').iterdir())
    assert meta['dvs_manifest'] in (tree/CONTROL).read_text() and '@DVS_MANIFEST@' not in (tree/CONTROL).read_text()
    assert len(json.loads((app/'startup-plan.json').read_bytes())['modules'])==19
    assert not (tree/'etc/systemd/system/multi-user.target.wants/e850-dvs.service').is_symlink()
    for path in ('opt/e850-remote/access-pair','etc/wpa_supplicant/wpa_supplicant-wlan0.conf',
                 'etc/ssh/e850-authorized-keys','opt/e850-hdmi-init/authorized'):
        assert not os.path.lexists(tree/path),path
    assert not list((tree/'etc/ssh').glob('ssh_host_*'))
    assert not (tree/'etc/machine-id').read_bytes().strip()
    # Use a disposable unit search path. Never enable anything in the image.
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d)/'etc/systemd/system'
        directory=folder/'multi-user.target.wants'
        directory.mkdir(parents=True)
        unit='e850-dvs.service'
        (folder/unit).write_bytes((tree/'etc/systemd/system'/unit).read_bytes())
        for state in ('disabled','enabled'):
            if state=='enabled':
                (directory/unit).symlink_to('../'+unit)
            r=subprocess.run(['systemctl','--root='+d,'is-enabled',unit],
                             capture_output=True,timeout=10,text=True)
            assert (r.returncode==0)==(state=='enabled') and r.stdout.strip()==state and not r.stderr,r
    for key in ('panel.py','device_health.py','gpu.py'):
        assert (app/key).stat().st_mode&0o004
    units=tree/'etc/systemd/system'
    assert b'ConditionPathExists=/var/lib/e850-dvs/selection.json' in (units/'e850-dvs.service').read_bytes()
    for unit in selector.BLOCKED:
        if unit!='e850-hdmi.service':
            assert b'ConditionPathExists=!/etc/systemd/system/e850-platform.service.d/' in (
                units/(unit+'.d')/selector.DROPIN).read_bytes()
    proc=subprocess.run(['systemd-analyze','verify','--root='+str(tree),'e850-dvs.service',
                        'e850-platform.service','e850-poweroff@e850.service','e850-isp@e850.service',
                        'e850-isp-icon@e850.service','e850-hdmi-init.service'],capture_output=True,timeout=90)
    assert proc.returncode==0 and not proc.stderr,proc.stderr[:400]
    print('PROFILE_TREE_AND_UNITS_OK',len(entries),len(binding),flush=True)
    subprocess.run(['qemu-aarch64-static','-L',tree,tree/'usr/bin/python3.11','-IB',
                    ROOT/'tests/image_replay.py',tree],check=True,timeout=220)


def main():
    need(__debug__,'do not disable assertions')
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--image',type=Path)
    cli.add_argument('--tree',type=Path)
    args=cli.parse_args()
    need(args.image or not args.tree,'tree requires image')
    fixture()
    if args.image:
        check(args.image,args.tree)


if __name__=='__main__':
    main()
