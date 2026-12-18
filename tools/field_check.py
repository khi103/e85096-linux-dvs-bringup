"""Read-only SSH observations for the lab PC. No sensor commands or physical image reads."""
import inspect
import re

import device_health as device
import desktop_evidence as desktop
from profile_dtb import need
import protection
from staging import values

VIEWS={'view-ready':0,'view-live':4,'view-stopped':5}
MODES={0:'READY_VIEW',4:'LIVE_VIEW',5:'IDLE_AFTER_STREAM'}

# Passed as source to the same unprivileged user that owns the Xfce session.
# Reuse the installed monitor's thermal, frequency, IRQ, CSI, and module checks.
def readers():
    shared=(device.thermal,device.irq_counts,protection.irq,protection.rail_path,
            protection.rail,protection.idle,protection.csi,protection.cis,protection.modules,
            protection.cpu_times,protection.cpu_load,protection.Meter)
    paths=('MODULE','PLATFORM','I2C','CORE','SENSOR','MALI','CPU','CIS')
    return ('\nimport time,re,subprocess\nfrom types import SimpleNamespace\n'
            +''.join(k+'=Path('+repr(str(getattr(protection,k)))+')\n' for k in paths)
            +values(PARAMETERS=protection.PARAMETERS,CAMERA_MODULES=protection.CAMERA_MODULES,
                    FREQUENCIES=device.FREQUENCIES)
            +'\n'.join(inspect.getsource(fn) for fn in shared)
            +'\ndevice=SimpleNamespace(digest=digest,irq_counts=irq_counts,FREQUENCIES=FREQUENCIES)\n')


START=r'''
def service():
    keys=('ActiveState','SubState','Result','NRestarts','MainPID','ExecMainStartTimestampMonotonic')
    props=subprocess.check_output(['systemctl','show','e850-dvs.service','-p',','.join(keys)],
                                  text=True,timeout=5)
    info=dict(line.split('=',1) for line in props.strip().splitlines())
    need(set(info)==set(keys) and info['ActiveState']=='active' and info['SubState']=='running' and
         info['Result']=='success' and int(info['MainPID'])>1 and info['NRestarts']=='0' and
         int(info['ExecMainStartTimestampMonotonic'])>0,'DVS service state')
    return info

def raw_paths():
    # Match device numbers, identity and access requirements without opening the devices.
    nodes={}
    for suffix,device_class in (('video102','video4linux'),('video214','video4linux'),
                                ('dma_heap/system','dma_heap'),('dma_heap/system-uncached','dma_heap'),
                                ('cam_throughput','misc')):
        path=Path('/dev')/suffix
        sys_path=Path('/sys/class')/device_class/path.name
        s=path.lstat()
        node=read(sys_path/'dev')
        need(stat.S_ISCHR(s.st_mode) and s.st_uid==0 and not s.st_mode&0o002 and
             s.st_rdev==os.makedev(*map(int,node.split(':'))) and
             (suffix!='cam_throughput' or not s.st_mode&0o022),'node '+suffix)
        if device_class=='video4linux':
            need(read(sys_path/'name')==NAMES[path.name],'unexpected video endpoint')
        nodes[suffix]=[node,oct(stat.S_IMODE(s.st_mode))]
    need(len({v[0] for v in nodes.values()})==len(nodes),'device number collision')
    cam=Path('/sys/class/devfreq/17000040.devfreq_cam')
    rate=int.from_bytes(Path('/proc/device-tree/exynos_is@14440000/is_dvfs/table0/front_preview_cam').read_bytes(),
                        'big')
    freqs=tuple(map(int,read(cam/'available_frequencies').split()))
    need(read(cam/'governor')=='interactive' and rate==670000 and rate in freqs and
         min(freqs)<rate<max(freqs),'CAM preview policy')
    return dict(nodes=nodes,preview=rate,governor='interactive')

def snapshot():
    need(identity()==BOOT,'boot changed')
    irq()
    modules(NOTES,True)
    need(cis()==STAGE,'not at expected CIS stage')
    path=rail_path()
    if STAGE==4:
        rail(path,True)
        need(read(SENSOR/'power/runtime_status')=='active','sensor asleep during stream')
    else:
        idle(path)
    need(read('/sys/class/net/wlan0/carrier')=='1','WLAN disconnected')
    temps=thermal()
    meter.sample(temps)
    return dict(time_ns=time.monotonic_ns(),crc=int(read(MODULE/'fimc_is/parameters/e850_csi_crc_count')),
                **meter.value)
need(identity()==BOOT and (BOOT==PREVIOUS)==(STAGE==0),'unexpected physical boot')
unit=service()
meter=Meter()
initial=snapshot()
paths=raw_paths()
rows=[]
'''


# The only allowed X11 reads cover the mode, clock and buffer counter text.
# Never request a pixel of the scene, a bounding box or the action label.
def status_strips(surface):
    mode=panel.pixels(surface,370,8,120,35,own=True)
    clock=panel.pixels(surface,518,8,100,35,own=True)
    counter=panel.pixels(surface,522,462,228,23,own=True)
    need(mode.count(bytes.fromhex(panel.CYAN[1:]))>15,'mode is not READY or LIVE')
    for buf in (clock,counter):
        need(sum(a>=90 and b>=112 and c>=128 for a,b,c in zip(buf[0::3],buf[1::3],buf[2::3]))>60,
             'unreadable text')
    return dict(clock=digest(clock),counter=digest(counter))


VIEW=r'''
try:
    canvas=app_canvas()
    for i in range(5):
        if i:time.sleep(.55)
        row=snapshot()
        row.update(status_strips(Surface()))
        rows.append(row)
finally:
    api('XCloseDisplay',I,V)(display)
'''
NO_WINDOW=r'''
for i in range(3):
    if i:time.sleep(.55)
    rows.append(snapshot())
'''

FINISH=r'''
end=snapshot()
need(service()==unit and identity()==BOOT,'service or boot changed')
print(json.dumps(dict(boot=BOOT,stage=STAGE,unit=unit,initial=initial,paths=paths,
                      rows=rows,end=end),sort_keys=True))
'''


def program(stage):
    need(type(stage) is int and stage in MODES,'unsupported CIS condition')
    view=(desktop.DISPLAY+'\n'+inspect.getsource(status_strips)+VIEW) if stage!=5 else NO_WINDOW
    return readers()+START+view+FINISH


def accepted(data,stage,boot,previous):
    need(type(stage) is int and stage in MODES and data['stage']==stage and data['boot']==boot and
         re.fullmatch('[0-9a-f]{64}',boot) and re.fullmatch('[0-9a-f]{64}',previous) and
         (boot==previous)==(stage==0),'physical test and rehearsal are separate')
    unit=data['unit']
    need(unit['ActiveState']=='active' and unit['SubState']=='running' and unit['NRestarts']=='0'
         and unit['Result']=='success' and int(unit['MainPID'])>1 and
         int(unit['ExecMainStartTimestampMonotonic'])>0,'DVS service')
    paths=data['paths']
    need(set(paths['nodes'])=={'video102','video214','dma_heap/system','dma_heap/system-uncached',
                              'cam_throughput'} and paths['preview']==670000 and
         paths['governor']=='interactive','capture dependencies')
    rows=data['rows']
    need(len(rows)==(3 if stage==5 else 5),'sample count')
    hottest=0
    clock=set()
    counters=set()
    previous_ns=0
    for row in [data['initial'],*rows,data['end']]:
        need(type(row['time_ns']) is int and row['time_ns']>previous_ns and
             type(row['crc']) is int and row['crc']==0,'clock or CSI CRC')
        previous_ns=row['time_ns']
        temps=row['temps']
        need(temps.keys()=={'G3D','LITTLE0','LITTLE1'} and
             all(type(t) is int and 5000<=t<76000 and t!=10000 for t in temps.values()),'TMU')
        hottest=max(hottest,*temps.values())
        need(len(row['khz'])==2 and all(0<x<=max(device.FREQUENCIES) for x in row['khz']) and
             0<=row['gpu_khz']<=1001000 and (row['gpu'] is None or 0<=row['gpu']<=100) and len(row['load'])==8 and
             all(v is None or type(v) is int and 0<=v<=100 for v in row['load']),'usage range')
    span=rows[-1]['time_ns']-rows[0]['time_ns']
    need((1000000000 if stage==5 else 2000000000)<=span<10000000000 and
         all(any(row['load'][i] is not None for row in rows) for i in range(8)),'sample window')
    for row in rows:
        if stage!=5:
            for key,seen in [('clock',clock),('counter',counters)]:
                need(re.fullmatch('[0-9a-f]{64}',row[key]),'display fingerprint')
                seen.add(row[key])
    if stage!=5:
        need(len(clock)>=2 and (len(counters)>=3 if stage==4 else len(counters)==1),
             'frozen, hidden or inconsistent display')
    return dict(mode=MODES[stage],seconds=round(span/1e9,3),peak_mC=hottest,crc=0,
                display_clock=len(clock),display_counts=len(counters),load=rows[-1]['load'],
                gpu_peak=max((row['gpu'] for row in rows if row['gpu'] is not None),default=None),
                gpu_khz=max(row['gpu_khz'] for row in rows))

# A failed display or an unfinished boot is evidence, never a stream approval.
# These values are already exported by systemd, the regulator and the drivers.
DIAGNOSTIC=r'''
need(identity()==BOOT,'diagnostic boot')
irq()
keys=('LoadState','ActiveState','SubState','Result','NRestarts','MainPID','ExecMainCode',
      'ExecMainStatus','ExecMainStartTimestampMonotonic')
text=subprocess.check_output(['systemctl','show','e850-dvs.service','-p',','.join(keys)],
                             text=True, timeout=5)
unit=dict(line.split('=',1) for line in text.strip().splitlines())
need(set(unit)==set(keys),'service fields')
loaded=sorted(m for m in CAMERA_MODULES if (MODULE/m).is_dir())
supply=rail_path()
info=dict(boot=BOOT,unit=unit,loaded=loaded,temps=thermal(),clock=time.monotonic_ns(),
          rail={k:read(supply/k) for k in ('state','num_users','microvolts')},
          cis=read(CIS) if 'is_cis_s5krc1s' in loaded else None,
          crc=read(MODULE/'fimc_is/parameters/e850_csi_crc_count') if 'fimc_is' in loaded else None,
          sensor=read(SENSOR/'power/runtime_status'),core=read(CORE/'power/runtime_status'))
# Save the first observation even if the last protection check fails.
print(json.dumps(info,sort_keys=True),flush=True)
need(identity()==BOOT,'boot interrupted')
irq()
need(not {'is_cis_ov5647','dvs','dvs_power'}.intersection(loaded),'competing camera')
if 'fimc_is' in loaded:
    csi()
if 'is_cis_s5krc1s' in loaded:
    cis()
'''


def diagnostic(data,board):
    need(data['boot']==board['boot'] and re.fullmatch('[a-f0-9]{64}',data['boot']) and
         type(data['clock']) is int and data['clock']>0,'diagnostic target')
    need(sorted(board['modules'])==data['loaded'] and set(data['loaded'])<=
         {'fimc_is','is_cis_s5krc1s','e850_dvs_ports'},'diagnostic module change')
    unit=data['unit']
    need(unit['ActiveState']==board['active']['e850-dvs'] and
         all(re.fullmatch('[a-z-]{1,32}',unit[k]) for k in
             ('ActiveState','SubState','Result','LoadState')) and
         all(re.fullmatch('[0-9]{1,20}',unit[k]) for k in
             ('MainPID','NRestarts','ExecMainCode','ExecMainStatus','ExecMainStartTimestampMonotonic')),
         'diagnostic service state')
    need(data['temps'].keys()=={'G3D','LITTLE0','LITTLE1'} and all(
         type(t) is int and 5000<=t<76000 and t!=10000 for t in data['temps'].values()),'diagnostic TMU')
    need(data['crc']==('0' if 'fimc_is' in data['loaded'] else None),'diagnostic CRC')
    if 'is_cis_s5krc1s' in data['loaded']:
        need(re.fullmatch('(?:[01235] 0 0000 0|4 0 0000 1)',data['cis']),'diagnostic CIS')
    else:
        need(data['cis'] is None,'unexpected CIS')
    rail=data['rail']
    need(rail['microvolts']=='3300000' and (rail['state'],rail['num_users']) in
         {('enabled','1'),('disabled','0')},'diagnostic rail')
    need(all(data[k] in ('active','suspended','suspending','resuming','unsupported','error')
             for k in ('sensor','core')),'runtime power state')
    return dict(unit=unit['ActiveState'],sub=unit['SubState'],result=unit['Result'],
                exit=unit['ExecMainStatus'],restarts=unit['NRestarts'],cis=data['cis'],
                crc=data['crc'],rail=rail['state'],sensor=data['sensor'],core=data['core'],
                peak_mC=max(data['temps'].values()))


def continuity(earlier,now,info,boot):
    accepted(earlier,0,boot,boot)
    result=accepted(now,0,boot,boot)
    unit=earlier['unit']
    need(unit==now['unit'] and all(info['unit'][k]==value for k,value in unit.items()),
         'standby process changed')
    need(info['boot']==boot and info['cis']=='0 0 0000 0' and info['crc']=='0'
         and info['rail']==dict(state='disabled',num_users='0',microvolts='3300000')
         and info['sensor']==info['core']=='suspended','standby camera')
    need(earlier['paths']==now['paths'] and earlier['rows'][0]['counter']==now['rows'][0]['counter'],
         'standby endpoint or message changed')
    start=int(unit['ExecMainStartTimestampMonotonic'])*1000
    need(0<start<earlier['initial']['time_ns'] and
         earlier['end']['time_ns']<info['clock']<now['initial']['time_ns'],'standby sample order')
    result.update(service_s=(now['end']['time_ns']-start)//10**9,
                  between_s=(now['initial']['time_ns']-earlier['end']['time_ns'])//10**9,
                  pid=int(unit['MainPID']),restarts=int(unit['NRestarts']),
                  peak_mC=max(result['peak_mC'],*info['temps'].values()))
    return result
