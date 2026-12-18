"""Transport stress test. Reference events are generated before encoding, without a camera."""
from array import array
from collections import Counter
import ctypes
import hashlib
from itertools import count
from pathlib import Path
from random import Random
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'tools/runtime')]
import decoder

PERIOD = 4194304000
FIRST = PERIOD - 24789
# This reference uses one last-seen time per pixel and eight spatial comparisons.
# It does not use the decoder's bit planes or two alternating millisecond buckets.
NEIGHBORS = (-963, -962, -961, -1, 1, 961, 962, 963)


class Reference:
    def __init__(self):
        self.seen = array('i', [-3]) * (962 * 722)
        self.counters = Counter(first_us=FIRST)
        self.windows = []
        self.edge = 60000
        self.clear()

    def clear(self):
        self.view = bytearray(480 * 360)
        self.grid = array('I', [0]) * (160 * 120 * 2)
        self.total = [0, 0, 0]

    def group(self, x, base, polarity, bits, ms):
        for y in bits:
            y += 8 * base
            pos = (1 + y) * 962 + x + 1
            target = (y // 2) * 480 + x // 2
            self.view[target] |= 1 << polarity
            self.total[polarity] += 1
            self.counters['off' if polarity else 'on'] += 1
            if any(self.seen[pos + delta] >= ms - 1 for delta in NEIGHBORS):
                self.total[2] += 1
                self.counters['supported'] += 1
                self.view[target] |= 4
                self.grid[polarity * 19200 + (y // 6) * 160 + x // 6] += 1
            self.seen[pos] = ms

    def packets(self):
        source = Random(314159)
        last_ref = None
        elapsed = 0
        stats = self.counters
        for number in count():
            step = 0 if not number else (247 if number == 1 else 741 if number == 2
                                         else source.randrange(493, 496))
            elapsed += step
            raw = (FIRST + elapsed) % PERIOD
            ref, sub = divmod(raw, 1000)
            if last_ref != ref:
                stats['refs'] += 1
                last_ref = ref
                yield 0x08000000 | ref
            stats.update(subs=1)
            stats['last_us'] = raw
            stats['elapsed_us'] = elapsed
            stats['wraps'] = (FIRST + elapsed) // PERIOD
            if step:
                stats['min_step'] = min(stats.get('min_step', step), step)
                stats['max_step'] = max(stats['max_step'], step)
            if elapsed >= self.edge:
                self.windows.append(decoder.Slice(self.edge, bytes(self.view), self.grid.tobytes(), *self.total))
                self.edge += 60000
                self.clear()
            yield 0x08800000 | sub
            # Some scans have no events. Others span multiple lines, including the last line.
            width = (0, 8, 32, 120, 64, 12, 960)[number % 7]
            for col in range(width):
                x = col if width == 960 else (number * 71 + col) % 960
                stats['columns'] += 1
                yield 0x04000000 | x
                shift = (0, 1, 8, 31)[(col + number) % 4]
                group = (col + number) % (90 - shift)
                if (number + col) % 11 == 0:
                    group = 0 if x < 480 else 89 - shift
                polarities = (source.randrange(2), source.randrange(2)) if shift else (0, 1)
                word = 0x80000000 | shift << 26 | group << 18
                for j, polarity in enumerate(polarities):
                    # Single-bit, adjacent and disjoint sets, including both array edges.
                    bits = ((0,), (7,), (1, 2), (0, 6, 7), (), (3, 5))[(number + col + j) % 6]
                    self.group(x, group + j * shift, polarity, bits, elapsed // 1000)
                    word |= sum(1 << bit for bit in bits) << (8 * j)
                    if shift:
                        word |= polarity << (16 + j)
                yield word
            stats['frame'] = (252 + number) % 256
            stats['ends'] += 1
            yield 0x0c000000 | stats['frame'] << 11


def reject(lib, buffers, index, pos, bad, reason):
    obj = decoder.Decoder(lib)
    for part in buffers[:index]:
        obj.feed(part)
    block = bytearray(buffers[index])
    struct.pack_into('>I', block, pos, bad)
    try:
        obj.feed(bytes(block))
    except RuntimeError as exc:
        assert reason in str(exc), exc
    else:
        raise AssertionError('accepted ' + reason)
    saved = obj.metrics()
    assert saved['bad_row'] == pos // 8192 and saved['bad_word'] == pos % 8192 // 4
    assert lib.dvs_feed(obj.ptr, buffers[index], len(block)) == saved['error'] and obj.metrics() == saved


def arm(tape, windows):
    library = ROOT/'build/digits/arm.so'
    fingerprint = hashlib.sha256(library.read_bytes()).hexdigest()
    assert fingerprint == '1216dbda785151326d9d1c1cb9587b2f1e823238aef65dd5cc751e060f13fa82'
    with tempfile.TemporaryDirectory(dir=ROOT/'build') as directory:
        executable = Path(directory)/'check-stream'
        subprocess.run(['aarch64-linux-gnu-gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                        ROOT/'tests/stream.c', library, '-o', executable], check=True, timeout=20)
        result = subprocess.run(['qemu-aarch64-static', '-L', '/usr/aarch64-linux-gnu', executable],
                                input=tape, capture_output=True, timeout=35)
        assert result.returncode == 0 and not result.stderr, (result.returncode, result.stderr[:300])
        assert result.stdout.decode().strip() == f'ARM_STREAM_PASS buffers=18 windows={windows}'
        print(result.stdout.decode().strip(), 'library=' + fingerprint)


def main():
    if not __debug__ or sys.argv[1:] not in ([], ['--arm']):
        raise SystemExit('use python3 -IB tests/test_stream.py [--arm]')
    assert sys.byteorder == 'little' and array('I').itemsize == 4
    emulated = bool(sys.argv[1:])
    tape = bytearray(struct.pack('<Q', 18))
    if not emulated:
        lib = decoder.native(ROOT/'build/digits/host.so')
        obj = decoder.Decoder(lib)
    ref = Reference()
    packets = ref.packets()
    sizes = Random(271828)
    buffers = []
    at_last = []
    split_groups = 0
    digest = hashlib.sha256()
    for b in range(18):
        block = bytearray(8192 * 128)
        for y in range(128):
            length = 2048 if b == 8 else sizes.randrange(12, 64) if b % 3 else sizes.randrange(256, 944)
            row = [next(packets) for _ in range(length)]
            if b and not y and row[0] >> 31:
                split_groups += 1
            if y == 127:
                at_last.extend((b, y * 8192 + i * 4) for i, word in enumerate(row)
                               if word >> 10 == 0x08800000 >> 10)
            struct.pack_into('>' + str(length) + 'I', block, 8192 * y, *row)
            ref.counters.update(words=length, rows=1)
        ref.counters['buffers'] += 1
        buffers.append(bytes(block))
        digest.update(block)
        if emulated:
            tape.extend(block)
            for frame in ref.windows:
                tape.extend(struct.pack('<Q', frame.us))
                tape.extend(frame.pixels)
                tape.extend(frame.grid)
            ref.windows.clear()
            tape.extend(ref.view)
            tape.extend(ref.grid.tobytes())
            for name in decoder.NAMES:
                tape.extend(struct.pack('<Q', ref.counters[name]))
            continue
        frames = obj.feed(buffers[-1])
        assert frames == ref.windows, ('60ms mismatch', b)
        ref.windows.clear()
        for name, value in obj.metrics().items():
            assert value == ref.counters[name], (b, name, value, ref.counters[name])
        assert ctypes.string_at(lib.dvs_map(obj.ptr), 480 * 360) == ref.view
        assert ctypes.string_at(lib.dvs_grid(obj.ptr), 19200 * 8) == ref.grid.tobytes()
        assert obj.verified() == (b >= 15)
    assert at_last and split_groups and ref.counters['wraps'] == 1
    assert digest.hexdigest() == '1d4d3eff35f855b6ae02d0cb2867f3cdc11410e7e178b2b934837ea4aec60075'
    if emulated:
        arm(tape, ref.edge // 60000 - 1)
        print('SYNTHETIC_ARM sha256=' + digest.hexdigest(), 'oracle=' + hashlib.sha256(tape).hexdigest())
        return
    scalar=decoder.Decoder(lib)
    seen=[0,0,0]
    with decoder.Parallel(lib) as parallel,decoder.Parallel(lib) as clean,decoder.Parallel(lib) as focus:
        clean.preview(1)
        focus.preview(2)
        for i,block in enumerate(buffers):
            frames=parallel.feed(block)
            assert frames==scalar.feed(block),('band plane',i)
            for trio in zip(frames,clean.feed(block),focus.feed(block),strict=True):
                assert len({(w.us,w.grid,w.on,w.off,w.kept) for w in trio})==1
                for j,w in enumerate(trio):
                    seen[j]+=len(w.pixels)-w.pixels.count(0)
                assert set(trio[1].pixels+trio[2].pixels)<={0,5,6,7}
                assert all((a&b)==b and (b&c)==c for a,b,c in zip(*(w.pixels for w in trio)))
            assert parallel.metrics()==scalar.metrics()==clean.metrics()==focus.metrics(),('band counters',i)
            assert parallel.verified()==scalar.verified()
    assert seen[0]>seen[1]>seen[2]>0
    with decoder.Parallel(lib,fast=True) as fast,decoder.Parallel(lib) as original:
        halves=[]
        checks=0
        for block in buffers:
            halves.extend(fast.feed(block))
            for full in original.feed(block):
                left,right=halves[:2]
                del halves[:2]
                assert left.us+30000==right.us==full.us
                assert right.grid==full.grid
                assert (right.on,right.off,right.kept)==(full.on,full.off,full.kept)
                assert all(a|b==c for a,b,c in zip(left.pixels,right.pixels,full.pixels))
                checks+=1
            assert fast.windows==original.windows and fast.metrics()==original.metrics()
        assert checks==obj.windows and len(halves)<=1
        print('HALF_VIEW_PASS complete=',checks)
    print('PREVIEW_ONLY raw clean focus',*seen)
    index, pos = at_last[0]
    reject(lib, buffers, index, pos, 0x088003e8, 'sub-time')
    reject(lib, buffers, index, pos, 0x00800000, 'unknown-packet')
    # The first interval is exactly 247 us and the second 741 us.
    reject(lib, buffers, 0, 12, 0x08800000 | ((FIRST + 246) % 1000), 'scan-gap')
    reject(lib, buffers, 0, 12, 0x08800000 | ((FIRST + 742) % 1000), 'scan-gap')
    print('SYNTHETIC_STREAM_PASS', 'sha256=' + digest.hexdigest(), 'windows=' + str(obj.windows),
          'last_row_subs=' + str(len(at_last)), 'split_groups=' + str(split_groups), 'faults=4', obj.metrics())


if __name__ == '__main__':
    main()
