"""Validate original lines and their order without opening board transports."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import uart_extract as u
import shutdown_observer as observer
from unittest.mock import patch
import io


def main():
    line=b'[   46.896185] [2:         insmod: 1236] E850_DVS_CIS_BOUND port=1 addr=10 no transfer\t \r\n'
    assert not u.exclude(line,False)
    assert not u.exclude(line.replace(b'] [2:',b']I[2:'),False)
    assert not u.exclude(b'  U-Boot 2026.01-dirty \r\n',True)
    for invalid in (line[:-1],line[:-2]+b'\x00\r\n',line[:24]+line[29:],
                    b'\r\n',b'foo\x1b[K\r\n',b'[ 13.00] short\r\n',
                    line[:41]+b'\r\n',line[:50]+b'\xff\r\n'):
        assert u.exclude(invalid,False)
    with patch('select.select',return_value=([1],[],[])),patch.object(sys,'stdin',io.StringIO('finish\nfinish\ncancel\n')):
        assert not observer.trial.console_finish(shutdown=True)
        assert observer.trial.console_finish(shutdown=False)
        try:
            observer.trial.console_finish(shutdown=True)
        except ValueError:
            pass
        else:
            raise AssertionError('explicit cancellation ignored')
    if sys.argv[1:]==['--private']:
        chunks=u.load()
        # A local replay only. The two physical recordings have a gap.
        fixture=b''.join(chunks)
        assert observer.session(fixture)['markers']==7
        assert not observer.trial.stream_stamps(fixture)
        for bad in (*chunks,fixture.split(b's2mpu12_read_pwron_status :')[0],
                    fixture.replace(b'Powering off.',b'no marker'),
                    fixture.replace(b'reboot: Power down',b'reboot: other')):
            try:
                observer.session(bad)
            except ValueError:
                continue
            raise AssertionError('invalid boundary accepted')
        out,removed=u.extract(chunks)
        assert sum(removed.values())==68 and out==u.DEST.read_bytes()
        lines=out.splitlines(keepends=True)
        for src,part in ((chunks[0],lines[:2269]),(chunks[1],lines[2269:])):
            raw=iter(src.splitlines(keepends=True))
            assert all(any(line==x for x in raw) for line in part)
        assert lines[2268].startswith(b'[  111.629615]') and lines[2269].startswith(b'[  449.925056]')
        assert lines[-1].startswith(b'[  454.192320]') and b'[dmesg]' not in out
        for bad in (chunks[::-1],(chunks[0]+b'x',chunks[1]),(chunks[0],)):
            try:
                u.extract(bad)
            except ValueError:
                continue
            raise AssertionError('unreviewed input')
    print('UART_EXTRACT_OK')


if __name__=='__main__':
    main()
