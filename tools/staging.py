"""Reviewed target programs for bounded OV-only transfers. Executed by rollout."""
import re

from profile_dtb import need

# The SSH connection can only deposit a file as the desktop account.
# Never issue a root command via the desktop session.
USER=r'''
import base64,hashlib,json,os,stat,sys
from pathlib import Path
def need(ok,why):
    if not ok: raise RuntimeError(why)
def read(path):
    return Path(path).read_text().strip()
def digest(b):
    return hashlib.sha256(b).hexdigest()
def identity():
    need(os.getuid()==1000 and os.uname().release==KERNEL and read('/proc/1/comm')=='systemd','identity')
    need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and
         read('/sys/block/mmcblk0boot1/force_ro')=='1' and
         read('/proc/sys/kernel/tainted')=='12288' and
         digest(read('/proc/cmdline').encode())==CMDLINE,'storage or profile')
    temps={}
    for zone in Path('/sys/class/thermal').glob('thermal_zone*'):
        name=read(zone/'type').removesuffix('_THERMAL')
        value=int(read(zone/'temp'))
        need(name not in temps and read(zone/'mode')=='enabled' and
             5000<=value<76000 and value!=10000,'thermal stop')
        temps[name]=value
    need(temps.keys()=={'G3D','LITTLE0','LITTLE1'},'temperature zones')
    need(read('/sys/devices/system/cpu/online')=='0-7' and
         all(Path('/sys/module',k).is_dir() for k in PROTECT),'protection')
    for i in (0,4):
        base=Path('/sys/devices/system/cpu/cpufreq')/('policy'+str(i))
        need(read(base/'scaling_governor')=='schedutil' and
             len(read(base/'scaling_available_frequencies').split())==12,'DVFS')
    return digest(read('/proc/sys/kernel/random/boot_id').encode())
'''

SEND=r'''
need(identity()==BOOT,'changed OV boot')
base=Path('/run/e850-desktop-e850')
need(base.resolve(strict=True)==base and base.is_dir() and base.stat().st_uid==1000
     and stat.S_IMODE(base.stat().st_mode)==0o700,'stage parent')
need(Path('/sys/module/is_cis_ov5647').is_dir() and not Path('/sys/module/is_cis_s5krc1s').exists()
     and not os.path.lexists('/run/e850-camera/latest'),'expected original OV')
for n in ('14410000.is_sensor1','14430000.exynos_is'):
    need(read(Path('/sys/bus/platform/devices')/n/'power/runtime_status')=='suspended','camera in use')
data=base64.b64decode(sys.stdin.buffer.read(4*((SIZE+2)//3)+1),validate=True)
need(0<SIZE==len(data)<5000000 and digest(data)==SHA,'wire data')
os.umask(0o077)
file=base/('dvs-transfer-'+TOKEN)
need(identity()==BOOT,'changed boot')
with file.open('xb') as f:
    need(f.write(data)==SIZE,'short write')
need(digest(file.read_bytes())==SHA and identity()==BOOT,'tmpfs readback')
print(SHA)
'''

FETCH=r'''
need(identity()==BOOT,'boot changed')
file=Path('/run')/('e850-dvs-check-'+TOKEN)/'panel.png'
need(file.resolve(strict=True)==file and file.is_file() and file.stat().st_uid==0 and
     stat.S_IMODE(file.stat().st_mode)==0o440 and file.stat().st_size<=1200000,'synthetic evidence')
image=file.read_bytes()
need(image.startswith(b'\x89PNG\r\n\x1a\n') and digest(image)==SHA,'image digest')
sys.stdout.buffer.write(base64.b64encode(image))
'''

STATUS=r'''
import subprocess
before=identity()
result={'boot':before,'uptime':int(float(read('/proc/uptime').split()[0]))}
result['modules']=[m for m in ('is_cis_ov5647','is_cis_s5krc1s','fimc_is','e850_dvs_ports')
                   if Path('/sys/module',m).exists()]
result['active']={}
for unit in ('e850-platform','e850-dvs','e850-access','e850-wifi','e850-desktop@e850','e850-xfce@e850',
             'e850-poweroff.socket','e850-debug-kinfo','serial-getty@ttyGS0'):
    result['active'][unit]=subprocess.check_output(['systemctl','show',unit,'-p','ActiveState','--value'],
                                                   text=True,timeout=5).strip()
need(identity()==before,'boot changed')
print(json.dumps(result,sort_keys=True))
'''

UNPACK=r'''
def unpack(data,root,kind,release):
    import io,zipfile
    private=root/'private'
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names=z.namelist()
        need(12<len(names)<64 and names==sorted(set(names)) and
             sum(f.file_size for f in z.infolist())<15000000,'package size or duplicates')
        need(all(re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9.@_-]+',k) for k in names),'package name')
        manifest=z.read('manifest.json')
        need(digest(manifest)==release,'release mismatch')
        plan=json.loads(manifest)
        need(plan['version']==1 and plan['kind']==kind and
             set(names)-{'manifest.json'}==plan['files'].keys(),'manifest')
        need((kind=='replay')==('trial.py' in names) and (kind=='install')==('installer.py' in names),
             'package purpose')
        need(kind=='install' or not any(n.endswith(('.ko','.dtb','.service')) for n in names),
             'unexpected module in replay')
        root.mkdir(mode=0o700)
        private.mkdir(mode=0o700)
        for entry in z.infolist():
            name=entry.filename
            mode=0o644 if name in ('gpu.py','panel.py','device_health.py') else 0o600
            expected=release if name=='manifest.json' else plan['files'][name]
            need(entry.external_attr>>16==stat.S_IFREG|mode and entry.file_size<=8000000,'package mode')
            b=z.read(entry)
            need(digest(b)==expected,'package digest '+name)
            path=root/name
            with path.open('xb') as f:
                need(f.write(b)==len(b),'stage write '+name)
                os.fchmod(f.fileno(),mode)
            need(actual(path)==expected,'stage readback '+name)
        if kind=='replay':
            # The Python file finder must list this directory. As on the
            # installed profile, only three code files permit public reads.
            root.chmod(0o755)
'''

DEPLOY=r'''
def transport(result):
    import pwd
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    state(EXPECTED_BOOT)
    modules(NOTES,False)
    idle(rail_path())
    unowned()
    need(kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),{})[3]==4,'protection markers')
    storage()
    state(EXPECTED_BOOT)
    os.umask(0o077)
    need(boot_id()==EXPECTED_BOOT and MODE in ('replay','prepare','withdraw'),'transfer mode')
    desktop=Path('/run/e850-desktop-e850')
    need(desktop.resolve(strict=True)==desktop and desktop.stat().st_uid==1000
         and stat.S_IMODE(desktop.stat().st_mode)==0o700,'desktop')
    path=desktop/('dvs-transfer-'+TOKEN)
    fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        info=os.fstat(fd)
        need(stat.S_ISREG(info.st_mode) and info.st_uid==1000 and info.st_nlink==1
             and stat.S_IMODE(info.st_mode)==0o600 and 0<info.st_size==SIZE<5000000,'transfer file')
        data=f.read(SIZE+1)
    need(len(data)==SIZE and digest(data)==SHA,'transfer digest')
    kind='replay' if MODE=='replay' else 'install'
    root=Path('/run')/(('e850-dvs-check-' if kind=='replay' else 'e850-dvs-stage-')+TOKEN)
    private=root/'private'
    need(root.parent.resolve(strict=True)==Path('/run') and not os.path.lexists(root),'stage target')
    unpack(data,root,kind,RELEASE)
    result.update(token=TOKEN,release=RELEASE,mode=MODE)
    if MODE=='prepare':
        previous=Path('/run')/('e850-dvs-check-'+PREVIOUS)
        proof=previous/'private/replay.json'
        need(actual(proof)==PROOF and proof.stat().st_uid==0 and
             json.loads(proof.read_bytes())['protection']['profile']=='OV','trial evidence')
        for name in SHARED:
            need(actual(previous/name)==actual(root/name),'untested application '+name)
    state(EXPECTED_BOOT)
    modules(NOTES,False)
    idle(rail_path())
    unowned()
    args=['/usr/bin/python3','-IB']
    args+=([str(root/'trial.py'),EXPECTED_BOOT] if MODE=='replay' else
           [str(root/'installer.py'),'--'+MODE,EXPECTED_BOOT,RELEASE])
    log=private/'messages'
    with log.open('xb') as out:
        proc=subprocess.Popen(args,stdin=subprocess.DEVNULL,cwd=root,
                              stdout=out,stderr=subprocess.STDOUT,start_new_session=True)
        deadline=time.monotonic()+102
        try:
            while proc.poll() is None:
                state(EXPECTED_BOOT)
                need(time.monotonic()<deadline and log.stat().st_size<2000000,'application bounds')
                time.sleep(.16)
        except BaseException:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=8)
            raise
    result.update(rc=proc.returncode,log=actual(log),log_bytes=log.stat().st_size)
    if proc.returncode or log.stat().st_size:
        text=log.read_bytes()
        result['tail']=(text[:900]+b'\n...\n'+text[-520:] if proc.returncode and len(text)>1420
                        else text[-(1420 if proc.returncode else 360):]).decode(errors='replace')
    if proc.returncode:
        if (private/'protection.json').exists():
            result['trace']=json.loads((private/'protection.json').read_bytes())
        if (private/'last.kmsg').exists():
            result['last']=base64.b64encode((private/'last.kmsg').read_bytes()[-512:]).decode()
        raise RuntimeError('application stopped')
    result['end']=hardware(EXPECTED_BOOT,OV_ARGS)
    modules(NOTES,False)
    idle(rail_path())
    unowned()
    state(EXPECTED_BOOT)
    if MODE=='replay':
        evidence=private/'replay.json'
        row=json.loads(evidence.read_bytes())
        shot=private/'simulated.png'
        need(actual(shot)==row['screen']['image'] and shot.stat().st_size<=1200000 and
             row['source']=='generated' and row['protection']['profile']=='OV','display evidence')
        with (root/'panel.png').open('xb') as target:
            need(target.write(shot.read_bytes())==shot.stat().st_size,'synthetic image copy')
            os.fchown(target.fileno(),0,pwd.getpwnam('e850').pw_gid)
            os.fchmod(target.fileno(),0o440)
        result.update(proof=actual(evidence),samples=row['counters'],windows=row['windows'],
                      labels=row['labels'],inferences=row['inferences'],seconds=row['seconds'],
                      max_decode_us=row['max_decode_us'],screen=row['screen'],gpu=row['gpu'],
                      protection=row['protection'])
        need(not result['log_bytes'],'application diagnostics require review')
    else:
        evidence=private/'receipt.json'
        row=json.loads(evidence.read_bytes())
        need(row['boot']==EXPECTED_BOOT and row['mode']=='--'+MODE and row['release']==RELEASE,
             'receipt')
        result.update(proof=actual(evidence),protection=row['protection'])
    state(EXPECTED_BOOT)
    result['end']=hardware(EXPECTED_BOOT,OV_ARGS)


run_checked(transport,EXPECTED_BOOT)
'''


def values(**kwargs):
    need(all(re.fullmatch(r'[A-Z_]+',k) for k in kwargs),'source keys')
    return '\n'+''.join(k+'='+repr(v)+'\n' for k,v in kwargs.items())
