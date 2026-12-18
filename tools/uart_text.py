"""Decode the complete J5 recording in order. Do not infer any missing text or time."""
import hashlib
from pathlib import Path
import re
import stat
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import baseline

ORIGIN = HERE.parent / 'evidence-private'
SOURCE = ORIGIN / 'run-listen-boot-r_nfhu2j'
WIRE = '83c23cc62a4ec56ccd60d71496732588e2868806b43daeca1ce32cf0e9d5ca7b'
OUT = ORIGIN / 'UART-20261218-1523'
NAME = 'E850-DVS-boot.txt'


def decode(data):
    rows = data.splitlines(keepends=True)
    text = []
    for row in rows:
        line = row.removesuffix(b'\n').removesuffix(b'\r')
        line = line.replace(b'\0', b'').replace(b'\x1b[K', b'').replace(b'\\x2d', b'-')
        if re.search(rb'[^\x20-\x7e\t]', line):
            raise ValueError('unreviewed terminal bytes')
        text.append(line.expandtabs(8).rstrip())
    return b'\r\n'.join(text) + b'\r\n'


def source():
    err = SOURCE / 'receiver.err'
    if err.resolve(strict=True) != err or not stat.S_ISREG(err.lstat().st_mode) or err.stat().st_size:
        raise ValueError('receiver error')
    return baseline.check_file(SOURCE / 'serial.uart', WIRE, 230938)


def timeline(raw):
    """Review is specific to this exact recording. Never accept a different boot here."""
    if hashlib.sha256(raw).hexdigest() != WIRE:
        raise ValueError('unreviewed recording')
    lines = decode(raw).decode('ascii').splitlines()
    fixed = {
        3: 'U-Boot 2026.01-dirty [build details withheld]',
        40: 'Linux version ' + baseline.REL + ' [build details withheld]',
        122: 'Kernel command line [withheld]',
        249: 'wireguard: [copyright notice withheld]',
        280: 'device-mapper: ioctl initialized [contact withheld]',
        336: 'Loaded X.509 cert [fingerprint withheld]',
        341: 'cfg80211: Loaded X.509 cert [fingerprint withheld]',
        342: 'cfg80211: Loaded X.509 cert [fingerprint withheld]',
        357: '[stage1] Bootargs [withheld]',
        1275: 'systemd: Hostname [withheld]',
        1574: '[hardware data withheld]',
        1803: 'wlbt: Firmware BUILD_ID [withheld]',
        1804: 'wlbt: Firmware ttid [withheld]',
        1885: 'wlbt: RF_CHIP_VERSION [withheld]',
        2078: 'wlbt: wlan0 opened [MAC withheld]',
        2081: 'wlbt: wlan0 connect [SSID and BSSID withheld]',
        2083: 'wlbt: WIFI_EVENT_FW_AUTH_STARTED [BSSID withheld]',
        2123: 'wlbt: wlan0 address changed [IP withheld]',
    }
    result = []
    for number, row in enumerate(lines, 1):
        if number < 39:
            stamp, body = ('[U-Boot] ' if row else ''), row
        else:
            m = re.fullmatch(r'(\[ *\d+\.\d{6}\])[ I]\[\d+:[^\]]{15}: *\d+\] ?(.*)', row)
            if not m:
                raise ValueError('record format ' + str(number))
            stamp, body = m[1] + ' ', m[2]
        if 2078 <= number <= 2123:
            dhcp = re.search(r'DHCP \[(DISCOVER|OFFER|REQUEST|ACK)\]', body)
            body = ('wlbt: DHCP ' + dhcp[1]) if dhcp else 'wlbt: [network details withheld]'
        body = fixed.get(number, body)
        if number != 2128:
            body = re.sub(r'(?i)(?<![a-z0-9])(?:0x)?[0-9a-f]{12,}(?![a-z0-9])', '<address>', body)
        result.append((stamp + body).rstrip())
    if len(result) != 2455 or sum(bool(re.match(r'^\[ *\d+\.\d{6}\]',x)) for x in result) != 2417:
        raise ValueError('time series incomplete')
    return ('\n'.join(result)+'\n').encode('ascii')


def main():
    raw = source()
    data = decode(raw)
    lines = data.splitlines()
    if len(lines) != 2455 or not lines[2].startswith(b'U-Boot ') or not lines[-1].endswith(b'sensor_module_probe(0)'):
        raise ValueError('unexpected range')
    OUT.mkdir(mode=0o700)
    path = OUT / NAME
    with path.open('xb') as f:
        f.write(data)
    path.chmod(0o600)
    if path.read_bytes() != data:
        raise ValueError('text readback')
    print('UART_TEXT_OK', len(lines), len(data), hashlib.sha256(data).hexdigest(), path)


if __name__ == '__main__':
    main()
