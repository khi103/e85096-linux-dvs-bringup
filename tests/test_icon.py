"""Local fixture for same-boot DVS control. Never accesses real X11 or hardware."""
import os
import json
from pathlib import Path
import io
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tests'),str(ROOT/'tools'),str(ROOT/'tools/runtime')]
import boot
import sensor_report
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
                          meter=SimpleNamespace(value=dict(temps=dict(G3D=44000,LITTLE0=42000,LITTLE1=62000))),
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
        assert switch.request(b'toggle')=='COOLING' and not switch.take()
        guard.meter.value['temps']['LITTLE1']=61000
        reject(lambda:sel.manual_start(stopped,(stopped,0)),'invalid desktop')
        assert switch.request(b'toggle')=='STARTING'
        assert switch.request(b'toggle')=='BUSY'
        start=boot.standby(guard,shutdown,False)
        assert start==dict(stopped,generation=37,phase='STARTING') and not switch.take()
        assert sel.choose(start,'3'*64,start['release'])=='HOLD'
        reject(lambda:sel.manual_start(stopped,(stopped,time.monotonic())),'invalid desktop')
        live=sel.update(start,'LIVE',guard.boot)
        assert switch.request(b'counters')=='UNAVAILABLE'
        doc=dict(state='LIVE',release=live['release'],boot=guard.boot,source='icon',start=37,
                 stats=dict(verified=True,windows=3,directions={'right':3},zones=[0,0,0,0,0,3,0,0,0],
                            polarities={'on':3},counters=dict(buffers=16,rows=2048,on=1000,off=20,
                                                           elapsed_us=185000,error=0)),
                 screen=dict(shown=3,renderer=dict(preferred='CPU',gpu=7,compared=7)),
                 protection=dict(done=False,kernel=dict(power=[1],dma=[[2,'on']]),
                                 peak={'CPU':43000},max_gap_ms=106),queue=dict(peak=1))
        sel.atomic(sel.RUN/'status.json',doc)
        msg=switch.request(b'counters')
        assert len(msg)<2048 and json.loads(msg)['directions']=={'right':3}
        row=json.loads(msg)
        row.update(view_us=30000,card=dict(located=3,digits=[0]*7+[2,0,0],paired=2,
                                            recent=[[2,7,1],[3,7,2]]))
        sensor_report.classifications(row)
        for readings in ([[3,7,1],[2,7,2]],[[2,7,4]],[[2,8,0]],[[0,7,0]],[[1,True,0]]):
            with TestCase().assertRaisesRegex(ValueError,'digit history'):
                sensor_report.classifications(dict(row,card=dict(row['card'],recent=readings)))
        with TestCase().assertRaisesRegex(ValueError,'digit totals'):
            sensor_report.classifications(dict(row,card=dict(row['card'],paired=3)))
        with patch.object(time,'time',return_value=time.time()+16):
            assert switch.request(b'counters')=='UNAVAILABLE'
        sel.atomic(sel.RUN/'status.json',dict(doc,start=34))
        assert switch.request(b'counters')=='UNAVAILABLE'
        sel.atomic(sel.RUN/'status.json',doc)
        assert switch.request(b'on')=='BUSY' and not stop.is_set()
        assert switch.request(b'off')=='STOPPING' and stop.is_set()
        assert switch.request(b'counters')=='UNAVAILABLE'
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
    watch.remember('analysis',RuntimeError('first'),tag=981)
    watch.remember('watchdog',RuntimeError('cleanup'))
    watch.remember('acquisition',RuntimeError('close'),vc0=982)
    assert watch.incident['error']=='RuntimeError: first' and watch.incident['tag']==981
    assert watch.incident['context']['acquisition']['vc0']==982


def display(base):
    def layout(sw,sh,x=14,y=43,w=766,h=500,mapped=True):
        panel.check_geometry(SimpleNamespace(winfo_screenwidth=lambda:sw,winfo_screenheight=lambda:sh,
             winfo_rootx=lambda:x,winfo_rooty=lambda:y,winfo_width=lambda:w,winfo_height=lambda:h,
             winfo_ismapped=lambda:mapped))
    for width in (800,801,1024):
        layout(width,600)
    for bad in [dict(x=-1),dict(w=765),dict(y=101),dict(mapped=False),dict(x=36),dict(h=501)]:
        reject(lambda:layout(801,600,**bad),'X11 geometry')
    incoming=io.BytesIO(b'READY20A1XD')
    link=panel.Link(SimpleNamespace(recv=incoming.read),base)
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
            path.write_bytes(panel.ICON.replace(b'Name=DVS\n',b'Name=DVS On-Off\n'))
            panel.launcher(True)
            assert path.read_bytes()==panel.ICON
            path.write_bytes(b'personal')
            reject(lambda:panel.launcher(True),'existing launcher')
            assert path.read_bytes()==b'personal'


def meter():
    meter=p.Meter()
    def sample(active,suspended,cpu=546000,clock=377000):
        rows=['cpu',cpu,1586000,clock,active,suspended]
        meter.last=0
        if meter.pm:
            meter.pm=(0,*meter.pm[1:])
        with patch.object(p,'read',side_effect=list(map(str,rows))) as read:
            meter.sample({})
            assert all(str(arg.args[0]).split('/')[-1]!='utilization' for arg in read.call_args_list)
        return meter.value['gpu']
    assert sample(306,258553,clock=0) is None
    assert sample(306,259038,clock=0)==0
    assert sample(466,259378)==32
    assert meter.missing_gpu==1 and meter.max_gpu==32 and meter.max_clock==377000
    assert sample(966,259378)==100
    for cpu in (0,2002001):
        reject(lambda:sample(990,259402,cpu=cpu),'CPU clock')
    for clock in (1001001,-1):
        reject(lambda:sample(990,259402,clock=clock),'GPU clock')
    for pair in [(966,259378),(965,259379),(967,259377)]:
        reject(lambda:sample(*pair),'invalid GPU PM interval')
    reject(lambda:sample(-1,259379),'negative GPU PM time')


if __name__=='__main__':
    with patch.object(p,'cpu_times',return_value=[(0,0)]*8):
        meter()
    with tempfile.TemporaryDirectory() as d:
        exercise(Path(d))
        display(Path(d))
    print('DESKTOP_MOCK_PASS manual_start=1 blocked=6 stale=3 archive=1 focus=1 serial=0')
