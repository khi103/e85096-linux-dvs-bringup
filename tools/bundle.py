"""Reproducible, private board packages. No hardware or deployment actions."""
import argparse
import io
import json
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys
import zipfile

HERE=Path(__file__).resolve().parent
RUNTIME=HERE/'runtime'
sys.path[:0]=[str(HERE),str(RUNTIME)]
import assembly
from baseline import sha
from profile_dtb import need, once
import ram_profile as ram
import selector
import pipeline

DRIVER='feb0e73dfd8586ca43abc7e3e6f1fb5f64f5240640bc65d470472a5024ba2e8e'
NATIVE='1216dbda785151326d9d1c1cb9587b2f1e823238aef65dd5cc751e060f13fa82'
AUTH='eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632'
OV_POWER='/opt/e850-power/e850-power.py'
COMMON=('capture.py','decoder.py','events.cl','gpu.py','motion.json','motion.py','panel.py',
        'pipeline.py','protection.py','selector.py')
PERSIST=('boot.py','installer.py','e850-dvs.service')
VISIBLE={'panel.py','gpu.py','device_health.py'}


def profile(files,units,plan,env):
    shared,_=ram.common_plan(plan,units,env)
    shared['bootargs']=plan['bootargs']
    src=files['platform/startup.py'].decode()
    snap=str(Path(ram.AUTH).with_name('snapshot.ko'))
    for name,path in (('authorized',ram.AUTH),('snapshot.ko',snap)):
        expr="HERE/'"+name+"'"
        need(src.count(expr)==2,'startup location '+name)
        src=src.replace(expr,"P('"+path+"')")
    src=ram.cut(src,"            if v['name']=='fimc_is':",
                "            if v['name']=='exynos_devfreq':")
    src=ram.cut(src,"        need((P('/sys/bus/platform/devices/14410000.is_sensor1",
                "        need(P('/dev/fb0')")
    src=ram.cut(src,"        need(any('E850_CAMERA_CORE_READY'",
                "        need(any('No memory group manager is configured'")
    src=once(src,"    mon=Monitor()","    need(not any((MOD/n).exists() for n in "
             "('fimc_is','is_cis_ov5647','is_cis_s5krc1s','e850_dvs_ports','dvs','dvs_power')),"
             "'Unexpected camera before common platform')\n    mon=Monitor()")
    src=once(src,'AUTONOMOUS_DRIVER_INIT_PASS','E850_DVS_COMMON_PASS')
    need('E850_CAMERA_' not in src and '7-0036' not in src,'OV still active')
    power=files[ram.POWER].decode()
    call="subprocess.run(['/usr/bin/systemctl', '--no-block', 'poweroff'], timeout=10, check=True)"
    power=once(power,'    '+call,'    sys.path.insert(0,str(Path(__file__).resolve().parent))\n'
               '    from selector import poweroff_confirmed\n    poweroff_confirmed(lambda: '+call+')')
    need(power.count('    hold = reason()')==2 and power.count(call)==1,'power checks')
    original={ram.AUTH:AUTH,snap:ram.SNAPSHOT,OV_POWER:sha(files[ram.POWER]),
              '/usr/local/libexec/e850-debug-kinfo.py':ram.INSTALLED_KINFO}
    for name,item in units.items():
        original[str(selector.UNIT/name)]=item['sha256']
    return {'common.py':src.encode(),'power.py':power.encode(),'startup-plan.json':ram.encoded(shared),
            'original.json':ram.encoded(original)}


def note(path):
    # The kernel exposes the GNU note including its header, unlike readelf -n.
    data=subprocess.check_output(['aarch64-linux-gnu-readelf','-n',str(path)],timeout=8)
    identifier,=re.findall(rb'Build ID: ([0-9a-f]{40})\n',data)
    return sha(struct.pack('<III4s',4,20,3,b'GNU\0')+bytes.fromhex(identifier.decode()))


def pinned(path,wanted):
    need(path.resolve(strict=True)==path and stat.S_ISREG(path.lstat().st_mode),'source path')
    data=path.read_bytes()
    need(sha(data)==wanted,'source changed '+path.name)
    return data


def collect(args):
    return assemble(args,assembly.read(args))


def assemble(args,inputs):
    files,modules,units,plan,env=inputs
    common={name:(RUNTIME/name).read_bytes() for name in COMMON}
    common.update({'events.so':pinned(args.native.absolute(),NATIVE),
                   'samples.gz':pinned(args.samples.absolute(),pipeline.SAMPLES),
                   'device_health.py':(HERE/'device_health.py').read_bytes()})
    need(sha(common['motion.json'])==pipeline.MODEL,'classifier digest')
    policy={k:plan[k] for k in ('fault','benign')}
    original={k:modules[k]['note_sha256'] for k in ('fimc_is','is_cis_ov5647')}
    replay=dict(common)
    replay['policy.json']=ram.encoded(dict(policy,notes=original))
    replay['trial.py']=(RUNTIME/'trial.py').read_bytes()
    install=dict(common)
    install.update({name:(RUNTIME/name).read_bytes() for name in PERSIST})
    install.update(profile(files,units,plan,env))
    path=args.driver.absolute()
    driver=json.loads(pinned(path/'modules.json',DRIVER))
    need(set(driver)=={'e850-dvs-ports.ko','fimc-is.ko','is-cis-s5krc1s.ko','ports.dtb'},'private driver')
    digests={}
    notes={}
    for name,row in driver.items():
        install[name]=pinned(path/name,row['sha256'])
        if name.endswith('.ko'):
            notes[Path(name).stem.replace('-','_')]=note(path/name)
            digests[name]=row['sha256']
    install['policy.json']=ram.encoded(dict(policy,notes=notes,modules=digests,ov=original))
    return dict(replay=replay,install=install)


def archive(kind,blobs):
    need(kind in ('install','replay') and 12<len(blobs)<64,'package inventory')
    need((kind=='replay')==('trial.py' in blobs) and
         (kind=='install')==('boot.py' in blobs),'package type')
    if kind=='replay':
        need(not any(k.endswith(('.ko','.service','.dtb')) for k in blobs),'replay contains driver')
    table={}
    for name,b in blobs.items():
        need(re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9.@_-]+',name) and name!='manifest.json','package name')
        if name.endswith('.py'):
            compile(b,name,'exec')
        table[name]=sha(b)
    manifest=ram.encoded(dict(version=1,kind=kind,files=table))
    full=dict(blobs)
    full['manifest.json']=manifest
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z:
        for name,b in sorted(full.items()):
            entry=zipfile.ZipInfo(name)
            entry.external_attr=(stat.S_IFREG|(0o644 if name in VISIBLE else 0o600))<<16
            z.writestr(entry,b,zipfile.ZIP_DEFLATED,6)
    data=out.getvalue()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        need(sorted(z.namelist())==sorted(full) and all(z.read(n)==b for n,b in full.items()),
             'package readback')
    return data,sha(manifest)


def options():
    parser=argparse.ArgumentParser(description=__doc__)
    assembly.base_options(parser)
    for name in ('native','samples','driver'):
        parser.add_argument('--'+name,required=True,type=Path)
    return parser


def main():
    args=options().parse_args()
    out=assembly.private_build('delivery')
    summary={}
    for kind,blobs in collect(args).items():
        data,release=archive(kind,blobs)
        assembly.save(out/(kind+'.zip'),data)
        summary[kind]=dict(bytes=len(data),sha256=sha(data),release=release,files=len(blobs)+1)
        print(kind,summary[kind])
    assembly.save(out/'receipts.json',ram.encoded(summary))


if __name__=='__main__':
    main()
