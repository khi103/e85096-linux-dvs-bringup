"""Single owner of the SS1 / VC0 pair. There is no standalone camera entry point."""
from collections import deque
from contextlib import ExitStack, contextmanager
import ctypes as ct
import fcntl
import mmap
import os
from pathlib import Path
import select
import stat
import struct
import time

from device_health import need, read

WIDTH, HEIGHT = 8192, 128
BA81 = int.from_bytes(b'BA81', 'little')
LENGTHS = WIDTH * HEIGHT, 51200
MAGIC = 0xb38 + 0xbc98
COUNT = 8
PAD = b'\xa5' * LENGTHS[1]
EMPTY = bytes(LENGTHS[1])
NAMES = {102: 'exynos-is-ss1', 214: 'exynos-is-ssdevice_idvc0'}
CAM = Path('/sys/class/devfreq/17000040.devfreq_cam')
CLK = Path('/proc/device-tree/exynos_is@14440000/is_dvfs/table0/front_preview_cam')
LDO = 'vdd_ldo32'
PRINTK = Path('/proc/sys/kernel/printk')
VIDEO = Path('/sys/class/video4linux')
LOCK = '/run/e850-ov5647.lock'


def descriptor(stack, path, flags, sys_dev):
    fd = os.open(path, flags | os.O_CLOEXEC | os.O_NOFOLLOW)
    stack.callback(os.close,fd)
    st = os.fstat(fd)
    major, minor = map(int, read(sys_dev).split(':'))
    need(stat.S_ISCHR(st.st_mode) and st.st_uid == 0 and not st.st_mode & 0o002 and
         st.st_rdev == os.makedev(major,minor), 'device identity ' + path)
    return fd


@contextmanager
def exclusive():
    flags = os.O_CREAT | os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(LOCK, flags, 0o600)
    try:
        st = os.fstat(fd)
        need(stat.S_ISREG(st.st_mode) and st.st_uid == 0 and st.st_nlink == 1
             and stat.S_IMODE(st.st_mode) == 0o600, 'camera lock metadata')
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


@contextmanager
def console():
    saved = read(PRINTK).split()
    need(saved == ['8','4','1','7'] and
         read('/sys/module/printk/parameters/ignore_loglevel') == 'N', 'printk state')
    # Keep the full kernel ring. Avoid sending high-rate info to a slow UART.
    try:
        PRINTK.write_text('5\n')
        need(read(PRINTK).split() == ['5',*saved[1:]], 'printk console level')
        yield
    finally:
        PRINTK.write_text(saved[0]+'\n')
        need(read(PRINTK).split() == saved, 'printk restore')


def preview(stack):
    # File-scoped platform preview request. Preserve governors and all ceilings.
    rate, = struct.unpack('>I',CLK.read_bytes())
    freqs = tuple(map(int,read(CAM/'available_frequencies').split()))
    need(read(CAM/'governor') == 'interactive' and rate == 670000
         and rate in freqs and min(freqs) < rate < max(freqs), 'preview policy')
    fd = descriptor(stack, '/dev/cam_throughput', os.O_WRONLY, '/sys/class/misc/cam_throughput/dev')
    need(not os.fstat(fd).st_mode & 0o022 and os.write(fd, struct.pack('<i',rate)) == 4,
         'preview request')


def allocate(stack, heap, size):
    length = 2*size
    req = bytearray(struct.pack('<QIIQ',(length+4095)&~4095,0,os.O_RDWR|os.O_CLOEXEC,0))
    fcntl.ioctl(heap, 0xc0184800, req)
    fd, = struct.unpack_from('<I',req,8)
    stack.callback(os.close,fd)
    return fd,stack.enter_context(mmap.mmap(fd,length))


@contextmanager
def sync(fd):
    fcntl.ioctl(fd,0x40086200,struct.pack('<Q',3))  # START | RW
    try:
        yield
    finally:
        fcntl.ioctl(fd,0x40086200,struct.pack('<Q',7))  # END | RW


def shot(buf):
    buf[:LENGTHS[1]] = EMPTY
    struct.pack_into('<I',buf,MAGIC,0x92345678)
    for offset, node in ((0x58,2),(0x88,114)):
        struct.pack_into('<12I',buf,offset,node,1,0,0,WIDTH,HEIGHT,0,0,WIDTH,HEIGHT,BA81,8)


def addr(buf):
    return ct.addressof(ct.c_char.from_buffer(buf))


class Node:
    def __init__(self, stack, number, guard):
        name = 'video'+str(number)
        need(read(VIDEO/name/'name') == NAMES[number], 'SS1 name '+name)
        self.fd = descriptor(stack, '/dev/'+name, os.O_RDWR|os.O_NONBLOCK, VIDEO/name/'dev')
        self.output = number == 102
        self.kind = 10 if self.output else 9
        self.planes = []
        self.pending = deque()
        self.previous = None
        self.frames = 0
        guard.check()
        fcntl.ioctl(self.fd,0xc0045627,struct.pack('<I',0x10201 if self.output else 0))
        if self.output:
            guard.identified()
            self.control(69,(WIDTH<<16)|HEIGHT)
        fmt = bytearray(208)
        struct.pack_into('<I4x5I',fmt,0,self.kind,WIDTH,HEIGHT,BA81,1,0)
        fcntl.ioctl(self.fd,0xc0d05605,fmt)
        need(struct.unpack_from('<I4x3I',fmt) == (self.kind,WIDTH,HEIGHT,BA81), 'RAW8 format')
        guard.check()

    def control(self, key, val):
        fcntl.ioctl(self.fd,0xc008561c,struct.pack('<II',0x009a1000+key,val))

    def io(self, request, index, planes):
        desc = bytearray(88)
        struct.pack_into('<II52xIQI',desc,0,index,self.kind,4,addr(planes),len(planes)//64)
        fcntl.ioctl(self.fd, request, desc)
        num, kind, flags, memory, count = struct.unpack_from('<II4xI44xI8xI',desc)
        need((kind,memory,count) == (self.kind,4,2) and not flags & 0x40 and
             struct.unpack_from('<4xI60xI',planes) == LENGTHS, 'V4L2 error/planes')
        return num

    def setup(self, stack, uncached, cached, scrub):
        self.scrub = scrub
        req = bytearray(struct.pack('<III8x',COUNT,self.kind,4))
        fcntl.ioctl(self.fd,0xc0145608,req)
        need(struct.unpack_from('<I',req)[0] == COUNT, 'REQBUFS count')
        for idx in range(COUNT):
            need(self.io(0xc0585609,idx,bytearray(512)) == idx, 'QUERYBUF index')
            image = allocate(stack,uncached if self.output else cached,LENGTHS[0])
            metadata = allocate(stack,uncached,LENGTHS[1])
            self.planes.append((image,metadata))
            fd, data = image
            if not self.output:
                with sync(fd):
                    need(self.scrub(addr(data),len(data),1) == 0, 'initial clear')
            metadata[1][LENGTHS[1]:] = PAD

    def queue(self, idx):
        need(idx not in self.pending and 0 <= idx < COUNT, 'duplicate or invalid buffer')
        planes = bytearray(128)
        meta = self.planes[idx][1][1]
        if self.output:
            shot(meta)
        else:
            meta[:LENGTHS[1]] = EMPTY
            struct.pack_into('<I',meta,12,0xffffffff)
        for j,(fd,_) in enumerate(self.planes[idx]):
            struct.pack_into('<IIi',planes,j*64,LENGTHS[j],LENGTHS[j],fd)
        need(self.io(0xc058560f,idx,planes) == idx, 'QBUF index')
        self.pending.append(idx)

    def take(self):
        planes = bytearray(128)
        try:
            idx = self.io(0xc0585611,0,planes)
        except BlockingIOError:
            return None
        need(self.pending and self.pending[0] == idx, 'DQBUF order')
        self.pending.popleft()
        (fd, data), (_, meta) = self.planes[idx]
        for i in range(2):
            used, _, plane_fd, offset = struct.unpack_from('<IIi4xI',planes,i*64)
            need(plane_fd == self.planes[idx][i][0] and not offset and
                 used in (0,LENGTHS[i]), 'unexpected V4L2 payload')
        need(meta[LENGTHS[1]:] == PAD, 'metadata overrun')
        payload = None
        if not self.output:
            tag, leader = struct.unpack_from('<4xI4xI',meta)
            need(leader == idx and (tag != 0 if self.previous is None else
                 tag == (self.previous+1)&0xffffffff), 'VC0 tag mismatch or frame loss')
            self.previous = tag
            with sync(fd):
                payload = data[:LENGTHS[0]]
                need(self.scrub(addr(data),len(data),0) == 0, 'VC0 extent or flush')
        self.frames += 1
        return idx,payload

    def stream(self, on):
        fcntl.ioctl(self.fd,0x40045612 if on else 0x40045613,struct.pack('<I',self.kind))


def pump(leader, vc, guard, consume, stopping, clock=time.monotonic):
    # Only recycle a pair after both independent dequeue operations complete.
    # On an orderly stop drain existing pairs. On a fault immediately unwind.
    draining = False
    deadline = clock()+8
    returned = {}
    while leader.pending or vc.pending:
        guard.check()
        draining = draining or stopping()
        if draining:
            guard.draining()
        need(clock()<deadline, 'DQBUF timeout')
        progress = False
        for node in (vc,leader):
            if not node.pending or node in returned:
                continue
            item = node.take()
            if item is not None:
                returned[node] = item
                progress = True
        if not progress:
            if vc in returned:
                time.sleep(.0008)
            else:
                select.select([vc.fd],[],[],.015)
            continue
        if len(returned) == 2:
            idx, payload = returned.pop(vc)
            need(returned.pop(leader)[0] == idx, 'pair mismatch')
            guard.check()
            consume(payload,vc.previous,draining)
            guard.check()
            draining = draining or stopping()
            if not draining:
                vc.queue(idx)
                leader.queue(idx)
            else:
                guard.draining()
            deadline = clock()+2
    need(draining and not returned and leader.frames == vc.frames, 'incomplete stream drain')
    return vc.frames


def run(guard, lib, consume, stopping):
    # Keep the common exclusion lock through final PM and regulator validation.
    with exclusive():
        guard.start_capture()
        leader=vc=None
        @contextmanager
        def before_cleanup():
            try:
                yield
            except BaseException as error:
                guard.remember('acquisition',error,ss1=leader.frames if leader else None,
                               vc0=vc.frames if vc else None,tag=vc.previous if vc else None)
                raise
        try:
            with console(), ExitStack() as buffers, ExitStack() as devices, before_cleanup():
                uncached, cached = (descriptor(buffers, '/dev/dma_heap/'+name, os.O_RDWR,
                                    '/sys/class/dma_heap/'+name+'/dev')
                                    for name in ('system-uncached','system'))
                leader = Node(devices,102,guard)
                guard.configured()
                vc = Node(devices,214,guard)
                for node in (leader,vc):
                    node.setup(buffers,uncached,cached,lib.dvs_scrub)
                    guard.check()
                preview(devices)
                for node in (vc,leader):
                    node.stream(True)
                    devices.callback(node.stream,False)
                for node in (vc,leader):
                    for idx in range(COUNT):
                        node.queue(idx)
                    guard.check()
                guard.before_stream()
                devices.callback(leader.control,14,0)
                devices.callback(guard.closing)
                leader.control(14,1)
                guard.streaming()
                frames = pump(leader,vc,guard,consume,stopping)
                guard.finish_stream(frames)
        finally:
            guard.after_capture()
        return frames
