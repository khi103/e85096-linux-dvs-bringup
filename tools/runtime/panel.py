"""Fixed-size, non-root viewer for the E850 Xfce session."""
from contextlib import contextmanager
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import pwd
import select
import socket
import stat
import struct
import subprocess
import sys
import time
import zlib

HERE=Path(__file__).resolve().parent
if __name__=='__main__':
    sys.path.insert(0,str(HERE))
from device_health import need
from gpu import receive as read_exact


def receive(sock,size):
    return read_exact(sock,size,'X11 panel')

WIDTH,HEIGHT=766,500
X,Y=15,63
W,H=480,360
N=W*H*3
BG='#0f1f30'
INK='#edf6ff'
DIM='#abc2d5'
CYAN='#25e9de'
ORANGE='#f98d5a'
GOLD='#ffd078'
LINE='#2b4256'
PURPLE='#beaeff'
PAPER='#091522'
DESKTOP=Path('/run/e850-desktop-e850/workspace/Desktop')
ENDPOINT=b'\0e850-dvs-control-v1'
ICON=b"""[Desktop Entry]
Type=Application
Name=DVS
Comment=Start or stop the DVS monitor
Icon=camera-video
Exec=/usr/bin/python3 -IB /opt/e850-dvs/panel.py --toggle
Terminal=false
StartupNotify=false
"""


def launcher(create=False):
    uid=os.geteuid()
    need(uid==1000,'desktop user')
    for path in (DESKTOP.parent.parent,DESKTOP.parent,DESKTOP):
        st=path.lstat()
        need(path.resolve(strict=True)==path and stat.S_ISDIR(st.st_mode) and
             st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'desktop directory')
    path=DESKTOP/'DVS.desktop'
    if create and not os.path.lexists(path):
        with path.open('xb') as f:
            need(f.write(ICON)==len(ICON),'desktop write')
            f.flush()
            os.fchmod(f.fileno(),0o700)
    st=path.lstat()
    if (create and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==uid and
            stat.S_IMODE(st.st_mode)==0o700 and st.st_size==len(ICON)+7 and
            path.read_bytes()==ICON.replace(b'Name=DVS\n',b'Name=DVS On-Off\n')):
        tmp=path.with_name('.DVS-'+os.urandom(8).hex())
        with tmp.open('xb') as f:
            need(f.write(ICON)==len(ICON),'desktop update')
            f.flush()
            os.fchmod(f.fileno(),0o700)
        os.replace(tmp,path)
        st=path.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==uid and
         stat.S_IMODE(st.st_mode)==0o700 and st.st_size==len(ICON) and
         path.read_bytes()==ICON,'existing launcher preserved')


def install():
    account=pwd.getpwnam('e850')
    need(account.pw_uid==1000,'desktop identity')
    subprocess.run(['/usr/bin/python3','-IB',str(HERE/'panel.py'),'--install'],
                   cwd=DESKTOP.parent.parent,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},
                   user=1000,group=account.pw_gid,extra_groups=(),check=True,timeout=6,
                   stdin=subprocess.DEVNULL)


def control(command):
    launcher()
    need(command in ('toggle','on','off','status','counters'),'control action')
    with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as client:
        client.settimeout(3)
        client.connect(ENDPOINT)
        need(struct.unpack('3i',client.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]==0,
             'control peer')
        client.sendall(command.encode())
        limit=2048 if command=='counters' else 128
        response=client.recv(limit).decode('ascii')
        need(response and len(response)<limit,'control response')
        return response


def toggle():
    try:
        answer=control('toggle')
        if answer in ('STARTING','STOPPING','BUSY'):
            return
        if answer=='COOLING':
            from tkinter import Tk,messagebox
            root=Tk()
            root.withdraw()
            messagebox.showinfo('DVS','Cooling down. Wait for the board to cool, then click DVS again.',parent=root)
            root.destroy()
            return
    except (OSError,RuntimeError):
        answer='The DVS controller is unavailable.'
        try:
            state=subprocess.run(['/usr/bin/systemctl','is-failed','e850-dvs.service'],
                                 capture_output=True,timeout=2)
            if state.returncode==0 and state.stdout.strip()==b'failed':
                answer='The DVS service stopped after an error.\nStart is blocked until the error is reviewed.'
        except (OSError,subprocess.TimeoutExpired):
            pass
    from tkinter import Tk,messagebox
    root=Tk()
    root.withdraw()
    messagebox.showwarning('DVS',answer+'\nKeep the cables connected for diagnosis.',parent=root)
    root.destroy()


def focus(rgb):
    # Both polarities have green > 21. Show edges without assigning a brightness sign.
    gray=rgb[1::3].translate(bytes(22)+bytes([245])*234)
    out=bytearray(N)
    out[::3]=out[1::3]=out[2::3]=gray
    return out


MODE={'REPLAY':('REPLAY',GOLD),'STANDBY':('STANDBY',GOLD),'READY':('READY',CYAN),
      'CHECK':('CHECKING',PURPLE),'LIVE':('LIVE',CYAN),'STOP':('STOPPED',ORANGE)}
LABELS={'walk':'Walk','sit_down':'Sit down','stand_up':'Stand up','bend':'Bend',
        'lie_down':'Lie down','fast_down':'Fast down','wave':'Wave','other':'Other',
        'tracking':'Tracking','quiet':'Quiet','multiple':'Multiple','uncertain':'Uncertain'}


class Image(C.Structure):
    _fields_=[(k,C.c_int) for k in ('width','height','offset','format')]+[('data',C.c_void_p)]+[
              (k,C.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[
              (k,C.c_ulong) for k in ('red','green','blue')]


def pixels(canvas,x,y,w,h,*,own=False):
    # Sample the displayed X11 rectangle, never the rest of the user's desktop.
    lib=C.CDLL('libX11.so.6')
    ptr=C.c_void_p
    ul=C.c_ulong
    lib.XOpenDisplay.argtypes=[C.c_char_p]
    lib.XOpenDisplay.restype=ptr
    lib.XDefaultRootWindow.argtypes=[ptr]
    lib.XDefaultRootWindow.restype=ul
    lib.XGetImage.argtypes=[ptr,ul,C.c_int,C.c_int,C.c_uint,C.c_uint,ul,C.c_int]
    lib.XGetImage.restype=C.POINTER(Image)
    lib.XDestroyImage.argtypes=[C.POINTER(Image)]
    lib.XCloseDisplay.argtypes=[ptr]
    canvas.update_idletasks()
    canvas.winfo_pointerxy()
    left,top=canvas.winfo_rootx()+x,canvas.winfo_rooty()+y
    need(0<=left<=800-w and 0<=top<=600-h,'panel outside display')
    display=lib.XOpenDisplay(None)
    need(display,'XOpenDisplay')
    try:
        target=canvas.winfo_id() if own else lib.XDefaultRootWindow(display)
        image=lib.XGetImage(display,target,x if own else left,y if own else top,w,h,ul(-1),2)
        need(image,'XGetImage')
        try:
            m=image.contents
            need((m.width,m.height,m.order,m.depth,m.stride,m.bpp,m.red,m.green,m.blue)==
                 (w,h,0,24,w*4,32,0xff0000,0xff00,0xff),'X11 pixel layout')
            raw=C.string_at(m.data,4*w*h)
            result=bytearray(3*w*h)
            for i in range(3):
                result[i::3]=raw[2-i::4]
            return bytes(result)
        finally:
            lib.XDestroyImage(image)
    finally:
        lib.XCloseDisplay(display)


def png(rgb,w,h):
    def chunk(tag,data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
    need(len(rgb)==3*w*h,'PNG length')
    rows=b''.join(b'\0'+rgb[i:i+3*w] for i in range(0,len(rgb),3*w))
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))
            +chunk(b'IDAT',zlib.compress(rows,2))+chunk(b'IEND',b''))


def clean(text):
    return ' '.join(text.split())[:62]


def number(count):
    if count>=1000000:
        return f'{count/1000000:.2f} M'
    if count>=1000:
        return f'{count/1000:.1f} k'
    return str(count)


def check_geometry(canvas):
    # VNC may negotiate a different root size when reconnecting. Only the
    # fixed-size application canvas and its containment affect our drawing.
    w,h=canvas.winfo_width(),canvas.winfo_height()
    left,top=canvas.winfo_rootx(),canvas.winfo_rooty()
    sw,sh=canvas.winfo_screenwidth(),canvas.winfo_screenheight()
    need(canvas.winfo_ismapped() and (w,h)==(WIDTH,HEIGHT) and
         0<=left<=sw-w and 0<=top<=sh-h,
         f'E850 X11 geometry {w}x{h}+{left}+{top} on {sw}x{sh}')


class View:
    def __init__(self,tk,sock):
        self.sock=sock
        self.window=tk.Tk()
        self.window.title('E850-96    /    DVS monitor')
        self.window.geometry(f'{WIDTH}x{HEIGHT}+14+43')
        self.window.resizable(False,False)
        self.window.configure(bg=BG)
        self.window.protocol('WM_DELETE_WINDOW',self.stop)
        self.window.bind('<Escape>',self.stop)
        self.canvas=tk.Canvas(self.window,bg=BG,width=WIDTH,height=HEIGHT,
                              highlightthickness=0,borderwidth=0)
        self.canvas.pack()
        self.picture=tk.PhotoImage(width=W,height=H)
        self.magnified=tk.PhotoImage(width=W,height=H)
        self.image=self.canvas.create_image(X,Y,anchor='nw',image=self.picture)
        self.choice=1
        self.live=False
        self.buttons={}
        self.items={}
        self.ended=False
        self.fatal=None
        self.count=0
        self.layout()
        self.window.report_callback_exception=self.failed
        self.window.update_idletasks()
        self.window.update()
        check_geometry(self.canvas)
        self.window.lift()

    def failed(self,typ,value,tb):
        self.fatal=value
        self.window.quit()

    def label(self,key,x,y,text='',color=INK,size=13,weight='normal',anchor='w'):
        item=self.canvas.create_text(x,y,text=text,fill=color,anchor=anchor,
                                     font=('DejaVu Sans',-size,weight))
        if key:
            self.items[key]=item
        return item

    def update(self,key,text,color=None):
        item=self.items[key]
        self.canvas.itemconfigure(item,text=text)
        if color:
            self.canvas.itemconfigure(item,fill=color)

    def line(self,x1,y1,x2,y2):
        self.canvas.create_line(x1,y1,x2,y2,fill=LINE)

    def bar(self,key,x,y,w,color):
        self.canvas.create_rectangle(x,y,x+w,y+5,fill=LINE,width=0)
        item=self.canvas.create_rectangle(x,y,x+1,y+5,fill=color,width=0)
        self.items[key]=(item,x,y,w)

    def level(self,key,val):
        item,x,y,w=self.items[key]
        self.canvas.coords(item,x,y,x+w*min(100,max(0,val))/100,y+5)

    def layout(self):
        c=self.canvas
        self.zoom=False
        self.digits=True
        self.label('',15,25,'DVS',CYAN,23,'bold')
        self.label('',77,26,'E850-96',INK,17,'bold')
        self.label('direction',211,27,'',DIM,13,'bold')
        self.zones=[]
        for i in range(9):
            x,y=174+10*(i%3),13+10*(i//3)
            self.zones.append(c.create_rectangle(x,y,x+7,y+7,outline='',fill=LINE))
        self.label('mode',484,26,'',GOLD,15,'bold','e')
        self.label('time',520,26,'',DIM,13)
        c.create_rectangle(679,10,750,42,fill=LINE,outline='#49667b',tags='stop')
        c.addtag_withtag('stop',self.label('stop',715,26,'Stop',INK,13,'bold','center'))
        c.tag_bind('stop','<Button-1>',self.stop)
        self.line(15,51,751,51)
        self.line(509,63,509,483)
        c.create_rectangle(X-1,Y-1,X+W,Y+H,outline=LINE)
        self.label('',15,442,'ON',CYAN,12,'bold')
        self.label('on',44,442)
        self.label('',154,442,'OFF',ORANGE,12,'bold')
        self.label('off',191,442)
        self.label('kept',493,442,'',DIM,12,'normal','e')
        self.label('hint',15,473,'',GOLD,13,'bold')
        for i,(key,name) in enumerate(((1,'1   Clean'),(0,'2   Raw'),(2,'3   Focus'))):
            x=15+i*114
            tag='choice'+str(key)
            rect=c.create_rectangle(x,457,x+106,489,outline=LINE,fill=LINE,tags=(tag,'controls'))
            label=self.label('',x+53,473,name,INK,12,'bold','center')
            c.addtag_withtag(tag,label)
            c.addtag_withtag('controls',label)
            self.buttons[key]=(rect,label)
            callback=lambda event,k=key:self.choose(k)
            c.tag_bind(tag,'<Button-1>',callback)
            self.window.bind(str(i+1),callback)
        self.label('span',491,473,'',DIM,12,'normal','e')
        c.tag_bind(self.items['span'],'<Button-1>',self.toggle_zoom)
        self.window.bind('z',self.toggle_zoom)
        c.itemconfigure('controls',state='hidden')
        self.label('task',524,74,'MOTION CANDIDATE',DIM,11,'bold')
        self.label('toggle',750,74,'',CYAN,11,'bold','e')
        c.tag_bind(self.items['toggle'],'<Button-1>',self.toggle_task)
        self.window.bind('m',self.toggle_task)
        self.label('action',524,101,'',INK,22,'bold')
        self.label('method',524,125,'Synthetic training  /  60 ms',PURPLE,12)
        self.line(524,143,751,143)
        self.label('',524,161,'CPU    /    8 CORES',DIM,11,'bold')
        for i in range(8):
            x=524+117*(i//4)
            y=185+(i%4)*23
            self.label('',x,y,str(i),DIM,11,'bold')
            self.bar('b'+str(i),x+15,y-2,50,CYAN)
            self.label('c'+str(i),x+106,y,'',INK,11,'normal','e')
        self.label('cpu',524,278,'',INK,12)
        self.label('thermal',524,297,'',DIM,12)
        self.line(524,314,751,314)
        self.label('',524,333,'MALI-G52    /    OPENCL',DIM,11,'bold')
        self.label('gpu',524,356,'',INK,14,'bold')
        self.bar('g',524,372,226,PURPLE)
        self.label('jobs',524,395,'',DIM,12)
        self.label('kernel',524,414,'',DIM,12)
        self.line(524,431,751,431)
        self.label('rate',524,450,'',INK,12,'bold')
        self.label('link',524,474,'',DIM,12)
        self.window.bind('<Control-q>',self.stop)

    def choose(self,key):
        if key==2 and self.live and not self.ended:
            self.zoom=False
            self.tabs()
        if self.live and not self.ended and key!=self.choice:
            self.choice=key
            self.sock.sendall(str(key).encode())
            self.tabs()

    def toggle_zoom(self,*_):
        if self.live and self.choice==2 and not self.ended:
            self.zoom=not self.zoom
            self.tabs()

    def toggle_task(self,*_):
        if self.live and not self.ended:
            self.digits=not self.digits

    def tabs(self):
        for key,(rect,label) in self.buttons.items():
            self.canvas.itemconfigure(rect,fill=CYAN if key==self.choice else LINE)
            self.canvas.itemconfigure(label,fill=BG if key==self.choice else INK)
        self.update('span',('30 ms   /   all','6 ms   /   edges',
                    '2×    Z  /  Full' if self.zoom else '3 ms    Z  /  2×')[self.choice],
                    CYAN if self.choice==2 else DIM)

    def stop(self,*_):
        if not self.ended:
            self.ended=True
            self.update('stop','Ending')
            self.sock.sendall(b'X')

    def draw(self,d,rgb):
        status,color=MODE[d['mode']]
        live=d['mode']=='LIVE'
        if live!=self.live:
            self.live=live
            self.canvas.itemconfigure('controls',state='normal' if live else 'hidden')
            self.canvas.itemconfigure(self.items['hint'],state='hidden' if live else 'normal')
            if live:
                self.tabs()
            else:
                self.update('span','')
        self.update('mode',status,color)
        for i,cell in enumerate(self.zones):
            self.canvas.itemconfigure(cell,fill=GOLD if live and i==d.get('zone') else LINE)
        digits=live and self.digits and 'card' in d
        card=d.get('card') or d.get('last_card')
        direction=(card.get('move') or 'waiting') if digits and card else d.get('direction','none')
        title={'none':'No track','waiting':'Tracking','unclear':'Unclear'}.get(direction,direction.title())
        self.update('direction','Move   '+title if live else 'S5KRC1S',
                    GOLD if live and direction in ('left','right','up','down') else DIM)
        self.update('time',time.strftime('%H:%M:%S'))
        self.update('hint',clean(d['hint']),color)
        self.update('link',d['link'])
        self.update('rate',f"{d['buffers_s']:.1f} buf/s     {d['fps']:.1f} view/s")
        self.update('on',number(d['on'])+' /s')
        self.update('off',number(d['off'])+' /s')
        bias=d.get('polarity','low')
        label={'on':'ON+','off':'OFF+','mixed':'Mix','low':'Low'}[bias]
        signal=f"{label}   ON {d['on_percent']}%   ·   " if live and 'on_percent' in d else ''
        self.update('kept',signal+f"{d['kept']}% kept",
                    CYAN if bias=='on' else ORANGE if bias=='off' else DIM)
        self.update('task','DIGIT   /   DIRECTION' if digits else 'MOTION CANDIDATE')
        self.update('toggle',('M  Motion' if digits else 'M  Digits') if live else '')
        if digits:
            n=card['number'] if card else None
            name=card['move'] if card else None
            arrow={'left':'←  Left','right':'→  Right','up':'↑  Up','down':'↓  Down'}
            text=(str(n) if n is not None else '—')+'     '+arrow.get(name,'—')
            self.update('action',text if card else 'Find card',CYAN if d.get('card') else DIM)
            hint=('Last reading' if 'last_card' in d else 'Seven segments   /   60 ms' if n is not None
                  else 'Reading strokes' if card else 'Show all four corners')
            self.update('method',hint,PURPLE)
        else:
            self.update('action',LABELS.get(d['label'],'—'),INK)
            previous=d.get('previous')
            self.update('method','Synthetic  /  Last '+LABELS[previous] if previous and
                        previous!=d['label'] else 'Synthetic training  /  60 ms')
        hw=d['hw']
        for i,v in enumerate(hw['load']):
            self.level('b'+str(i),v or 0)
            self.update('c'+str(i),'—' if v is None else f'{v}%')
        a,b=hw['khz']
        self.update('cpu',f'{a/1e6:.2f}  /  {b/1e6:.2f} GHz')
        t=hw['temps']
        thermal=[round(t[k]/1000) for k in ('LITTLE0','LITTLE1','G3D')]
        self.update('thermal','CPU %d / %d     GPU %d °C'%tuple(thermal),
                    GOLD if max(thermal)>=70 else DIM)
        self.level('g',hw['gpu'] or 0)
        g=d['renderer']
        load='—' if hw['gpu'] is None else str(hw['gpu'])+'%'
        self.update('gpu',f"Active {load}   {hw['gpu_khz']/1000:.0f} MHz")
        self.update('jobs',f"{g['backend']}    /    {g['gpu']:,} GPU jobs")
        self.update('kernel',f"Kernel {g['kernel_us']*.001:.2f}   Total {g['gpu_us']*.001:.2f} ms")
        mono=live and self.choice==2
        zoom=mono and self.zoom
        self.picture.configure(data=b'P6\n480 360\n255\n'+(focus(rgb) if mono else rgb),format='PPM')
        if zoom:
            self.picture.tk.call(str(self.magnified),'copy',str(self.picture),
                                 '-from',120,90,360,270,'-zoom',2,2)
        self.canvas.itemconfigure(self.image,image=self.magnified if zoom else self.picture)
        self.canvas.delete('marker')
        if digits and d.get('card') and not zoom:
            x,y,h=card['position']
            self.outline((x-.42*h,y-.61*h,x+.42*h,y+.61*h))
        if d['mode'] in ('STANDBY','READY'):
            ready=d['mode']=='READY'
            self.canvas.create_text(255,188,text='Ready for shutdown' if ready else 'Checking the board',
                                    font=('DejaVu Sans',-22,'bold'),fill=CYAN if ready else INK,tags='marker')
            self.canvas.create_text(255,228,text='Sensor power is off   /   No I²C transfers',
                                    font=('DejaVu Sans',-14),fill=INK,tags='marker')
            self.canvas.create_text(255,266,text='Disconnect all power before changing the sensor',
                                    font=('DejaVu Sans',-13),fill=GOLD,tags='marker')
            self.update('stop','Close')
        elif d['mode']=='STOP':
            self.canvas.create_text(255,230,text='Capture stopped',font=('DejaVu Sans',-21,'bold'),
                                    fill=ORANGE,tags='marker')
            self.update('stop','Close')

    def outline(self,box):
        if box:
            l,t,r,b=box
            x0,x1=max(X,X+3*l),min(X+W-1,X+3*r)
            y0,y1=max(Y,Y+3*t),min(Y+H-1,Y+3*b)
            for x,u in ((x0,1),(x1,-1)):
                for y,v in ((y0,1),(y1,-1)):
                    self.canvas.create_line(x+9*u,y,x,y,x,y+9*v,fill=GOLD,width=2,tags='marker')

    def step(self):
        if not select.select([self.sock],[],[],0)[0]:
            self.window.after(4,self.step)
            return
        op=receive(self.sock,1)
        if op==b'Q':
            self.window.quit()
            return
        need(op==b'P','panel opcode')
        size,=struct.unpack('<I',receive(self.sock,4))
        need(4<=size<=4096,'panel message')
        d=json.loads(receive(self.sock,size))
        rgb=receive(self.sock,N)
        self.draw(d,rgb)
        self.count+=1
        need(d['sequence']==self.count,'panel frame order')
        proof=bytes(32)
        shot=b''
        if d['verify']:
            need(d['mode']=='REPLAY','only synthetic X11 evidence')
            actual=pixels(self.canvas,X,Y,W,H)
            need(actual==rgb,'X11 preview mismatch')
            proof=hashlib.sha256(actual).digest()
        if not self.live or (self.choice!=2 and not (self.digits and 'card' in d)):
            self.outline(d['box'])
        self.canvas.update_idletasks()
        if d['snapshot']:
            need(d['verify'],'unchecked snapshot')
            shot=png(pixels(self.canvas,0,0,WIDTH,HEIGHT,own=True),WIDTH,HEIGHT)
        self.sock.sendall(b'A'+struct.pack('<I32sI',self.count,proof,len(shot))+shot)
        self.window.after(3,self.step)

    def run(self):
        self.sock.sendall(b'READY')
        self.window.after(12,self.step)
        self.window.mainloop()
        self.window.destroy()
        if self.fatal:
            raise self.fatal
        self.sock.sendall(b'DONE')


class Link:
    def __init__(self,sock,output):
        self.sock=sock
        self.output=output
        self.sequence=0
        self.proofs=set()
        self.stopped=False
        self.mode=1
        self.saved=None
        need(receive(sock,5)==b'READY','panel handshake')

    def next(self):
        op=receive(self.sock,1)
        while op in (b'X',b'0',b'1',b'2'):
            if op==b'X':
                self.stopped=True
            else:
                self.mode=int(op)
            op=receive(self.sock,1)
        return op

    def show(self,d,rgb,verify=False,snapshot=False):
        need(len(rgb)==N and (not snapshot or (verify and not self.saved)),'panel image')
        self.sequence+=1
        meta=dict(d,sequence=self.sequence,verify=verify,snapshot=snapshot)
        data=json.dumps(meta,separators=(',',':'),allow_nan=False).encode()
        need(len(data)<=4096,'panel message length')
        self.sock.sendall(b'P'+struct.pack('<I',len(data))+data+rgb)
        need(self.next()==b'A','panel reply')
        seq,proof,size=struct.unpack('<I32sI',receive(self.sock,40))
        need(seq==self.sequence and bool(size)==snapshot and size<=1200000,'panel acknowledgement')
        if verify:
            need(proof==hashlib.sha256(rgb).digest(),'panel digest')
            self.proofs.add(proof.hex())
        if snapshot:
            raw=receive(self.sock,size)
            need(raw.startswith(b'\x89PNG\r\n\x1a\n'),'panel snapshot type')
            with (self.output/'simulated.png').open('xb') as f:
                need(f.write(raw)==len(raw),'panel snapshot write')
            self.saved=hashlib.sha256(raw).hexdigest()

    def close(self):
        self.sock.sendall(b'Q')
        need(self.next()==b'D' and receive(self.sock,3)==b'ONE','panel close')


@contextmanager
def window(output):
    account=pwd.getpwnam('e850')
    runtime=Path('/run/e850-desktop-e850')
    need(account.pw_uid==1000 and runtime.resolve(strict=True)==runtime
         and runtime.stat().st_uid==1000 and (runtime/'Xauthority').is_file(),'desktop session')
    env=dict(PATH='/usr/bin:/bin',HOME=str(runtime/'workspace'),LANG='C.UTF-8',
             DISPLAY=':90',XAUTHORITY=str(runtime/'Xauthority'),XDG_RUNTIME_DIR=str(runtime),
             LIBGL_ALWAYS_SOFTWARE='1')
    a,b=socket.socketpair()
    with a,b:
        a.settimeout(10)
        cmd=['/usr/bin/python3','-IB',str(HERE/'panel.py'),'--viewer',str(b.fileno())]
        proc=subprocess.Popen(cmd,cwd=runtime,env=env,user=account.pw_uid,group=account.pw_gid,
                              extra_groups=(),pass_fds=(b.fileno(),),stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL)
        b.close()
        try:
            link=Link(a,output)
            a.settimeout(4)
            yield link
            link.close()
            need(proc.wait(timeout=5)==0,'viewer exit')
        finally:
            a.close()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.terminate()
                proc.wait(timeout=5)
                raise


if __name__=='__main__':
    need(os.geteuid()==1000 and sys.flags.isolated,'desktop identity')
    if sys.argv[1:]==['--install']:
        launcher(True)
        sys.exit(0)
    if sys.argv[1:]==['--toggle']:
        toggle()
        sys.exit(0)
    if len(sys.argv)==2 and sys.argv[1] in ('--on','--off','--status'):
        print(control(sys.argv[1][2:]))
        sys.exit(0)
    need(os.geteuid()==1000 and sys.flags.isolated and len(sys.argv)==3 and
         sys.argv[1]=='--viewer','panel environment')
    import tkinter as tk
    with socket.socket(fileno=int(sys.argv[2])) as sock:
        need(sock.family==socket.AF_UNIX and struct.unpack('3i',sock.getsockopt(
             socket.SOL_SOCKET,socket.SO_PEERCRED,12))[:2]==(os.getppid(),0),'panel peer')
        sock.settimeout(5)
        View(tk,sock).run()
