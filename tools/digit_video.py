"""Render a dark, silent portrait loop from the geometric seven-segment target."""
import argparse
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phone_cards import DOC,blocks

W,H,FPS=720,1280,30
MOVE,GAP=18,6
VECTORS=((1,0),(0,1),(-1,0),(0,-1))
SEQUENCE=tuple((n,VECTORS[(n+turn)%4]) for turn in range(4) for n in range(10))


def frame(n,dx,dy,i,move=MOVE):
    if not 0<=i<move:
        return bytes(W*H)
    # Leave a black margin on every side. All four anchors always travel together.
    t=2*i/(move-1)-1
    cx=W//2+round(t*dx*126)
    cy=H//2+round(t*dy*174)
    data=bytearray(W*H)
    for x,y,w,val in blocks(n):
        left,top=cx+(x-50)*4-w*2,cy+(y-80)*4-w*2
        assert left>0 and top>0 and left+4*w<W and top+4*w<H
        row=bytes([244*val])*(4*w)
        for y1 in range(top,top+4*w):
            off=y1*W+left
            data[off:off+len(row)]=row
    return data


def render(exe,slow):
    move,gap=(42,12) if slow else (MOVE,GAP)
    name='dvs-digits-slow' if slow else 'dvs-digits'
    cmd=[exe,'-hide_banner','-loglevel','error','-nostdin','-n']
    mp4=DOC/(name+'.mp4')
    gif=DOC/(name+'.gif')
    assert len(set(SEQUENCE))==40 and not gif.exists() and not mp4.exists()
    with subprocess.Popen(cmd+['-f','rawvideo','-pixel_format','gray','-video_size',f'{W}x{H}',
            '-framerate',str(FPS),'-i','pipe:0','-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','4',
            '-preset','veryfast','-crf','13','-profile:v','main','-movflags','+faststart',str(mp4)],
            stdin=subprocess.PIPE) as process:
        for n,(dx,dy) in SEQUENCE:
            for i in range(move+gap):
                process.stdin.write(frame(n,dx,dy,i,move))
        process.stdin.close()
        if process.wait(timeout=20):
            raise RuntimeError('MP4 generation')
    # Threshold after reducing size, so the loop contains only two colors.
    filters=('fps=15,scale=360:640:flags=neighbor,format=gray,lut=y=if(gt(val\\,127)\\,244\\,0),'
             'split[a][b];[a]palettegen=max_colors=4:reserve_transparent=1[p];'
             '[b][p]paletteuse=dither=none')
    subprocess.run(cmd+['-i',str(mp4),'-filter_complex',filters,'-loop','0',str(gif)],
                   check=True,timeout=100)
    print('DVS_TARGET_VIDEO',len(SEQUENCE),'steps',len(SEQUENCE)*(move+gap)/FPS,'seconds',
          mp4.stat().st_size,gif.stat().st_size)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--ffmpeg',default='ffmpeg')
    parser.add_argument('--slow',action='store_true')
    args=parser.parse_args()
    render(args.ffmpeg,args.slow)
