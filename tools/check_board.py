"""Inspect an OV5647 boot over COM12. No deployment, writes or resets."""
from pathlib import Path
import json
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from acm import REF, console
from baseline import PINS, reference, table
from profile_dtb import need

BODY = r'''
def inspect(result):
    result['t0'] = hardware(EXPECTED_BOOT, OV_ARGS)
    result['interrupts'] = irq_counts(read('/proc/interrupts'))
    result['trace'] = {}
    result['kmsg'] = kmsg(re.compile(FAULT, re.I), re.compile(BENIGN), result['trace'], diagnose=DIAG)
    if DIAG:
        return
    storage()
    result['saved_environment_and_rollback'] = True
    result['ov_idle'] = [read('/sys/bus/platform/devices/' + d + '/power/runtime_status')
                         for d in ('14410000.is_sensor1','14430000.exynos_is')]
    need(result['ov_idle'] == ['suspended']*2 and not os.path.lexists('/run/e850-camera/latest'), 'OV busy')
    paths = [
        '/etc/systemd/system/e850-platform.service', '/usr/local/libexec/e850-debug-kinfo.py',
        '/opt/e850-power/e850-power.py', '/opt/e850-isp-32dcebb7-25a25ef3/platform/snapshot.ko',
        '/opt/e850-gpu-r38p0/libmali.so.0.38.0', '/opt/e850-gpu-r38p0/libOpenCL.so.2.1.0',
        '/opt/e850-gpu-r38p0-deps/libdrm.so.2.4.0', '/usr/local/bin/e850-xfce.py',
        '/usr/local/libexec/e850-wlan-boot.py', '/usr/local/bin/e850-desktop.py',
    ]
    result['files'] = [actual(p) if Path(p).is_file() else None for p in paths]
    result['platform_mount'] = command('findmnt','-rn','-o','TARGET', '-T', paths[0]) == paths[0]
    result['dropins'] = [bool(command('systemctl','show',u,'-p','DropInPaths','--value')) for u in
                         ('e850-platform','e850-isp@e850','e850-wifi','e850-debug-kinfo')]
    result['acm'] = command('systemctl','is-active','serial-getty@ttyGS0')
    result['boot1_ro'] = read('/sys/block/mmcblk0boot1/force_ro')
    result['modprobe'] = [line for line in command('/usr/sbin/modprobe','-c').splitlines()
                          if re.match(r'^(?:blacklist|install) (?:fimc[-_]is|is[-_]cis[-_](?:ov5647|s5krc1s))\b',line)]
    result['gpu_dev'] = [oct(Path('/dev/mali0').stat().st_mode & 0o777),Path('/dev/mali0').stat().st_gid]
    result['gpu_paths'] = [p.name for p in Path('/sys/devices/platform/11500000.mali').glob('*')
                           if re.search('clock|freq|util|busy|load|time',p.name)]
    result['devfreq'] = sorted(p.name for p in Path('/sys/class/devfreq').glob('*'))
    result['free_mib'] = [os.statvfs(base).f_bavail * os.statvfs(base).f_frsize >> 20
                          for base in ('/opt','/run')]
    result['models'] = [Path(p).is_file() for p in ('/var/lib/dvsact/model.onnx','/var/tmp/mix.onnx')]
    result['cpus'] = [int(read('/sys/devices/system/cpu/cpufreq/policy'+x+'/scaling_cur_freq'))
                      for x in ('0','4')]
    result['t1'] = hardware(EXPECTED_BOOT, OV_ARGS)


run_checked(inspect, EXPECTED_BOOT)
'''

INTEGRATION = r'''
def inspect(result):
    import importlib.util
    result['t0'] = hardware(EXPECTED_BOOT, OV_ARGS)
    counts = irq_counts(read('/proc/interrupts'))
    need([len(counts[k]) for k in counts] == [5,1,5,2] and
         not any(sum(v) for v in counts.values()), 'PMIC IRQ')
    trace = {}
    result['kmsg'] = kmsg(re.compile(FAULT, re.I), re.compile(BENIGN), trace)
    need(result['kmsg'][3] == 4, 'TMU/PMIC markers')
    result['ov'] = [read('/sys/bus/platform/devices/' + d + '/power/runtime_status')
                     for d in ('14410000.is_sensor1','14430000.exynos_is')]
    need(result['ov'] == ['suspended']*2 and not os.path.lexists('/run/e850-camera/latest'), 'OV busy')
    result['gpu'] = [read('/sys/devices/platform/11500000.mali/'+key)[:120]
                     for key in ('clock','utilization')]
    result['dirs'] = [oct(Path(p).stat().st_mode & 0o777) if Path(p).is_dir() else None
                      for p in ('/opt/e850-gpu-r38p0','/opt/e850-gpu-r38p0-deps','/opt/e850-dvs',
                                '/etc/systemd/system/e850-platform.service.d',
                                '/run/e850-desktop-e850','/opt/e850-platform')]
    result['tools'] = [bool(importlib.util.find_spec(n)) for n in
                       ('tkinter','numpy','PIL','onnxruntime','cv2','torch','sklearn')]
    result['binaries'] = [Path('/usr/bin/'+n).is_file() for n in
                          ('systemd-analyze','systemd-run','xdpyinfo','xwininfo','setpriv','gcc','xz')]
    result['units'] = []
    for unit in ('platform','hdmi','hdmi-init','isp@e850','isp-icon@e850','camera@e850',
                 'camera-icon@e850','desktop@e850','xfce@e850','debug-kinfo','poweroff@dvs'):
        unit = 'e850-' + unit + '.service'
        row = dict(s.split('=',1) for s in command('systemctl','show',unit,'-p','FragmentPath',
                   '-p','ActiveState','-p','DropInPaths','-p','LoadState').splitlines())
        path = row['FragmentPath']
        result['units'].append([unit, row['ActiveState'], row['LoadState'],bool(row['DropInPaths']),
                                actual(path) if path else None])
    result['authorized'] = actual('/opt/e850-isp-32dcebb7-25a25ef3/platform/authorized')
    result['cmd'] = digest(read('/proc/cmdline').encode())
    result['misc'] = [read('/proc/sys/kernel/modules_disabled'),
                      read('/sys/bus/i2c/devices/i2c-7/name')[:70],
                      Path('/sys/bus/i2c/devices/7-0010').exists(),
                      read('/sys/bus/i2c/devices/7-0036/name')[:60],
                      read('/sys/firmware/devicetree/base/hsi2c@138C0000/pinctrl-names')[:80]]
    result['cam'] = sorted(p.name for p in Path('/sys/module').iterdir()
                           if re.match('^fimc|^is_cis|^dvs|^e850_dvs',p.name))
    result['vc'] = sorted([p.name,read(p/'name')[:36]] for p in Path('/sys/class/video4linux').glob('video*')
                          if re.search(r'(?:sensor|ss[0-9])', read(p/'name'), re.I))[:12]
    result['t1'] = hardware(EXPECTED_BOOT, OV_ARGS)


run_checked(inspect, EXPECTED_BOOT)
'''


WIRING = r'''
def inspect(result):
    result['before'] = hardware(EXPECTED_BOOT, OV_ARGS)
    counts = irq_counts(read('/proc/interrupts'))
    need([len(counts[k]) for k in counts] == [5,1,5,2] and
         not any(sum(v) for v in counts.values()), 'PMIC IRQ')
    result['kmsg'] = kmsg(re.compile(FAULT, re.I), re.compile(BENIGN), {})
    need(result['kmsg'][3] == 4, 'TMU/PMIC markers')
    def attr(p, name):
        return read(p/name)[:72] if (p/name).is_file() else None
    result['nodes'] = []
    for path in ('platform/devices/14410000.is_sensor1','platform/devices/14430000.exynos_is',
                 'i2c/devices/7-0036','i2c/devices/7-0010'):
        p = Path('/sys/bus',path)
        mod = p/'driver/module'
        result['nodes'].append([p.exists(),mod.resolve().name if mod.exists() else None,
                                attr(p/'power','runtime_status'), (p/'of_node/i2c_dummy_enable').exists()])
    need([n[2] for n in result['nodes'][:2]] == ['suspended']*2 and
         not os.path.lexists('/run/e850-camera/latest'), 'OV busy')
    result['videos'] = [[p.name, attr(p,'name'), p.stat().st_uid, p.stat().st_gid,
                         oct(p.stat().st_mode & 0o777)] for p in
                        (Path('/sys/class/video4linux')/n for n in ('video102','video214')) if p.is_dir()]
    result['devices'] = [[p.name,p.stat().st_uid,p.stat().st_gid,oct(p.stat().st_mode & 0o777)]
                         for p in [Path('/dev/video102'),Path('/dev/video214'),
                                   *Path('/dev/dma_heap').glob('system*')] if p.is_char_device()]
    result['supplies'] = [[p.name, attr(p,'name'), attr(p,'state'), attr(p,'microvolts'),
                           attr(p,'num_users')] for p in Path('/sys/class/regulator').glob('regulator.*')
                          if re.search('ldo.?32|cam|sensor', read(p/'name'), re.I)]
    result['regulator_count'] = len(list(Path('/sys/class/regulator').glob('regulator.*')))
    result['existing'] = [Path(p).exists() for p in ('/run/e850-desktop-e850/Xauthority',
                          '/run/e850-poweroff.sock','/usr/bin/insmod','/usr/sbin/insmod',
                          '/etc/e850-dvs','/opt/e850-dvs','/var/lib/e850-dvs','/run/e850-dvs')]
    result['services'] = []
    for name in ('e850-desktop@e850','e850-xfce@e850','e850-isp@e850','e850-isp-icon@e850',
                 'e850-hdmi-init','e850-poweroff.socket','e850-wifi','e850-platform'):
        fields = ['PrivateTmp','User','Group','JoinsNamespaceOf','UnitFileState','SubState','MainPID']
        props = dict(s.split('=',1) for s in command('systemctl','show',name,'-p',','.join(fields)).splitlines())
        result['services'].append([name]+[props.get(k,'')[:54] for k in fields])
    result['os'] = [read('/etc/debian_version'),command('systemctl','--version').splitlines()[0],
                    command('python3','--version'), len(command('loginctl','list-sessions',
                    '--no-legend','--no-pager').splitlines())]
    result['gpu_time'] = [attr(Path('/sys/devices/platform/11500000.mali'),n)
                          for n in ('clock','utilization','power/runtime_status','time_in_state')]
    result['dt'] = []
    dt = Path('/sys/firmware/devicetree/base')
    for node in ('is_sensor1@14410000','exynos_is@14440000','hsi2c@138C0000'):
        root = dt/node
        result['dt'].append([root.is_dir(),(root/'i2c_dummy_enable').exists(),attr(root,'status')])
    result['after'] = hardware(EXPECTED_BOOT, OV_ARGS)


run_checked(inspect, EXPECTED_BOOT)
'''


def guard_inspection():
    """Use only read-only state/identity functions. No service, streaming or module entry point."""
    source = (HERE/'runtime/protection.py').read_text()
    body = source[source.index('MODULE = '):source.index('class Records:')]
    source = ('\nfrom types import SimpleNamespace\ndevice=SimpleNamespace(**globals())\n' + body)
    key = 'modules.tsv'
    mods = table(reference(REF, key, PINS[key]), 'module', 77)
    notes = {name:mods[name]['note_sha256'] for name in ('fimc_is','is_cis_ov5647')}
    return source + '\nNOTES='+repr(notes)+'\n'+r'''
def inspect(result):
    result['start']=hardware(EXPECTED_BOOT, OV_ARGS)
    irq()
    result['kmsg']=kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),{})
    need(result['kmsg'][3]==4,'protection markers')
    modules(NOTES,False)
    result['modules']=True
    idle(rail_path())
    result['idle']=True
    unowned()
    result['unowned']=True
    result['nodes']=[(p/'of_node').resolve(strict=True).name for p in (SENSOR,CORE)]
    result['heaps']=[read('/sys/class/dma_heap/'+n+'/dev') for n in ('system-uncached','system')]
    result['dma']=[read('/sys/class/video4linux/'+n+'/dev') for n in ('video102','video214')]
    result['cam_clock']=[read('/sys/class/devfreq/17000040.devfreq_cam/'+n)
                         for n in ('governor','available_frequencies','cur_freq')]
    result['preview']=int.from_bytes(Path('/proc/device-tree/exynos_is@14440000/is_dvfs/table0/front_preview_cam').read_bytes(),'big')
    result['log']=[read('/proc/sys/kernel/printk').split(),read('/sys/module/printk/parameters/ignore_loglevel')]
    result['dir_owner']=[[p.stat().st_uid, oct(p.stat().st_mode & 0o777)] for p in
                         (Path('/run/e850-desktop-e850'),Path('/run/e850-desktop-e850/workspace'))]
    result['abi']=[os.sysconf('SC_PAGE_SIZE'),os.uname().machine]
    result['process_checks']=[command('systemctl','is-active','e850-'+n) for n in
                              ('debug-kinfo','poweroff.socket','xfce@e850','access','wifi')]
    result['extras']=[p.name for p in (Path('/etc/systemd/system')/'e850-platform.service.d',
                     Path('/var/lib/e850-dvs'),Path('/run/e850-dvs'),Path('/opt/e850-dvs')) if os.path.lexists(p)]
    result['tmu']=[]
    meter=Meter()
    rates=[]
    for _ in range(7):
        start=time.monotonic()
        values=state(EXPECTED_BOOT)
        result['tmu'].append(max(values.values()))
        meter.sample(values)
        rates.append(int((time.monotonic()-start)*1000000))
        time.sleep(.09)
    result['meter']=meter.value
    result['sample_us']=rates
    result['end']=hardware(EXPECTED_BOOT, OV_ARGS)


run_checked(inspect, EXPECTED_BOOT)
'''


def service_layout():
    key='services.tsv'
    services=table(reference(REF,key,PINS[key]),'unit',17)
    units={u:r['sha256'] for u,r in services.items()}
    return '\nUNITS='+repr(units)+'\n'+r'''
def inspect(result):
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    counts=irq_counts(read('/proc/interrupts'))
    need([len(v) for v in counts.values()]==[5,1,5,2] and
         not any(sum(v) for v in counts.values()),'protection IRQ')
    result['kernel']=kmsg(re.compile(FAULT,re.I),re.compile(BENIGN),{})
    need(result['kernel'][3]==4,'protection markers')
    base=Path('/etc/systemd/system')
    rows=[]
    for name,want in UNITS.items():
        unit=name.replace('@.', '@check.' if 'poweroff' in name else '@e850.')
        props=dict(row.split('=',1) for row in command('systemctl','show',unit,'-p',
                   'LoadState,FragmentPath,DropInPaths,ActiveState,SubState,ConditionResult').splitlines())
        p=Path(props['FragmentPath'])
        rows.append([name,props['LoadState'],props['ActiveState'],props['SubState'],p==base/name,
                     actual(p)==want if p.is_file() else False,props['DropInPaths'][:128],
                     oct(p.stat().st_mode & 0o777) if p.is_file() else None])
    result['units']=rows
    result['paths']=[]
    for p in (base,base/'multi-user.target.wants',Path('/opt'),Path('/var/lib'),Path('/run'),
              Path('/run/e850-ov5647.lock'),Path('/run/e850-platform-startup.log'),
              Path('/run/e850-platform-startup.kmsg')):
        result['paths'].append([p.name,p.resolve()==p,p.stat().st_uid if p.exists() else None,
                                oct(p.stat().st_mode & 0o777) if p.exists() else None])
    result['mounts']=[command('findmnt','-rn','-o','FSTYPE,OPTIONS','-T',x)[:120] for x in ('/opt','/run')]
    result['units_extra']=[q.name for q in base.glob('e850-*.d')]
    result['ports']=[command('systemctl','is-active',u) for u in
                     ('serial-getty@ttyGS0.service','e850-access.service')]
    result['getty']=('--autologin' in command('systemctl','show','serial-getty@ttyGS0',
                        '-p','ExecStart','--value'))
    result['acm_sessions']=len(command('loginctl','list-sessions','--no-legend','--no-pager').splitlines())
    result['jobs']=len(command('systemctl','list-jobs','--no-legend','--no-pager').splitlines())
    result['end']=hardware(EXPECTED_BOOT,OV_ARGS)


run_checked(inspect, EXPECTED_BOOT)
'''


def messages(boot,static):
    """Read only the most recent failed OV staging log, pinned by the prior receipt."""
    if static:
        data=dict(token='0'*16,mode='replay',log='f'*64)
    else:
        folder=HERE.parent/'evidence-private'
        path=max(folder.glob('run-*/outcome.json'),key=lambda f:f.stat().st_mtime_ns)
        need(path.resolve()==path and not path.stat().st_mode&0o077,'private result')
        data=json.loads(path.read_bytes())
        need(not data['ok'] and data['boot']==boot and data['mode'] in ('replay','prepare','withdraw')
             and data['log_bytes']>0,'no failed OV trial with a log')
    import re
    need(re.fullmatch('[0-9a-f]{16}',data['token']) and re.fullmatch('[0-9a-f]{64}',data['log']),
         'trial receipt')
    prefix='check' if data['mode']=='replay' else 'stage'
    path='/run/e850-dvs-'+prefix+'-'+data['token']+'/private/messages'
    return '\nPATH='+repr(path)+'\nHASH='+repr(data['log'])+'\n'+r'''
def inspect(result):
    result['start']=hardware(EXPECTED_BOOT,OV_ARGS)
    counts=irq_counts(read('/proc/interrupts'))
    need([len(v) for v in counts.values()]==[5,1,5,2] and
         not any(sum(v) for v in counts.values()),'protection IRQ')
    need(actual(PATH)==HASH and Path(PATH).stat().st_uid==0 and
         not Path(PATH).stat().st_mode&0o077,'log identity')
    raw=Path(PATH).read_bytes()
    result.update(log=HASH,bytes=len(raw),start_bytes=base64.b64encode(raw[:2850]).decode(),
                  end=hardware(EXPECTED_BOOT,OV_ARGS))


run_checked(inspect,EXPECTED_BOOT)
'''


def platform():
    key = "platform/startup-plan.json"
    plan = json.loads(reference(REF, key, PINS[key]))
    return ("FAULT=" + repr(plan['fault']) + "\nBENIGN=" + repr(plan['benign']) + "\n" +
            (HERE / "device_health.py").read_text())


def snapshot(path):
    record = json.loads(path.read_bytes())
    need(path.is_file() and not path.is_symlink() and record['active'] == 10 and
         not record['inactive'] and record['state'] == 'running' and record['acm'] == 'configured'
         and not record['failed'], "need confirmed SSH snapshot")
    return record['boot']


def main(argv):
    need(argv == ['--check'] or len(argv) in (2, 3) and argv[0] == '--inspect'
         and argv[2:] in ([], ['--logs'], ['--integration'], ['--wiring'], ['--guards'], ['--layout'],
                          ['--diagnostic']),
         'use --check or --inspect <OV snapshot> [--logs|--integration|--wiring|--guards|--layout|--diagnostic]')
    check = argv == ['--check']
    boot = 'f' * 64 if check else snapshot(Path(argv[1]))
    diag = '--logs' in argv
    if check or '--diagnostic' in argv:
        item=console(platform()+messages(boot,check),boot,'ov-diagnostic',check=check,timeout=25)
        if not check:
            print({k:v for k,v in item.items() if k not in ('boot','start_bytes')})
            need(item['ok'],'diagnostic incomplete')
            return
    if check or '--layout' in argv:
        layout=console(platform()+service_layout(),boot,'ov-layout',check=check,timeout=30)
        if not check:
            print({k:v for k,v in layout.items() if k not in ('boot','units')})
            need(layout['ok'],'service layout incomplete')
            return
    if check or '--guards' in argv:
        sample = console(platform()+guard_inspection(), boot, 'ov-guard', check=check, timeout=30)
        if not check:
            print({k: v for k, v in sample.items() if k != 'boot'})
            need(sample['ok'], 'guard inspection incomplete')
            return
    if check or '--wiring' in argv:
        wiring = console(platform()+WIRING, boot, 'ov-wiring', check=check, timeout=30)
        if not check:
            print({k: v for k, v in wiring.items() if k not in ('boot','services')})
            need(wiring['ok'], 'wiring inspection incomplete')
            return
    if check or '--integration' in argv:
        integration = console(platform()+INTEGRATION, boot, 'ov-services', check=check, timeout=30)
        if not check:
            print({k: v for k, v in integration.items() if k not in ('boot', 'units', 'cmd')})
            need(integration['ok'], 'integration inspection incomplete')
            return
    result = console(platform()+f'\nDIAG={diag!r}\n'+BODY, boot, 'ov-logs' if diag else 'ov-audit',
                     check=check, timeout=25)
    if check:
        return
    print({k: v for k, v in result.items() if k not in ('boot', 'files', 'modprobe', 'trace')})
    need(result['ok'], 'read-only inventory incomplete')
    if diag:
        print('DIAGNOSTIC_ONLY', result['trace'].get('matches', 0))
        return
    need(result['kmsg'][3] == 4 and [len(result['interrupts'][k]) for k in
         ('BUCK_OCP_IRQ', 'BB_OCP_IRQ', 'BUCK_OI_IRQ', 'TEMP_IRQ')] == [5, 1, 5, 2]
         and not any(sum(v) for v in result['interrupts'].values()), 'PMIC IRQ or init')
    print('PROTECTION_AND_RECOVERY_FILES_CHECKED')


if __name__ == '__main__':
    main(sys.argv[1:])
