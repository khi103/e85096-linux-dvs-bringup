"""No device files or real ioctls. Exercise the byte layout and close ordering."""
from collections import deque
from contextlib import nullcontext
import ctypes as ct
from pathlib import Path
import struct
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'tools/runtime')]
import capture as c


class Device:
    def __init__(self, fault):
        self.fault = fault
        self.calls = []
        self.fds = {102: deque(), 214: deque()}
        self.count = 0
        self.maps = {}
        self.guard = []
        self.clock = 0
        self.expect = 0
        self.pending = set()

    def descriptor(self, stack, path, flags, sys):
        fd = {'/dev/dma_heap/system': 5, '/dev/dma_heap/system-uncached': 4,
              '/dev/video102': 102, '/dev/video214': 214}[path]
        stack.callback(self.calls.append,('close',fd))
        return fd

    def allocate(self, stack, heap, size):
        fd = 1000 + len(self.maps)
        assert heap == 4 or (heap == 5 and size == 1048576)
        mem = bytearray(2*size)
        self.maps[fd] = mem
        stack.callback(self.maps.pop,fd)
        return fd,mem

    def ioctl(self, fd, op, data):
        if op == 0x40086200:
            flag, = struct.unpack('<Q',data)
            if flag == 3:
                assert fd not in self.pending
                self.pending.add(fd)
            else:
                assert flag == 7
                self.pending.remove(fd)
            return
        assert fd in (102,214)
        kind = {102:10,214:9}[fd]
        if op == 0xc0045627:
            assert data == struct.pack('<I',0x10201 if fd == 102 else 0)
            self.calls.append(('input',fd))
        elif op == 0xc008561c:
            assert fd == 102
            key, val = struct.unpack('<II',data)
            if key == 0x009a1045:
                assert val == 0x20000080
            else:
                assert key == 0x009a100e
                self.calls.append(('sensor',val))
                if val and self.fault == 'stream':
                    raise OSError('injected stream')
        elif op == 0xc0d05605:
            assert len(data)==208 and struct.unpack_from('<I4x3I',data)==(kind,8192,128,0x31384142)
            if self.fault=='format':
                data[8]=2
        elif op == 0xc0145608:
            assert len(data)==20 and struct.unpack_from('<3I',data)==(8,kind,4)
            if self.fault=='count':
                data[0]=3
        elif op in (0x40045612,0x40045613):
            assert struct.unpack('<I',data)==(kind,)
            self.calls.append(('on' if op==0x40045612 else 'off',fd))
            if self.fault=='off' and self.calls[-1]==('off',102):
                raise OSError('injected off')
        else:
            assert op in (0xc0585609,0xc058560f,0xc0585611)
            assert len(data)==88 and struct.unpack_from('<I',data,4)==(kind,)
            assert struct.unpack_from('<I',data,60)==(4,)
            p, num = struct.unpack_from('<QI',data,64)
            idx, = struct.unpack_from('<I',data)
            a = (ct.c_ubyte*(num*64)).from_address(p)
            if op==0xc0585609:
                assert num==8
                struct.pack_into('<I',data,72,2)
                struct.pack_into('<4xI60xI',a,0,1048576,51200 if self.fault!='abi' else 4096)
            elif op==0xc058560f:
                assert num==2
                for i,n in enumerate((1048576,51200)):
                    assert struct.unpack_from('<II',a,64*i)==(n,n)
                img, meta = struct.unpack_from('<8xi60xi',a)
                assert img not in self.pending
                m = self.maps[meta]
                if fd==102:
                    assert struct.unpack_from('<I',m,51152)==(0x92345678,)
                    for off,vid in ((0x58,2),(0x88,114)):
                        assert struct.unpack_from('<12I',m,off)==(vid,1,0,0,8192,128,0,0,8192,128,0x31384142,8)
                    m[0x8c]=0
                else:
                    assert not any(m[:12]) and m[12:16]==b'\xff'*4
                self.fds[fd].append((idx,img,meta))
            else:
                assert num==2
                if self.fault=='timeout':
                    raise BlockingIOError
                idx,img,meta = self.fds[fd].popleft()
                m=self.maps[meta]
                struct.pack_into('<I',data,0,idx if self.fault!='order' else idx+1)
                if self.fault=='flags':
                    struct.pack_into('<I',data,12,0x40)
                for i,n in enumerate((1048576,51200)):
                    struct.pack_into('<IIi',a,64*i,0 if fd==214 else n,n,(img,meta)[i])
                if self.fault=='payload':
                    struct.pack_into('<I',a,0,11)
                if fd==214:
                    self.count += 1
                    seq = (0xfffffff5 + self.count) & 0xffffffff
                    if self.fault=='tag' and self.count==3:
                        seq += 1
                    struct.pack_into('<4xI4xI',m,0,seq,idx if self.fault!='leader' else 55)
                    self.maps[img][0]=self.count
                    if self.fault=='redzone':
                        m[51200]=0
                if self.fault=='io':
                    raise OSError('injected ioctl')

    def dvs_scrub(self, ptr, size, init):
        assert size==2097152 and self.pending
        if self.fault=='overrun' and not init:
            return -2
        return 0

    def check(self):
        if self.fault=='protect' and self.count>=4:
            raise RuntimeError('protection')

    def start_capture(self): self.guard.append('start')
    def identified(self): self.guard.append('identify')
    def configured(self): self.guard.append('ready')
    def before_stream(self): self.guard.append('launch')
    def streaming(self): self.guard.append('stream')
    def draining(self): pass
    def finish_stream(self,n): assert n == self.expect
    def closing(self): self.guard.append('closing')
    def after_capture(self): self.guard.append('end')

    def consume(self,payload,tag,draining):
        assert len(payload)==1048576 and payload[0]==self.count
        assert draining == (self.count>19)
        self.expect += 1

    def now(self):
        self.clock+=3
        return self.clock

    def run(self):
        with patch.multiple(c, exclusive=nullcontext,console=nullcontext,descriptor=self.descriptor,
                            allocate=self.allocate,read=lambda p: c.NAMES[int(p.parent.name[5:])],
                            preview=lambda stack: None), patch.object(c.fcntl,'ioctl',self.ioctl), \
                patch.object(c.select,'select',lambda *args: ([],[],[])):
            if self.fault=='timeout':
                with patch.object(c,'pump',lambda *a, f=c.pump: f(*a,clock=self.now)):
                    c.run(self,self,self.consume,lambda:False)
            else:
                count=c.run(self,self,self.consume,lambda: self.count>=19)
                assert count==self.expect==26
                assert self.guard==['start','identify','ready','launch','stream','closing','end']
                assert all(not q for q in self.fds.values())


def main():
    cases = {None:'', 'format':'RAW8 format', 'count':'REQBUFS count', 'abi':'V4L2 error/planes',
             'stream':'injected stream', 'off':'injected off', 'flags':'V4L2 error/planes',
             'order':'DQBUF order', 'payload':'unexpected V4L2 payload',
             'tag':'VC0 tag mismatch or frame loss', 'leader':'VC0 tag mismatch or frame loss',
             'redzone':'metadata overrun', 'io':'injected ioctl', 'overrun':'VC0 extent or flush',
             'protect':'protection', 'timeout':'DQBUF timeout'}
    for fault,message in cases.items():
        dev = Device(fault)
        try:
            dev.run()
        except (RuntimeError,OSError) as exc:
            assert fault is not None and str(exc)==message, (fault,exc)
        else:
            assert fault is None, fault
        assert dev.guard[-1]=='end' and not dev.pending and not dev.maps
        if ('sensor',1) in dev.calls:
            assert dev.calls[-7:]==[('sensor',0),('off',102),('off',214),('close',214),
                                    ('close',102),('close',5),('close',4)]
        assert dev.calls.count(('sensor',1)) <= 1
    print('CAPTURE_MOCK_PASS pairs=26 stop=19 errors=15')


if __name__=='__main__':
    main()
