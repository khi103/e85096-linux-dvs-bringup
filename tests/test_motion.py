"""Independent perturbation, refusal and sequence tests. Synthetic data only."""
from array import array
from collections import Counter
from dataclasses import replace
import json
from pathlib import Path
from random import Random
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/runtime')]
import decoder
import motion
import scene


def directions(lib):
    def sample(m,points):
        a=array('I',[0])*(2*decoder.GRID)
        for x,y in points:
            for dy in range(6):
                for dx in range(6):
                    a[(y+dy)*160+x+dx]=8
        return m.step(decoder.Slice(m.previous_us+60000,b'',a.tobytes(),sum(a),0,sum(a)))
    for label,dx,dy in [('left',-2,0),('right',2,0),('up',0,-2),('down',0,2),
                        ('unclear',0,0),('unclear',2,2)]:
        m=motion.Motion(lib)
        frames=[sample(m,[(76+i*dx,56+i*dy)]) for i in range(4)]
        assert all(f['direction']=='waiting' and f['zone']==4 for f in frames[:3])
        assert frames[-1]['direction']==label and frames[-1]['polarity']=='on'
        ambiguous=sample(m,[(16,32),(80,56)])
        assert ambiguous['zone'] is None and ambiguous['direction']=='none'
        assert sample(m,[(78,56)])['direction']=='waiting'
        assert sample(m,[])['zone'] is None
    m=motion.Motion(lib)
    for i in range(9):
        f=sample(m,[(12+i%3*58,12+i//3*40)])
        assert f['zone']==i and f['direction']=='waiting'
    assert motion.direction([(10,8),(14,8),(12,8),(15,8)])=='unclear'
    assert [motion.polarity(*x) for x in [(0,0),(99,0),(60,40),(40,60),(59,41),(41,59)]]==[
        'low','low','on','off','mixed','mixed']
    print('DIRECTION_MOCK_PASS axes=4 zones=9 polarity=6 diagonal=1 reversal=1 loss=1')


def packet_directions(lib):
    # A compact moving patch traverses the decoder's band boundaries.
    axes={'right':(1,0),'left':(-1,0),'down':(0,1),'up':(0,-1)}
    def patch_events(name,phase,_actor,_rng):
        i=round(phase*11)+3
        dx,dy=axes[name]
        x=448+dx*(i-8)*12
        y=328+dy*(i-8)*16
        return [(u,v,int(i>=9),2) for u in range(x,x+64,2) for v in range(y,y+64,8)]
    with patch.object(scene,'cloud',patch_events),decoder.Parallel(lib) as parser:
        model=motion.Motion(lib)
        results=[model.step(frame) for buf in scene.stream(axes) for frame in parser.feed(buf)]
        assert parser.metrics()['error']==0 and parser.metrics()['wraps']==1
    for index,name in enumerate(axes):
        run=results[index*24:(index+1)*24]
        assert len(run)==24 and all(x['direction']=='none' for x in run[:4]+run[22:])
        assert all(x['direction']==name for x in run[7:22])
        assert [x['polarity'] for x in run[4:22]]==['on']*9+['off']*9
    print('DIRECTION_PACKETS_PASS motion_windows=60 polarity_windows=72 bands=4 clock_wrap=1')


def stressed(spatial,model,seed):
    rng=Random(seed)
    report={}
    # Wider ranges than training, a stationary distractor and biased noisy floor.
    # The input is cropped at a moving edge and events are thinned independently.
    for label in motion.LABELS:
        result=Counter()
        for _ in range(20):
            a=replace(scene.actor(rng),height=rng.uniform(28,79),rate=rng.uniform(.55,1.5),
                      delay=rng.uniform(-.19,.24),amount=rng.uniform(.77,1.16),noise=200,density=4)
            history=[]
            crop=rng.uniform(.0,.2)
            bg=array('I',[0])*(19200*2)
            for j in range(1600):
                bg[rng.randrange(len(bg))]+=rng.randrange(2,9)
            for i in range(12):
                phase=(i+rng.uniform(-.3,.3))/11
                points=scene.cloud(label,phase,a,rng)
                points=[p for p in points if rng.random()>.18 and
                        p[1]<(a.bottom-crop*a.height)*6]
                arr=array('I')
                arr.frombytes(scene.grid(points))
                for _ in range(1300):
                    arr[rng.randrange(len(bg))]+=rng.randrange(1,6)
                for j,k in enumerate(bg):
                    if k:
                        arr[j]+=k
                status,v=spatial.read(arr.tobytes())
                if status!=1:
                    break
                history.append(v)
            y='no_track' if len(history)<12 else motion.predict(model,motion.features(history))[0]
            result[y]+=1
        report[label]=dict(result)
    print('PERTURBED',json.dumps(report,sort_keys=True))
    good=sum(row.get(label,0) for label,row in report.items())
    withheld=sum(row.get('uncertain',0)+row.get('no_track',0) for row in report.values())
    print('STRESS_SUMMARY',seed,good,withheld,160-good-withheld,flush=True)


def main():
    lib=decoder.native(ROOT/'build/exercises/host.so')
    directions(lib)
    packet_directions(lib)
    m=motion.Motion(lib)
    assert motion.predict(m.model,[20]*motion.DIM)==('uncertain',0.)
    for n in range(1,17):
        s=decoder.Slice(n*60000,b'',bytes(153600),0,0,0)
        assert m.step(s)['label']=='quiet' and m.count==0
    for n in range(17,37):
        cloudy=decoder.Slice(n*60000,b'',b'\xff'*153600,1000,1000,1700)
        assert m.step(cloudy)['label']=='multiple' and m.count==0
    try:
        m.step(cloudy)
    except RuntimeError as e:
        assert 'gap' in str(e)
    else:
        raise AssertionError('duplicate window')
    d=decoder.Decoder(lib)
    m=motion.Motion(lib)
    seen=set()
    for data in scene.stream(('sit_down','walk'),seed=855):
        for window in d.feed(data):
            s=m.step(window)
            seen.add(s['label'])
    assert seen.issuperset(('quiet','sit_down','walk','tracking','uncertain')) and d.verified()
    print('MOTION_PASS quiet=16 diffuse=20 duplicate=1 unseen_replays=2')
    for seed in (10410,348905):
        stressed(m.spatial,m.model,seed)


if __name__=='__main__':
    main()
