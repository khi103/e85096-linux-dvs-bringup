"""Select complete lines from the reviewed J5 bytes without rewriting any byte."""
from collections import Counter
import os
from pathlib import Path
import re
import stat
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from baseline import sha,check_file
from profile_dtb import need

PRIVATE=HERE.parent/'evidence-private'
DEST=PRIVATE/'UART-20261218-1602/UART.txt'
SOURCES=(
    ('run-listen-boot-saybnapi','6e168dde3ed62b14ad8c55dcd8b861dc3adfc2fe81345109eaeb04e3832244b6',220987),
    ('run-listen-boot-b2gaevag','8c14e0da846a526500a88eba83ee9743b4ef6e2e3c414de1c6081873ac01a771',24930))
OUTPUT='b2a76f8b1f9a9476f23afdf4c995b11b0f34bd1ae77130ecf423569edee3262b'
# These readable ASCII fragments contain a torn message or two joined bodies.
# Line numbers belong only to the first file above. Never reuse on new input.
TORN={1090,1110,1115,1119,1128,1137,1495,1508,1534,1560,1586}
STAMP=re.compile(rb'\[ *\d+\.\d{6}\][ I]\[\d+:[^\]]{15}: *\d+\] ?(.*)')


def load():
    chunks=[]
    for folder,pin,size in SOURCES:
        root=PRIVATE/folder
        err=root/'receiver.err'
        need(err.resolve(strict=True)==err and stat.S_ISREG(err.lstat().st_mode)
             and not err.stat().st_size,'receiver error')
        chunks.append(check_file(root/'serial.uart',pin,size))
    return tuple(chunks)


def exclude(line,pre_kernel):
    if not line.endswith(b'\r\n'):
        return 'partial'
    if re.search(rb'[^\x20-\x7e\t]',line[:-2]):
        return 'control'
    if not line.strip():
        return 'blank'
    if not pre_kernel:
        match=STAMP.fullmatch(line[:-2])
        if not match:
            return 'damaged header'
        if not match[1].strip():
            return 'empty message'
    return None


def extract(chunks):
    need(len(chunks)==2,'two J5 recordings required')
    kept=[]
    skipped=Counter()
    for part,(raw,(_,pin,size)) in enumerate(zip(chunks,SOURCES)):
        need(len(raw)==size and sha(raw)==pin,'unexpected UART input')
        count=0
        for i,line in enumerate(raw.splitlines(keepends=True),1):
            why='torn body' if not part and i in TORN else exclude(line,not part and i<39)
            if why:
                skipped[why]+=1
                continue
            kept.append(line)
            count+=1
        need(count==(2269,294)[part],'line count')
    out=b''.join(kept)
    need(sha(out)==OUTPUT and len(out)==240507,'unexpected extraction')
    return out,skipped


def main():
    need(sys.argv[1:] in (['--check'],['--write']),'use --check or --write')
    data,skipped=extract(load())
    if sys.argv[1]=='--write':
        folder=DEST.parent
        need(folder.resolve(strict=True)==folder and folder.stat().st_uid==os.getuid()
             and stat.S_IMODE(folder.stat().st_mode)==0o700,'private destination')
        with DEST.open('xb') as f:
            os.fchmod(f.fileno(),0o600)
            need(f.write(data)==len(data),'short write')
    need(check_file(DEST,OUTPUT,len(data))==data,'J5 text mismatch')
    print('J5_ONLY_OK',len(data),len(data.splitlines()),dict(skipped),OUTPUT)


if __name__=='__main__':
    main()
