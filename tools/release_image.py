"""Build a private DVS Linux installation kit on a host. No device transport."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tarfile
import tempfile
import uuid

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE/'runtime')]
import assembly
import baseline
import bundle
import release_app
import device_health
import selector
import installer
from profile_dtb import need, once
from ram_profile import encoded

PLATFORM = '1a45db460698ed6c4a86940dac5a5ef1b62e8e1d'
TREE_LIST = '35fae262184fe5acf6a539d89f79f4d9d6929386b77ccabdb68f33948e2e764e'
RECIPE = '5e6641b18af701357624018dae177e9b33667f98e2c3cbf311e7cc08ae5d0386'
INSTALLER = '77756c03553a32861c3c114fed135dfdf29c5057279300c736a9a1178242d8a6'
CONTROL = 'usr/local/sbin/e850-dvs-setup.py'


def private(path):
    path = Path(os.path.abspath(path))
    need(path.resolve(strict=True)==path and path.is_dir() and path.stat().st_uid==os.getuid()
         and not path.stat().st_mode & 0o077, 'private directory '+path.name)
    return path


def platform_source(ov, dest):
    # Read objects at one commit. The live worktree, branch and index are irrelevant.
    def git(*cmd):
        return subprocess.check_output(['git','--no-optional-locks','--no-replace-objects',
                                        '-C',ov,*cmd],timeout=60)
    subset=[PLATFORM,'--','release/ov5647','tools']
    entries=git('ls-tree','-rz',*subset)
    need(baseline.sha(entries)==TREE_LIST,'unreviewed platform tree')
    expected={}
    for line in entries.rstrip(b'\0').split(b'\0'):
        info,name=line.decode().split('\t')
        mode,kind,pin=info.split()
        need(mode=='100644' and kind=='blob' and not Path(name).is_absolute() and
             '..' not in Path(name).parts,'platform path')
        expected[name]=pin
    raw=git('archive','--format=tar',*subset)
    dest.mkdir()
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:') as arc:
        for item in arc:
            if item.isdir():
                continue
            need(item.isfile() and item.name in expected and item.size<8<<20,'source entry')
            contents=arc.extractfile(item).read()
            obj=b'blob '+str(len(contents)).encode()+b'\0'+contents
            need(hashlib.sha1(obj).hexdigest()==expected.pop(item.name),'Git blob')
            path=dest/item.name
            path.parent.mkdir(exist_ok=True,parents=True)
            assembly.save(path,contents)
    need(not expected,'incomplete platform sources')
    recipe=dest/'tools/e850_image.py'
    baseline.check_file(recipe,RECIPE)
    baseline.check_file(dest/'tools/e850-install.py',INSTALLER)
    return runpy.run_path(str(recipe))


def kernel_index(api, folder, tmp):
    # write-tree uses a private copy of the index and a scratch object directory.
    src=folder/'vendor-src'
    old=src/'.git'
    for key in ('index','objects'):
        p=old/key
        need(p.resolve(strict=True)==p,'kernel Git path')
    objects=tmp/'objects'
    objects.mkdir()
    index=tmp/'source.index'
    shutil.copyfile(old/'index',index)
    env=dict(api['host_env'](),GIT_INDEX_FILE=str(index),GIT_OBJECT_DIRECTORY=str(objects),
             GIT_ALTERNATE_OBJECT_DIRECTORIES=str(old/'objects'),GIT_OPTIONAL_LOCKS='0')
    def isolated(path,*args):
        need(path==src and args in (('rev-parse','HEAD'),('write-tree',),
             ('diff','--exit-code','--'),('ls-files','--others')),'kernel source operation')
        return subprocess.check_output(['/usr/bin/git','--no-replace-objects','-C',path,*args],
                                       timeout=300,env=env,text=True).strip()
    need(isolated(src,'rev-parse','HEAD')==api['VENDOR_HEAD'] and
         isolated(src,'write-tree')==api['PLATFORM_TREE'],'integrated Linux sources')
    isolated(src,'diff','--exit-code','--')
    need(not isolated(src,'ls-files','--others'),'extra Linux input')
    api['git_at']=isolated


def prepare(args,work):
    need(os.geteuid()!=0 and sys.version_info>=(3,11),'use an unprivileged Python 3.11+')
    need(shutil.disk_usage(work).free>=13*1024**3,'13 GiB required')
    folder=private(args.kernel)
    assets=private(args.assets)
    tmp=Path(tempfile.mkdtemp(dir=work,prefix='.image-'))
    base=platform_source(args.ov,tmp/'source')
    api=base['api']
    kernel_index(api,folder,tmp)
    mali=base['mali_input'](args.mali)
    inputs,debs,system=api['inputs']()
    cache=private(assets/'cache')
    paths={k:api['obtain'](cache,k,pin,True) for k,pin in inputs.items()}
    print('VERIFIED_OFFLINE_INPUTS',len(paths),flush=True)
    debian=api['cached_debian'](assets,system)
    shutil.copyfile(assets/'debian-arm64.tar',work/'debian-arm64.tar')
    api['pinned'](work/'debian-arm64.tar',debian)
    baseline.check_file(folder/'build/Module.symvers',baseline.SYMVERS)
    root=tmp/'payload'
    dest=tmp/'out'
    root.mkdir()
    dest.mkdir()
    api['populate'](root,paths,debs,system,api['compile_camera'](paths,tmp))
    base['gpu_runtime'](root/'rootfs',mali,paths[debs['libdrm2']])
    ident=uuid.uuid4()
    tree=base['setup_tree'](root,tmp,folder,api['early_inputs'](paths,debs),ident,dest)
    return base,tmp,tree,ident,debian


def arguments():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('ov','assets','kernel','mali','install'):
        parser.add_argument('--'+name,type=Path,required=True)
    return parser.parse_args()


# Applied only to a fresh, unused root. The measured application's original
# boot pins and the verified platform Git objects remain unchanged.
STORAGE = """def environment():
    need(read('/sys/block/mmcblk0boot1/force_ro')=='1','protected environment')
    with open('/dev/mmcblk0boot1','rb',buffering=0) as f:
        data=f.read(131072)
    need(len(data)==131072,'boot1 length')
    return digest(data)


def storage():
    import selector
    selector.safe(selector.STATE,0o700)
    path=selector.STATE/'environment.json'
    selector.trusted(path)
    need(json.loads(path.read_bytes())==dict(sha256=environment()),'reviewed boot1 fingerprint')
"""
HDMI = """

def no_legacy_hdmi():
    import subprocess
    p=subprocess.run(['systemctl','show','e850-hdmi.service','-p','LoadState','--value'],
                     capture_output=True,text=True,timeout=5)
    need(p.returncode in (0,4) and p.stdout.strip()=='not-found' and not p.stderr,
         'unexpected alternate HDMI unit')
"""
BOARD_DTB='fb44e1b83e6862655d867eefba67f7712e2d361f12b33c1981645cdf960859b8'
APP='/opt/e850-dvs'
BASE='/opt/e850-platform'
OLD_HDMI='e850-hdmi.service'


def app_plan(tree,blobs):
    old=json.loads(blobs['startup-plan.json'])
    current=json.loads((tree/'opt/e850-platform/startup-plan.json').read_bytes())
    local={item['name']:item for item in current['modules'] if item['local']}
    need(len(current['modules'])==21 and set(local)=={'fimc_is','is_cis_ov5647'},
         'unexpected start modules')
    current['modules']=[v for v in current['modules'] if not v['local']]
    need(dict(current,modules=old['modules'],snapshot_sha=old['snapshot_sha'])==old
         and len(current['modules'])==len(old['modules'])==19
         and baseline.sha(current['bootargs'].encode())==device_health.OV_ARGS,
         'common plan changed')
    for a,b in zip(current['modules'],old['modules']):
        need(dict(a,bytes=b['bytes'],sha256=b['sha256'])==b,'changed module metadata')
        path=tree/'usr/lib/modules'/baseline.REL/a['path']
        baseline.check_file(path,a['sha256'],a['bytes'])
    startup=tree/'opt/e850-platform'
    baseline.check_file(startup/'startup.py',baseline.PINS['platform/startup.py'])
    baseline.check_file(startup/'authorized',bundle.AUTH)
    baseline.check_file(startup/'snapshot.ko',current['snapshot_sha'],17224)
    baseline.check_file(tree/bundle.OV_POWER[1:],baseline.PINS[bundle.ram.POWER])
    return current,local['fimc_is']


def verify_driver(tmp,tree,blobs,provider,kernel):
    target=tmp/'modules-dvs'
    target.mkdir()
    syms=baseline.symbols(baseline.check_file(kernel/'build/Module.symvers',baseline.SYMVERS),{4,5})
    policy=json.loads(blobs['policy.json'])
    results={}
    for file,name,count,deps,softdep in (
        ('e850-dvs-ports.ko','e850_dvs_ports',25,[],''),
        ('fimc-is.ko','fimc_is',306,provider['depends'],provider['softdep']),
        ('is-cis-s5krc1s.ko','is_cis_s5krc1s',20,['fimc_is'],''),
    ):
        dest=target/file
        assembly.save(dest,blobs[file])
        need(bundle.note(dest)==policy['notes'][name] and
             baseline.sha(blobs[file])==policy['modules'][file],'driver ID '+file)
        results[name]=baseline.module_abi(dest,name,syms,count,deps,softdep)
    platform=tree/'boot/e850-r3-tmu-trial/ov5647.dtb'
    baseline.check_file(platform,BOARD_DTB,161854)
    ports=target/'ports.dtb'
    assembly.save(ports,blobs['ports.dtb'])
    def fdt(file,*args):
        return subprocess.check_output(['fdtget',*args[:1],file,*args[1:]],timeout=5,text=True).strip()
    bus='/hsi2c@138C0000'
    sensor='/is_sensor1@14410000'
    need(all(fdt(platform,'-ts',s,'status') in ('ok','okay') for s in (bus,sensor,'/exynos_is@14440000'))
         and 'i2c_dummy_enable' not in fdt(platform,'-p',sensor).split()
         and fdt(platform,'-ts',bus,'pinctrl-names')=='default'
         and fdt(platform,'-tu',bus,'clock-frequency')=='400000'
         and fdt(platform,'-tx','/pinctrl@139b0000/gpc0','phandle')=='ce'
         and fdt(ports,'-tx','/is_sensor_s5krc1s/power_seq','gpio_mclk')=='ce 2 1',
         'separate DVS profile wiring')
    assembly.save(tmp/'out/dvs-abi.json',encoded(results))
    print('DVS_ABI_AND_PORTS_OK',sum(i['imports'] for i in results.values()),flush=True)


def transform(blobs,plan,boot):
    need(blobs['device_health.py']==(HERE/'device_health.py').read_bytes()
         and all(blobs[name]==(bundle.RUNTIME/name).read_bytes() for name in
                 (*bundle.COMMON,*bundle.PERSIST)),'unmeasured runtime source')
    common=blobs['common.py'].decode()
    old=str(Path(bundle.ram.AUTH).parent)+'/'
    need(common.count(old)==4,'startup paths')
    blobs['common.py']=common.replace(old,BASE+'/').encode()
    blobs['startup-plan.json']=encoded(plan)
    code=blobs['device_health.py'].decode()
    code=once(code,'ENVIRONMENT = '+repr(device_health.ENVIRONMENT)+'\n','')
    code=bundle.ram.cut(code,'BOOT_FILES = {','FREQUENCIES = ')
    code=once(code,'FREQUENCIES = ','BOOT_FILES = '+repr(boot)+'\nFREQUENCIES = ')
    code=bundle.ram.cut(code,'def storage():','    for name, expected in BOOT_FILES.items():')
    code=once(code,'    for name, expected in BOOT_FILES.items():',
              STORAGE+'    for name, expected in BOOT_FILES.items():')
    blobs['device_health.py']=code.encode()
    code=once(blobs['selector.py'].decode(),",'e850-hdmi.service'",'')
    code=once(code,"    data=load()\n    boot=boot_id()",
              "    if not os.path.lexists(STATE/'selection.json'):\n        return poweroff()\n"
              "    data=load()\n    boot=boot_id()")
    blobs['selector.py']=(code+HDMI).encode()
    blobs['boot.py']=once(blobs['boot.py'].decode(),'def gate(review):',
                          'def gate(review):\n    selector.no_legacy_hdmi()').encode()
    service=blobs[installer.SERVICE].decode()
    blobs[installer.SERVICE]=once(service,'[Unit]\n',
        '[Unit]\nConditionPathExists=/var/lib/e850-dvs/selection.json\n').encode()
    policy=json.loads(blobs['policy.json'])
    del policy['ov']
    blobs['policy.json']=encoded(policy)
    del blobs['installer.py'],blobs['original.json']


def apply_profile(base,tmp,tree,blobs,kernel):
    import gpu
    api=base['api']
    add=api['add_bytes']
    need(tree==tmp/'payload/rootfs' and not any(os.path.lexists(tree/name) for name in
         (APP[1:],'var/lib/e850-dvs',CONTROL,'opt/e850-hdmi-init/authorized',
          'etc/systemd/system/'+OLD_HDMI,'etc/systemd/system/'+installer.SERVICE)),
         'unused image required')
    initial=tmp/'out/installed-files.json'
    before=initial.read_text()
    prior=json.loads(before)
    pins={name:prior[name[1:]][2] for name in device_health.BOOT_FILES
          if name.startswith(('/boot/e850-r3-tmu-trial/','/boot/Image-r3'))}
    need(len(pins)==3,'boot files')
    units=tree/'etc/systemd/system'
    existing={str(p.relative_to(tree)) for p in units.iterdir() if p.is_file()}
    need(len(existing)==16 and all(p.startswith('etc/systemd/system/e850-') for p in existing),
         'platform units')
    plan,provider=app_plan(tree,blobs)
    verify_driver(tmp,tree,blobs,provider,kernel)
    transform(blobs,plan,pins)
    extra=installer.additions(bundle.RUNTIME)
    del extra[selector.UNIT/(OLD_HDMI+'.d')/selector.DROPIN]
    extra[selector.UNIT/installer.SERVICE]=blobs[installer.SERVICE]
    verified={name:prior[name[1:]][2] for name in (
        BASE+'/authorized',BASE+'/snapshot.ko',BASE+'/startup.py',BASE+'/startup-plan.json',
        bundle.OV_POWER,'/usr/local/libexec/e850-debug-kinfo.py','/usr/local/libexec/e850-wlan-boot.py',
        '/opt/e850-remote/tailscale','/usr/local/sbin/e850-setup.py')}
    verified.update({'/'+name:prior[name][2] for name in existing})
    verified.update(pins)
    for name,digest in gpu.FILES.items():
        baseline.check_file(tree/name[1:],digest)
        verified[name]=digest
    for path,body in extra.items():
        add(tree,str(path)[1:],body)
        verified[str(path)]=baseline.sha(body)
    blobs['platform.json']=encoded(verified)
    for name,body in blobs.items():
        if name.endswith('.py'):
            compile(body,name,'exec')
    manifest=encoded(dict(version=1,kind='install',files={n:baseline.sha(v) for n,v in blobs.items()}))
    release=baseline.sha(manifest)
    for name,body in dict(blobs,**{'manifest.json':manifest}).items():
        add(tree,APP[1:]+'/'+name,body,0o644 if name in bundle.VISIBLE else 0o600)
    local=once((HERE/'image_setup.py').read_text(),'@DVS_MANIFEST@',release)
    compile(local,CONTROL,'exec')
    add(tree,CONTROL,local.encode(),0o600)
    (tree/'var/lib/e850-dvs').mkdir(parents=True,mode=0o700)
    entries=api['catalog'](tmp/'payload')
    overlay={name[7:]:v for name,v in entries.items() if name.startswith('rootfs/')}
    overlay['var/lib/e850-dvs'][1]=0o700
    need(all(overlay.get(k)==v for k,v in prior.items()),'platform files changed')
    for name,(kind,mode,pin) in overlay.items():
        if kind!='link':
            (tree/name).chmod(mode)
    api['check_entrypoints'](tmp/'payload')
    base['new_text'](initial,before,encoded(overlay).decode())
    print('DVS_PROFILE_VERIFIED',release,'common',len(plan['modules']),'added',len(overlay)-len(prior),flush=True)
    return release


def readback_source(src,out):
    folder=src/'tools/debian-rootfs'
    code=(folder/'e850-verify-installed-rootfs.py').read_text()
    need(code.count('e850-ov5647.ext4')==2,'readback reference')
    code=code.replace('e850-ov5647.ext4','e850-dvs.ext4')
    code=once(code,'E850 OV5647 EXT4 DIRECTORY OK','E850 DVS EXT4 DIRECTORY OK')
    code=once(code,"cli.add_argument('--image-dir', type=Path)",
              "cli.add_argument('--image-dir', type=Path, required=True)")
    code=once(code,"meta['module_count'] == 77,",
              "meta['module_count'] == 77 and meta['profile'] == 'S5KRC1S' and "
              "meta['dvs_module_count'] == 3,")
    code=bundle.ram.cut(code,"    else:\n        need(args.at_uboot_prompt and not args.port,",
                        '    check_port(port)')
    code=bundle.ram.cut(code,'FLASH = Path.home()', 'START, END = ')
    code=once(code,'def check_port(port=PORT):','def check_port(port):')
    code=once(code,'current=args.image_dir is not None','current=True')
    helper='e850-prepare-readback.py'
    old='a091c5251c6885c70fdda0bc26f22a3c5cd987a6114fd2921a866f6b1fb91b4d'
    original=baseline.check_file(folder/helper,old).decode()
    # Retain just the generic hash/CRC code. No paths or fallback to old lab images.
    fn='import hashlib\nimport zlib\n\n'+original[original.index('def need('):original.index('def main(')]
    compile(fn,helper,'exec')
    assembly.save(out/helper,fn.encode())
    code=once(code,old,baseline.sha(fn.encode()))
    compile(code,'e850-dvs-readback.py','exec')
    assembly.save(out/'e850-dvs-readback.py',code.encode())


def publish(base,tmp,work,ident,debian,release):
    dest=tmp/'out'
    final=work/'e850-dvs'
    need(not os.path.lexists(final),'existing image')
    details=dict(root_uuid=str(ident),system_packages=375,debian_tar_sha256=debian,
                 release=baseline.REL,kernel_tree=base['api']['PLATFORM_TREE'],module_count=77,
                 profile='S5KRC1S',dvs_module_count=3,dvs_manifest=release,
                 application_input=release_app.expected()['install'][0],
                 assembler_sha256=base['digest'](HERE/'release_image.py'),
                 setup_template_sha256=base['digest'](HERE/'image_setup.py'),
                 platform_commit=PLATFORM,platform_recipe=RECIPE,platform_installer=INSTALLER,
                 private_mali=True,image_bytes=3*1024**3,target_written=False,target_boot_tested=False)
    assembly.save(dest/'build.json',encoded(details))
    for suffix in ('.ext4','.simg'):
        target=dest/('e850-dvs'+suffix)
        need(not os.path.lexists(target),'existing output')
        (dest/('e850-ov5647'+suffix)).rename(target)
    finalize(base,dest,final)


def finalize(base,dest,final):
    sums=[]
    for path in sorted(dest.iterdir()):
        need(base['regular'](path),'unexpected release file')
        path.chmod(0o600)
        if path.name!='first-login.txt':
            sums.append(base['digest'](path)+'  '+path.name+'\n')
    assembly.save(dest/'SHA256SUMS',''.join(sums).encode('ascii'))
    result=subprocess.run([sys.executable,'-IB',dest/'e850-dvs-readback.py','--image-dir',dest],
                          stdin=subprocess.DEVNULL,capture_output=True,timeout=300)
    need(result.returncode==0 and not result.stderr and b'HOST_REFERENCE_OK 192 ' in result.stdout
         and result.stdout.endswith(b'UART_NOT_OPENED\n'),'local readback table')
    need(not os.path.lexists(final),'existing image')
    dest.rename(final)
    print('DVS_PRIVATE_HOST_IMAGE',final,'REFERENCE_OK',192,'TARGET_NOT_WRITTEN_OR_BOOTED',flush=True)


def build(args):
    blobs=release_app.verified(args.install)
    work=assembly.private_build('dvs-linux')
    base,tmp,tree,ident,debian=prepare(args,work)
    release=apply_profile(base,tmp,tree,blobs,private(args.kernel))
    readback_source(tmp/'source',tmp/'out')
    base['generate_filesystem'](tmp,ident)
    publish(base,tmp,work,ident,debian,release)
    return work/'e850-dvs'


if __name__=='__main__':
    build(arguments())
