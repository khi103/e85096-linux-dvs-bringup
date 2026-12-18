"""Estimate agreement against one normal-speed target loop from controller receipts.

No hardware calls. Only transitions observed after the calibration receipt
can be scored. No time offset is fitted to evaluation data.
"""
import argparse
import json
from pathlib import Path
import statistics
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE/'runtime')]
from digit_video import FPS, MOVE, GAP, SEQUENCE
from motion import DIRECTIONS
from profile_dtb import need
from sensor_report import classifications

STEP=(MOVE+GAP)*1_000_000//FPS
TICK=60000
AXES={'left':(-1,0),'right':(1,0),'up':(0,-1),'down':(0,1)}
ORDER=tuple((digit,tuple(AXES[name] for name in DIRECTIONS).index(axis))
            for digit,axis in SEQUENCE)
CYCLE=len(ORDER)*STEP
need(STEP==800000 and len(set(ORDER))==len(ORDER)==40,'normal loop')


def calibration(history):
    """Unwrap phase estimates around a circular medoid, then take the median."""
    need(len(history)==16,'need a full calibration history')
    offsets=[(i*TICK-ORDER.index((n,d))*STEP)%CYCLE for i,n,d in history]
    def wrap(delta):
        return (delta+CYCLE//2)%CYCLE-CYCLE//2
    origin=min(offsets,key=lambda v:sum(abs(wrap(x-v)) for x in offsets))
    phase=int(statistics.median(origin+wrap(x-origin) for x in offsets))%CYCLE
    support=sum(abs(wrap(x-phase))<=STEP//4 for x in offsets)
    need(support>=12,'calibration not consistent with a normal unmirrored loop')
    return phase,support


def score(samples):
    """Score the earliest full set of 40 complete slots after calibration."""
    need(2<=len(samples)<=120,'receipt count')
    earlier=None
    events=[]
    for entry in samples:
        s=entry['counters']
        need(entry['action']=='icon-sample' and entry['ok'] is True and s['phase']=='LIVE'
             and s['source'] in ('icon','power') and s['view_us']==30000 and
             s['windows']==s['elapsed_us']//TICK and s['generation']==s['start']+1 and
             all(entry[k]==s[k] for k in ('generation','boot','phase','release')),'receipt')
        classifications(s)
        recent=s['card']['recent']
        if earlier is None:
            phase,support=calibration(recent)
            first=(s['elapsed_us']-phase+STEP//2+STEP-1)//STEP
            lower=phase+first*STEP-STEP//2
            upper=lower+CYCLE
        else:
            prev=earlier['counters']
            need(entry['at_ns']>earlier['at_ns'] and s['elapsed_us']>prev['elapsed_us'] and
                 all(s[k]==prev[k] for k in ('boot','release','generation','source','start')) and
                 s['card']['paired']>=prev['card']['paired'],'mixed session or reversed time')
            prior=prev['card']['recent']
            overlap=max((i for i in range(1,len(prior)+1) if prior[-i:]==recent[:i]),default=0)
            need(overlap>0,'gap in recent transitions')
            fresh=recent[overlap:]
            need(all(i>prev['windows'] for i,n,d in fresh) and
                 len(fresh)<=s['card']['paired']-prev['card']['paired'],'invalid transition time or count')
            events.extend(fresh)
        earlier=entry
    need(earlier['counters']['windows']*TICK>=upper,'incomplete loop')
    buckets=[set() for _ in ORDER]
    deviations=[]
    for i,n,d in events:
        if lower<=i*TICK<upper:
            index,offset=divmod(i*TICK-lower,STEP)
            buckets[index].add((n,d))
            deviations.append(abs(offset-STEP//2))
    counts={'match':0,'wrong':0,'unconfirmed':0}
    by_digit=[[0,0,0] for _ in range(10)]
    for j,observed in enumerate(buckets):
        expected=ORDER[(first+j)%len(ORDER)]
        # A conflicting additional decision also counts against the slot.
        result='unconfirmed' if not observed else 'match' if observed=={expected} else 'wrong'
        counts[result]+=1
        by_digit[expected[0]][list(counts).index(result)]+=1
    return dict(counts,phase_us=phase,calibration_support=support,first=first%len(ORDER),
                begin_us=lower,end_us=upper,max_deviation_us=max(deviations,default=None),
                by_digit=by_digit)


def load(path):
    need(path.is_file() and path.stat().st_size<=32768,'receipt size')
    return json.loads(path.read_bytes())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipts',type=Path,nargs='+')
    args=parser.parse_args()
    need(len(args.receipts)<=120,'too many receipts')
    print(json.dumps(score([load(p) for p in args.receipts]),sort_keys=True))
