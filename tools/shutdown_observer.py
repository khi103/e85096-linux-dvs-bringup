"""Receive-only evidence for an attended desktop shutdown. Never issues a board command."""
import re
import time

from baseline import sha
import hardware_trial as trial
from profile_dtb import need

# Require kernel timestamps and complete lines from the current uptime.
STAMP=rb'^\[\s*(\d+\.\d{6})\][ I]\[\d+:[^]\r\n]{1,64}\]\s+'
LINES=(
    rb'systemd-shutdown\[1\]: Syncing filesystems and block devices\.',
    rb"\(sd-remount\)\[\d+\]: Remounting '/' read-only with options ''\.",
    rb'EXT4-fs \(mmcblk0p24\): re-mounted\. Opts: \(null\)',
    rb'systemd-shutdown\[1\]: All filesystems unmounted\.',
    rb'systemd-shutdown\[1\]: Powering off\.',
    rb'reboot: Power down',
)
MARKERS=tuple(re.compile(STAMP+line+rb'\r?\n',re.M) for line in LINES)
ORDER=(0,1,2,3,0,4,5)
BAD=re.compile(rb'Kernel panic|Oops:|I/O error|EXT4-fs error|Buffer I/O|'
               rb'Failed to (?:remount|unmount)|E850_(?:DVS_|CORE )STOP|CSIS_ERR_|'
               rb'PMIC thermal|BUCK(?:\[\d+\]|BOOST) (?:OCP|OI) IRQ|'
               rb'ITMON.*(?:fatal|timeout error)|Restarting system|U-Boot 20\d\d|Starting kernel|'
               rb'firmware panic|watchdog: .*lockup',re.I)


def parse(data,uptime,elapsed):
    need(0<len(data)<=4000000 and uptime>0 and 0<elapsed<250,'serial limits')
    need(not BAD.search(data),'shutdown, storage or reboot fault')
    times=[]
    matches=sorted((m.start(),i,m) for i,pat in enumerate(MARKERS) for m in pat.finditer(data))
    need(tuple(i for _,i,_ in matches)==ORDER,'incomplete or unordered shutdown')
    need(all(len(re.findall(body,data))==ORDER.count(i) for i,body in enumerate(LINES)),
         'extra shutdown marker outside a complete line')
    for _,_,match in matches:
        now=float(match[1])
        need(uptime-1<=now<=uptime+elapsed+4 and (not times or times[-1]<now),
             'unexpected shutdown time')
        times.append(now)
    return dict(markers=len(times),sync=times[0],down=times[-1],bytes=len(data),sha256=sha(data))


def listen(out,uptime):
    # Requires a user physically at the board. Do not start an overnight listener.
    start=time.monotonic()
    with trial.receive(out) as data:
        print('RX_ONLY_WAITING_FOR_USER_UP_TO_210_SECONDS',flush=True)
        while time.monotonic()-start<210:
            need(not BAD.search(data),'serial shutdown fault')
            if MARKERS[-1].search(data):
                # Capture trailing storage errors and reject a restart, if present.
                time.sleep(2.5)
                break
            time.sleep(.2)
        else:
            raise RuntimeError('no complete shutdown record, keep the current wiring')
    return parse(bytes(data),uptime,time.monotonic()-start)
