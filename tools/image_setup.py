"""On-device DVS enrolment. Installed in fresh images only. No reboot or camera start."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import time

ROOT = Path('/opt/e850-dvs')
RELEASE = '@DVS_MANIFEST@'
WANTS = Path('/etc/systemd/system/multi-user.target.wants')
LINK = WANTS / 'e850-dvs.service'
KERNEL = '5.10.157-debian-r3-g3b6b9ca51034-dirty'


def need(ok, why):
    if not ok:
        raise ValueError(why)


def verify(path, mode=None):
    meta = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(meta.st_mode) and
         meta.st_nlink == 1 and meta.st_uid == 0 and not meta.st_mode & 0o022 and
         (mode is None or stat.S_IMODE(meta.st_mode) == mode), 'file '+path.name)
    with path.open('rb') as src:
        return hashlib.file_digest(src, 'sha256').hexdigest()


def on_console():
    # A sudo monitor may have put the child on its own pseudo-terminal.
    # Check the kernel's terminal number up the local process chain.
    target = Path('/dev/ttyGS0').stat()
    need(stat.S_ISCHR(target.st_mode), 'J1 console missing')
    pid = os.getpid()
    for _ in range(8):
        if pid <= 1:
            break
        record = Path('/proc', str(pid), 'stat').read_text().rsplit(') ', 1)[1].split()
        if int(record[4]) == target.st_rdev:
            return True
        pid = int(record[1])
    return False


def verify_profile():
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and os.geteuid() == 0 and
         sys.stdin.isatty() and sys.stdout.isatty() and os.uname().release == KERNEL and
         re.fullmatch('[0-9a-f]{64}', RELEASE), 'local administrator on the matching image required')
    need(on_console(), 'use the local J1 console')
    need(ROOT.resolve(strict=True) == ROOT and ROOT.stat().st_uid == 0 and
         stat.S_IMODE(ROOT.stat().st_mode) == 0o755, 'DVS folder')
    file = ROOT / 'manifest.json'
    need(verify(file, 0o600) == RELEASE, 'image profile')
    files = json.loads(file.read_bytes())['files']
    need({p.name for p in ROOT.iterdir()} == set(files) | {'manifest.json'}, 'profile entries')
    for name, expected in files.items():
        need(verify(ROOT / name) == expected, name)
    for name, expected in json.loads((ROOT / 'platform.json').read_bytes()).items():
        need(verify(Path(name)) == expected, 'platform file '+name)


def platform(boot, device, protect, sel):
    device.hardware(boot, device.OV_ARGS)
    protect.state(boot)
    sel.safe(sel.STATE, 0o700)
    protect.unowned()
    protect.rail(protect.rail_path(), False)
    for unit in ('e850-platform', 'e850-debug-kinfo', 'e850-wifi', 'e850-access',
                 'e850-desktop@e850', 'e850-xfce@e850', 'e850-poweroff.socket',
                 'serial-getty@ttyGS0'):
        need(device.command('systemctl', 'is-active', unit) == 'active', unit)
    for unit in sel.BLOCKED:
        key = unit.replace('@.', '@e850.')
        need(device.command('systemctl', 'show', key, '-p', 'ActiveState', '--value') == 'inactive',
             'camera or HDMI conflict')
    need(device.read('/sys/class/net/wlan0/carrier') == '1', 'Wi-Fi')
    verify(Path('/opt/e850-remote/access-pair'), 0o600)
    need(device.read('/run/e850-platform-startup.log').count('E850_DVS_COMMON_PASS') == 1,
         'camera-free platform')
    sel.no_legacy_hdmi()
    sel.safe(WANTS, 0o755)
    need(not os.path.lexists('/opt/e850-hdmi-init/authorized'), 'HDMI profile')
    policy = json.loads((ROOT / 'policy.json').read_bytes())
    need(device.kmsg(re.compile(policy['fault'], re.I), re.compile(policy['benign']), {})[3] == 4,
         'protection markers')
    protect.state(boot)


def enabled(device):
    need(LINK.is_symlink() and os.readlink(LINK) == '../e850-dvs.service' and
         LINK.resolve(strict=True) == WANTS.parent / LINK.name and
         device.command('systemctl', 'is-enabled', LINK.name) == 'enabled', 'service link')


def passive(doc, release, boot, calibration):
    need(doc['boot'] == boot and doc['release'] == release and doc['state'] == 'TESTED',
         'simulation identity')
    guard = doc['protection']
    evidence = guard['kernel']
    need(guard['states'] == [0] and guard['profile'] == 'STANDBY' and
         not evidence['power'] and not evidence['cis'] and not evidence['dma'] and
         len(evidence['binding']) == 5 and guard['gpu_metric'] == 'runtime_pm' and
         guard['samples'] > guard['missing_gpu'] and 0 < guard['max_gap_ms'] < 800 and
         set(guard['peak']) == {'G3D', 'LITTLE0', 'LITTLE1'} and
         all(5000 <= v < 76000 and v != 10000 for v in guard['peak'].values()),
         'passive protection')
    result = doc['result']
    screen = result['screen']
    check = result['queue_test']
    need(check['words'] == 8388608 and check['bands'] == 4 and
         0 <= check['peak'] <= 32 and 1 <= check['seconds'] < 4, 'decoder load')
    need(result['source'] == 'generated' and result['windows'] == screen['shown'] == 192 and
         result['inferences'] == 56 and len(screen['proofs']) == len(set(screen['proofs'])) == 8 and
         screen['renderer']['compared'] == 18 and screen['renderer']['gpu'] >= 18 and
         screen['benchmark']['sha256'] == calibration and result['gpu']['type'] == 4,
         'CPU/Mali result')
    return screen['image']


def prepare(boot, device, protect, sel):
    pin = input('검토한 boot1 앞 131072바이트의 SHA-256을 입력하세요. ').strip()
    need(re.fullmatch('[0-9a-f]{64}', pin), 'boot1 SHA-256')
    need(input('단안 S5KRC1S 연결과 별도 복구본을 확인했다면 S5KRC1S를 입력하세요. ') == 'S5KRC1S',
         'sensor and recovery confirmation')
    platform(boot, device, protect, sel)
    with sel.locked():
        need(not os.path.lexists(LINK) and not list(sel.STATE.iterdir()), 'existing selection or incomplete enrolment')
        need(not any((protect.MODULE / name).exists() for name in protect.CAMERA_MODULES),
             'camera already active')
        need(device.command('systemctl', 'show', 'e850-dvs', '-p', 'ActiveState', '--value')
             == 'inactive', 'service already started')
        need(device.environment() == pin, 'boot1 differs from the reviewed digest')
        for name, expected in device.BOOT_FILES.items():
            protect.state(boot)
            need(device.actual(name) == expected, 'boot file')
        sel.atomic(sel.STATE / 'environment.json', {'sha256': pin})
        device.storage()
        protect.state(boot)
        protect.rail(protect.rail_path(), False)
        # An interrupted enrolment has no usable selection. Never start the unit here.
        LINK.symlink_to('../e850-dvs.service')
        sel.directory_sync(WANTS)
        enabled(device)
        protect.state(boot)
        sel.atomic(sel.STATE / 'selection.json',
                   dict(phase='TRIAL', generation=0, boot=boot, release=RELEASE))
    print('TRIAL_NEXT_BOOT')


def confirm(boot, device, protect, sel):
    import decoder
    platform(boot, device, protect, sel)
    enabled(device)
    sel.safe(sel.RUN, 0o700)
    before = sel.load()
    need(before == dict(boot=boot, phase='TESTED', generation=2, release=RELEASE),
         'expected a completed first passive trial')
    policy = json.loads((ROOT / 'policy.json').read_bytes())

    def check():
        sel.check_heartbeat(before)
        protect.state(boot)
        protect.modules(policy['notes'], True)
        protect.idle(protect.rail_path())
        protect.unowned()
        need(protect.cis() == 0 and not os.path.lexists(sel.RUN / 'failure.json') and
             device.command('systemctl', 'is-active', 'e850-dvs') == 'active', 'passive service')

    check()
    device.storage()
    status = sel.RUN / 'status.json'
    verify(status, 0o600)
    digest = passive(json.loads(status.read_bytes()), RELEASE, boot, decoder.CALIBRATION)
    need(verify(sel.RUN / 'simulated.png') == digest, 'synthetic display evidence')
    check()
    ready = sel.update(before, 'READY', boot)
    # The service publishes the new standby selection on its next heartbeat.
    # Wait for that report without issuing any command to the sensor.
    deadline = time.monotonic() + 3.5
    while True:
        protect.state(boot)
        beat = sel.RUN / 'heartbeat.json'
        verify(beat, 0o600)
        if json.loads(beat.read_bytes())['selection'] == ready:
            break
        need(time.monotonic() < deadline, 'no READY heartbeat')
        time.sleep(0.15)
    sel.check_heartbeat(ready)
    protect.state(boot)
    print('READY_EXIT_CONSOLE_THEN_DESKTOP_POWER_OFF')


def main():
    os.umask(0o077)
    os.environ['PATH'] = '/usr/sbin:/usr/bin:/sbin:/bin'
    need(sys.argv[1:] in (['prepare'], ['confirm']), 'prepare | confirm')
    verify_profile()
    sys.path.insert(0, str(ROOT))
    import device_health as device
    import protection as protect
    import selector as sel
    need(sel.ROOT == ROOT and sel.manifest() == RELEASE, 'wrong application')
    action = prepare if sys.argv[1] == 'prepare' else confirm
    action(device.boot_id(), device, protect, sel)


if __name__ == '__main__':
    main()
