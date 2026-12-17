"""Read-only observation before a camera swap. Never opens either serial port."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from baseline import REVISION, REL, sha
from profile_dtb import need

REPO = HERE.parent.parent / "e85096-linux-camera-bringup"
ARCHIVE = "docs/archive/20261216-isp-tuning_KO.md"
ARCHIVE_SHA = "00b6776cd7a835b8100bf45dc4ba6ab4a8bb008cf12165283b105853e23e8bcd"
TARGET = r"""
import hashlib,json,os,subprocess
from pathlib import Path
def read(path):
    return Path(path).read_text().strip()
def run(*args):
    return subprocess.check_output(args, text=True, timeout=6).strip()
def digest(data):
    return hashlib.sha256(data).hexdigest()
def boot():
    return digest(read('/proc/sys/kernel/random/boot_id').encode())
def need(cond, why):
    if not cond:
        raise RuntimeError(why)
def temps():
    t={}
    for z in Path('/sys/class/thermal').glob('thermal_zone*'):
        n=read(z/'type').removesuffix('_THERMAL')
        v=int(read(z/'temp'))
        need(n not in t and read(z/'mode')=='enabled' and 5000<=v<76000 and v!=10000,'thermal STOP')
        t[n]=v
    need(set(t)=={'LITTLE0','LITTLE1','G3D'},'zones')
    return t
need(os.getuid()==1000 and read('/proc/1/comm')=='systemd' and os.uname().release==RELEASE,'identity')
result={'boot':boot(),'t0':temps(),'uptime_s':int(float(read('/proc/uptime').split()[0]))}
need(run('findmnt','-rn','-o','SOURCE,FSTYPE','/')=='/dev/mmcblk0p24 ext4' and
     read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','storage')
need(read('/sys/devices/system/cpu/online')=='0-7' and read('/proc/sys/kernel/tainted')=='12288','cpu/taint')
need(not Path('/sys/module/is_cis_s5krc1s').exists(),'DVS loaded')
for n,h in [('fimc_is','16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5'),
            ('is_cis_ov5647','55b852f77a83aaa42b4bc05e88a614954f3e69c30aa5b8d384855449eaaa958f')]:
    need(digest(Path('/sys/module',n,'notes/.note.gnu.build-id').read_bytes())==h,'module '+n)
for name in ['exynos_thermal','exynos_itmon','exynos_dm','exynos_acme','ems']:
    need(Path('/sys/module',name).is_dir(),name)
for n in ['policy0','policy4']:
    pol=Path('/sys/devices/system/cpu/cpufreq',n)
    need(read(pol/'scaling_governor')=='schedutil' and len(read(pol/'scaling_available_frequencies').split())==12,n)
for n in ['14410000.is_sensor1','14430000.exynos_is']:
    need(read('/sys/bus/platform/devices/'+n+'/power/runtime_status')=='suspended','camera in use')
need(not os.path.lexists('/run/e850-camera/latest') and read('/sys/class/net/wlan0/carrier')=='1','camera/network')
units=['e850-platform','e850-wifi','e850-tailscaled','e850-access','e850-desktop@e850','e850-xfce@e850',
       'e850-isp@e850','e850-poweroff.socket','e850-debug-kinfo','e850-isp-icon@e850']
need(digest(Path('/etc/systemd/system/e850-access.service').read_bytes())==
     '90ae3f4ecae74691424ffc2c62978da9ebe81fc608898a39f817855c7f05a95e','SSH provider')
need('/usr/sbin/sshd' in run('systemctl','show','-p','ExecStart','--value','e850-access.service'),
     'unexpected SSH service')
result['stock_ssh']=run('systemctl','show','ssh.service','-p','ActiveState','--value')
states=run('systemctl','is-active',*units).splitlines()
need(len(states)==len(units),'service count')
result['inactive']={u:s for u,s in zip(units,states) if s!='active'}
result['active']=states.count('active')
result['state']=subprocess.run(['systemctl','is-system-running'],text=True,capture_output=True,timeout=6).stdout.strip()
result['failed']=len(run('systemctl','--failed','--plain','--no-legend','--no-pager').splitlines())
result['acm']=read('/sys/class/udc/13600000.dwc3/state')
result['t1']=temps()
need(boot()==result['boot'],'reboot')
print(json.dumps(result,sort_keys=True))
"""


def local_script():
    raw = subprocess.check_output(["git", "--no-optional-locks", "-C", REPO, "cat-file", "blob",
                                   REVISION + ":" + ARCHIVE], timeout=10)
    need(sha(raw) == ARCHIVE_SHA, "pinned launcher preflight")
    lines = raw.decode().split("### Windows PowerShell 전송 3\n\n")[1].splitlines()[1:7]
    need(len(lines) == 6 and "0198dab5" in lines[-1], "launcher identity")
    return "\n".join(lines + [
        'Join-Path $d ssh_config',
        '"ACM=" + [int]([IO.Ports.SerialPort]::GetPortNames() -contains "COM12")',
        '"VIEWERS=" + @(Get-Process -Name vncviewer -ErrorAction SilentlyContinue | '
        r'Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count',
        '"TERMINALS=" + @(Get-Process -Name putty,minicom,teraterm,ttermpro -ErrorAction SilentlyContinue).Count',
    ])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    modes = ap.add_mutually_exclusive_group(required=True)
    for action in ("check", "pc", "ov"):
        modes.add_argument("--" + action, action="store_true")
    args = ap.parse_args()
    code = ("RELEASE=" + repr(REL) + "\n" + TARGET).encode()
    compile(code, "observer", "exec")
    ps = local_script()
    need(len(ps) < 4000, "PowerShell length")
    if args.check:
        print("STATIC", sha(code), sha(ps.encode()))
        return
    cfg, acm, viewers, terminals = subprocess.check_output(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", ps],
        text=True, timeout=12).splitlines()
    need(cfg.endswith(r"\E850Remote\ssh_config") and acm in ("ACM=0", "ACM=1") and
         viewers.startswith("VIEWERS=") and terminals.startswith("TERMINALS="), "PC status")
    print("PC_LAUNCHER_OK", acm, viewers, terminals, "WSL_FTDI=" + str(Path('/dev/ttyUSB0').is_char_device()),
          flush=True)
    if not args.ov:
        return
    os.umask(0o077)
    private = HERE.parent / "evidence-private"
    private.mkdir(mode=0o700, exist_ok=True)
    need(private.resolve() == private and not private.stat().st_mode & 0o077, "private output directory")
    out = Path(tempfile.mkdtemp(dir=private, prefix="ov-check-"))
    stamp = datetime.now(timezone.utc).isoformat()
    result = subprocess.run(["ssh.exe", "-F", cfg, "-T", "-o", "ConnectTimeout=5",
                             "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
                             "-o", "ClearAllForwardings=yes", "e850", "python3 -IB -"],
                            input=code, capture_output=True, timeout=30)
    for name, data in (("stdout", result.stdout), ("stderr", result.stderr), ("target.py", code),
                       ("started", stamp.encode())):
        with (out / name).open("xb") as dst:
            dst.write(data)
    print(out.name, result.returncode, sha(result.stdout), sha(result.stderr))
    if result.returncode or result.stderr:
        for name in ("thermal STOP", "storage", "cpu/taint", "identity", "DVS loaded", "camera in use",
                     "PermissionError", "No such file", "timed out", "refused", "unreachable", "service"):
            if name.encode() in result.stderr:
                print("STOP", name)
        raise SystemExit(1)
    data = json.loads(result.stdout)
    print("OV_SNAPSHOT", data["boot"][:8], data["uptime_s"], data["active"], data["acm"],
          data["t0"], data["t1"], data["inactive"], data["state"], data["failed"],
          "stock_ssh=" + data["stock_ssh"])
    need(not data["inactive"] and data["state"] == "running" and data["failed"] == 0, "service")


if __name__ == "__main__":
    main()
