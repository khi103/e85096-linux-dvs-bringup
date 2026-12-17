"""Deterministic point clouds and wire-format packets for no-camera acceptance.
No frames from a real person. Coordinates are expressed in 160 x 120 cells.
"""
from dataclasses import dataclass
from array import array
from math import cos, sin, pi, ceil
from random import Random
import struct


@dataclass(frozen=True)
class Actor:
    height: float
    x: float
    bottom: float
    facing: int
    amount: float
    phase: float
    rate: float
    delay: float
    noise: int
    density: int


def actor(rng):
    return Actor(rng.uniform(32,73),rng.uniform(67,93),rng.uniform(82,111),
                 rng.choice((-1,1)),rng.uniform(.82,1.06),rng.uniform(-.32,.32),
                 rng.uniform(.72,1.31),rng.uniform(-.13,.18),rng.randrange(0,90),rng.randrange(2,5))


def joints(label,progress,a):
    phase=min(1,max(0,(progress-.5)*a.rate+.5+a.delay))
    bend=seat=slide=roll=lift=step=lean=0.
    x=0.
    f=phase*phase*(3-2*phase)
    if label=='walk':
        x=(progress-.5)*.89*a.amount
        step=sin(progress*3*pi+a.phase)*.17
    elif label in ('sit_down','stand_up'):
        seat=(f if label=='sit_down' else 1-f)*a.amount
        lean=.18*sin(phase*pi)
    elif label=='bend':
        bend=sin(phase*pi)*1.22*a.amount
    elif label=='lie_down':
        roll=f*1.52*a.amount
        seat=.34*sin(phase*pi)
        slide=.32*f
    elif label=='fast_down':
        velocity=min(1,max(0,(phase-.32)*3.2))
        roll=velocity*1.42*a.amount
        slide=.44*velocity
    elif label=='wave':
        lift=1.75+sin(phase*4*pi+a.phase)*.92
    elif label=='other':
        step=.02*cos(phase*4*pi)
        x=.034*sin(phase*2*pi)
    else:
        raise ValueError(label)
    x+=.014*sin(phase*4+a.phase)-.12*seat
    hip=(x,.54+.235*seat)
    theta=bend+lean
    neck=(x+.34*sin(theta),hip[1]-.34*cos(theta))
    skull=(neck[0]+.095*sin(theta),neck[1]-.095*cos(theta))
    segments=[(hip,neck)]
    for side in (-1,1):
        foot=(.048*side+step*side+.145*seat+x,1-abs(step)*.33)
        knee=(x+.044*side+.25*seat+step*side*.55,.77+.04*seat-abs(step)*.3)
        pelvis=(x+.04*side,hip[1])
        shoulder=(neck[0]+side*.092,neck[1]+.045)
        el=(shoulder[0]+side*.047-.7*step*side+.10*seat,shoulder[1]+.17)
        wrist=(el[0]+side*.016-.55*step*side+.09*seat,el[1]+.16-.12*seat)
        if side==1 and label=='wave':
            el=(shoulder[0]+.17,shoulder[1]-.05)
            wrist=(el[0]+.17*cos(lift),el[1]-.17*sin(lift))
        segments.extend(((neck,shoulder),(shoulder,el),(el,wrist),(shoulder,pelvis),
                         (pelvis,hip),(pelvis,knee),(knee,foot)))
    head=[(skull[0]+.071*cos(i*pi/7),skull[1]+.087*sin(i*pi/7)) for i in range(15)]
    segments.extend(zip(head,head[1:]))

    def position(pt):
        u,v=pt
        # Rotation about the foot with translation to keep the body in frame.
        return (a.x+a.height*a.facing*(u*cos(roll)+(1-v)*sin(roll)-slide),
                a.bottom+a.height*(min(0,u*sin(roll)-(1-v)*cos(roll))-.08*sin(roll)))
    return [(position(u),position(v)) for u,v in segments]


def cloud(label,progress,a,rng):
    points=[]
    for u,v in joints(label,progress,a):
        n=max(1,ceil(max(abs(u[0]-v[0]),abs(u[1]-v[1]))*1.2))
        for i in range(n+1):
            s=i/n
            cx=u[0]+(v[0]-u[0])*s
            cy=u[1]+(v[1]-u[1])*s
            for side in (-1,1):
                xx=int((cx+side*.57+rng.uniform(-.22,.22))*6)
                yy=int((cy+rng.uniform(-.38,.38))*6)
                if 0<=xx<960 and 0<=yy<720:
                    # One packet per small vertical edge, opposite edge polarity.
                    points.append((xx,yy & ~7,int(side!=a.facing),a.density))
    for _ in range(a.noise):
        points.append((rng.randrange(960),rng.randrange(90)*8,rng.randrange(2),1))
    return points


def grid(points):
    dst=array('I',[0])*(2*160*120)
    for x,y,off,density in points:
        base=off*19200+x//6
        for bit in range(1,4):
            dst[base+((y+bit)//6)*160]+=density
    return dst.tobytes()


def stream(labels,seed=923):
    rng=Random(seed)
    n=0
    packets=bytearray(1<<20)
    for label in labels:
        a=Actor(61,79,96,1,1.,0.,1.,0.,15,3)
        for k in range(24):
            step=k-4
            from_scan=n*494//60000
            limit=((from_scan+1)*60000+493)//494
            points=cloud(label,(step-3)/11,a,rng) if 0<=step<18 else []
            events=[]
            for x,y,off,density in points:
                word=0x80000000|((y//8)<<18)|(15<<(8*off))
                for _ in range(density):
                    events.append((0x04000000|x,word))
            stride=limit-n
            for i in range(stride):
                t=(4194304000-24700+n*494)%4194304000
                words=[0x08000000|(t//1000),0x08800000|(t%1000)]
                for item in events[i::stride]:
                    words.extend(item)
                words.append(0x0c000000|(((n+127)&255)<<11))
                assert len(words)<=2048
                struct.pack_into('>'+str(len(words))+'I',packets,(n%128)*8192,*words)
                n+=1
                if n%128==0:
                    yield bytes(packets)
                    packets=bytearray(1<<20)
    while n%128:
        t=(4194304000-24700+n*494)%4194304000
        struct.pack_into('>3I',packets,(n%128)*8192,0x08000000|(t//1000),
                         0x08800000|(t%1000),0x0c000000|(((n+127)&255)<<11))
        n+=1
        if n%128==0:
            yield bytes(packets)
