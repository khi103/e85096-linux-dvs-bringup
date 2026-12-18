"""Exclusive receive-only 1.8 V FTDI listener. No serial writes or local files."""
import base64
import fcntl
import os
from pathlib import Path
import select
import stat
import subprocess
import sys
import termios
import time
import tty


def need(test,detail):
    if not test:
        raise RuntimeError(detail)


def main():
    need(sys.argv[1:]==['--listen'] and sys.flags.isolated and sys.flags.dont_write_bytecode,
         'use the RX-only launcher')
    path=Path('/dev/ttyUSB0')
    need(stat.S_ISCHR(path.lstat().st_mode),'FTDI char device')
    serial=Path('/sys/class/tty/ttyUSB0/device').resolve(strict=True)
    usb=next(p for p in serial.parents if (p/'idVendor').is_file())
    need((usb/'idVendor').read_text().strip()=='0403' and
         (usb/'idProduct').read_text().strip()=='6001' and
         (serial/'driver').resolve(strict=True).name=='ftdi_sio','FTDI identity')
    busy=subprocess.run(['/usr/bin/fuser',str(path)],timeout=10,capture_output=True)
    need(busy.returncode==1 and not busy.stdout and not busy.stderr,'FTDI in use')
    fd=os.open(path,os.O_RDONLY|os.O_NOCTTY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    old=None
    try:
        fcntl.ioctl(fd,termios.TIOCEXCL)
        old=termios.tcgetattr(fd)
        tty.setraw(fd,termios.TCSANOW)
        attributes=termios.tcgetattr(fd)
        attributes[2]|=termios.CLOCAL|termios.CREAD
        attributes[2]&=~(termios.CSTOPB|termios.PARENB|termios.CSIZE|getattr(termios,'CRTSCTS',0))
        attributes[2]|=termios.CS8
        attributes[4]=attributes[5]=termios.B115200
        termios.tcsetattr(fd,termios.TCSANOW,attributes)
        print('E850_RX_READY',flush=True)
        start=time.monotonic()
        total=0
        while True:
            ready=select.select([fd,0],[],[],.5)[0]
            if fd in ready:
                chunk=os.read(fd,16384)
                total+=len(chunk)
                need(chunk and total<=4000000,'FTDI disconnected or bounds exceeded')
                print(base64.b64encode(chunk).decode('ascii'),flush=True)
            if 0 in ready:
                need(os.read(0,1)==b'Q','listener control EOF')
                break
            # 170 s for physical power, then at most 180 s for service startup.
            need(time.monotonic()-start<375,'FTDI deadline')
    finally:
        if old is not None:
            termios.tcsetattr(fd,termios.TCSANOW,old)
            fcntl.ioctl(fd,termios.TIOCNXCL)
        os.close(fd)
    print('E850_RX_END',total,flush=True)


if __name__=='__main__':
    main()
