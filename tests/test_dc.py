"""DC-only cold start acceptance fixtures. No USB, network, VNC, or hardware calls."""
from pathlib import Path
import sys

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
print('DC_FIXTURES_PASS cable=1 cold=1 reconnect=1 negative=19')
