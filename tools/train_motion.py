"""Host-only training, evaluation and synthetic packet fixtures. No device access."""
from collections import Counter
from array import array
from dataclasses import replace
import gzip
import hashlib
import json
import math
from pathlib import Path
from random import Random
import statistics
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(HERE),str(HERE/'runtime')]
import decoder
import motion
from scene import actor,cloud,grid,stream

LIB=ROOT/'build/exercises/host.so'
TRAIN_SEED,TEST_SEED=82341,19119


def noisy(points,a,rng,variant):
    crop,floor,rate,width=variant
    subset=[p for p in points if p[1]/6 <= (a.bottom-a.height*crop) and rng.random()>rate]
    arr=array('I')
    arr.frombytes(grid(subset))
    for _ in range(floor):
        arr[rng.randrange(len(arr))]+=rng.randrange(1,width)
    return arr.tobytes()


def examples(spatial,seed,count,augmented=False):
    rng=Random(seed)
    for label in motion.LABELS:
        for k in range(count):
            a=actor(rng)
            augment=augmented and k%3!=0
            if augment:
                a=replace(a,height=rng.uniform(28,79),rate=rng.uniform(.6,1.48),
                          delay=rng.uniform(-.18,.19),noise=rng.randrange(0,240),
                          density=rng.randrange(3,6))
                variant=(rng.uniform(0,.21),rng.randrange(500,5300),rng.uniform(.01,.23),rng.randrange(3,9))
            observations=[]
            for i in range(motion.WIDTH):
                t=(i+(rng.uniform(-.21,.21) if augment else 0))/(motion.WIDTH-1)
                points=cloud(label,t,a,rng)
                status,v=spatial.read(noisy(points,a,rng,variant) if augment else grid(points))
                if status!=1:
                    break
                observations.append(v)
            yield label,motion.features(observations) if len(observations)==motion.WIDTH else None


def kmeans(rows):
    def dist(row):
        return min(math.dist(row,c) for c in centers)
    centers=[tuple(map(statistics.mean,zip(*rows)))]
    while len(centers)<6:
        centers.append(max(rows,key=dist))
    for _ in range(40):
        groups=[[] for _ in centers]
        for row in rows:
            ix=min(range(len(centers)),key=lambda i:math.dist(row,centers[i]))
            groups[ix].append(row)
        updated=[tuple(map(statistics.mean,zip(*group))) for group in groups]
        if centers==updated:
            break
        centers=updated
    radius=max(.20,statistics.quantiles(map(dist,rows),n=20)[-1]*1.4)
    return dict(centers=[[round(x,6) for x in c] for c in centers],
                radius=round(radius,6),count=len(rows))


def train(spatial):
    rows={label:[] for label in motion.LABELS}
    for y,x in examples(spatial,TRAIN_SEED,192,True):
        if x is not None:
            rows[y].append(x)
    print('TRAIN',sum(map(len,rows.values())),{y:len(v) for y,v in rows.items()},flush=True)
    assert all(len(v)>=70 for v in rows.values())
    return motion.validate(dict(format=1,training='synthetic',step_us=60000,
           window=motion.WIDTH,input='two-polarity-160x120',seed=TRAIN_SEED,
           classes={name:kmeans(v) for name,v in rows.items()}))


def evaluate(spatial,model):
    cases={y:Counter() for y in motion.LABELS}
    for y,x in examples(spatial,TEST_SEED,48):
        label='no_track' if x is None else motion.predict(model,x)[0]
        cases[y][label]+=1
    print('TEST',json.dumps(cases,sort_keys=True),flush=True)
    print('SUMMARY correct=%d reject=%d total=%d'%(
        sum(v[y] for y,v in cases.items()),
        sum(v['uncertain']+v['no_track'] for v in cases.values()),
        sum(sum(v.values()) for v in cases.values())),flush=True)
    return cases


def replay(path):
    with path.open('xb') as f:
        with gzip.GzipFile(fileobj=f,filename='',mode='wb',compresslevel=2,mtime=0) as z:
            for payload in stream(motion.LABELS):
                z.write(payload)
    print('FIXTURE',path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest())


def trial(lib,model,path):
    d=decoder.Decoder(lib)
    classifier=motion.Motion(lib,model)
    outputs={}
    with gzip.open(path,'rb') as f:
        while data:=f.read(decoder.DMA):
            for v in d.feed(data):
                stats=classifier.step(v)
                ix=(v.us//60000-1)//24
                if ix<len(motion.LABELS):
                    outputs.setdefault(motion.LABELS[ix],[]).append(stats['label'])
    for label,seq in outputs.items():
        print(label,dict(Counter(seq)))
    print('REPLAY',d.verified(),classifier.count,d.windows,d.metrics(),flush=True)
    return outputs


def main():
    if len(sys.argv)!=2:
        raise SystemExit('use a fresh build directory for output')
    work=Path(sys.argv[1])
    assert work.resolve().parent==(ROOT/'build').resolve() and not work.exists()
    work.mkdir(mode=0o700)
    lib=decoder.native(LIB)
    spatial=motion.Spatial(lib)
    model=train(spatial)
    raw=(json.dumps(model,sort_keys=True,indent=1)+'\n').encode()
    (work/'motion.json').write_bytes(raw)
    print('MODEL',len(raw),hashlib.sha256(raw).hexdigest(),flush=True)
    result=evaluate(spatial,model)
    fixture=work/'samples.gz'
    replay(fixture)
    trace=trial(lib,model,fixture)
    report=dict(synthetic=result,output=trace)
    (work/'evaluation.json').write_text(json.dumps(report,sort_keys=True,indent=1)+'\n')


if __name__=='__main__':
    main()
