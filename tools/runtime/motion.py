"""Single-cluster motion candidates from 12 consecutive sensor-time windows."""
from collections import deque
import ctypes as C
import json
import math
from pathlib import Path

from device_health import need

LABELS = ('walk','sit_down','stand_up','bend','lie_down','fast_down','wave','other')
WIDTH = 12
DIM = 19
MODEL = Path(__file__).resolve().with_name('motion.json')
DIRECTIONS = ('left','right','up','down')


def direction(history):
    """Require three consecutive displacements along one axis in display coordinates."""
    if len(history)<4:
        return 'waiting'
    points=[p[:2] for p in list(history)[-4:]]
    dx,dy=(points[-1][i]-points[0][i] for i in (0,1))
    axis=int(abs(dy)>abs(dx))
    main,cross=(dy,dx) if axis else (dx,dy)
    if abs(main)<3 or abs(main)<1.6*abs(cross):
        return 'unclear'
    steps=[b[axis]-a[axis] for a,b in zip(points,points[1:])]
    if any(v*main<0 for v in steps) or sum(abs(v)>=.5 for v in steps)<2:
        return 'unclear'
    return DIRECTIONS[2*axis+int(main>0)]


def polarity(on,off):
    total=on+off
    if total<100:
        return 'low'
    if 5*max(on,off)<3*total:
        return 'mixed'
    return 'on' if on>off else 'off'


class Spatial:
    def __init__(self,lib):
        self.fn=lib.dvs_track
        self.fn.restype=C.c_int
        self.fn.argtypes=[C.c_void_p,C.c_size_t,C.POINTER(C.c_float)]
        self.buf=(C.c_float*10)()

    def read(self,grid):
        need(isinstance(grid,bytes) and len(grid)==153600,'2-channel geometry')
        status=self.fn(grid,len(grid),self.buf)
        need(status in (0,1,2),'cluster extraction')
        return status,tuple(self.buf)


def features(observations):
    need(len(observations)==WIDTH,'action history')
    def smooth(v):
        return [(v[max(i-1,0)]+2*x+v[min(i+1,WIDTH-1)])*.25 for i,x in enumerate(v)]
    x,y,l,t,r,b=map(smooth,zip(*(v[:6] for v in observations)))
    w=[r[i]-l[i] for i in range(WIDTH)]
    h=[b[i]-t[i] for i in range(WIDTH)]
    scale=max(10,max(w),max(h))

    def delta(v):
        return (sum(v[-3:])-sum(v[:3]))/(3*scale)

    def amplitude(v):
        return (max(v)-min(v))/scale

    def travel(v):
        return sum(abs(v[i+1]-v[i]) for i in range(WIDTH-1))/scale

    def avg(v):
        return sum(v)/(len(v)*scale)

    def speed(v):
        return max(v[i+2]-v[i] for i in range(WIDTH-2))/scale

    return (1.6*abs(delta(x)),2*delta(y),delta(t),delta(b),1.4*delta(h),delta(w),
            amplitude(x),amplitude(y),amplitude(h),amplitude(w),.6*travel(x),.6*travel(y),
            .3*travel(t),.3*travel(w),avg(w[:3]),avg(w[-3:]),avg(h[-3:]),2*speed(y),speed(t))


def validate(model):
    need(model['format']==1 and model['window']==WIDTH and model['step_us']==60000
         and model['input']=='two-polarity-160x120' and model['training']=='synthetic'
         and set(model['classes'])==set(LABELS),'model format')
    for name in LABELS:
        row=model['classes'][name]
        need(len(row['centers'])==6 and 0<row['radius']<10 and
             all(len(c)==DIM and all(math.isfinite(x) and abs(x)<16 for x in c)
                 for c in row['centers']), 'model class '+name)
    return model


def predict(model,v):
    scores=[]
    for name in LABELS:
        dist=min(math.dist(v,c) for c in model['classes'][name]['centers'])
        scores.append((dist,name))
    scores.sort()
    d,label=scores[0]
    margin=1-d/max(1e-9,scores[1][0])
    if d>model['classes'][label]['radius'] or margin<.16:
        return 'uncertain',0.
    return label,margin


class Motion:
    def __init__(self,lib,model=None):
        self.spatial=Spatial(lib)
        self.model=validate(json.loads(MODEL.read_bytes()) if model is None else model)
        self.history=deque(maxlen=WIDTH)
        self.candidates=deque(maxlen=3)
        self.previous_us=0
        self.last=None
        self.count=0

    def step(self,frame):
        need(frame.us==self.previous_us+60000,'motion window gap')
        self.previous_us=frame.us
        status,obs=self.spatial.read(frame.grid)
        result=dict(label='quiet' if not status else 'multiple' if status==2 else 'tracking',
                    direction='none',zone=None,polarity=polarity(frame.on,frame.off),
                    gap=0,box=[],background=int(obs[8]),training='synthetic',inferences=self.count)
        if status!=1:
            self.history.clear()
            self.candidates.clear()
            self.last=None
            return result
        result['box']=list(map(int,obs[2:6]))
        if self.last is not None:
            jump=math.dist(self.last[:2],obs[:2])
            if jump>max(12,.62*max(self.last[5]-self.last[3],self.last[4]-self.last[2])):
                self.history.clear()
                self.candidates.clear()
        self.last=obs
        self.history.append(obs)
        result['zone']=int(obs[1]*3/120)*3+int(obs[0]*3/160)
        result['direction']=direction(self.history)
        if len(self.history)==WIDTH:
            label,margin=predict(self.model,features(self.history))
            self.count+=1
            result['inferences']=self.count
            self.candidates.append((label,margin))
            result['label']='uncertain'
            if len(self.candidates)==3 and len({c[0] for c in self.candidates})==1:
                result['label']=label
                result['gap']=round(100*min(c[1] for c in self.candidates))
        return result
