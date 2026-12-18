"""Assemble a new private E850 DVS installation, without opening any board connection."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
import release_image as image
from release_image import assembly,need,release_app

NAMES=frozenset('''Connect-PC.ps1 Open-E850.ps1 build.json dvs-abi.json e2fsck.log
e850-dvs-readback.py e850-dvs.ext4 e850-dvs.simg e850-prepare-readback.py
installed-files.json module-build.json u-boot-boot.txt u-boot-verify.txt'''.split())
RAW='e850-dvs.ext4'
SPARSE='e850-dvs.simg'
SECRET='first-login.txt'


def digest(path):
    need(path.resolve(strict=True)==path and stat.S_ISREG(path.lstat().st_mode),'input '+path.name)
    with path.open('rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()


def catalog(path):
    seen={}
    for line in path.read_text('ascii').splitlines():
        match=re.fullmatch(r'([a-f0-9]{64})  ([A-Za-z0-9_./+-]+)',line)
        need(match and match[2] not in seen and all(i not in ('','.','..') for i in match[2].split('/')),
             'checksum line')
        seen[match[2]]=match[1]
    return seen


def inventory(folder):
    folder=image.private(folder)
    sums=folder/'SHA256SUMS'
    seal=digest(sums)
    pins=catalog(sums)
    names={p.name for p in folder.iterdir()}
    need(set(pins)==NAMES and names in (NAMES|{'SHA256SUMS'},NAMES|{'SHA256SUMS',SECRET}),
         'complete image inventory')
    if SECRET in names:
        f=folder/SECRET
        need(f.resolve(strict=True)==f and stat.S_ISREG(f.lstat().st_mode) and
             stat.S_IMODE(f.stat().st_mode)==0o600 and f.stat().st_nlink==1,'login file privacy')
    pins['SHA256SUMS']=seal
    for name in pins:
        file=folder/name
        info=file.lstat()
        need(file.resolve(strict=True)==file and stat.S_ISREG(info.st_mode) and info.st_nlink==1 and
             info.st_uid==os.getuid() and not info.st_mode & 0o077,'private file '+name)
        if name not in (RAW,SPARSE):
            need(info.st_size<2<<20 and digest(file)==pins[name],'image metadata '+name)
    meta=json.loads((folder/'build.json').read_bytes())
    need(meta['image_bytes']==(folder/RAW).stat().st_size==3*1024**3 and
         0<(folder/SPARSE).stat().st_size<3*1024**3 and not meta['target_written'] and
         not meta['target_boot_tested'] and meta['module_count']==77 and meta['dvs_module_count']==3 and
         meta['profile']=='S5KRC1S' and meta['private_mali'] is True and
         meta['platform_commit']==image.PLATFORM and meta['application_input']==release_app.expected()['install'][0],
         'unknown installation profile')
    abi=json.loads((folder/'dvs-abi.json').read_bytes())
    need({k:v['imports'] for k,v in abi.items()}==dict(e850_dvs_ports=25,fimc_is=306,is_cis_s5krc1s=20),
         'DVS ABI')
    entries=json.loads((folder/'installed-files.json').read_bytes())
    need(entries['opt/e850-dvs/manifest.json']==['file',0o600,meta['dvs_manifest']] and
         entries['var/lib/e850-dvs']==['dir',0o700,''] and
         'var/lib/e850-dvs/selection.json' not in entries and image.CONTROL in entries and
         'etc/systemd/system/multi-user.target.wants/e850-dvs.service' not in entries and
         not any(k.startswith(('etc/wpa_supplicant/wpa_supplicant-wlan0.conf',
                               'etc/ssh/ssh_host_','opt/e850-remote/access-pair')) for k in entries),
         'factory state')
    return folder,pins


def entry(name):
    info=zipfile.ZipInfo(name,date_time=(2026,12,18,0,0,0))
    info.create_system=3
    info.external_attr=(stat.S_IFREG|0o600)<<16
    info.compress_type=zipfile.ZIP_DEFLATED
    return info


def finish(path,pins):
    with zipfile.ZipFile(path) as arc:
        need(len(arc.infolist())==len(pins) and set(arc.namelist())==set(pins),'unexpected ZIP inventory')
        for item in arc.infolist():
            need(item.external_attr>>16==stat.S_IFREG|0o600 and not item.is_dir() and
                 Path(item.filename).name!=SECRET,'unexpected ZIP entry')
            with arc.open(item) as src:
                need(hashlib.file_digest(src,'sha256').hexdigest()==pins[item.filename],
                     'ZIP readback '+item.filename)
    pin=digest(path)
    result=path.with_suffix('')
    need(not os.path.lexists(result),'existing ZIP')
    path.rename(result)
    assembly.save(result.with_suffix('.zip.sha256'),(pin+'  '+result.name+'\n').encode('ascii'))
    print('ZIP_READBACK_OK',result,'BYTES',result.stat().st_size,'FILES',len(pins),'SHA256',pin,flush=True)
    return result


def pack(folder):
    folder,pins=inventory(folder)
    out=assembly.private_build('private-installer')
    partial=out/'E850-DVS-private.zip.partial'
    files={'e850-dvs/'+n:folder/n for n in pins}
    expected={'e850-dvs/'+n:p for n,p in pins.items()}
    for name in ('IMAGE_KO.md','INSTALL_KO.md'):
        path=ROOT/'docs'/name
        files['docs/'+name]=path
        expected['docs/'+name]=digest(path)
    with zipfile.ZipFile(partial,'x',allowZip64=True) as arc:
        for name,path in sorted(files.items()):
            info=entry(name)
            info.file_size=path.stat().st_size
            if path.name in (RAW,SPARSE):
                # Streaming ZipInfo in the pinned Python 3.12 has no public
                # per-member compression level. Keep RAM bounded and use fast
                # deflate for the two multi-gigabyte inputs.
                info._compresslevel=1
                print('PACKING_VERIFIED_IMAGE',path.name,info.file_size,flush=True)
            with path.open('rb') as src,arc.open(info,'w') as dst:
                h=hashlib.sha256()
                while data:=src.read(1<<20):
                    h.update(data)
                    need(dst.write(data)==len(data),'short ZIP write')
                need(h.hexdigest()==expected[name],'changed image '+name)
    print('VERIFYING_PRIVATE_ZIP',len(files),flush=True)
    result=finish(partial,expected)
    print('PRIVATE_ONLY',result,'LOGIN_FILE_EXCLUDED',flush=True)
    return result


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--pack',type=Path,help='package an existing verified private image folder')
    for arg in ('ov','assets','driver','kernel','mali'):
        cli.add_argument('--'+arg,type=Path)
    args=cli.parse_args()
    inputs=(args.ov,args.assets,args.driver,args.kernel,args.mali)
    if args.pack:
        need(not any(inputs),'use --pack alone')
        pack(args.pack)
        return
    need(all(inputs),'--ov --assets --driver --kernel --mali are required')
    app=assembly.private_build('delivery')
    release_app.build(args.ov,args.driver,app)
    args.install=app/'install.zip'
    folder=image.build(args)
    pack(folder)
    print('KEEP_LOGIN_PRIVATE',folder/SECRET,flush=True)


if __name__=='__main__':
    main()
