"""Virtual time and byte fragments. This test never opens a serial device."""
import contextlib
import io
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parents[1]/'tools'
sys.path[:0]=[str(HERE),str(HERE/'runtime')]
import hardware_trial as trial
import uart_text


def run(packets,stop=680):
    now=0
    data=bytearray()
    def tick():
        nonlocal now
        now+=1
        if now in packets:
            data.extend(packets[now])
        return now>=stop
    with contextlib.redirect_stdout(io.StringIO()):
        trial.wait_for_boot(data,lambda:True,tick)
    return now,trial.stream_stamps(data)


def main():
    header=b'U-Boot 2026.01-dirty\r\n'
    def msg(i,body):
        return b'[   %d.100000] [1:         insmod: 1207] '%(i+44)+body+b'\r\n'
    setup=b''.join(msg(i,s) for i,s in enumerate(trial.STREAM_MARKERS))
    start=msg(11,b'[@][0][CSI1][VC0][F2] DMA on [7/1/0]')
    stream=setup+start
    t,marks=run({2:header,55:setup,81:start[:-1],82:start[-1:]})
    assert t==680 and len(marks)==11 and marks[-1]==55.1
    assert run({})==(680,[])
    assert run({3:header,10:setup})==(680,[])
    assert run({390:header,650:stream})==(680,marks)
    assert trial.stream_stamps(stream.replace(b'[F2]',b'[F3]'))==marks
    for bad in (stream[:-1],stream+start,start+setup,stream.replace(b'F2',b'F4'),
                stream.replace(b'7/1/0',b'8/1/0'),stream.replace(b'CSI1',b'CSI0'),
                stream.replace(b'55.1',b'44.1'),stream.replace(b' state=4',b' state=0'),
                stream.replace(b'sensor=42',b'sensor=43')):
        assert not trial.stream_stamps(bad)
    for data in (header*2,bytes(4000001)):
        try:
            run({1:data})
        except ValueError:
            continue
        raise AssertionError('duplicate or excessive input')
    assert uart_text.decode(b'\x00a\r1\x1b[K\r\nb\\x2dc\r\n')==b'a\r\n1\r\nb-c\r\n'
    for extra in (b'\x1b[2J',b'\xff',b'\x08'):
        try:
            uart_text.decode(extra)
        except ValueError:
            continue
        raise AssertionError('unreviewed byte')
    if sys.argv[1:]==['--private']:
        wire=uart_text.source()
        assert not trial.stream_stamps(wire)
        assert uart_text.decode(wire)==(uart_text.OUT/uart_text.NAME).read_bytes()
        public=uart_text.timeline(wire)
        assert public==(HERE.parent/'docs/evidence/dvs-power-20261218.txt').read_bytes()
        lines=wire.splitlines()
        for secret in (lines[2].split(b' - ')[-1],lines[39].split(b' (')[1].split(b')')[0],
                       lines[2080].split(b'slsi_connect: ')[1].split(b' Freq')[0],
                       lines[2122].split(b'IP: ')[-1].strip()):
            assert len(secret)>3 and secret not in public
        try:
            uart_text.timeline(wire+b'private')
        except ValueError:
            pass
        else:
            raise AssertionError('unreviewed file accepted')
        assert run({1:wire,78:b'\r\n'+b''.join(msg(i,s) for i,s in
               enumerate(trial.STREAM_MARKERS) if i>=4)+start})[0]==680
    print('UART_STREAM_HOST_OK first_dma_after_56s fragmented delayed absent duplicate bytes decoder')


if __name__=='__main__':
    main()
