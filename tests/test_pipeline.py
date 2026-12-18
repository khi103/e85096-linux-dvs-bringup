"""Full host pipeline exercise, no device operations and no claims about X11 or Mali."""
from contextlib import ExitStack
import hashlib
from pathlib import Path
from types import SimpleNamespace
import sys
import threading
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/runtime')]
import decoder
import gpu
import pipeline
import panel


class Clock:
    def __init__(self):
        self.at=0.
    def monotonic(self):
        self.at+=.0001
        return self.at
    def is_set(self):
        return False
    def wait(self,n):
        self.at+=n


class Pretend:
    def __init__(self):
        self.meter=SimpleNamespace(value={'load':[3]*8})
        self.records=SimpleNamespace(power=[],transitions=[],dma=[])
        self.stopped=False
        self.sequence=0
        self.proofs=set()
        self.saved=None
        self.checks=0
    def check(self):
        self.checks+=1
    def show(self,data,rgb,verify,snapshot):
        self.sequence+=1
        assert data['us']==self.sequence*60000 and data['mode']=='REPLAY'
        assert len(rgb)==518400 and data['hw']['load']==[3]*8
        if verify:
            self.proofs.add(hashlib.sha256(rgb).hexdigest())
        if snapshot:
            assert data['label']=='walk' and self.saved is None
            self.saved='SIMULATION'


class Driver:
    def __init__(self,stack):
        self.info={'test':'API_DOUBLE'}
        self.impl=gpu.OpenCL(stack)
    def render(self,pixels):
        raw,ns=self.impl.render(pixels)
        return raw,100000000,ns


def main():
    fixture=Path(sys.argv[1]).absolute()
    lib=decoder.native(ROOT/'build/digits/host.so')
    clock=Clock()
    with patch.object(gpu,'OPENCL',str(ROOT/'build/digits/mock.so')), \
            patch.object(gpu,'mapped'),patch.object(pipeline,'time',clock),ExitStack() as stack:
        hardware=Pretend()
        renderer=decoder.Renderer(lib,Driver(stack),hardware)
        renderer.calibrate()
        screen=pipeline.Screen(renderer,hardware,hardware)
        r=pipeline.simulated(lib,hardware,screen,fixture,clock)
        assert r['source']=='generated' and r['screen']['shown']==192
        print('PIPELINE_MOCK_PASS',r['windows'],r['inferences'],len(r['screen']['proofs']),
              r['screen']['renderer']['compared'],r['counters']['buffers'])
    engine=pipeline.Engine(lib,hardware,False)
    hardware.checkpoint=hardware.check
    hardware.records=SimpleNamespace(format=1,settle=12,group=True,dma=[[2,'on']])
    with pipeline.gzip.open(fixture,'rb') as stream:
        for i in range(16):
            list(engine.feed(stream.read(decoder.DMA),i+2))
            assert engine.verified==(i==15)
        try:
            list(engine.feed(stream.read(decoder.DMA),19))
        except RuntimeError as e:
            assert str(e)=='physical tag continuity'
        else:
            raise AssertionError('accepted gap')
    print('LINK_GATE_MOCK_PASS promotion=16 gap_rejected=1')
    assert panel.png(bytes((7,3,1)),1,1).startswith(b'\x89PNG')
    stop=threading.Event()
    assert [pipeline.display_period(t) for t in (62000,63000,66000,69000)]==[.023,.042,.070,.12]
    guard=SimpleNamespace(meter=SimpleNamespace(value=dict(temps=dict(G3D=40000,LITTLE0=49000,LITTLE1=50000))))
    assert pipeline.hottest(guard)==50000
    with pipeline.Latest(SimpleNamespace(show=lambda x:None,guard=guard,link=SimpleNamespace(stopped=False)),stop) as latest:
        for i in range(9):
            latest.submit((i,))
    assert not stop.is_set()


if __name__=='__main__':
    main()
