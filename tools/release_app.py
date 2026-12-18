"""Recreate the measured application's two archives offline, without a board dump."""
import argparse
import ast
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import zipfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE), str(HERE/'runtime')]
import assembly
import baseline
import bundle
from bundle import ram,need
import train_motion


def reference_inputs(repo):
    """Source identity only. This cannot certify a target or its rollback files."""
    names=('services.tsv','modules.tsv','platform/startup.py','platform/startup-plan.json',
           'platform/uboot-reference.txt',ram.POWER)
    data={n:baseline.reference(repo,n,baseline.PINS[n]) for n in names}
    modules=baseline.table(data['modules.tsv'],'module',77)
    units=baseline.table(data['services.tsv'],'unit',17)
    plan=json.loads(data['platform/startup-plan.json'])
    env=dict(s.split('=',1) for s in data['platform/uboot-reference.txt'].decode().splitlines())
    need(plan['release']==baseline.REL and plan['bootargs'].endswith(' '+env['bootargs']) and
         len(plan['modules'])==21 and plan['snapshot_sha']==modules['e850_tmu_init_read']['file_sha256'],
         'source platform')
    return data,modules,units,plan,env


def expected():
    tree=ast.parse((HERE/'rollout.py').read_bytes())
    entries=[n.value for n in tree.body if isinstance(n,ast.Assign) and
             any(isinstance(t,ast.Name) and t.id=='PINS' for t in n.targets)]
    need(len(entries)==1,'ambiguous controller manifest')
    pins=ast.literal_eval(entries[0])
    need(set(pins)=={'install','replay'},'controller archive names')
    return pins


def native(out):
    target=out/'events.so'
    need(not os.path.lexists(target),'existing compiler output')
    sources=[HERE/'runtime'/name for name in ('events.c','planes.c','track.c','digits.c')]
    cmd=['aarch64-linux-gnu-gcc','-fPIC','-shared','-std=c11','-O3','-Wl,-z,relro,-z,now',
         '-Wall','-Wextra','-Werror',*sources,'-o',target]
    subprocess.run(cmd,check=True,timeout=90,stdin=subprocess.DEVNULL)
    bundle.pinned(target,bundle.NATIVE)
    return target


def normalized(path):
    """Accept lexical parent components, but never follow a redirected input."""
    path=Path(path)
    absolute=Path(os.path.abspath(path))
    need(path.resolve(strict=True)==absolute and absolute.resolve(strict=True)==absolute,
         'redirected input '+path.name)
    return absolute


def verified(archive,kind='install'):
    """Use only the two exact archives referenced by the measured controller."""
    digest,release=expected()[kind]
    raw=baseline.check_file(normalized(archive),digest)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        manifest=z.read('manifest.json')
        need(baseline.sha(manifest)==release,'application manifest')
        obj=json.loads(manifest)
        need(obj['kind']==kind and obj['version']==1 and
             sorted(z.namelist())==sorted([*obj['files'],'manifest.json']),'archive membership')
        contents={}
        for name,pin in obj['files'].items():
            data=z.read(name)
            mode=stat.S_IFREG|(0o644 if name in bundle.VISIBLE else 0o600)
            need(name==Path(name).name and not name.startswith('.') and
                 z.getinfo(name).external_attr>>16==mode and baseline.sha(data)==pin,
                 'invalid archive entry')
            contents[name]=data
    return contents


def build(ov,driver,out):
    pins=expected()
    driver=normalized(driver)
    need(driver.is_dir(),'authorized driver directory')
    inputs=reference_inputs(ov)
    args=argparse.Namespace(driver=driver,native=native(out),samples=out/'samples.gz')
    train_motion.replay(args.samples)
    blobs=bundle.assemble(args,inputs)
    summary={}
    for name in ('install','replay'):
        archive,release=bundle.archive(name,blobs[name])
        digest=baseline.sha(archive)
        need(pins[name]==(digest,release),'archive or manifest differs from measured '+name)
        summary[name]=dict(sha256=digest,release=release,bytes=len(archive),files=len(blobs[name])+1)
        assembly.save(out/(name+'.zip'),archive)
        need(verified(out/(name+'.zip'),name)==blobs[name],'application readback')
    assembly.save(out/'receipts.json',ram.encoded(summary))
    print('VERIFIED_APPLICATION_ONLY',json.dumps(summary,sort_keys=True))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ov',required=True,type=Path,help='pinned platform Git repository')
    parser.add_argument('--driver',required=True,type=Path,help='authorized private driver directory')
    args=parser.parse_args()
    build(args.ov,args.driver,assembly.private_build('delivery'))


if __name__=='__main__':
    main()
