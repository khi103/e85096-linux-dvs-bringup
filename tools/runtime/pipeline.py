"""Sensor-time pipeline. The synthetic path cannot open a camera or activate a profile."""
from collections import Counter
from contextlib import contextmanager
import gzip
import json
from pathlib import Path
import queue
import threading
import time

import capture
import decoder
from device_health import actual, need
import gpu
import motion
import panel
import protection

HERE=Path(__file__).resolve().parent
SAMPLES='3315e64c1d82116426f0f39659a0db572d160aec288eac29ed5565eb0561f9e5'
MODEL='204455106cb59d3a916557ac521c1e9e215cee827031f0205f84190c361e1199'
REPLAY_TOTALS=dict(buffers=183,rows=23424,words=545124,on=474932,off=474772,supported=869665,
                   columns=237426,refs=23424,subs=23424,ends=23424,wraps=1,min_step=494,max_step=494,
                   elapsed_us=11570962,prefix=0,error=0)
PROOFS=(19,43,67,91,115,139,163,187)


class Engine:
    def __init__(self,lib,guard,simulated,parser=None):
        self.decoder=parser if parser is not None else decoder.Decoder(lib)
        self.classifier=motion.Motion(lib)
        self.card=motion.Card(lib) if not simulated else None
        self.previous_display=None
        self.hold=None
        self.guard=guard
        self.simulated=simulated
        self.seen=Counter()
        self.directions=Counter()
        self.polarities=Counter()
        self.zones=[0]*9
        self.last_action=None
        self.verified=False
        self.first_tag=None
        self.previous=None
        self.rate=0.
        self.span=time.monotonic()
        self.begin=None
        self.prior=0
        self.minimum=None
        self.maximum=0
        self.first_live=None

    def feed(self,payload,tag=None,draining=False):
        self.guard.check()
        frames=self.decoder.feed(payload)
        metrics=self.decoder.metrics()
        now=time.monotonic()
        if not self.simulated:
            need(tag is not None and (self.previous is None or tag==(self.previous+1)&0xffffffff),
                 'physical tag continuity')
            if self.previous is None:
                self.first_tag=tag
                self.begin=now
            self.previous=tag
            if not self.verified and self.decoder.verified():
                self.guard.checkpoint()
                rec=self.guard.records
                need(rec.format==1 and rec.settle and rec.group and len(rec.dma)==1 and
                     self.first_tag==rec.dma[0][0],'first frame versus CSI start')
                self.verified=True
                self.first_live=metrics['buffers']
            if not self.verified and not draining:
                need(metrics['buffers']<128 and now-self.begin<12,'no confirmed sensor events')
        if now-self.span>=.52:
            self.rate=(metrics['buffers']-self.prior)/(now-self.span)
            self.span,self.prior=now,metrics['buffers']
        for frame in frames:
            if frame.us%60000:
                # Publish the intermediate 30 ms view with the last complete
                # analysis. Missing history is left blank on the first half.
                if self.previous_display is not None:
                    yield dict(self.previous_display,us=frame.us),frame.pixels
                continue
            action=self.classifier.step(frame)
            label=action['label']
            self.seen[label]+=1
            self.directions[action['direction']]+=1
            self.polarities[action['polarity']]+=1
            if action['zone'] is not None:
                self.zones[action['zone']]+=1
            if label in motion.LABELS:
                self.last_action=(frame.us,label)
            events=frame.on+frame.off
            self.minimum=events if self.minimum is None else min(events,self.minimum)
            self.maximum=max(self.maximum,events)
            if self.simulated:
                mode='REPLAY'
                hint='Synthetic events   /   Camera off'
                link=f"Simulated  ·  {metrics['buffers']} buffers"
                ix=(frame.us//60000-1)//24
                if label in motion.LABELS:
                    need(label==motion.LABELS[ix],'unexpected fixture candidate')
            else:
                mode='LIVE' if self.verified else 'CHECK'
                hint='Sensor events   /   CTRL + Q to end' if self.verified else 'Verifying the stream'
                link=f"CRC 0   ·   {metrics['buffers']:,} buffers"
            if draining:
                hint='Returning buffers'
            d=dict(mode=mode,hint=hint,link=link,label=label,box=action['box'],
                   direction=action['direction'],zone=action['zone'],polarity=action['polarity'],
                   on_percent=round(100*frame.on/max(1,events)),
                   on=round(frame.on/.06),off=round(frame.off/.06),
                   kept=round(100*frame.kept/max(1,events)),buffers_s=round(self.rate,1),
                   us=frame.us)
            if self.last_action and frame.us-self.last_action[0]<1000000:
                d['previous']=self.last_action[1]
            if self.card:
                readout=self.card.step(frame.us,frame.grid)
                d['card']=readout
                if readout and readout['number'] is not None and readout['move']:
                    self.hold=(frame.us,readout)
                if not readout and self.hold and frame.us-self.hold[0]<=240000:
                    d['last_card']=self.hold[1]
                self.previous_display=d
            yield d,frame.pixels

    def summary(self):
        return dict(counters=self.decoder.metrics(),windows=self.decoder.windows,
                    **(dict(view_us=30000,card=self.card.summary()) if self.card else {}),
                    directions=dict(self.directions),polarities=dict(self.polarities),zones=self.zones[:],
                    inferences=self.classifier.count,labels=dict(self.seen),first=self.first_tag,
                    last=self.previous,first_live=self.first_live,verified=self.verified,
                    events_range=[self.minimum,self.maximum],max_decode_us=self.decoder.maximum_ns//1000)


class Screen:
    def __init__(self,renderer,link,guard):
        self.renderer=renderer
        self.link=link
        self.guard=guard
        self.fps=0.
        self.start=time.monotonic()
        self.prior=0

    def show(self,meta,pixels):
        self.guard.check()
        t=time.monotonic()
        if t-self.start>=.5:
            self.fps=round((self.link.sequence-self.prior)/(t-self.start),1)
            self.start,self.prior=t,self.link.sequence
        if pixels is None:
            rgb=bytes((9,21,34))*decoder.PIXELS
        else:
            rgb=self.renderer.render(pixels)
        data=dict(meta,hw=self.guard.meter.value,fps=self.fps,renderer=self.renderer.stats())
        test=meta['mode']=='REPLAY' and meta['us']//60000 in PROOFS
        self.link.show(data,rgb,verify=test,snapshot=test and meta['us']==19*60000)
        self.guard.check()

    def message(self,mode,hint):
        self.show(dict(mode=mode,hint=hint,link='Camera off',label='',box=[],on=0,off=0,
                       kept=0,buffers_s=0,us=0),None)

    def summary(self):
        return dict(shown=self.link.sequence,proofs=sorted(self.link.proofs),image=self.link.saved,
                    renderer=self.renderer.stats(),benchmark=self.renderer.benchmark)


@contextmanager
def ready(guard,folder,lib):
    guard.checkpoint()
    decoder.scrub_check(lib)
    guard.checkpoint()
    need(actual(HERE/'motion.json')==MODEL,'motion model digest')
    with gpu.service(folder) as client:
        guard.checkpoint()
        renderer=decoder.Renderer(lib,client,guard)
        renderer.calibrate()
        guard.checkpoint()
        with panel.window(folder) as link:
            yield Screen(renderer,link,guard)
        guard.checkpoint()
    guard.checkpoint()


def simulated(lib,guard,screen,fixture,stop):
    need(actual(fixture)==SAMPLES,'replay file')
    engine=Engine(lib,guard,True)
    start=time.monotonic()
    with gzip.open(fixture,'rb') as source:
        for _ in range(REPLAY_TOTALS['buffers']):
            need(not stop.is_set() and not screen.link.stopped,'replay cancelled')
            guard.check()
            data=source.read(decoder.DMA)
            for d,pixels in engine.feed(data):
                left=start+d['us']/1e6-time.monotonic()
                if left>0:
                    stop.wait(min(left,.1))
                need(time.monotonic()-start<45,'replay duration')
                screen.show(d,pixels)
        need(not source.read(1),'trailing fixture data')
    duration=round(time.monotonic()-start,3)
    result=engine.summary()
    totals=result['counters']
    need(all(totals[k]==v for k,v in REPLAY_TOTALS.items()) and engine.decoder.verified()
         and result['windows']==screen.link.sequence==192 and result['inferences']==56 and
         set(motion.LABELS)<=set(engine.seen),'replay event totals')
    need(screen.link.saved and len(screen.link.proofs)==len(PROOFS)
         and screen.renderer.compared==18 and screen.renderer.gpu_count>=18
         and not guard.records.power and not guard.records.transitions and not guard.records.dma,
         'screen, compute or sensor isolation evidence')
    result.update(seconds=duration,screen=screen.summary(),gpu=screen.renderer.gpu.info,source='generated')
    return result


def replay(boot,policy,folder,fixture,stop,profile='OV'):
    need(profile in ('OV','STANDBY'),'replay profile')
    lib=decoder.native()
    with capture.exclusive(), protection.Guard(boot,policy,folder,profile) as guard:
        with ready(guard,folder,lib) as screen:
            result=simulated(lib,guard,screen,fixture,stop)
    result['protection']=guard.summary()
    (folder/'replay.json').write_text(json.dumps(result,sort_keys=True)+'\n')
    return result


def hottest(guard):
    temps=guard.meter.value['temps']
    need(temps.keys()=={'LITTLE0','LITTLE1','G3D'} and
         all(type(v) is int and 5000<=v<76000 and v!=10000 for v in temps.values()),'TMU sample')
    return max(temps.values())


def display_period(t):
    # Only the viewer is paced. Keep packet checks, votes and the watchdog independent.
    return .12 if t>=69000 else .070 if t>=66000 else .042 if t>=63000 else .023


class Latest:
    """Discard only obsolete display requests. Decode and classification run on every window."""
    def __init__(self,screen,stop):
        self.q=queue.Queue(2)
        self.screen=screen
        self.stop=stop
        self.skipped=0
        self.error=None
        self.thread=threading.Thread(target=self.run,name='DVS viewer',daemon=True)

    def run(self):
        try:
            last=0.
            while True:
                item=self.q.get()
                if item is None:
                    return
                # A single DMA completion may release several slices. Do not
                # send them back-to-back or let the screen stall the decoder.
                delay=last+display_period(hottest(self.screen.guard))-time.monotonic()
                if delay>0 and not self.stop.is_set():
                    self.stop.wait(delay)
                last=time.monotonic()
                self.screen.show(*item)
                if self.screen.link.stopped:
                    self.stop.set()
                    return
        except BaseException as exc:
            self.error=exc
            self.stop.set()
        finally:
            try:
                if self.q.get_nowait() is not None:
                    self.skipped+=1
            except queue.Empty:
                pass

    def submit(self,item):
        if self.error is not None:
            raise self.error
        try:
            self.q.put_nowait(item)
        except queue.Full:
            try:
                self.q.get_nowait()
                self.skipped+=1
            except queue.Empty:
                pass
            self.q.put_nowait(item)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self,*_):
        if self.thread.is_alive():
            self.q.put(None,timeout=5)
        self.thread.join(5)
        need(not self.thread.is_alive(),'viewer busy')
        if self.error is not None:
            raise self.error


class Analysis:
    """Transfer owned byte copies in order. The sole V4L2 owner never waits for analysis."""
    def __init__(self,process,stop,*,physical=False):
        self.process=process
        self.stop=stop
        self.queue=queue.Queue(64)
        self.physical=physical
        self.paused=False
        self.thinned=0
        self.pressure=False
        self.error=None
        self.cancel=threading.Event()
        self.worker=threading.Thread(target=self.run,name='DVS decode',daemon=True)
        self.count=self.peak=self.delay=self.interval=self.previous=0

    def run(self):
        try:
            while True:
                item=self.queue.get()
                if item is None or self.cancel.is_set():
                    return
                when,payload,tag,drain=item
                self.delay=max(self.delay,time.monotonic_ns()-when)
                self.process(payload,tag,drain)
                self.count+=1
        except BaseException as exc:
            self.error=exc

    def stopping(self):
        if self.error is not None:
            raise self.error
        return self.stop.is_set() or self.pressure

    def submit(self,payload,tag,drain):
        self.stopping()
        need(type(payload) is bytes and len(payload)==decoder.DMA,'independent DMA copy')
        now=time.monotonic_ns()
        if self.previous:
            self.interval=max(self.interval,now-self.previous)
        self.previous=now
        try:
            self.queue.put_nowait((now,payload,tag,drain))
        except queue.Full as exc:
            raise RuntimeError('analysis queue full') from exc
        self.peak=max(self.peak,self.queue.qsize())
        # Reserve space for every outstanding device pair. Do not recycle a
        # ninth pair under pressure or silently discard a submitted payload.
        if self.peak>=self.queue.maxsize-capture.COUNT:
            self.pressure=True
        elif self.physical and self.peak>=32:
            # Stop recycling early. Even with all eight outstanding pairs,
            # a full drain stays strictly below the 56-entry fault boundary.
            self.paused=True
            self.stop.set()

    def display(self,us):
        # Classifications, event counters and integrity checks already ran.
        # Discard only obsolete display work while the consumer catches up.
        n=self.queue.qsize()
        divisor=8 if n>=16 else 4 if n>=8 else 2 if n>=4 else 1
        if (us//30000)%divisor:
            self.thinned+=1
            return False
        return True

    def stats(self):
        return dict(peak=self.peak,delay_us=self.delay//1000,interval_us=self.interval//1000,
                    bands=4)

    def __enter__(self):
        self.worker.start()
        return self

    def __exit__(self,kind,*_):
        if kind is not None:
            self.cancel.set()
        if self.worker.is_alive():
            try:
                self.queue.put(None,timeout=2)
            except queue.Full:
                self.cancel.set()
        self.worker.join(5)
        need(not self.worker.is_alive(),'analysis worker busy')
        if self.error is not None:
            raise self.error


def test_queue(guard,lib,stop):
    """Full RAW8 rows with 4 events per group. No device access."""
    import struct
    body=b''.join(struct.pack('>II',1<<26|i%960,1<<31|(i%90)<<18|0x0603)
                  for i in range(1022))+struct.pack('>I',1<<26)
    engine=Engine(lib,guard,True,decoder.Parallel(lib))
    def process(payload,tag,drain):
        need(engine.decoder.metrics()['buffers']==tag and not drain,'FIFO order')
        for _ in engine.feed(payload):
            guard.check()
    start=time.monotonic()
    with engine.decoder, Analysis(process,stop) as fifo:
        for tag in range(32):
            guard.check()
            need(not stop.is_set(),'queue test cancelled')
            rows=[]
            for i in range(tag*128,(tag+1)*128):
                ref,sub=divmod(i*494,1000)
                rows.append(struct.pack('>II',2<<26|ref,2<<26|1<<23|sub)+body+
                            struct.pack('>I',3<<26|(i%256)<<11))
            fifo.submit(b''.join(rows),tag,False)
            stop.wait(max(0,start+(tag+1)*.033-time.monotonic()))
    metrics=engine.decoder.metrics()
    need(fifo.count==metrics['buffers']==32 and metrics['on']==metrics['off']==2*1022*4096 and
         metrics['words']==8388608 and metrics['ends']==4096 and not metrics['error'] and
         not guard.records.power and not guard.records.dma and not guard.records.transitions,
         'dense stream proof')
    return dict(**fifo.stats(),words=metrics['words'],max_decode_us=engine.decoder.maximum_ns//1000,
                seconds=round(time.monotonic()-start,3))


def physical(guard,lib,screen,stop,save):
    engine=Engine(lib,guard,False,decoder.Parallel(lib,fast=True))
    updated=0.
    with engine.decoder, Latest(screen,stop) as latest:
        def consume(payload,tag,draining):
            nonlocal updated
            engine.decoder.preview(getattr(screen.link,'mode',1))
            for frame in engine.feed(payload,tag,draining):
                if not stop.is_set() and analysis.display(frame[0]['us']):
                    latest.submit(frame)
            if engine.verified and not stop.is_set() and time.monotonic()-updated>=5:
                updated=time.monotonic()
                save(dict(state='LIVE',stats=engine.summary(),screen=screen.summary(),
                          protection=guard.summary(),display_skips=latest.skipped+analysis.thinned,queue=analysis.stats(),
                          preview=engine.decoder.mode))
        need(not stop.is_set(),'cancelled before capture')
        def checked(payload,tag,draining):
            try:
                consume(payload,tag,draining)
            except BaseException as error:
                guard.remember('analysis',error,tag=tag,completed=analysis.count,queue=analysis.stats())
                raise
        with Analysis(checked,stop,physical=True) as analysis:
            cooling=False
            def stopping():
                nonlocal cooling
                if hottest(guard)>=72000:
                    cooling=True
                    stop.set()
                return analysis.stopping()
            try:
                n=capture.run(guard,lib,analysis.submit,stopping)
            except BaseException as error:
                guard.remember('stream',error,completed=analysis.count,queue=analysis.stats())
                raise
        need(not analysis.pressure,'analysis backlog, device queue drained')
    need(n==analysis.count==engine.decoder.metrics()['buffers'] and engine.verified,'physical completion')
    return dict(state='STOPPED',cooling=cooling,backlog_pause=analysis.paused,
                stats=engine.summary(),screen=screen.summary(),
                display_skips=latest.skipped+analysis.thinned,protection=guard.summary(),queue=analysis.stats(),
                preview=engine.decoder.mode)
