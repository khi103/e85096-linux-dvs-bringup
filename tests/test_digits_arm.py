"""Check the packaged AArch64 card reader with the shuffled 32-second MP4."""
import argparse
import ctypes as C
import hashlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import rollout
import digit_video


def grids(exe):
    raw=subprocess.check_output([exe,'-v','error','-i',str(ROOT/'docs/dvs-digits.mp4'),'-vf',
        'scale=180:320:flags=neighbor','-fps_mode','passthrough','-pix_fmt','gray',
        '-f','rawvideo','pipe:1'],timeout=40)
    assert len(raw)==57600*960
    scene=C.CDLL(str(ROOT/'build/digits/sim.so'))
    scene.show_card.argtypes=(C.c_void_p,C.c_void_p,*([C.c_int]*5))
    scene.show_card.restype=scene.clear_scene.restype=None
    scene.clear_scene()
    grid=(C.c_uint32*38400)()
    us=0
    for i in range(960):
        scene.show_card(raw[i*57600:(i+1)*57600],grid,180,0,0,0,0)
        if us+60000<=(i+1)*1000000//30:
            us+=60000
            if 5<=i%24<=16:
                yield i//24,bytes(grid)
            C.memset(grid,0,C.sizeof(grid))


def main(exe):
    assert __debug__ and sys.byteorder=='little'
    arm=ROOT/'build/digits/arm.so'
    host=ROOT/'build/digits/host.so'
    with zipfile.ZipFile(io.BytesIO(rollout.package('install')[0])) as z:
        assert arm.read_bytes()==z.read('events.so')
    assert hashlib.sha256(host.read_bytes()).hexdigest()==rollout.LIBS['host.so']
    scenes=list(grids(exe))
    data=b''.join(g for _,g in scenes)
    results=[]
    with tempfile.TemporaryDirectory(dir=ROOT/'build') as folder:
        for cc,lib,run in [('gcc',host,[]),('aarch64-linux-gnu-gcc',arm,
                                    ['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu'])]:
            binary=Path(folder)/cc
            subprocess.run([cc,'-std=c11','-O2','-Wall','-Wextra','-Werror',ROOT/'tests/digits_arm.c',
                            lib,'-o',binary],check=True,timeout=25)
            p=subprocess.run([*run,binary],input=data,capture_output=True,check=True,timeout=60)
            assert not p.stderr
            results.append([list(map(float,line.split())) for line in p.stdout.splitlines()])
    positions=[[] for _ in range(40)]
    for (i,_),a,b in zip(scenes,*results,strict=True):
        assert len(a)==len(b)==6 and all(abs(x-y)<.001 for x,y in zip(a,b,strict=True)),(i,a,b)
        found,x,y,h,digit,key=b
        if found and digit!=-1:
            assert digit==digit_video.SEQUENCE[i][0] and key==0 and 23<=h<=99,(i,b)
            positions[i].append((x,y))
    for points,(digit,(dx,dy)) in zip(positions,digit_video.SEQUENCE,strict=True):
        assert len(points)>=3,(digit,points)
        x,y=points[0]
        assert (points[-1][0]-x)*dx+(points[-1][1]-y)*dy>1.4,(digit,points)
    print('ARM_DIGITS_PASS emulated=1 cards=40 samples='+str(len(scenes)),
          'valid='+str(sum(map(len,positions))),'invalid=3 controls=2',
          'sha256='+hashlib.sha256(data).hexdigest())


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--ffmpeg',default='ffmpeg')
    main(parser.parse_args().ffmpeg)
