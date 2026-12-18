"""Recover the E850 DVS transfer image and review files from one known rootfs. Host only."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import release_image as image
from release_image import assembly,baseline,encoded,need

LAB_IMAGE='247e564c9e71328f6a40a02c62cd754d659d1bb8d2fce896d703a03c193e815f'
RELEASE_IMAGE='ae64644970eaca0f69aba8aebc868f365e1ca6b5b15a321c73a18a74fff71ff6'
SIZE=3*1024**3
PC={
    'release/ov5647/Connect-PC.ps1':'74b798df2097f17d9a45d7c6b5476b311842439d5339d7b7eb7244580b559fdb',
    'tools/desktop/Open-E850.ps1':'5bbf2897a9e4420625ffacde8d850c9e5fd141ed175be22af3cdf8849ac26d10',
}
BOOT=('boot/Image-r3','boot/e850-r3-tmu-trial/ov5647.dtb','boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz')


def check_input(path,pin):
    need(pin is None or re.fullmatch('[a-f0-9]{64}',pin),'expected SHA-256')
    path=Path(os.path.abspath(path))
    info=path.lstat()
    need(path.resolve(strict=True)==path and stat.S_ISREG(info.st_mode) and info.st_size==SIZE,
         'expected an unredirected 3 GiB file')
    return path


def read_only(raw,tree,key):
    target=tree/key
    target.parent.mkdir(exist_ok=True,parents=True)
    need(not os.path.lexists(target) and re.fullmatch('[a-zA-Z0-9./_-]+',key)
         and '..' not in key and not key.startswith('/'),'unsafe image entry')
    p=subprocess.run(['debugfs','-R','dump /'+key+' '+key,raw],cwd=tree,timeout=120,
                     capture_output=True,env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C'})
    need(not p.returncode and not p.stdout and re.fullmatch(rb'debugfs [^\n]+\n',p.stderr)
         and target.resolve(strict=True)==target and target.is_file() and 0<target.stat().st_size<=64<<20,
         'read-only check '+key)
    return target


def approved(actual,expected):
    return actual in ({LAB_IMAGE,RELEASE_IMAGE} if expected is None else {expected})


def recover(ov,rootfs,expected):
    need(os.geteuid()!=0 and sys.version_info>=(3,11),'use an unprivileged Python 3.11+')
    rootfs=check_input(rootfs,expected)
    work=assembly.private_build('from-ext4')
    need(shutil.disk_usage(work).free>=9*1024**3,'9 GiB required')
    with tempfile.TemporaryDirectory(prefix='.checking-',dir=work) as scratch:
        tmp=Path(scratch)
        src=tmp/'source'
        base=image.platform_source(ov,src)
        dest=tmp/'out'
        dest.mkdir()
        tree=tmp/'tree'
        tree.mkdir()
        raw=dest/'e850-dvs.ext4'
        # Verify our own private copy before invoking a filesystem parser.
        shutil.copyfile(rootfs,raw)
        actual=base['digest'](raw)
        need(raw.stat().st_size==SIZE and approved(actual,expected),'unexpected ext4 digest')
        expected=actual
        print('VERIFIED_EXT4',expected,flush=True)
        p=subprocess.run(['e2fsck','-fn',raw],capture_output=True,timeout=480)
        assembly.save(dest/'e2fsck.log',p.stdout+p.stderr)
        need(p.returncode==0 and b'Pass 5:' in p.stdout,'filesystem inspection failed')
        for name in BOOT:
            read_only(raw,tree,name)
        app=tree/'opt/e850-dvs'
        manifest=read_only(raw,tree,'opt/e850-dvs/manifest.json')
        header=json.loads(manifest.read_bytes())
        need(header['kind']=='install' and header['version']==1,'DVS manifest')
        release=base['digest'](manifest)
        setup=read_only(raw,tree,image.CONTROL)
        need(("RELEASE = '"+release+"'").encode() in setup.read_bytes(),'installed DVS setup')
        for key in ('platform.json','policy.json','boot.py','events.so','ports.dtb',
                    'e850-dvs-ports.ko','fimc-is.ko','is-cis-s5krc1s.ko'):
            file=read_only(raw,tree,'opt/e850-dvs/'+key)
            baseline.check_file(file,header['files'][key])
        platform=json.loads((app/'platform.json').read_bytes())
        need(platform['/'+BOOT[1]]==image.BOARD_DTB and
             all(platform['/'+k]==base['digest'](tree/k) for k in BOOT),'boot file identities')
        policy=json.loads((app/'policy.json').read_bytes())
        need(len(policy['modules'])==3 and all(header['files'][n]==v for n,v in policy['modules'].items())
             and header['files']['events.so']==image.bundle.NATIVE,'DVS modules and decoder')
        base['boot_commands'](dest,tree)
        for name,pin in PC.items():
            assembly.save(dest/Path(name).name,baseline.check_file(src/name,pin))
        image.readback_source(src,dest)
        sparse=dest/'e850-dvs.simg'
        restored=tmp/'restored.ext4'
        base['runner']('img2simg',raw,sparse,'4096',timeout=1200)
        chunks=base['sparse_layout'](sparse)
        base['runner']('simg2img',sparse,restored,timeout=1200)
        need(restored.stat().st_size==SIZE and base['digest'](restored)==expected,'sparse round trip')
        print('SPARSE_ROUNDTRIP_OK',sparse.stat().st_size,'CHUNKS',chunks,flush=True)
        meta=dict(source_ext4=expected,profile='S5KRC1S',image_bytes=SIZE,dvs_manifest=release,
                  release=baseline.REL,module_count=77,dvs_module_count=3,platform_commit=image.PLATFORM,
                  target_written=False,target_boot_tested=False,credentials_recovered=False)
        assembly.save(dest/'build.json',encoded(meta))
        image.finalize(base,dest,work/'e850-dvs')
    print('KEEP_ORIGINAL_FIRST_LOGIN_SEPARATELY')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ov',required=True,type=Path,help='read-only platform Git repository')
    parser.add_argument('--ext4',required=True,type=Path)
    parser.add_argument('--sha256',help='trusted digest for a different private build')
    args=parser.parse_args()
    recover(args.ov,args.ext4,args.sha256)


if __name__=='__main__':
    main()
