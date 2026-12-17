"""Offline, receive-only proof validation. A historical log is optional."""
from pathlib import Path
import sys
from unittest.mock import patch
from contextlib import contextmanager

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import shutdown_observer as so

OLD='16a6547bd120fad02ba73dcc94afc7a6036c912fb158b68f93cd530c6ce8560a'


def sample():
    messages=[
        'systemd-shutdown[1]: Syncing filesystems and block devices.',
        "(sd-remount)[23]: Remounting '/' read-only with options ''.",
        'EXT4-fs (mmcblk0p24): re-mounted. Opts: (null)',
        'systemd-shutdown[1]: All filesystems unmounted.',
        'systemd-shutdown[1]: Syncing filesystems and block devices.',
        'systemd-shutdown[1]: Powering off.',
        'reboot: Power down',
    ]
    return b''.join(f'[  214.{i}00000] [0:systemd-shutdow:    1] {msg}\r\n'.encode()
                    for i,msg in enumerate(messages))


def reject(data,base=210):
    try:
        so.parse(data,base,8)
    except ValueError:
        return
    raise AssertionError('incomplete shutdown accepted')


def cases(data):
    assert so.parse(data,210,8)['markers']==7
    for marker in so.MARKERS:
        part=marker.search(data)[0]
        reject(data.replace(part,b''))
        reject(data+part)
        reject(data+b'\r\n'+part)
    reject(data[:so.MARKERS[-1].search(data).end()-1])
    second=list(so.MARKERS[0].finditer(data))[1][0]
    reject(data.replace(second,b''))
    reject(data.replace(second,second+second))
    reject(data.replace(b'mmcblk0p24',b'mmcblk0p25'))
    reject(data.replace(b'read-only',b'read-write'))
    reject(data,230)
    reject(data,180)
    a,b=(m.search(data)[0] for m in so.MARKERS[1:3])
    reject(data.replace(a,b'__swap__').replace(b,a).replace(b'__swap__',b))
    for text in (b'I/O error, dev mmcblk0',b'Kernel panic',b'BUCK[2] OI IRQ',
                 b'Starting kernel ...',b'U-Boot 2026',b'Failed to unmount',b'CSIS_ERR_CRC'):
        reject(data+b'\n'+text+b'\n')
    return 33


def simulated(data):
    @contextmanager
    def fake_receive(_):
        yield bytearray(data)
    with patch.object(so.trial,'receive',fake_receive),\
         patch.object(so.time,'monotonic',side_effect=[10,12,18]),patch.object(so.time,'sleep'):
        assert so.listen(None,210)['sha256']==so.sha(data)
    with patch.object(so.trial,'receive',fake_receive),\
         patch.object(so.time,'monotonic',side_effect=[10,221]):
        try:
            so.listen(None,210)
        except RuntimeError as err:
            assert 'no complete' in str(err)
        else:
            raise AssertionError('timeout accepted')


if __name__=='__main__':
    assert len(sys.argv) in (1,2)
    bad=cases(sample())
    simulated(sample())
    if len(sys.argv)>1:
        data=Path(sys.argv[1]).read_bytes()
        assert so.sha(data)==OLD
        bad+=cases(data)
    print('DVS_SHUTDOWN_OBSERVER_PASS historical='+str(len(sys.argv)-1),'rejected='+str(bad),'timeout=1')
