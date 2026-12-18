"""Test offline stream alignment, stale samples, wraps, conflicts and omissions."""
from copy import deepcopy
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import score_cards as cards


def make(omit=(),conflict=(),drift=0):
    history=[]
    entries=[]
    counts=[0]*10
    for i in range(60):
        t=cards.CYCLE+cards.STEP*i
        tick=(t+cards.TICK//2)//cards.TICK
        if i not in omit:
            n,d=cards.ORDER[i%40]
            history.append([tick+drift*(i>=16),n,d])
            counts[n]+=1
            if i in conflict:
                history.append([tick+1,(n+1)%10,d])
                counts[(n+1)%10]+=1
        if i in (15,25,35,45,55,59):
            elapsed=t+100000
            windows=elapsed//cards.TICK
            common=dict(boot='a'*64,generation=9,release='b'*64,phase='LIVE')
            s=dict(common,start=8,source='icon',view_us=30000,windows=windows,elapsed_us=elapsed,
                   directions={'none':windows},polarities={'low':windows},zones=[0]*9,
                   card=dict(located=len(history),digits=counts[:],paired=len(history),recent=history[-16:]))
            entries.append(dict(common,ok=True,action='icon-sample',at_ns=i,counters=s))
    return entries


def reject(entries):
    try:
        cards.score(entries)
    except ValueError:
        return
    raise AssertionError('invalid test accepted')


def tests():
    data=make()
    score=cards.score(data)
    assert score['match']==40 and score['first']==16
    assert min(score['phase_us'],cards.CYCLE-score['phase_us'])<=30000
    counts=cards.score(make(omit={20,45},conflict={18,44}))
    assert [counts[k] for k in ('match','wrong','unconfirmed')]==[36,2,2]
    reject(data[:1])
    reject(data[:-2])
    reject([data[0]]+data[2:])
    reject(data[::-1])
    for k,v in (('boot','c'*64),('release','f'*64),('generation',19),('source','power')):
        bad=deepcopy(data)
        bad[2]['counters'][k]=v
        if k!='source':
            bad[2][k]=v
        if k=='generation':
            bad[2]['counters']['start']=v-1
        reject(bad)
    bad=deepcopy(data)
    bad[2]['counters']['card']['recent'][0][1]=10
    reject(bad)
    bad=deepcopy(data)
    bad[0]['counters']['card']['recent'][0][0]=0
    reject(bad)
    reject(make(omit={3}))
    bad=deepcopy(data)
    for row in bad[0]['counters']['card']['recent']:
        row[2]=(row[2]+1)%4
    reject(bad)
    print('CARD_SCORE_MOCK_PASS wrap=1 conflicts=2 omissions=2 invalid=12')


if __name__=='__main__':
    tests()
    if sys.argv[1:]==['--private']:
        names=('tlf0szlj','4j28zp8x','4jdypef1','6zu1uxud','pt3ttldx')
        rows=[cards.load(ROOT/'evidence-private'/('run-icon-sample-'+n)/'success.json') for n in names]
        assert all(r['generation']==76 for r in rows)
        actual=cards.score(rows)
        assert actual==dict(phase_us=4610000,calibration_support=14,first=34,begin_us=191410000,
            end_us=223410000,max_deviation_us=210000,match=33,wrong=0,unconfirmed=7,
            by_digit=[[n,0,4-n] for n in [2,4,4,4,4,4,2,4,1,4]])
        print('CARD_HISTORY_PASS',actual)
