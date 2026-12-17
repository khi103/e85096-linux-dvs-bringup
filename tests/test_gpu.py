"""Mock the native OpenCL API and run the actual .cl source as scalar C. No GPU access."""
from contextlib import ExitStack
import ctypes as C
from pathlib import Path
import queue
import socket
import sys
import threading
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/runtime')]
import decoder
import gpu


class Permit:
    def check(self):
        return None


class Memory:
    """Fragment every reply. No file descriptor or network requirements."""
    def __init__(self,source,target):
        self.source,self.target=source,target
        self.pending=b''

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.target.put(b'')

    def settimeout(self,seconds):
        assert 0<seconds<=90

    def sendall(self,data):
        self.target.put(data)

    def recv(self,n):
        if not self.pending:
            self.pending=self.source.get(timeout=3)
        take=min(n,4096)
        result,self.pending=self.pending[:take],self.pending[take:]
        return result


def fragmented():
    a,b=queue.Queue(),queue.Queue()
    return Memory(a,b),Memory(b,a)


def test(endpoints):
    mock=ROOT/'build/exercises/mock.so'
    api=C.CDLL(str(mock))
    lib=decoder.native(ROOT/'build/exercises/host.so')
    decoder.scrub_check(lib)
    with patch.object(gpu,'OPENCL',str(mock)), patch.object(gpu,'mapped'):
        for code,expected in enumerate(('','unique ARM','kernel build','EnqueueNDRangeKernel',
                                        'command incomplete','timestamp order','Mali RGB mismatch')):
            api.inject(code)
            if code:
                try:
                    with ExitStack() as stack:
                        driver=gpu.OpenCL(stack)
                        a=bytes(decoder.PIXELS)
                        rgb,ns=driver.render(a)
                        if rgb!=decoder.Renderer(lib,None,None).cpu(a):
                            raise RuntimeError('Mali RGB mismatch')
                except RuntimeError as e:
                    assert expected in str(e),e
                else:
                    raise AssertionError('missed fault')
                assert api.outstanding()==0
                continue
            a,b=endpoints()
            err=[]
            def serve():
                try:
                    with b:
                        gpu.serve(b)
                except BaseException as exc:
                    err.append(exc)
                    raise
            t=threading.Thread(target=serve,daemon=True)
            t.start()
            with a:
                client=gpu.Client(a)
                r=decoder.Renderer(lib,client,Permit())
                report=r.calibrate()
                assert report['pairs']==6 and report['kernel_ns']==1000 and report['gpu_ns']>1000
                assert r.render(bytes(decoder.PIXELS))==bytes((9,21,34))*decoder.PIXELS
                for backend in ('Mali','CPU'):
                    r.benchmark['preferred']=backend
                    image=bytes([7])*decoder.PIXELS
                    assert r.render(image)==bytes((249,233,222))*decoder.PIXELS
                    assert r.backend==backend
                assert (r.compared,client.count,api.calls())==(7,8,8)
                a.sendall(b'Q')
                assert gpu.receive(a,4)==b'DONE'
            t.join(3)
            assert not t.is_alive() and not err and api.outstanding()==0,err
            print('OPENCL_ABI_MOCK_PASS transport='+endpoints.__name__+' calibrated=6 digest='+report['sha256'])
    print('OPENCL_ABI_FAULTS_PASS cases=6')


if __name__=='__main__':
    assert sys.argv[1:] in ([],['--memory'])
    test(fragmented if sys.argv[1:] else socket.socketpair)
