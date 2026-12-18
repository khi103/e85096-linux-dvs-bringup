"""Build the distributable code ZIP from a closed set of tracked source files."""
import ast
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from install_kit import ROOT,assembly,entry,finish,need,release_app
from baseline import sha

NAME='E850-DVS-installer'
FILES=('docs/IMAGE_KO.md','docs/INSTALL_KO.md','.gitignore',
       'tests/test_release_app.py','tests/test_release_image.py','tests/image_replay.py')
MODULES=tuple('tools/'+n+'.py' for n in '''
assembly baseline bundle device_health from_ext4 image_setup install_kit profile_dtb ram_profile
release_app release_image scene train_motion'''.split())
RUNTIME=tuple('tools/runtime/'+n for n in '''
boot.py capture.py decoder.py digits.c e850-dvs.service events.c events.cl events.h gpu.py installer.py
motion.json motion.py panel.py pipeline.py planes.c protection.py selector.py track.c trial.py'''.split())
GITHUB='https://github.com/khi103/e85096-linux-dvs-bringup/blob/main/'


def tracked(name):
    # Require exactly the staged regular file. Never walk a user's workspace.
    data=subprocess.check_output(['git','--no-optional-locks','-C',ROOT,'show',':'+name],timeout=10)
    path=ROOT/name
    need(path.resolve(strict=True)==path and path.is_file() and path.read_bytes()==data and
         0<len(data)<1<<20 and b'\0' not in data,'unreviewed file '+name)
    data.decode('utf-8')
    return data


def contents():
    items={name:tracked(name) for name in (*FILES,*MODULES,*RUNTIME)}
    # release_app verifies the literal PINS table. No serial, SSH, or lab
    # deployment entry point from the field controller belongs in the kit.
    old=tracked('tools/rollout.py').decode()
    nodes=[n for n in ast.parse(old).body if isinstance(n,ast.Assign) and
           any(isinstance(t,ast.Name) and t.id=='PINS' for t in n.targets)]
    need(len(nodes)==1 and ast.literal_eval(nodes[0].value)==release_app.expected(),'archive references')
    items['tools/rollout.py']=('# Archive verification constants only. No board controller.\n'+
                               ast.get_source_segment(old,nodes[0])+'\n').encode()
    for name in ('docs/INSTALL_KO.md','docs/IMAGE_KO.md'):
        def link(m):
            target=m[1]
            if target.startswith(('https://','#')):
                return m[0]
            rel=os.path.normpath('docs/'+target)
            need(not rel.startswith(('/','..')),'relative document path')
            return m[0] if rel.split('#')[0] in items else ']('+GITHUB+rel+')'
        items[name]=re.sub(r'\]\(([^)\n]+)\)',link,items[name].decode()).encode()
    items['README_KO.md']=('''# E850-96 단안 DVS 설치 도구

[설치 순서와 검사 기준](docs/IMAGE_KO.md)에서 가진 파일에 따라 경로를 고른다.
WSL의 이 폴더에서 먼저 다음 명령으로 모든 입력을 검사한다.

~~~bash
sha256sum -c SHA256SUMS
python3 -IB tests/test_release_image.py
~~~

보드 개별 키, 비밀번호와 배포 권한이 필요한 이진 파일은 포함하지 않는다.
도구는 PC에서 실행한다. ZIP을 보드에 직접 기록하지 않는다.
''').encode()
    for name,data in items.items():
        if name.endswith('.py'):
            compile(data,name,'exec')
        need(b'-----BEGIN OPENSSH PRIVATE KEY-----' not in data and b'-----BEGIN PRIVATE KEY-----' not in data,
             'private key')
    items['SHA256SUMS']=''.join(sha(items[k])+'  '+k+'\n' for k in sorted(items)).encode('ascii')
    return items


def main():
    files=contents()
    work=assembly.private_build('github-installer')
    partial=work/(NAME+'.zip.partial')
    pins={}
    with zipfile.ZipFile(partial,'x') as z:
        for name,body in sorted(files.items()):
            key=NAME+'/'+name
            z.writestr(entry(key),body)
            pins[key]=sha(body)
    result=finish(partial,pins)
    print('SOURCE_ONLY',result)


if __name__=='__main__':
    main()
