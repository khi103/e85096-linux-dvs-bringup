"""Check a local or downloaded installer against the same tracked source revision."""
import argparse
import ast
import hashlib
import io
import posixpath
from pathlib import Path
import re
import stat
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import release_kit as kit
from install_kit import catalog,digest,inventory,RAW,SPARSE,SECRET
from from_ext4 import RELEASE_IMAGE
from profile_dtb import need


def verify(data,checksum,source):
    need(hashlib.sha256(data).hexdigest()==checksum,'release asset digest')
    base=kit.NAME+'/'
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        need(len(archive.namelist())==len(source)==41 and set(archive.namelist())=={base+s for s in source},
             'source asset membership')
        for name,expected in source.items():
            entry=archive.getinfo(base+name)
            need(entry.external_attr>>16==stat.S_IFREG|0o600 and entry.file_size==len(expected) and
                 archive.read(entry)==expected and b'\0' not in expected,'release source '+name)
            need(not name.startswith(('private/','evidence-private/','build/')) and
                 Path(name).suffix.lower() in ('','.md','.py','.c','.h','.cl','.json','.service') and
                 not re.search(rb'-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|gh[pousr]_[a-zA-Z0-9]{25,}|'
                               rb'tskey-[A-Za-z0-9_-]{16,}|ssh-ed25519 AAAA[A-Za-z0-9/+]{35,}',expected),
                 'unexpected private material '+name)
            if name.endswith('.md'):
                for href in re.findall(r'\]\(([^)\n]+)\)',expected.decode()):
                    if not href.startswith(('https://','#')):
                        path=posixpath.join(posixpath.dirname(name),href.split('#')[0])
                        need(posixpath.normpath(path) in source,'broken kit link '+href)
    code,=ast.parse(source['tools/rollout.py']).body
    need(isinstance(code,ast.Assign) and ast.literal_eval(code.value)==kit.release_app.expected(),
         'only archive constants may be present')
    rows=''.join(kit.sha(v)+'  '+k+'\n' for k,v in sorted(source.items()) if k!='SHA256SUMS')
    need(rows.encode()==source['SHA256SUMS'],'internal checksums')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip',required=True,type=Path)
    parser.add_argument('--image',type=Path)
    parser.add_argument('--restored',type=Path)
    args=parser.parse_args()
    file=args.zip.resolve(strict=True)
    need(file.name==kit.NAME+'.zip' and file.stat().st_size<1<<20,'installer file')
    checksum=catalog(file.with_suffix('.zip.sha256'))
    need(set(checksum)=={file.name},'release checksum inventory')
    source=kit.contents()
    data=file.read_bytes()
    verify(data,checksum[file.name],source)
    for modified in (data[:-1],data+b'X'):
        try:
            verify(modified,checksum[file.name],source)
        except ValueError:
            continue
        raise AssertionError('altered distribution accepted')
    print('RELEASE_KIT_OK',len(source),checksum[file.name],'TAMPER_REJECTED',2,flush=True)
    need(not args.restored or args.image,'missing original image')
    if args.image:
        folder,left=inventory(args.image)
        need(left[RAW]==RELEASE_IMAGE and not (folder/SECRET).exists(),'private output separation')
        for n in (RAW,SPARSE):
            need(digest(folder/n)==left[n],'unpacked '+n)
        if args.restored:
            other=args.restored.resolve(strict=True)
            right=catalog(other/'SHA256SUMS')
            expected={RAW,SPARSE,'Connect-PC.ps1','Open-E850.ps1','u-boot-boot.txt','u-boot-verify.txt',
                      'e2fsck.log','e850-dvs-readback.py','e850-prepare-readback.py'}
            need(set(right)==expected|{'build.json'} and not (other/SECRET).exists(),'recovered kit')
            for n in sorted(expected):
                need(left[n]==right[n]==digest(other/n),'recovered '+n)
            print('RELEASE_RESTORED_OK',len(expected),flush=True)


if __name__=='__main__':
    main()
