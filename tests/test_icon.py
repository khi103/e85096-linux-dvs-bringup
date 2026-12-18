"""Local fixture for same-boot DVS control. Never accesses real X11 or hardware."""
import os
from pathlib import Path
import socket
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tests'),str(ROOT/'tools'),str(ROOT/'tools/runtime')]
import boot
import panel
import protection as p
from test_selector import fake_files,reject


def exercise(base):
    sel=fake_files(base)
    sel.RUN.mkdir(mode=0o700)
    sel.STATE.mkdir(mode=0o700)
    stopped=dict(phase='STOPPED',boot='1'*64,generation=36,release='2'*64)
    sel.manifest=lambda:stopped['release']
    sel.boot_id=lambda:stopped['boot']
    save=lambda row:sel.atomic(sel.STATE/'selection.json',row)
    pulse=lambda row:sel.atomic(sel.RUN/'heartbeat.json',dict(selection=row,clock=time.monotonic()))
    guard=SimpleNamespace(boot=stopped['boot'],check=lambda:None,checkpoint=lambda:None,
                          rail='mock',done_stream=True)
    stop,shutdown=threading.Event(),threading.Event()
    switch=boot.Switch(guard,stop,shutdown)
    guard.switch=switch
    with patch.multiple(boot,selector=sel,RUN=sel.RUN),patch.multiple(p,cis=lambda:5,
             idle=lambda _:None,unowned=lambda:None):
        for phase in ('ARMED','HOLD','READY','FAILED','TESTED','STARTING'):
            save(dict(stopped,phase=phase))
            assert switch.request(b'toggle')=='BUSY' and not switch.take()
        save(stopped)
        pulse(stopped)
        assert switch.request(b'status')=='STOPPED 36'
        assert switch.request(b'other')=='UNKNOWN'
        assert switch.request(b'off')=='BUSY' and not stop.is_set()
        reject(lambda:sel.manual_start(stopped,(stopped,0)),'invalid desktop')
        assert switch.request(b'toggle')=='STARTING'
        assert switch.request(b'toggle')=='BUSY'
        start=boot.standby(guard,shutdown,False)
        assert start==dict(stopped,generation=37,phase='STARTING') and not switch.take()
        assert sel.choose(start,'3'*64,start['release'])=='HOLD'
        reject(lambda:sel.manual_start(stopped,(stopped,time.monotonic())),'invalid desktop')
        live=sel.update(start,'LIVE',guard.boot)
        assert switch.request(b'on')=='BUSY' and not stop.is_set()
        assert switch.request(b'off')=='STOPPING' and stop.is_set()
        assert switch.request(b'off')=='BUSY'
        stopped=sel.update(live,'STOPPED',guard.boot)
        reject(lambda:switch.request(b'on'),'heartbeat')
        pulse(stopped)
        assert switch.request(b'on')=='STARTING'
        pending=switch.take()
        sel.atomic(sel.RUN/'failure.json',dict(error='fixture'))
        reject(lambda:sel.manual_start(stopped,pending),'invalid desktop')
        shutdown.set()
        assert switch.request(b'on')=='UNAVAILABLE'
    watch=p.Guard(guard.boot,dict(fault='never',benign='never'),sel.RUN,'LIVE')
    watch.out=(sel.RUN/'events.kmsg').open('xb',buffering=0)
    watch.out.write(b'old fixture')
    watch.records=p.Records(watch.policy,watch.out)
    watch.records.last=555
    watch.records.binding=list(range(5))
    watch.records.transitions=[[0,1]]
    watch.done_stream=True
    watch.checkpoint=watch.drain=lambda:None
    watch.rail=0
    watch.policy['notes']={}
    with patch.multiple(p,cis=lambda:5,idle=lambda _:None,unowned=lambda:None,modules=lambda *a:None):
        watch.restart(39)
    assert watch.rest==5 and watch.records.last==555 and not watch.done_stream
    assert watch.records.binding==list(range(5)) and not watch.records.transitions
    assert (sel.RUN/'stopped-39/events.kmsg').read_bytes()==b'old fixture'
    watch.out.close()


def display(base):
    a,b=socket.socketpair()
    with a,b:
        b.sendall(b'READY20A1XD')
        link=panel.Link(a,base)
        assert link.mode==1 and link.next()==b'A' and link.mode==0 and not link.stopped
        assert link.next()==b'D' and link.stopped and link.mode==1
    rgb=bytes([9,21,34,37,233,222,249,109,90])*(panel.N//9)
    assert panel.focus(rgb)==bytes([0]*3+[245]*6)*(panel.N//9)
    desktop=base/'session/workspace/Desktop'
    for path in (desktop.parent.parent,desktop.parent,desktop):
        path.mkdir(mode=0o700)
    with patch.object(panel,'DESKTOP',desktop),patch.object(panel.os,'geteuid',return_value=1000):
        if os.getuid()==1000:
            panel.launcher(True)
            panel.launcher()
            path=desktop/'DVS.desktop'
            path.write_bytes(b'personal')
            reject(lambda:panel.launcher(True),'existing launcher')
            assert path.read_bytes()==b'personal'


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        exercise(Path(d))
        display(Path(d))
    print('DESKTOP_MOCK_PASS manual_start=1 blocked=6 stale=3 archive=1 focus=1 serial=0')
