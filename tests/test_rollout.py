"""Local transfer and proof tests. All targets are temporary directories or byte strings."""
import base64
import io
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import zipfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import rollout as r
import staging
import hardware_trial as trial
from baseline import sha
import device_health


def reject(f,phrase):
    try:
        f()
    except (RuntimeError,ValueError) as exc:
        assert phrase in str(exc),exc
    else:
        raise AssertionError('accepted '+phrase)


def zip_cases(base):
    context={}
    exec(compile((ROOT/'tools/device_health.py').read_text()+staging.UNPACK,'extract-test','exec'),context)
    unpack=context['unpack']
    def change(raw,how):
        output=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(raw)) as a,zipfile.ZipFile(output,'w') as b:
            for name in a.namelist():
                entry=a.getinfo(name)
                data=a.read(name)
                if name=='trial.py':
                    if how=='mode':
                        entry.external_attr=0o120777<<16
                    if how=='name':
                        entry.filename='zz/../../trial.py'
                    if how=='content':
                        data+=b'#'
                b.writestr(entry,data)
        return output.getvalue()
    for kind in ('replay','install'):
        raw,digest,release=r.package(kind)
        root=base/kind
        unpack(raw,root,kind,release)
        meta=json.loads((root/'manifest.json').read_bytes())
        assert all(sha((root/n).read_bytes())==h for n,h in meta['files'].items())
        assert (root.stat().st_mode&0o777)==(0o755 if kind=='replay' else 0o700)
        assert all((root/n).stat().st_mode&0o777==(0o644 if n in r.bundle.VISIBLE else 0o600)
                   for n in meta['files'])
        reject(lambda:unpack(raw,base/'bad',kind,'a'*64),'release mismatch')
        reject(lambda:unpack(raw,base/'bad','invalid',release),'manifest')
        if kind=='replay':
            # Same effective directory permissions as the desktop account,
            # without elevation, sockets or a display.
            assert {n for n in meta['files'] if (root/n).stat().st_mode&0o004}=={
                'device_health.py','gpu.py','panel.py'}
            script=('import sys;sys.path.insert(0,sys.argv[1]);import panel;'
                    'assert str(panel.HERE)==sys.argv[1]')
            try:
                for mode,success in ((0o100,False),(0o500,True)):
                    root.chmod(mode)
                    res=subprocess.run([sys.executable,'-IB','-c',script,str(root)],capture_output=True,
                                       timeout=6)
                    if os.geteuid()!=0 or success:
                        assert (res.returncode==0)==success,res.stderr
            finally:
                root.chmod(0o755)
            for how,phrase in [('name','package name'),('mode','package mode'),('content','package digest')]:
                reject(lambda:unpack(change(raw,how),base/how,kind,release),phrase)
        assert not (base/'trial.py').exists()


def uart_test():
    cmd=b'console=ttySAC1 maxcpus=8'
    rows=[b'U-Boot 2026.01-dirty',b'[   0.000000] Kernel command line: '+cmd]
    rows.extend([b'E850_TMU_INIT zone='+name+b' hw_probe=3 cached_temp=49' for name in
                 (b'LITTLE0',b'LITTLE1',b'G3D')])
    rows.append(b'E850_TMU_INIT COMPLETE read-only')
    raw=b'\r\n'.join(rows)+b'\r\n'
    with patch.object(device_health,'OV_ARGS',sha(cmd)):
        trial.uart_proof(raw)
        for a,b in [(b'49',b'76'),(b'49',b'10'),(b'G3D',b'wrong'),(b'LITTLE1',b'LITTLE0')]:
            reject(lambda:trial.uart_proof(raw.replace(a,b)),'thermal')
        for x in (raw+raw,raw.replace(cmd,b'wrong'),raw.replace(b'2026',b'2024')):
            reject(lambda:trial.uart_proof(x),'saved profile')
        reject(lambda:trial.uart_proof(raw+b'Kernel panic'),'review UART')
    helper=(ROOT/'tools/uart_receive.py').read_text()
    assert 'os.O_RDONLY' in helper and 'os.write(' not in helper and 'TIOCEXCL' in helper


def verify_report():
    guard=dict(profile='OV',max_gap_ms=314.,samples=16,peak={'G3D':61000},
               kernel=dict(dma=[],cis=[],power=[],binding=[]))
    record=dict(mode='replay',protection=guard,samples=r.pipeline.REPLAY_TOTALS,windows=192,
                screen=dict(shown=192,proofs=[str(i)*64 for i in range(8)],
                            benchmark=dict(sha256=r.decoder.CALIBRATION,kernel_ns=1620),
                            renderer=dict(compared=18,gpu=18)),inferences=56,gpu=dict(type=4))
    r.evidence(record)
    for group,k,v in ((guard,'max_gap_ms',800),(guard,'profile','LIVE'),(guard['kernel'],'dma',[[2,'on']]),
                      (guard['kernel'],'cis',[[0,1]]),(guard['kernel'],'power',[1]),(guard['peak'],'G3D',76000)):
        with patch.dict(group,{k:v}):
            reject(lambda:r.evidence(record),'guard result')
    for group,k,v in ((record,'inferences',55),(record['screen'],'proofs',['x']*8),
                      (record['gpu'],'type',2),(record['screen']['benchmark'],'kernel_ns',0)):
        with patch.dict(group,{k:v}):
            reject(lambda:r.evidence(record),'packet evidence')


def main():
    for user in (staging.SEND,staging.FETCH):
        code=r.user_code(user,'a'*64,TOKEN='b'*16,SHA='0'*64,SIZE=1573848)
        args=shlex.split(r.remote(code))
        assert args[:3]==['python3','-IB','-c'] and len(args)==4
        data,=re.findall(r"b64decode\('([^']+)'\)",args[3])
        assert base64.b64decode(data,validate=True)==code
        compile(args[3],'remote-shell','exec')
    with tempfile.TemporaryDirectory() as folder:
        zip_cases(Path(folder))
    uart_test()
    verify_report()
    for code in (trial.PREBOOT,trial.POSTBOOT,staging.DEPLOY):
        assert 'systemctl reboot' not in code and 'systemctl poweroff' not in code
    print('ROLLOUT_FIXTURES_PASS packages=2 ssh=2 uart_failures=8 bad_evidence=10')


if __name__=='__main__':
    main()
