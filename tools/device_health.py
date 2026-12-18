"""Board-side read-only checks shared by the hardware tests."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import time

ENVIRONMENT = '01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
OV_ARGS = '724f90d5a214cbcf6fcaacfe9ce3ec8d200f7805db3c8d9f659a20e3a2438eb6'
BOOT_FILES = {
    '/boot/Image-r3': '7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',
    '/boot/e850-r3-tmu-trial/ov5647.dtb': '30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',
    '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':
        '1517cafd16dd4a21430bb176cadcbc388be5bff88677c9911327713171577053',
    '/boot/e850-isp-vblank-1517cafd/trial-initramfs.cpio.gz':
        'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',
}
FREQUENCIES = (546000, 650000, 806000, 949000, 1053000, 1157000,
               1300000, 1456000, 1586000, 1742000, 1846000, 2002000)
PROTECTION = ('exynos_thermal', 'exynos_itmon', 'exynos_dm', 'exynos_acme', 'ems',
              's2mpu12_mfd', 's2mpu12_regulator', 'exynos_devfreq', 'gpu_cooling')
EXTRA = re.compile(r'EXT4-fs error|Buffer I/O error|CSIS_ERR_|DTP detected|firmware panic|'
                   r'BUCK(?:\[\d+\]|BOOST) (?:OCP|OI) IRQ|PMIC thermal (?:120|140)C IRQ|'
                   r'Unexpected interrupt latency|CSIS.*(?:CRC error|overflow)|'
                   r'ITMON.*(?:fatal|timeout error)|I/O error, dev mmcblk', re.I)
APM = re.compile(r'wlbt: [0-9A-F]{8} (?:\*{13}DONE apm_ipc_protocol_setup\(void\) \\x0a|'
                 r'\*{13}\\x0a|BUCK10_LDOS Command sequence completed|APM IPC apm_proto_check_valid_ack\(\)|'
                 r'APM IPC -- CMD (?:[89]|1[0-9]|20|2[2-9]|3[0-4]) VALID !)')
EARLY_MMC = re.compile(rb'4,\d+,\d+,-;dwmmc_exynos 12100000\.dwmmc0: Unexpected interrupt latency\n'
                       rb'(?: SUBSYSTEM=platform\n DEVICE=\+platform:12100000\.dwmmc0\n)?')
STORAGE_FAULT = re.compile(r'I/O error|EXT4-fs (?:error|warning)|JBD2:.*(?:error|abort)|'
                           r'(?:mmc0:|mmcblk0:|12100000\.dwmmc0:).*(?:timeout|timed out|crc error|error -\d+)',re.I)


def need(ok, why):
    if not ok:
        raise RuntimeError(why)


def read(path):
    return Path(path).read_text().strip()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def command(*args):
    return subprocess.check_output(args, text=True, timeout=5).strip()


def actual(path):
    p = Path(path)
    need(p.resolve(strict=True) == p and stat.S_ISREG(p.lstat().st_mode), 'file ' + str(p))
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def boot_id():
    return digest(read('/proc/sys/kernel/random/boot_id').encode())


def thermal(root=Path('/sys/class/thermal')):
    values = {}
    for z in root.glob('thermal_zone*'):
        name = read(z / 'type').removesuffix('_THERMAL')
        val = int(read(z / 'temp'))
        need(name not in values and read(z / 'mode') == 'enabled' and
             5000 <= val < 76000 and val != 10000, 'temperature STOP ' + name)
        values[name] = val
    need(values.keys() == {'G3D', 'LITTLE0', 'LITTLE1'}, 'TMU zones')
    return values


def hardware(boot, cmd_hash):
    need(boot_id() == boot and read('/proc/1/comm') == 'systemd' and os.getuid() == 0, 'identity')
    need(digest(read('/proc/cmdline').encode()) == cmd_hash and
         read('/sys/devices/system/cpu/online') == '0-7' and
         read('/proc/sys/kernel/tainted') == '12288', 'command line/CPU/taint')
    values = thermal()
    need(read('/sys/kernel/debug/exynos-thermal/emul_call') == '0', 'emulated temperature')
    need(command('findmnt', '-rn', '-o', 'SOURCE,FSTYPE', '/') == '/dev/mmcblk0p24 ext4' and
         read('/sys/fs/ext4/mmcblk0p24/errors_count') == '0' and
         read('/sys/block/mmcblk0boot1/force_ro') == '1', 'storage')
    for n in PROTECTION:
        need(Path('/sys/module', n).is_dir(), 'missing ' + n)
    for name, wanted in {'scheduler_ready': 'Y', 'tables_ready': 'Y', 'provider_ready': 'Y',
                         'policy_failed': 'N'}.items():
        need(read('/sys/module/ems/parameters/' + name) == wanted, 'EMS ' + name)
    for n in ('policy0', 'policy4'):
        base = Path('/sys/devices/system/cpu/cpufreq') / n
        need(read(base / 'scaling_governor') == 'schedutil' and
             tuple(map(int, read(base / 'scaling_available_frequencies').split())) == FREQUENCIES,
             'DVFS ' + n)
    return values


def irq_counts(text):
    irqs = {k: [] for k in ('BUCK_OCP_IRQ', 'BB_OCP_IRQ', 'BUCK_OI_IRQ', 'TEMP_IRQ')}
    for line in text.splitlines():
        parts = line.split()
        if parts and parts[-1] in irqs:
            counts = parts[1:9]
            need(len(counts) == 8, 'IRQ CPU count')
            irqs[parts[-1]].append(sum(map(int, counts)))
    return irqs


def storage():
    with open('/dev/mmcblk0boot1', 'rb', buffering=0) as env:
        need(digest(env.read(131072)) == ENVIRONMENT, 'boot1 fingerprint')
    for name, expected in BOOT_FILES.items():
        thermal()
        need(actual(name) == expected, 'boot file ' + name)


def archived_rows(data):
    rows = re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)', data)[1:]
    need(rows and b''.join(rows) == data, 'archive framing')
    for seq, row in enumerate(rows):
        need(row.endswith(b'\n') and int(row.split(b',', 2)[1]) == seq, 'archive gap')
    return rows


def join_records(rows, pull, trace, limit=20000):
    """Match the same boot's archived tail before accepting any new record."""
    overlap = False
    last = -1
    for _ in range(limit):
        try:
            record = pull()
        except BlockingIOError:
            need(overlap, 'no live overlap')
            return
        except BrokenPipeError:
            need(not overlap, 'live kernel overrun')
            trace['rotated'].append(last)
            need(len(trace['rotated']) <= 8, 'excessive rotation')
            continue
        need(record.endswith(b'\n'), 'short record')
        number = int(record.split(b',', 2)[1])
        need(number > last, 'kernel sequence reversal')
        if not overlap:
            trace.setdefault('oldest', number)
            need(number < len(rows) and record == rows[number], 'uncovered history ' + str(number))
            overlap = number == len(rows) - 1
        else:
            need(number == last + 1, 'new kernel gap')
            yield record
        last = number
    raise RuntimeError('kernel log limit')


def early_mmc(rows, mounts, errors):
    """Only one pending command IRQ *before* the archived, successful root remount."""
    hits = [i for i, row in enumerate(rows) if b'Unexpected interrupt latency' in row]
    if len(hits) != 1:
        return None
    seq = hits[0]
    rw = [r.split() for r in mounts.splitlines() if r.split()[1:2] == ['/']]
    if (not EARLY_MMC.fullmatch(rows[seq]) or int(rows[seq].split(b',')[1]) != seq or
            errors != '0' or len(rw) != 1 or rw[0][:3] != ['/dev/mmcblk0p24','/','ext4'] or
            'rw' not in rw[0][3].split(',') or
            any(STORAGE_FAULT.search(row.decode(errors='replace')) for row in rows)):
        return None
    remount = [i for i,row in enumerate(rows) if re.match(
        rb'\d+,\d+,\d+,-;EXT4-fs \(mmcblk0p24\): re-mounted\. Opts: ',row)]
    return seq if remount and seq < remount[0] else None


def verify_wifi_summary(summary, apm, early):
    entries = re.findall(r'(?m)^WLAN_KMSG_SUMMARY apm_progress=(\d+) review=(\d+)$', summary)
    reviewed = re.findall(r'(?m)^WLAN_KMSG_EARLY_MMC_REVIEW seq=(\d+)$', summary)
    notes = re.findall(r'(?m)^WLAN_KMSG_REVIEW seq=(\d+) priority=(\d+)$', summary)
    expected = [] if early is None else [str(early)]
    need(entries == [(str(apm),str(len(expected)))] and reviewed == expected and
         notes == [(n,'4') for n in expected] and 'WLAN_MMC_PENDING' not in summary and
         'WLAN_DRIVER_READY channel=1' in summary,'WLAN progress count')


def kmsg(fault, benign, trace, *, diagnose=False):
    unit = 'e850-wifi.service'
    begin, end = (int(command('systemctl','show',unit,'-p','ExecMain' + phase + 'TimestampMonotonic',
                              '--value')) for phase in ('Start','Exit'))
    need(0 < begin < end and command('systemctl','is-active',unit) == 'active'
         and read('/sys/class/net/wlan0/carrier') == '1', 'WLAN startup window')
    trace.update(wlan_us=[begin, end], apm=0)
    path = Path('/run/e850-platform-startup.kmsg')
    need(path.resolve(strict=True) == path and path.stat().st_uid == 0 and
         not path.stat().st_mode & 0o022 and 0 < path.stat().st_size < 8388608, 'log metadata')
    data = path.read_bytes()
    rows = archived_rows(data)
    early = early_mmc(rows, read('/proc/mounts'), read('/sys/fs/ext4/mmcblk0p24/errors_count'))
    if early is not None:
        trace['early_mmc'] = dict(seq=early, sha256=digest(rows[early]))
    trace.update(archived=len(rows), startup_sha=digest(data), rotated=[])
    flags = set()
    count = 0
    last = -1

    def inspect(line):
        nonlocal count, last
        count += len(line)
        match = re.match(rb'^(\d+),(\d+),\d+,[^;]+;([^\n]*)', line)
        need(match and count < 16 << 20, 'malformed kmsg')
        seq = int(match[2])
        need(seq == last + 1, 'kernel sequence gap')
        last = seq
        msg = match[3].decode(errors='replace')
        time_us = int(line.split(b',', 3)[2])
        known = int(match[1]) == 0 and begin <= time_us <= end and APM.fullmatch(msg)
        if known:
            trace['apm'] += 1
        if ((int(match[1]) % 8 <= 2 and not known) or STORAGE_FAULT.search(msg)
                or fault.search(msg) and not benign.search(msg) or EXTRA.search(msg) and seq != early):
            need(diagnose, 'kernel fault record ' + str(seq))
            trace['matches'] = trace.get('matches', 0) + 1
            if sum(map(len,trace.setdefault('raw', []))) + len(line) * 2 < 2400:
                trace['raw'].append(base64.b64encode(line).decode())
        for label in ('s2mpu12_set_interrupt: Done', 's2mpu12_oi_function: Done',
                      '0x89[0x1f]', 'E850_TMU_INIT COMPLETE read-only'):
            if label in msg:
                flags.add(label)

    for line in rows:
        inspect(line)
    fd = os.open('/dev/kmsg', os.O_RDONLY | os.O_NONBLOCK)
    start = time.monotonic()
    try:
        os.lseek(fd, 0, os.SEEK_SET)
        for line in join_records(rows, lambda: os.read(fd, 65536), trace):
            need(time.monotonic() - start < 5, 'kernel log time')
            inspect(line)
    finally:
        os.close(fd)
    summary = command('journalctl','-b','-u',unit,'-o','cat','--no-pager','-n','60')
    entries = re.findall(r'(?m)^WLAN_KMSG_SUMMARY apm_progress=(\d+) review=(\d+)$', summary)
    trace['driver_count'] = entries
    if not diagnose:
        verify_wifi_summary(summary,trace['apm'],early)
    return [0, last, count, len(flags)]


def report(result):
    data = base64.b64encode(json.dumps(result, sort_keys=True, separators=(',', ':')).encode())
    need(len(data) <= 6000, 'report bound')
    print('DVS_DATA ' + data.decode(), flush=True)


def run_checked(task, expected):
    result = {'boot': boot_id(), 'ok': False}
    try:
        need(result['boot'] == expected, 'boot ID mismatch')
        task(result)
        need(boot_id() == expected, 'boot changed')
        result['ok'] = True
    except Exception as exc:
        result['error'] = [type(exc).__name__, str(exc)[:180], exc.__traceback__.tb_lineno]
    report(result)
