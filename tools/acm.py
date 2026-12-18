"""Bounded COM12 transport. Only reviewed entry points construct target programs."""
import base64
import gzip
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import subprocess
import tempfile
import time
import types

from baseline import REL, REVISION, sha
from profile_dtb import need, once

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT.parent / "e85096-linux-camera-bringup"
TOOLS = REF / "tools/functional-acceptance"
PINS = {
    "e850-wifi-acm-redraw.py": "a6e3a60b586cb139da2d71b31c8ca470d520dc8bdee799161ebf65f9b403f348",
    "e850-wifi-profile-preflight.py": "51b28f7cc21e9ef36cd3e5d3ce07d4997ff0b99d02befe9716a6d377757fc192",
}


def reference(name):
    blob = subprocess.check_output(["git", "--no-optional-locks", "-C", REF, "cat-file",
                                    "blob", REVISION + ":tools/functional-acceptance/" + name],
                                   timeout=10)
    need(sha(blob) == PINS[name], "COM12 helper drift " + name)
    m = types.ModuleType(name)
    m.__file__ = str(TOOLS / name)
    exec(compile(blob, m.__file__, "exec"), m.__dict__)
    return m


def ps_transport(timeout):
    need(12 <= timeout <= 120, "console timeout")
    port = reference("e850-wifi-acm-redraw.py").load_helper()
    pf = reference("e850-wifi-profile-preflight.py")
    text = pf.ps_code(port.TRANSPORT)
    start = text.index('        if($i -eq $commands.Count-1)')
    stop = text.index('        if(!$rc.Success', start)
    text = text[:start] + r"""
        foreach($row in ($reply -split "`n")){
            if($row -cmatch '^DVS_DATA [A-Za-z0-9+/=]{4,6000}$'){
                [Console]::WriteLine($row)
            }
        }
""" + text[stop:]
    text = once(text, "+$prompt) 12000", "+$prompt) " + str(timeout * 1000))
    text = once(text, "$phase='OPEN'", r"""$phase='OWNERSHIP'
    $other=@(Get-Process -Name putty,minicom,ttermpro -ErrorAction SilentlyContinue)
    if($other.Count -ne 0 -or $ftdi.Count -ne 0){throw [IO.IOException]::new()}
    $phase='OPEN'""")
    need("REDRAW_PROMPT" in text and "char]12" in text and "CONFIRMED_IDLE" not in text and
         text.count("$p.Open()") == 1 and text.count("$p.Close()") == 1 and
         "$p.Write(\"`r\")" not in text, "prompt safety")
    return text


def make_lines(body, boot, token):
    """Use a unique shell variable. Require a new prompt for every step."""
    need(re.fullmatch("[0-9a-f]{64}", boot) and re.fullmatch("[0-9a-f]{16}", token), "identity")
    compile(body, "acm-target", "exec")
    var = "dvs_" + token
    commands = [
        'test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && '
        f'test "$(uname -r)" = {REL} && '
        'test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = ' + boot +
        ' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured && '
        'test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0 && '
        'test "$(cat /sys/block/mmcblk0boot1/force_ro)" = 1 && '
        'test -z "${' + var + '+x}"'
    ]
    packed = base64.b64encode(gzip.compress(body, mtime=0)).decode("ascii")
    need(0 < len(packed) < 48000, "console transfer size")
    for start in range(0, len(packed), 640):
        commands.append(var + "=" + ("${" + var + "}" if start else "") + packed[start:start+640])
    wrapper = ("import sys,base64,gzip,hashlib;"
               "b=gzip.decompress(base64.b64decode(sys.stdin.buffer.read(),validate=True));"
               f"hashlib.sha256(b).hexdigest()=='{sha(body)}' or sys.exit(71);"
               "exec(compile(b,'acm-target','exec'))")
    commands.append(f'printf %s "${var}" | /usr/bin/python3 -IB -c ' + shlex.quote(wrapper))
    commands.append("unset " + var)
    marks = [f"DVS_STEP_{token}_{i}" for i in range(len(commands))]
    lines = [f" {c}; printf '\\n%s %s\\n' {m} \"$?\"" for c, m in zip(commands, marks)]
    for line in lines:
        need(len(line.encode("ascii")) < 960 and "\r" not in line and "\n" not in line, "line length")
    subprocess.run(["/bin/bash", "-n"], input=("\n".join(lines)+"\n").encode(), timeout=4, check=True)
    return lines, marks


def evidence(label):
    need(re.fullmatch("[a-z0-9-]{2,32}", label), "output label")
    os.umask(0o077)
    parent = ROOT / "evidence-private"
    parent.mkdir(mode=0o700, exist_ok=True)
    need(parent.resolve() == parent and parent.stat().st_uid == os.getuid() and
         parent.stat().st_mode & 0o077 == 0, "evidence directory")
    return Path(tempfile.mkdtemp(dir=parent, prefix=label + "-"))


def save(out, name, data):
    with (out / name).open("xb") as f:
        need(f.write(data) == len(data), "short evidence")
    need((out / name).read_bytes() == data, "evidence readback")


def parse(result, count):
    rows = result.stdout.decode("ascii").splitlines()
    steps = [l for l in rows if l.startswith("STEP=")]
    # R119. Three Reviewed PowerShell module initialization progress objects
    # (CP949 CLIXML). Any additional byte or different stream still stops.
    if result.stderr:
        need(sha(result.stderr) == "c77d2fd7a35979cec83ce4515d1357668647cc3a0290e9cf51fe3fbb6f7082d2",
             "new PowerShell diagnostic")
    need(result.returncode == 0 and
         rows.count("ACM_DEVICES=1;FTDI_DEVICES=0") == 1 and
         steps == [f"STEP={i}:0" for i in range(count)] and
         rows[-1] == "PHASE=COMPLETE" and len(rows) == count + 3,
         "COM12 receipt or status, inspect private logs")
    prefixed, = [v for v in rows if v.startswith("DVS_DATA ")]
    need(rows.index(prefixed) == rows.index(steps[-2]) + 1, "unexpected result order")
    return json.loads(base64.b64decode(prefixed[9:], validate=True))


def console(payload, boot, label, *, check, timeout=20, j1_only=False):
    need(type(check) is bool, "explicit mode")
    body = (f"EXPECTED_BOOT={boot!r}\n" + payload).encode()
    ps = ps_transport(timeout)
    lines, marks = make_lines(body, boot, secrets.token_hex(8))
    record=_exchange(label,check,body,ps,lines,marks,timeout,j1_only)
    if not check:
        need(record["boot"] == boot, "boot changed")
    return record


def identify_dvs(release, *, check):
    """Only read a boot digest on the enrolled DVS when no SSH path exists."""
    need(type(check) is bool and re.fullmatch('[a-f0-9]{64}',release),'manifest')
    code=('import hashlib,json,base64;'
          'b=open("/proc/sys/kernel/random/boot_id","rb").read().strip();'
          'd=json.dumps({"boot":hashlib.sha256(b).hexdigest()}).encode();'
          'print("DVS_DATA",base64.b64encode(d).decode())')
    commands=['test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && '
              f'test "$(uname -r)" = {REL} && '
              'test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured && '
              'test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0 && '
              'test "$(cat /sys/block/mmcblk0boot1/force_ro)" = 1 && '
              'test "$(sha256sum /opt/e850-dvs/manifest.json|cut -c1-64)" = '+release,
              '/usr/bin/python3 -IB -c '+shlex.quote(code),':']
    token=secrets.token_hex(8)
    marks=[f'DVS_STEP_{token}_{i}' for i in range(3)]
    lines=[f" {c}; printf '\\n%s %s\\n' {m} \"$?\"" for c,m in zip(commands,marks)]
    need(all(len(x)<960 and '\n' not in x and '\r' not in x for x in lines),'identity length')
    subprocess.run(['/bin/bash','-n'],input=('\n'.join(lines)+'\n').encode(),timeout=4,check=True)
    row=_exchange('dvs-link-id',check,code.encode(),ps_transport(15),lines,marks,15,True)
    if not check:
        need(set(row)=={'boot'} and re.fullmatch('[a-f0-9]{64}',row['boot']),'identity reply')
        return row['boot']


def _exchange(label,check,body,ps,lines,marks,timeout,j1_only):
    argv = ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand",
            base64.b64encode(ps.encode("utf-16-le")).decode("ascii")]
    need(len(subprocess.list2cmdline(argv)) < 27000, "PowerShell length")
    data = json.dumps(dict(commands=lines, marks=marks)).encode("ascii") + b"\n"
    if check:
        print("STATIC_ONLY", label, len(lines), max(map(len, lines)), sha(body), sha(ps.encode()))
        return None
    import fcntl
    out = evidence(label)
    print("PRIVATE", out.name, "TARGET", sha(body), flush=True)
    save(out, "target.py", body)
    save(out, "transport.ps1", ps.encode())
    save(out, "request.json", data)
    save(out, "start-ns", str(time.time_ns()).encode())
    with (out.parent / "board.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if j1_only:
            # Attended application work and read-only diagnosis only.
            devices=subprocess.check_output(['usbipd.exe','list'],timeout=12).split(b'Persisted:')[0]
            ids=re.findall(rb'(?mi)^\s*\d+-[\d.]+\s+([0-9a-f]{4}:[0-9a-f]{4})\s+',devices.lower())
            need(label in ('dvs-digit-ready','dvs-digit-install','dvs-digit-status',
                           'dvs-link-id','dvs-link-status','dvs-vpn-status') and
                 ids.count(b'1d6b:0104')==1 and b'0403:6001' not in ids and
                 not Path('/dev/ttyUSB0').exists(),'J1-only update')
        else:
            need(Path("/dev/ttyUSB0").is_char_device(), "no WSL FTDI")
            serial = Path("/sys/class/tty/ttyUSB0/device").resolve(strict=True)
            usb = next(x for x in serial.parents if (x / "idVendor").is_file())
            need((usb / "idVendor").read_text().strip() == "0403" and
                 (usb / "idProduct").read_text().strip() == "6001" and
                 (serial / "driver").resolve(strict=True).name == "ftdi_sio", "FTDI identity")
        try:
            result = subprocess.run(argv, input=data, capture_output=True,
                                    timeout=timeout + len(lines) * 2 + 28)
        except subprocess.TimeoutExpired as e:
            save(out, "out.partial", e.stdout or b"")
            save(out, "err.partial", e.stderr or b"")
            raise RuntimeError("COM12 timed out, no replay") from None
        save(out, "stdout", result.stdout)
        save(out, "stderr", result.stderr)
        save(out, "returncode", str(result.returncode).encode())
    print("RECEIPT", result.returncode, sha(result.stdout), sha(result.stderr))
    record = parse(result, len(lines))
    save(out, "result.json", (json.dumps(record, indent=2, sort_keys=True) + "\n").encode())
    return record
