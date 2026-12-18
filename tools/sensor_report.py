"""Read one bounded report from the running service. No device configuration or camera data."""
import base64
import json
import re
import zlib

import acm
from baseline import sha
import decoder
import hardware_trial as trial
import motion
from profile_dtb import need
from staging import values

# The service, not this reader, decides whether a stream can start.
READ=r'''
def observe(result):
    import zlib
    need(boot_id()==EXPECTED_BOOT and EXPECTED_BOOT!=PREVIOUS,'new boot required')
    result['begin']=hardware(EXPECTED_BOOT,OV_ARGS)
    state(EXPECTED_BOOT)
    app=trusted_application()
    sel=app.selector
    current=app.installed(RELEASE)
    result['phase']=phase=current['phase']
    result['generation']=current['generation']
    need(current['boot']==EXPECTED_BOOT and phase in ('LIVE','STOPPED'),'not a physical result')
    stopped=phase=='STOPPED'
    def boundary():
        state(EXPECTED_BOOT)
        need(sel.load()==current and not (sel.RUN/'failure.json').exists(),'phase changed or failed')
        props=dict(s.split('=',1) for s in command('systemctl','show','e850-dvs.service','-p',
                   'ActiveState,SubState,NRestarts,Result').splitlines())
        need(props==dict(ActiveState='active',SubState='running',NRestarts='0',Result='success'),
             'DVS service changed')
        modules(json.loads((sel.ROOT/'policy.json').read_bytes())['notes'],True)
        need(cis()==(5 if stopped else 4),'CIS phase')
        if stopped:
            idle(rail_path())
            unowned()
            sel.check_heartbeat(current)
        else:
            rail(rail_path(),True)
            need(read(SENSOR/'power/runtime_status')=='active','sensor is not active')
        need(read('/sys/class/net/wlan0/carrier')=='1','lost Wi-Fi')
    sel.safe(sel.RUN,0o700)
    boundary()
    status=sel.RUN/'status.json'
    sel.trusted(status)
    with status.open('rb') as inp:
        st=os.fstat(inp.fileno())
        need(0<st.st_size<=32768 and stat.S_IMODE(st.st_mode)==0o600,'status metadata')
        raw=inp.read(32769)
        need(len(raw)==st.st_size and (stopped or 0<=time.time()-st.st_mtime<=20),'stale report')
    doc=json.loads(raw)
    need(doc['boot']==EXPECTED_BOOT and doc['release']==RELEASE and doc['state']==phase,'state agreement')
    record=doc['protection']['kernel']
    log=sel.RUN/'events.kmsg'
    sel.trusted(log)
    size=record['saved']
    need(0<size<=record['bytes'] and size<=4194304,'record size')
    with log.open('rb') as source:
        prefix=source.read(size)
    need(len(prefix)==size,'kernel evidence incomplete')
    result['prefix']=digest(prefix)
    if size==record['bytes']:
        need(result['prefix']==record['hash'],'kernel record mismatch')
    compressed=zlib.compress(raw,9)
    need(len(compressed)<=2350,'status exceeds console allowance')
    result['hash']=digest(raw)
    boundary()
    result['end']=state(EXPECTED_BOOT)
    result['crc']=int(read(MODULE/'fimc_is/parameters/e850_csi_crc_count'))
    result['packed']=base64.b64encode(compressed).decode('ascii')


run_checked(observe,EXPECTED_BOOT)
'''


def probe(boot,previous,release,static):
    need(boot!=previous,'passive boot is not capture evidence')
    code=trial.telemetry()+values(PREVIOUS=previous,RELEASE=release)+trial.TRUST+READ
    return acm.console(code,boot,'dvs-report',check=static,timeout=55)


def valid_temps(temps):
    return (temps.keys()=={'G3D','LITTLE0','LITTLE1'} and
            all(type(v) is int and 5000<=v<76000 and v!=10000 for v in temps.values()))


def unpack(result):
    compressed=base64.b64decode(result['packed'],validate=True)
    need(len(compressed)<=2350,'bounded packet')
    z=zlib.decompressobj()
    raw=z.decompress(compressed,32769)
    need(z.eof and not z.unused_data and 0<len(raw)<=32768 and sha(raw)==result['hash'],
         'report integrity')
    return raw


def classifications(s):
    n=s['windows']
    if 'card' in s or 'view_us' in s:
        a=s.get('card')
        need(s.get('view_us')==30000 and isinstance(a,dict) and
             set(a)=={'located','digits','paired','recent'},'digit counters')
        counts,history=a['digits'],a['recent']
        need(type(counts) is list and len(counts)==10 and
             all(type(x) is int and 0<=x<=n for x in [*counts,a['located'],a['paired']]) and
             type(history) is list and len(history)<=16 and
             len(history)<=a['paired']<=sum(counts)<=a['located']<=n and
             bool(history)==bool(a['paired']),'digit totals')
        before=0
        for row in history:
            need(type(row) is list and len(row)==3 and all(type(x) is int for x in row) and
                 before<row[0]<=n and 0<=row[1]<10 and counts[row[1]] and 0<=row[2]<4,
                 'digit history')
            before=row[0]
    d,p,z=s['directions'],s['polarities'],s['zones']
    need(set(d)<=set(motion.DIRECTIONS)|{'none','waiting','unclear'} and
         set(p)<={'on','off','mixed','low'} and len(z)==9 and
         all(type(v) is int and v>=0 for v in [*d.values(),*p.values(),*z]) and
         sum(d.values())==sum(p.values())==n and sum(z)+d.get('none',0)==n,
         'direction, zone or polarity totals')
    return dict(directions=d,polarities=p,zones=z)


def statistics(s):
    c=s['counters']
    need(set(c)==set(decoder.NAMES) and all(type(n) is int and n>=0 for n in c.values()),
         'metric shape')
    n,t=c['buffers'],c['elapsed_us']
    need(s['verified'] is True and 16<=s['first_live']<=min(n,128) and
         c['rows']==128*n and c['rows']<=c['words']<=2048*c['rows'] and
         c['error']==c['bad_row']==c['bad_word']==0,'buffer validity')
    need(s['first'] in (2,3) and s['last']==(s['first']+n-1)&0xffffffff,'VC0 sequence')
    need(c['subs']>=200 and c['ends']>=200 and c['refs']>0 and c['frame']<=255 and
         c['refs']+c['subs']+c['ends']+c['columns']<=c['words'] and
         247<=c['min_step']<=c['max_step']<=741,'packet counts or step')
    period=(1<<22)*1000
    need(max(c['first_us'],c['last_us'])<period and
         c['last_us']-c['first_us']+period*c['wraps']==t and
         c['min_step']*(c['subs']-1)<=t<=c['max_step']*(c['subs']-1),'sensor time')
    total=c['on']+c['off']
    need(c['on']>0 and c['off']>0 and 0<c['supported']<=total<=16*c['words'] and
         c['columns']>0,'event population')
    labels=s['labels']
    need(2<=s['windows']==t//60000 and sum(labels.values())==s['windows'] and
         set(labels)<=set(motion.LABELS)|{'tracking','uncertain','multiple','quiet'} and
         all(type(x) is int and x>=0 for x in labels.values()) and
         sum(labels.get(k,0) for k in motion.LABELS)<=s['inferences']<=s['windows'],'analysis windows')
    return dict(buffers=n,rows=c['rows'],on=c['on'],off=c['off'],supported=c['supported'],
                elapsed_us=t,windows=s['windows'],inferences=s['inferences'],labels=labels,
                events_s=round(total*1000000/t),buffers_s=round(n*1000000/t,3),
                average_scan_us=round(t/(c['subs']-1),3),wraps=c['wraps'],first_live=s['first_live'])


def guard(g,stats,stopped,dtb,prefix):
    need(g['profile']=='LIVE' and g['done'] is stopped and valid_temps(g['peak']) and
         g['samples']>0 and 0<g['max_gap_ms']<800 and g['history'][3]==4 and
         0<=g['max_gpu']<=100 and 0<=g['max_gpu_khz']<=1001000,'protection')
    k=g['kernel']
    need(k['binding']==['E850_DVS_PROFILE sha256='+dtb+' devices=1','E850_CAMERA_CORE_READY',
                        'E850_CAMERA_SENSOR_READY device_id=1','E850_DVS_PORT_READY device_id=1 sensor=42',
                        'E850_DVS_CIS_BOUND port=1 addr=10 no transfer'],'binding')
    need(0<k['saved']<=min(k['bytes'],4194304) and re.fullmatch(r'[0-9a-f]{64}',k['hash']) and
         re.fullmatch(r'[0-9a-f]{64}',prefix) and (k['saved']<k['bytes'] or prefix==k['hash']),
         'kernel evidence')
    need(k['format']==1 and k['group'] is True and 0<k['settle']<256 and
         k['power']==([1,0] if stopped else [1]) and
         k['cis']==[[i,i+1] for i in range(5 if stopped else 4)],'sensor lifecycle')
    start=stats['first']
    expected=[[start,'on']]
    if stopped:
        expected.append([(start+stats['counters']['buffers'])&0xffffffff,'off'])
    need(k['dma']==expected,'DMA versus delivered pairs')
    combined=k.get('combined_irqs',0)
    need(type(combined) is int and combined>=0,'combined IRQ count')
    return dict(peak_mC=max(g['peak'].values()),max_gap_ms=g['max_gap_ms'],
                full_log_checked=k['saved']==k['bytes'],shot_warnings=k['shot_warnings'],
                **({'combined_irqs':combined} if 'combined_irqs' in k else {}))


def screen(d,stopped):
    view=d['screen']
    shown=view['shown']
    skipped=d['display_skips']
    interval=d['stats'].get('view_us',60000)
    need(interval in (30000,60000),'display interval')
    windows=d['stats']['counters']['elapsed_us']//interval
    need(view['image'] is None and not view['proofs'] and 0<shown<=windows and
         0<=skipped<=windows-shown,'display or simulated input')
    b=view['benchmark']
    r=view['renderer']
    preferred='Mali' if b['gpu_ns']<b['cpu_ns'] else 'CPU'
    need(b['sha256']==decoder.CALIBRATION and b['pairs']==6 and min(b['cpu_ns'],b['kernel_ns'])>0
         and b['gpu_ns']>=b['kernel_ns'] and b['preferred']==r['preferred']==preferred,'GPU calibration')
    # A periodic LIVE snapshot may overlap one render. STOPPED is after the viewer joined.
    allowed=0 if stopped else 1
    pairs=6+(shown+15)//16
    need(pairs<=r['compared']<=pairs+allowed and r['cpu']>=r['compared'] and r['gpu']>=r['compared']
         and shown+6<=r['cpu']+r['gpu']-r['compared']<=shown+6+allowed and
         r['gpu_us']>=r['kernel_us']>0,'render accounting')
    return dict(shown=shown,display_skips=skipped,not_presented=windows-shown,preferred=preferred,
                gpu_jobs=r['gpu'],cpu_jobs=r['cpu'],matches=r['compared'])


def verify(result,boot,previous,release,dtb,*,ready_generation=6):
    need(result['ok'] is True and result['boot']==boot!=previous and
         result['phase'] in ('LIVE','STOPPED') and result['crc']==0 and
         valid_temps(result['begin']) and valid_temps(result['end']),'reader boundary')
    raw=unpack(result)
    doc=json.loads(raw)
    stopped=result['phase']=='STOPPED'
    generation=result['generation']
    need(doc['state']==result['phase'] and doc['boot']==boot and doc['release']==release and
         type(ready_generation) is int and ready_generation in (6,11,18,25,32,39,52) and type(generation) is int,
         'profile, generation or state')
    if ready_generation in (39,52):
        need(doc['source'] in ('icon','power') and type(doc['start']) is int and
             doc['start']>=ready_generation+(1 if doc['source']=='icon' else 2) and
             doc['start']+1+int(stopped)==generation and doc['preview'] in (0,1,2),
             'desktop generation or state')
    else:
        first=ready_generation+(2 if ready_generation in (18,25,32) else 3)
        need(generation>=first and (generation-first)%4==int(stopped),'profile, generation or state')
    stats=statistics(doc['stats'])
    summary=dict(state=doc['state'],generation=generation,crc=0,**stats,
                 **guard(doc['protection'],doc['stats'],stopped,dtb,result['prefix']),
                 **screen(doc,stopped))
    if ready_generation==52:
        summary.update(classifications(doc['stats']))
    if ready_generation in (39,52):
        summary.update(source=doc['source'],missing_gpu=doc['protection']['missing_gpu'],preview=('Raw','Clean','Focus')[doc['preview']])
    if ready_generation in (25,32,39,52):
        queue=doc['queue']
        need((ready_generation==25 or queue['bands']==4) and
             0<=queue['peak']<=(32 if ready_generation==25 else 64) and min(queue['delay_us'],queue['interval_us'])>=0,'analysis queue')
        summary.update(queue=queue,max_decode_us=doc['stats']['max_decode_us'])
    return raw,summary
