"""Additive profile switch. Keep the original units and all boot assets intact."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
if __name__=='__main__':
    sys.path.insert(0,str(HERE))
import capture
import device_health as device
from device_health import actual,boot_id,command,need,read
import protection
import selector
from selector import BLOCKED,DROPIN,ROOT,RUN,STATE,UNIT

BASE='e850-platform.service'
POWER='e850-poweroff@.service'
SERVICE='e850-dvs.service'
TARGET='multi-user.target.wants'
LINK=UNIT/TARGET/SERVICE
GATE=UNIT/(BASE+'.d')/DROPIN
ACTIVE={'e850-isp@.service','e850-isp-icon@.service','e850-hdmi-init.service'}
PUBLIC={'device_health.py','gpu.py','panel.py'}


def additions(source):
    result={UNIT/SERVICE:(source/SERVICE).read_bytes()}
    for name in BLOCKED:
        result[UNIT/(name+'.d')/DROPIN]=('[Unit]\nConditionPathExists=!'+str(GATE)+'\n').encode()
    start='[Service]\nExecStart=\nExecStart=/usr/bin/python3 -IB '+str(ROOT)+'/'
    result[UNIT/(POWER+'.d')/DROPIN]=(start+'power.py --serve\nReadWritePaths='+str(STATE)+'\n').encode()
    result[GATE]=(start+'common.py --activate\n').encode()
    return result


def create(path,data,mode):
    with path.open('xb') as f:
        need(f.write(data)==len(data),'file write '+path.name)
        f.flush()
        os.fchmod(f.fileno(),mode)
        os.fsync(f.fileno())
    selector.directory_sync(path.parent)
    selector.trusted(path)
    need(path.read_bytes()==data,'file check '+path.name)


def new_directory(path,mode):
    path.mkdir(mode=mode)
    path.chmod(mode)
    selector.directory_sync(path.parent)
    selector.safe(path,mode)


def original(source):
    entries=json.loads((source/'original.json').read_bytes())
    need(len(entries)==21,'original inventory')
    for path,expected in entries.items():
        need(actual(path)==expected,'changed original '+Path(path).name)
    need(command('findmnt','-rn','-o','TARGET','-T',str(UNIT/BASE))==str(UNIT/BASE),
         'base platform mount')
    blacklist=[s for s in command('/usr/sbin/modprobe','-c').splitlines()
               if re.match(r'^(?:blacklist|install) (?:fimc[-_]is|is[-_]cis[-_](?:ov5647|s5krc1s))\b',s)]
    need(blacklist==['blacklist fimc_is','blacklist is_cis_ov5647'],'unexpected module alias rules')


def instance(template):
    return template.replace('@.','@dvs.' if template==POWER else '@e850.')


def props(name):
    keys='LoadState,ActiveState,SubState,DropInPaths,FragmentPath,MainPID,ExecStart,ConditionResult'
    return dict(item.split('=',1) for item in command('systemctl','show',name,
                '-p',keys).splitlines())


def units(enabled,ov):
    pids={}
    for unit in (*BLOCKED,BASE,POWER,'e850-access.service','e850-desktop@.service',
                 'e850-xfce@.service','e850-debug-kinfo.service','e850-poweroff.socket',
                 'e850-power-icon@.service','e850-wifi.service','e850-tailscaled.service'):
        d=props(instance(unit))
        inactive=unit==POWER or (unit in BLOCKED and (not ov or unit not in ACTIVE))
        need(d['LoadState']=='loaded' and d['FragmentPath']==str(UNIT/unit)
             and d['ActiveState']==('inactive' if inactive else 'active'),'unit status '+unit)
        if inactive:
            need(d['SubState']=='dead','unit busy '+unit)
        if unit=='e850-wifi.service':
            wanted=str(UNIT/(unit+'.d')/'20-verified-init.conf')
        elif enabled and unit in (*BLOCKED,BASE,POWER):
            wanted=str(UNIT/(unit+'.d')/DROPIN)
        else:
            wanted=''
        need(d['DropInPaths']==wanted,'unexpected settings '+unit)
        if unit in (BASE,POWER):
            path=(str(ROOT/('common.py' if unit==BASE else 'power.py')) if enabled else
                  ('/opt/e850-isp-32dcebb7-25a25ef3/platform/startup.py' if unit==BASE else
                   '/opt/e850-power/e850-power.py'))
            need(d['ExecStart'].count(path)==1 and d['ExecStart'].count('argv[]=')==1,
                 'loaded command '+unit)
        if 'MainPID' in d:
            pids[unit]=d['MainPID']
    if enabled:
        d=props(SERVICE)
        need(d['LoadState']=='loaded' and d['FragmentPath']==str(UNIT/SERVICE)
             and d['ActiveState']==('inactive' if ov else 'active') and not d['DropInPaths']
             and str(ROOT/'boot.py')+' --run' in d['ExecStart'],'DVS service state')
    return pids


def installed(release):
    selector.safe(ROOT,0o755)
    need(selector.manifest()==release,'installed profile')
    for path,data in additions(ROOT).items():
        selector.trusted(path)
        need(path.read_bytes()==data,'DVS settings changed '+path.parent.name)
        if path.parent!=UNIT:
            selector.safe(path.parent,0o755)
            need(list(path.parent.iterdir())==[path],'additional service settings')
    need(LINK.is_symlink() and os.readlink(LINK)=='../'+SERVICE and LINK.lstat().st_uid==0
         and LINK.resolve(strict=True)==UNIT/SERVICE,'DVS link changed')
    record=selector.load()
    need(record['release']==release,'selection and files differ')
    return record


def paths(source):
    for path in (ROOT.parent,STATE.parent,UNIT,UNIT/TARGET,RUN.parent):
        selector.safe(path,0o755)
    for path in (ROOT,STATE,RUN,LINK,UNIT/SERVICE,*[q.parent for q in additions(source) if q.parent!=UNIT]):
        need(not os.path.lexists(path),'existing '+str(path))
    for path in (ROOT.parent,STATE.parent,RUN.parent):
        s=os.statvfs(path)
        need(s.f_frsize*s.f_bavail>96*1024*1024,'disk space')
    need(not any((Path(prefix)/SERVICE).exists() for prefix in
         ('/lib/systemd/system','/usr/local/lib/systemd/system','/run/systemd/system')),
         'foreign DVS service')


def no_sessions():
    need(not command('loginctl','list-sessions','--no-legend','--no-pager') and
         command('systemctl','is-system-running')=='running' and
         not command('systemctl','list-jobs','--no-legend','--no-pager') and
         not command('systemctl','--failed','--no-legend','--no-pager'),
         'other sessions, jobs or failed units')


def check_shutdown(source):
    # Evaluate the existing read-only readiness function. Do not open its
    # listening socket, generate a token, or queue a shutdown.
    import runpy
    power=runpy.run_path(str(source/'power.py'),run_name='check_power')
    need(not power['reason'](),'desktop power checks failed')


def common_check(source):
    proc=subprocess.run(['/usr/bin/python3','-IB',str(source/'common.py'),'--check'],
                        stdin=subprocess.DEVNULL,timeout=40,capture_output=True)
    sys.stdout.buffer.write(proc.stdout)
    sys.stderr.buffer.write(proc.stderr)
    need(proc.returncode==0 and not proc.stderr and
         proc.stdout.count(b'AUTONOMOUS_PREFLIGHT_PASS; no module load')==1,
         'common preflight')


def install_files(source,selection,check):
    new_directory(ROOT,0o755)
    names=set(json.loads((source/'manifest.json').read_bytes())['files'])|{'manifest.json'}
    for name in sorted(names):
        check()
        create(ROOT/name,(source/name).read_bytes(),0o644 if name in PUBLIC else 0o600)
    need(selector.manifest()==selection['release'],'copy digest')
    new_directory(STATE,0o700)
    selector.atomic(STATE/'selection.json',selection)
    files=additions(ROOT)
    for path,data in files.items():
        if path!=GATE:
            check()
            if path.parent!=UNIT:
                new_directory(path.parent,0o755)
            create(path,data,0o644)
    check()
    os.symlink('../'+SERVICE,LINK)
    selector.directory_sync(LINK.parent)
    # Until this last rename, every OV condition remains true and DVS is
    # skipped even if a power failure occurs during a file copy.
    check()
    new_directory(GATE.parent,0o755)
    staged=GATE.with_suffix('.pending')
    create(staged,files[GATE],0o644)
    check()
    need(not os.path.lexists(GATE),'existing activation gate')
    os.rename(staged,GATE)
    selector.directory_sync(GATE.parent)
    need(installed(selection['release'])==selection,'activation readback')


def reload_system():
    subprocess.run(['/usr/bin/systemctl','daemon-reload'],check=True,timeout=30)


def verify_units():
    names=[SERVICE,BASE,instance(POWER)]+[instance(n) for n in BLOCKED]
    proc=subprocess.run(['/usr/bin/systemd-analyze','verify','--man=no',*names],timeout=35,
                        capture_output=True)
    sys.stdout.buffer.write(proc.stdout)
    sys.stderr.buffer.write(proc.stderr)
    need(not proc.returncode and not proc.stdout,'unit syntax or dependency')
    for line in proc.stderr.decode().splitlines():
        need('is marked world-inaccessible' in line and 'Proceeding anyway' in line,
             'unit warning '+line[:160])


def prepare(source,boot,release,guard):
    original(source)
    paths(source)
    before=units(False,True)
    common_check(source)
    check_shutdown(source)
    no_sessions()
    guard.checkpoint()
    selection=dict(phase='TRIAL',boot=boot,release=release,generation=0)
    install_files(source,selection,guard.checkpoint)
    guard.checkpoint()
    verify_units()
    guard.checkpoint()
    reload_system()
    guard.checkpoint()
    need(units(True,True)==before,'active services changed')
    need(installed(release)==selection,'unexpected trial state')
    original(ROOT)
    device.storage()
    check_shutdown(ROOT)
    no_sessions()
    guard.checkpoint()
    return selection


def withdraw(release,boot,guard):
    # This path is for the known OV boot before the swap. A DVS session
    # cannot silently change the next boot to the OV loader.
    selection=installed(release)
    need(selection==dict(phase='TRIAL',boot=boot,release=release,generation=0),'past initial OV boot')
    need(list(STATE.iterdir())==[STATE/'selection.json'],'unexpected selection files')
    original(ROOT)
    guard.checkpoint()
    archive=UNIT/('.e850-dvs-'+release[:16])
    new_directory(archive,0o700)
    def move(path,target):
        guard.checkpoint()
        need(not os.path.lexists(target),'retained copy exists')
        os.rename(path,target)
        selector.directory_sync(target.parent)
        selector.directory_sync(path.parent)
    move(GATE.parent,archive/GATE.parent.name)
    move(LINK,archive/'enable-link')
    for file in additions(ROOT):
        if file!=GATE and file.parent!=UNIT:
            move(file.parent,archive/file.parent.name)
    move(UNIT/SERVICE,archive/SERVICE)
    for path in (STATE,ROOT):
        move(path,path.with_name('.e850-dvs-'+release[:16]))
    reload_system()
    guard.checkpoint()
    units(False,True)
    original(HERE)
    device.storage()


def main():
    need(os.geteuid()==0 and sys.flags.isolated and sys.flags.dont_write_bytecode and
         len(sys.argv)==4 and sys.argv[1] in ('--prepare','--withdraw') and
         sys.argv[2]==boot_id() and HERE.parent==Path('/run') and
         re.fullmatch(r'e850-dvs-stage-[0-9a-f]{16}',HERE.name),'installer context')
    mode,boot,release=sys.argv[1:]
    os.umask(0o077)
    folder=HERE/'private'
    selector.safe(HERE,0o700)
    selector.safe(folder,0o700)
    need(selector.manifest(HERE)==release,'stage fingerprint')
    policy=json.loads((HERE/'policy.json').read_bytes())
    policy['notes']=policy.pop('ov')
    device.hardware(boot,device.OV_ARGS)
    protection.irq()
    with capture.exclusive(),protection.Guard(boot,policy,folder,'OV') as guard:
        if mode=='--prepare':
            prepare(HERE,boot,release,guard)
        else:
            withdraw(release,boot,guard)
        guard.checkpoint()
    selector.atomic(folder/'receipt.json',dict(mode=mode,release=release,boot=boot,
                                              protection=guard.summary()))


if __name__=='__main__':
    main()
