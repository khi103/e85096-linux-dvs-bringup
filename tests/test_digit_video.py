"""Verify every encoded frame, deriving position and segment states from pixels."""
from pathlib import Path
import argparse
import subprocess

ROOT=Path(__file__).resolve().parents[1]
MASKS=(0x3f,6,0x5b,0x4f,0x66,0x6d,0x7d,7,0x7f,0x6f)
CXY=((50,36),(74,58),(74,102),(50,124),(26,102),(26,58),(50,80))


def verify(ffmpeg,fmt,slow,folder):
    movie=folder/('dvs-digits'+('-slow' if slow else '')+'.'+fmt)
    step,active=(54,42) if slow else (24,18)
    if fmt=='gif':
        step,active=step//2,active//2
    if fmt=='gif':
        assert b'NETSCAPE2.0\x03\x01\x00\x00\x00' in movie.read_bytes()
    cmd=[ffmpeg,'-v','error','-nostdin','-i',str(movie),'-vf','scale=180:320:flags=neighbor',
         '-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','pipe:1']
    binary=bytes(int(i>127) for i in range(256))
    trials=[]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as p:
        for j in range(40):
            history=[]
            for i in range(step):
                data=p.stdout.read(180*320).translate(binary)
                assert len(data)==180*320
                if i>=active:
                    assert data.count(1)==0
                    continue
                y,x=divmod(data.index(1),180)
                cx,cy=x+45,y+67
                def white(a,b):
                    return data[(cy+b-80)*180+cx+a-50]
                assert all(white(a,b)==0 and white(a+5,b)==1 for a in (12,88) for b in (20,140))
                assert white(31,20)
                bits=sum(white(a,b)<<k for k,(a,b) in enumerate(CXY))
                if not i:
                    digit=MASKS.index(bits)
                assert MASKS.index(bits)==digit
                history.append((cx,cy))
            dx,dy=(b-a for a,b in zip(history[0],history[-1]))
            assert (abs(dx)>50 and not dy) or (abs(dy)>70 and not dx)
            trials.append((digit,(dx>0)-(dx<0),(dy>0)-(dy<0)))
        assert not p.stdout.read(1) and p.wait(timeout=10)==0
    assert len(set(trials))==40
    for a,b in zip(trials,trials[1:]+trials[:1]):
        assert a[0]!=b[0] and a[1:]!=b[1:]
    assert all(len({r[0] for r in trials[j:j+10]})==10 for j in range(0,40,10))
    print('ENCODED_FRAMES_PASS',fmt,40*step,'trials',len(trials))
    return trials


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--ffmpeg',default='ffmpeg')
    parser.add_argument('--folder',type=Path,default=ROOT/'docs')
    args=parser.parse_args()
    rows=[]
    for suffix in ('mp4','gif'):
        for slow in (False,True):
            rows.append(verify(args.ffmpeg,suffix,slow,args.folder))
    assert all(row==rows[0] for row in rows)
    for i,(digit,dx,dy) in enumerate(rows[0]):
        direction={(1,0):'Right',(-1,0):'Left',(0,1):'Down',(0,-1):'Up'}[dx,dy]
        print(i+1,digit,direction)
