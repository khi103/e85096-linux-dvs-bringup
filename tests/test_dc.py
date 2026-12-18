"""DC-only cold start acceptance fixtures. No USB, network, VNC, or hardware calls."""
from pathlib import Path
import sys
import json
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import rollout as r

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


def ready_recovery():
    board=dict(boot=s['boot'],active={'e850-dvs':'active','serial-getty@ttyGS0':'inactive'},
               modules=['fimc_is','is_cis_s5krc1s','e850_dvs_ports'])
    previous=r.recovery.COLD
    ready=dict(phase='READY',boot=previous,generation=64,at_ns=11)
    down=dict(boot=previous,generation=64,pc=pc,at_ns=12,shutdown=dict(markers=7))
    records={'confirm':ready,'observe-off':down,
             'gpu-repair':dict(boot=previous,prior=r.grepair.PRIOR,phase='TESTED',generation=63)}
    def receipt(key,boot=None,release=None):
        assert release==s['release'] and (boot is None or boot==previous)
        return records[key].copy()
    first=dict(s,generation=67,start=66)
    last=dict(first,buffers=33,rows=4224,on=9900,off=14600,elapsed_us=2430000,shown=40,compared=10,gpu=10)
    def read(cfg,out,stem,code):
        assert b"panel.control('counters')" in code
        row={'wifi':first,'wifi-end':last}[stem]
        return json.dumps(dict(route=['wlan0'],usb='not attached',counters=row))
    def run():
        return r.wireless('dc-live',board,s['release'],None,None)
    with patch.object(r,'receipt',receipt),patch.object(r,'ssh',read),\
         patch.object(r,'observe',return_value={'summary':dict(mode='LIVE_VIEW')}),\
         patch.object(dc,'host',return_value=dict(pc,view='4',tunnel='5',usb=0,uart=0)):
        assert run()['counts']==last
        reject(r.wireless,'dc-live',dict(board,boot=previous),s['release'],None,None)
        for row,key,bad in [(ready,'generation',63),(down,'generation',65),
                            (down['shutdown'],'markers',6),(ready,'at_ns',13),
                            (first,'start',65),(last,'source','icon')]:
            good=row[key]
            row[key]=bad
            reject(run)
            row[key]=good
ready_recovery()
for mode in r.ICON_ACTIONS:
    code=r.icon_code(s['boot'],mode)
    compile(code,mode,'exec')
    assert ('ACTION='+repr(mode[5:])).encode() in code
print('DC_FIXTURES_PASS cable=1 cold=1 reconnect=1 passive=1 icon=7 negative=26')
