"""Ensure no untrusted text from the UART appears in a public report."""
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import uart_report as report


def reject(call):
    try:
        call()
    except (ValueError,OSError):
        return
    raise AssertionError('invalid capture accepted')


def main():
    secret=b'not-a-public-identifier'
    args=b'allowed test profile'
    zones=[b'[ 12.120000] E850_TMU_INIT zone='+z+b' read cached_temp=46 '+secret
           for z in (b'LITTLE1',b'LITTLE0',b'G3D')]
    event=b'\r\n'.join([b'\0U-Boot 2026.01-dirty '+secret,b'Starting kernel ...',
                          b'[ 0.000000] Linux version '+report.baseline.REL.encode()+b' '+secret,
                          b'[ 0.000000] Kernel command line: '+args,*zones,
                          b'E850_TMU_INIT COMPLETE read-only',secret])
    with patch.object(report.device_health,'OV_ARGS',report.baseline.sha(args)):
        text=report.timeline(event)
        assert secret.decode() not in text and args.decode() not in text
        assert text.count('46°C')==3 and 'NUL 바이트 1개' in text
        for bad in (b'',event*2,event+b'Kernel panic',event.replace(b'46',b'76'),
                    event.replace(args,b'unknown'),event.replace(b'Starting kernel ...',b''),
                    event.replace(b'Linux version',b'wrong version')):
            reject(lambda:report.timeline(bad))
        with tempfile.TemporaryDirectory() as base,patch.object(report,'HERE',Path(base)/'tools'):
            path=Path(base)/'evidence-private'/'run-listen-boot-12345678'
            path.mkdir(parents=True)
            digest=report.baseline.sha(event)
            wire=path/'serial.uart'
            err=path/'receiver.err'
            wire.write_bytes(event)
            err.touch()
            assert report.receipt(path,digest)==text
            reject(lambda:report.receipt(path,'1'*64))
            reject(lambda:report.receipt(path.parent,digest))
            err.write_bytes(b'error')
            reject(lambda:report.receipt(path,digest))
            err.unlink()
            err.symlink_to('/dev/null')
            reject(lambda:report.receipt(path,digest))
    print('UART_REPORT_OK privacy, order, thermal, profile, receiver, path, digest')


if __name__=='__main__':
    main()
