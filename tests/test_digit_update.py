"""Run the desktop deployment against disposable files. No device or service access."""
import contextlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
import rollout
import installer
import device_health as health
import digit_update as u
from test_selector import fake_files,reject


def exercise(base,fault,fix=False):
    sel=fake_files(base)
    run,store,root=sel.RUN,sel.STATE,sel.ROOT
    run.mkdir(mode=0o700)
    store.mkdir(mode=0o700)
    root.mkdir(mode=0o755)
    blob,checksum,new=rollout.package('install')
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        z.extractall(root)
    manifest=json.loads((root/'manifest.json').read_bytes())
    changed=('boot.py','panel.py') if fix else ('boot.py','motion.py','panel.py','pipeline.py','decoder.py','events.so')
    for name in changed:
        (root/name).write_bytes(b'prior')
        manifest['files'][name]=health.actual(root/name)
    sel.atomic(root/'manifest.json',manifest)
    old=sel.manifest()
    current=dict(phase='STOPPED',release=old,boot=u.BOOT,generation=71)
    sel.atomic(store/'selection.json',current)
    sel.atomic(run/'heartbeat.json',dict(selection=current,clock=time.monotonic()))
    prior=run/'stopped-68'
    prior.mkdir(mode=0o700)
    marks=['marker'+str(i) for i in range(5)]
    raw=('\n'.join(marks)+'\n').encode()
    (prior/'events.kmsg').write_bytes(raw+b'extra after stop\n')
    k=dict(binding=marks,power=[1,0],dma=[[2,'on'],[10652,'off']],cis=[[i,i+1] for i in range(5)],
           hash=health.digest(raw),bytes=len(raw),saved=len(raw))
    g=dict(kernel=k,peak={'cpu':56000},history=[0,2222,80000,4],states=[5],max_gap_ms=102,done=True)
    common=dict(boot=u.BOOT,state='STOPPED',release=old,protection=g)
    sel.atomic(prior/'status.json',dict(**common,start=66,source='power',
               stats=dict(verified=True,counters=dict(buffers=1920))))
    (run/'events.kmsg').write_bytes(raw)
    sel.atomic(run/'status.json',dict(**common,start=69,source='icon',stats=dict(verified=True,
               counters=dict(rows=10650*128,buffers=10650,error=0,elapsed_us=542170121)),
               screen=dict(shown=8989,renderer=dict(compared=568))))
    status=health.actual(run/'status.json')
    desktop=run.parent/'e850-desktop-e850'
    desktop.mkdir(mode=0o700)
    (desktop/'dvs-transfer-sample').write_bytes(blob)
    if fault=='incomplete':
        (prior/'events.kmsg').write_bytes(raw[5:])
    if fault=='status':
        status='0'*64
    service='e850-dvs.service'
    props=dict(Restart='no',SendSIGKILL='no',RuntimeDirectoryPreserve='yes',Result='success',
               MainPID='123',ActiveState='active')
    gen=74 if fix else 72
    expected=['start'] if fix else ['stop','start']
    if fix:
        props.update(MainPID='0',ActiveState='failed',Result='exit-code',DropInPaths='')
        current=dict(current,generation=73,phase='FAILED')
        sel.atomic(store/'selection.json',current)
        archived=store/'desktop-71'
        run.rename(archived)
        archive={str(p.relative_to(archived)):health.actual(p) for p in archived.rglob('*') if p.is_file()}
        sel.atomic(store/'desktop-consumed-72.json',dict(selection=dict(current,generation=72,phase='STOPPED'),
                   retained=archive['stopped-68/events.kmsg'],files=archive))
        run.mkdir(mode=0o700)
        (run/'events.kmsg').write_bytes(raw)
        sel.atomic(run/'failure.json',dict(at='STOPPED',boot=u.BOOT,first='RuntimeError: X11 panel IPC closed'))
        sel.atomic(run/'protection.json',dict(g,kernel=dict(k,power=[],dma=[],cis=[])))
        files={p.name:health.actual(p) for p in run.iterdir()}
        if fault=='archive':
            (archived/'status.json').write_bytes(b'changed')
    ops=[]
    def checked(command,check,timeout):
        assert command[0]=='/usr/bin/systemctl' and command[2]==service and check and timeout<=35
        ops.append(command[1])
        if ops==['stop']:
            props.update(MainPID='0',ActiveState='inactive')
            sel.atomic(run/'protection.json',g)
            if fault=='shutdown':
                props['Result']='failed'
        else:
            assert ops==expected and sel.manifest()==new
            assert sel.load()==dict(current,generation=gen,phase='STOPPED',release=new)
            assert (store/f'desktop-review-{gen}.json').is_file()
            props.update(MainPID='432',ActiveState='active')
            run.mkdir(mode=0o700)
            sel.atomic(run/'heartbeat.json',dict(selection=sel.load(),clock=time.monotonic()))
            passive=dict(g,kernel=dict(k,power=[1] if fault=='power' else [],dma=[],cis=[]))
            sel.atomic(run/'display.json',dict(protection=passive,queue=dict(peak=3,words=8388608,bands=4),
                       screen=dict(shown=1,renderer=dict(compared=6))))
    def installed(release):
        assert sel.manifest()==release
        return sel.load()
    def exclusive():
        if fault=='busy':
            raise BlockingIOError('busy')
        return contextlib.nullcontext()
    noop=lambda *a:None
    app=SimpleNamespace(selector=sel,ROOT=root,RUN=run,STATE=store,SERVICE=service,props=lambda _:props,
             installed=installed,original=noop,check_shutdown=noop,no_sessions=noop,units=noop,
             PUBLIC=installer.PUBLIC,create=installer.create,new_directory=installer.new_directory,
             capture=SimpleNamespace(exclusive=exclusive))
    body=u.CHECK+u.staging.UNPACK+u.repair.SWAP+(u.INSPECT+u.CORRECT if fix else u.INSTALL)
    body=body.replace("Path('/run/e850-desktop-e850')",'desktop_path')
    body=body.replace('st_uid==1000','st_uid==os.getuid()')
    result={}
    env=dict(Path=Path,stat=stat,os=os,re=re,json=json,time=time,actual=health.actual,digest=health.digest,
        TOKEN='sample',EXPECTED_BOOT=u.BOOT,STATUS=status,RELEASE=old,NEW=new,SIZE=len(blob),SHA=checksum,
        FAULT='fault',BENIGN='benign',OV_ARGS='',hardware=noop,state=noop,csi=noop,cis=lambda:5,
        rail_path=noop,modules=noop,storage=noop,unowned=noop,idle=noop,kmsg=lambda *a:g['history'],
        need=health.need,trusted_application=lambda:app,run_checked=lambda task,_:task(result),
        desktop_path=desktop,command=lambda *args:props[args[-2]],subprocess=SimpleNamespace(run=checked))
    if fix:
        def command(*args):
            if args[0]=='journalctl':
                return 'Traceback (most recent call last): View(tk,sock) RuntimeError: E850 X11 geometry'
            if args[1]=='--failed':return service
            if args[1]=='show':return props[args[-2]]
            return ''
        env.update(command=command,FILES=files,ARCHIVE=archive,PANEL=rollout.viewer_files()['panel.py'])
    def go():
        exec(compile(body,'mock-install','exec'),env)
    with patch.object(installer,'selector',sel):
        if fault:
            reject(go,dict(status='unreviewed desktop',incomplete='earlier binding',busy='busy',
                        shutdown='service shutdown',power='passive sensor',archive='earlier archive')[fault])
            if fault!='power':
                assert sel.manifest()==old and sel.load()==current
                assert ops==(['stop'] if fault=='shutdown' else [])
        else:
            go()
            assert ops==expected and result['phase']=='STOPPED' and result['generation']==gen
            if fix:
                assert health.actual(store/'failure-73/failure.json')==files['failure.json']
            assert health.actual(store/'desktop-71/status.json')==status
            assert health.actual(root.with_name('.e850-dvs-before-'+old[:16])/'manifest.json')==old


if __name__=='__main__':
    os.umask(0o077)
    for case in (None,'archive'):
        with tempfile.TemporaryDirectory(dir=ROOT/'build') as work:
            exercise(Path(work),case,True)
    print('DIGIT_CORRECTION_MOCK_PASS transitions=73:74 faults=1 hardware=0',flush=True)
    for case in (None,'status','incomplete','busy','shutdown','power'):
        with tempfile.TemporaryDirectory(dir=ROOT/'build') as work:
            exercise(Path(work),case)
    print('DIGIT_UPDATE_MOCK_PASS transitions=71:72 faults=5 hardware=0')
