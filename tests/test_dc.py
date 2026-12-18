"""DC-only cold start acceptance fixtures. No USB, network, VNC, or hardware calls."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import rollout as r
import panel

dc=r.dc_check
s=dict(phase='LIVE',source='power',start=57,generation=58,boot='2'*64,release='3'*64,
       peak=62000,gap=140,queue=2,buffers=32,rows=4096,on=9850,off=14500,
       windows=40,elapsed_us=2400000,shown=39,preferred='CPU',gpu=9,compared=9,
       directions={'right':1,'none':39},zones=[0,0,0,0,1,0,0,0,0],polarities={'on':2,'mixed':38})
pc=dict(auto=True,start='1',view='2',tunnel='3')


def reject(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('unexpected acceptance')


def check(row,route='wlan0',usb='not attached',power=True):
    return dc.validate(dict(counters=row,route=[route],usb=usb),s['boot'],s['release'],58,power)


assert check(s)==s
assert check(dict(s,source='icon',phase='STOPPED',start=56),usb='configured',power=False)
for key,bad in [('peak',76000),('gap',800),('queue',56),('source','icon'),('start',55),
                ('phase','STOPPED'),('windows',39),('rows',0),('boot','4'*64),('generation',57),
                ('directions',{'right':40}),('polarities',{'on':39}),('zones',[0]*9),('off',0)]:
    reject(check,dict(s,**{key:bad}))
reject(check,s,'eth0')
reject(check,s,'wlan0','configured')
dc.reconnected(pc,dict(pc,view='4',tunnel='5'))
reject(dc.reconnected,pc,pc)
reject(dc.reconnected,pc,dict(pc,start='2',view='4',tunnel='5'))
dc.progress(s,dict(s,buffers=33,elapsed_us=2700000,on=12000,off=15000,shown=45,compared=10))
reject(dc.progress,s,s)


def ready_recovery(previous=r.recovery.COLD,generation=64,release=s["release"]):
    board=dict(boot=s['boot'],active={'e850-dvs':'active','serial-getty@ttyGS0':'inactive'},
               modules=['fimc_is','is_cis_s5krc1s','e850_dvs_ports'])
    ready=dict(phase='READY',boot=previous,generation=generation,at_ns=11)
    down=dict(boot=previous,generation=generation,pc=pc,at_ns=12,shutdown=dict(markers=7))
    records={'confirm':ready,'observe-off':down,
             'gpu-repair':dict(boot=previous,prior=r.grepair.PRIOR,phase='TESTED',generation=63)}
    revision=release
    def receipt(key,boot=None,release=None):
        assert release==revision and (boot is None or boot==previous)
        return records[key].copy()
    first=dict(s,generation=generation+3,start=generation+2,release=release)
    last=dict(first,buffers=33,rows=4224,on=9900,off=14600,elapsed_us=2430000,shown=40,compared=10,gpu=10)
    def read(cfg,out,stem,code):
        assert b"panel.control('counters')" in code
        row={'wifi':first,'wifi-end':last}[stem]
        return json.dumps(dict(route=['wlan0'],usb='not attached',counters=row))
    def run():
        return r.wireless('dc-live',board,release,None,None)
    with patch.object(r,'receipt',receipt),patch.object(r,'ssh',read),\
         patch.object(r,'observe',return_value={'summary':dict(mode='LIVE_VIEW')}),\
         patch.object(dc,'host',return_value=dict(pc,view='4',tunnel='5',usb=0,uart=0)):
        with redirect_stdout(io.StringIO()):
            assert run()['counts']==last
        reject(r.wireless,'dc-live',dict(board,boot=previous),release,None,None)
        for row,key,bad in [(ready,'generation',63),(down,'generation',65),
                            (down['shutdown'],'markers',6),(ready,'at_ns',13),
                            (first,'start',65),(last,'source','icon')]:
            good=row[key]
            row[key]=bad
            reject(run)
            row[key]=good


ready_recovery()
ready_recovery(r.hold_review.BOOT,112,r.hold_review.NEW)


def wired_cycle():
    release=r.hold_review.NEW
    old=dc.WIRED_BOOT
    stop=dict(s,boot=old,release=release,phase='STOPPED',generation=116,start=114)
    data=dict(route=['wlan0'],usb='configured',counters=stop)
    assert dc.validate(data,old,release,116,False)==stop
    reject(dc.validate,dict(data,counters=dict(stop,source='icon')),old,release,116,False)
    assert dc.wired_source(119)=='icon'
    for bad in (115,117,118,2**32,False):
        reject(dc.wired_source,bad)
    previous=dict(boot=old,generation=116,pc=pc,at_ns=11,counts=stop)
    down=dict(boot=old,generation=116,at_ns=12,shutdown=dict(markers=7))
    records={'confirm':dict(phase='READY',generation=112),'observe-off':down,'dc-preflight':previous}
    first=dict(s,generation=119,start=118,release=release)
    last=dict(first,buffers=33,rows=4224,on=9900,off=14600,elapsed_us=2430000,shown=40,compared=10,gpu=10)
    board=dict(boot=s['boot'],active={'e850-dvs':'active'},modules=['fimc_is','is_cis_s5krc1s','e850_dvs_ports'])
    def read(cfg,out,stem,code):
        return json.dumps(dict(route=['wlan0'],usb='not attached',counters={'wifi':first,'wifi-end':last}[stem]))
    def run():
        return r.wireless('dc-live',board,release,None,None)
    with patch.object(r,'receipt',lambda key,*a,**k:records[key]),patch.object(r,'ssh',read), \
         patch.object(r,'observe',return_value={'summary':dict(mode='LIVE_VIEW')}), \
         patch.object(dc,'host',return_value=dict(pc,view='4',tunnel='5',usb=0,uart=0)):
        with redirect_stdout(io.StringIO()):
            assert run()['counts']==last
        for row,key,bad in [(down,'generation',117),(down['shutdown'],'markers',6),(down,'at_ns',9),
                            (stop,'source','icon'),(first,'start',115),(last,'boot',old)]:
            good=row[key]
            row[key]=bad
            reject(run)
            row[key]=good
    print('WIRED_TO_DC_MOCK_PASS 112:115:116:119 negative=12')


wired_cycle()


def current_cycle():
    previous=r.irq_review.BOOT
    release=r.hold_review.OLD
    current=s['boot']
    board=dict(boot=previous,active={'e850-dvs':'active','serial-getty@ttyGS0':'inactive'},
               modules=['fimc_is','is_cis_s5krc1s','e850_dvs_ports'])
    origin=dict(phase='STOPPED',generation=95,prior=r.irq_review.OLD)
    oldpc=dict(pc,acm=False,usb=0,uart=0)
    newpc=dict(oldpc,view='4',tunnel='5')
    cold=dict(s,release=release,generation=104,start=103,view_us=30000,
              card=dict(located=0,digits=[0]*10,paired=0,recent=[]))
    prior=dict(cold,boot=previous,source='icon',generation=100,start=99)
    last=dict(cold,buffers=33,rows=4224,on=9900,off=14600,elapsed_us=2430000,shown=40,compared=10,gpu=10)
    def data(row):
        return dict(route=['wlan0'],usb='configured' if row is prior else 'not attached',
                    speed='high-speed',crc='0',counters=row)
    def read(cfg,out,stem,code):
        assert b"panel.control('counters')" in code
        return json.dumps(data(prior if board['boot']==previous else {'wifi':cold,'wifi-end':last}[stem]))
    def receipt(action,boot=None,release=None):
        assert release==cold['release']
        if action=='irq-restore':
            assert boot==previous
            return origin
        assert action=='wifi-reference'
        return base
    def power():
        return r.wireless('dc-power',board,release,None,None)
    with patch.object(r,'receipt',receipt),patch.object(r,'ssh',read),\
         patch.object(r,'observe',return_value={'summary':dict(mode='LIVE_VIEW')}),\
         patch.object(dc,'host',side_effect=lambda *_:oldpc if board['boot']==previous else newpc),\
         redirect_stdout(io.StringIO()):
        reject(r.wireless,'dc-session',board,release,None,None)
        base=dict(r.wireless('wifi-reference',board,release,None,None),action='wifi-reference')
        assert base['counts']==prior
        reject(dc.current_session,dict(data(cold),usb='configured'),current,release)
        reject(dc.current_session,dict(data(cold),usb='suspended'),current,release)
        reject(power)
        board['boot']=current
        assert power()['counts']==last
        base['generation']=101
        base['counts']=dict(prior,generation=101,phase='STOPPED')
        assert power()['counts']==last
        for row,key,value in [(oldpc,'acm',True),(oldpc,'uart',1),(newpc,'start','7'),
                             (base,'usb','UNKNOWN'),(base,'route',['eth0']),(cold,'source','icon'),
                             (base,'crc','1'),(base,'action','dc-session'),
                             (last,'generation',105),(last,'shown',39),(cold,'view_us',60000),
                             (base,'ok',False),(base,'generation',103),(origin,'generation',94)]:
            good=row[key]
            row[key]=value
            reject(power)
            row[key]=good
    print('DC_CURRENT_MOCK_PASS reference=2 cold=1 rejected=18 no_hardware=1')


current_cycle()
for mode in r.ICON_ACTIONS:
    code=r.icon_code(s['boot'],mode)
    compile(code,mode,'exec')
    assert ('ACTION='+repr(mode[5:])).encode() in code
print('DC_FIXTURES_PASS cable=1 cold=1 reconnect=1 passive=1 icon=7 negative=26')


def recorded_cycle():
    """Replay only the December 18 receipts. No fresh hardware actions."""
    root=ROOT/'evidence-private'
    steps=(('confirm','6wkols1f'),('observe-off','1e92p0ue'),('dc-live','wmbeasqk'),
           ('icon-click-off','ktbb3ijm'),('view-stopped','v6u0sqdn'),('icon-click-on','pdvptflq'),
           ('view-live','qhcnvp3f'),('icon-sample','unjr72_p'))
    def load(i,name):
        action,suffix=steps[i]
        folder=root/('run-'+action+'-'+suffix)
        return (folder/name).read_bytes()
    def record(i,name='success.json'):
        return json.loads(load(i,name))
    records=[record(i) for i in range(len(steps))]
    ready,down,live,stop,idle,start,display,again=records
    prior,boot,release=down['boot'],live['boot'],live['release']
    assert prior==r.recovery.COLD and boot!=prior and ready['phase']=='READY'
    assert ready['generation']==down['generation']==64 and live['generation']==67
    assert ready['protection']['states']==[0] and not ready['protection']['kernel']['power']
    for i,row in enumerate(records):
        assert row['action']==steps[i][0] and row['ok'] is True and row['release']==release
        assert row['boot']==(prior if i<2 else boot)
        if i:
            assert row['at_ns']>records[i-1]['at_ns']
    before=record(1,'wifi.out')
    assert before['route']==['wlan0'] and before['usb']=='configured'
    # Confirmation preceded the listener. Its timestamp bounds the capture duration.
    bound=(down['at_ns']-ready['at_ns'])/1e9
    assert down['shutdown']==r.shutdown_observer.parse(load(1,'serial.uart'),before['uptime'],bound)
    for result,count in ((down,1),(live,0)):
        pc=result['pc']
        assert pc['acm'] is bool(count) and pc['usb']==pc['uart']==count
    dc.reconnected(down['pc'],live['pc'])
    first,last=[dc.validate(record(2,name),boot,release,67,True) for name in ('wifi.out','wifi-end.out')]
    assert live['counts']==last
    dc.progress(first,last)
    active=record(2,'view.out')
    for i,stage,summary in [(2,4,live['view']),(4,5,idle['summary']),(6,4,display['summary'])]:
        view=record(i,'view.out')
        assert r.field.accepted(view,stage,boot,prior)==summary and active['unit']==view['unit']
    assert stop['icon']==start['icon']==again['icon']==r.sha(panel.ICON)
    for i in (3,5,7):
        packet=record(i,'control.out')
        assert all(records[i][key]==value for key,value in packet.items())
    assert (stop['phase'],stop['generation'])==('STOPPED',68)
    assert (start['phase'],start['generation'])==(again['phase'],again['generation'])==('LIVE',70)
    end=dc.session(stop['counters'],boot,release,68,'STOPPED','power')
    assert all(end[k]>last[k] for k in ('on','off','buffers','elapsed_us','shown','compared'))
    new=dc.session(again['counters'],boot,release,70,'LIVE','icon')
    assert new['start']==end['generation']+1
    print('DC_ARCHIVE_PASS sessions=2 transition=64:67:68:70 buffers=',end['buffers'],new['buffers'])


def recorded_wired():
    """Compare independent stop, shutdown, launcher, live and public UART records."""
    from uart_report import receipt as uart
    base=ROOT/'evidence-private'
    def read(step,suffix,name='success.json'):
        return json.loads((base/('run-'+step+'-'+suffix)/name).read_bytes())
    obs=read('sensor-report','15paxkrd')
    off=read('observe-off','1d2furn8')
    pre=read('dc-preflight','4hv2ot3n')
    real=read('dc-live','x6l7ai23')
    assert obs['at_ns']<pre['at_ns']<off['at_ns']<real['at_ns']
    assert all(k['ok'] and k['release']==r.hold_review.NEW for k in (obs,pre,off,real))
    assert dc.WIRED_BOOT==obs['boot']==pre['boot']==off['boot']!=real['boot']
    assert obs['summary']['generation']==pre['generation']==off['generation']==116
    assert obs['summary']['crc']==0 and obs['summary']['full_log_checked']
    stop=dc.validate(read('dc-preflight','4hv2ot3n','wifi.out'),off['boot'],off['release'],116,False)
    assert all(stop[k]==obs['summary'][k] for k in ('buffers','rows','on','off','windows','zones','directions'))
    uptime=read('observe-off','1d2furn8','identity.out')['uptime']
    wire=(base/'run-observe-off-1d2furn8/serial.uart').read_bytes()
    assert off['shutdown']==r.shutdown_observer.parse(wire,uptime,(off['at_ns']-pre['at_ns'])/1e9)
    for packet,n in ((pre,1),(real,0)):
        assert packet['pc']['acm'] is bool(n) and packet['pc']['usb']==packet['pc']['uart']==n
    dc.reconnected(pre['pc'],real['pc'])
    assert real['generation']==119
    first,last=[dc.validate(read('dc-live','x6l7ai23',name),real['boot'],real['release'],119,True)
                for name in ('wifi.out','wifi-end.out')]
    dc.progress(first,last)
    assert last==real['counts'] and real['view']['crc']==0
    assert r.field.accepted(read('dc-live','x6l7ai23','view.out'),4,real['boot'],r.hold_review.BOOT)==real['view']
    for suffix,digest,stage in [('i65qxp2e',r.hold_review.WIRE,'hold'),
            ('r_nfhu2j','83c23cc62a4ec56ccd60d71496732588e2868806b43daeca1ce32cf0e9d5ca7b','power')]:
        assert uart(base/('run-listen-boot-'+suffix),digest)==(
            ROOT/'docs/evidence'/('dvs-'+stage+'-20261218.md')).read_text()
    print('DC_WIRED_ARCHIVE_PASS transition=116:119 uart=2 buffers=',first['buffers'],last['buffers'])


if sys.argv[1:]==['--private']:
    recorded_cycle()
    recorded_wired()
