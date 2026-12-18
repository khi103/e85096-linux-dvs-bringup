"""Exercise the card reader on event differences from re-decoded phone movies."""
import argparse
import ctypes as C
from pathlib import Path
import subprocess
import sys
from collections import Counter
from random import Random

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/runtime'))
sys.path.insert(0,str(ROOT/'tools'))
import digit_video
import motion


def run(raw,fps,step,scale,roll,flip,noise,lib):
    reader=motion.Card(lib)
    rng=Random(987)
    scene=lib.show_card
    scene.argtypes=(C.c_void_p,C.c_void_p,*([C.c_int]*5))
    results=[Counter() for _ in range(40)]
    lib.clear_scene()
    grid=(C.c_uint32*38400)()
    us=0
    assert len(raw)==57600*40*step
    for i in range(len(raw)//57600):
        scene(raw[i*57600:(i+1)*57600],grid,scale,0,0,roll,flip)
        while us+60000<=(i+1)*1000000//fps:
            us+=60000
            if noise:
                for j in range(noise):
                    grid[rng.randrange(len(grid))]+=rng.randint(1,4)
            hit=reader.step(us,bytes(grid))
            if hit and hit['number'] is not None and hit['move']:
                results[i//step][hit['number'],hit['move']]+=1
            C.memset(grid,0,C.sizeof(grid))
    totals=Counter()
    for i,(n,(dx,dy)) in enumerate(digit_video.SEQUENCE):
        dx=dx*(-1 if flip&1 else 1)
        dy=dy*(-1 if flip&2 else 1)
        expected=(n,{(1,0):'right',(-1,0):'left',(0,1):'down',(0,-1):'up'}[dx,dy])
        top=results[i].most_common(2)
        if not top or top[0][1]<2 or (len(top)>1 and top[0][1]==top[1][1]):
            totals['abstained']+=1
        elif top[0][0]==expected:
            totals['correct']+=1
        else:
            totals['wrong']+=1
        totals['wrong_windows']+=sum(v for k,v in results[i].items() if k!=expected)
    print('SIMULATED',fps,step,scale,roll,flip,noise,dict(totals),reader.summary()['paired'],flush=True)
    return totals


def main(exe):
    lib=C.CDLL(str(ROOT/'build/digits/sim.so'))
    test=motion.Card(lib)
    for i in range(1,20):
        assert not test.step(i*60000,bytes(153600))
    passed=[]
    for ext,fps,step in [('mp4',30,24),('gif',30,24),('mp4',30,54)]:
        path=ROOT/'docs'/('dvs-digits'+('-slow' if step==54 else '')+'.'+ext)
        raw=subprocess.check_output([exe,'-v','error','-i',str(path),'-vf','scale=180:320:flags=neighbor',
                         '-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','pipe:1'])
        for scene in ([(180,0,0,0),(140,0,0,0),(220,6,1,0),(180,-9,3,1800)] if step==24 and ext=='mp4'
                      else [(180,0,0,0)]):
            totals=run(raw,fps,step,*scene,lib)
            passed.append(totals['correct']>=35 and not totals['wrong'])
    assert all(passed)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--ffmpeg',default='ffmpeg')
    main(p.parse_args().ffmpeg)
