"""Reproduce the startup sequence and confirm only the unbound client is eligible."""
from contextlib import ExitStack
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/runtime')]
import boot
import protection as p
import registration

SIG='[@][ERR]is_ssxvc0_video_open:149:is_resource_open is fail(-11)'
PROFILE='E850_DVS_PROFILE sha256='+'a'*64+' devices=1'
CORE='[@]E850_CAMERA_CORE_READY'
SENSOR='[@]E850_CAMERA_SENSOR_READY device_id=1'
PORT='E850_DVS_PORT_READY device_id=1 sensor=42'
CIS='E850_DVS_CIS_BOUND port=1 addr=10 no transfer'
POLICY={'fault':'Kernel panic','benign':'^$'}
BOOT='0'*64


def reject(fn):
    try:
        fn()
    except (ValueError,RuntimeError):
        return
    raise AssertionError('negative case passed')


def feed(rows,register=True):
    obj=p.Records(POLICY,io.BytesIO(),register)
    obj.last=0
    for i,entry in enumerate(rows,1):
        priority,text=entry if isinstance(entry,tuple) else (3,entry)
        obj.accept(f'{priority},{i},900,-;{text}\n'.encode())
    return obj


def negative():
    data=[PROFILE,CORE,SIG,SENSOR,PORT]
    assert feed(data).summary()['early_sensor']==1
    reject(lambda:feed(data,False))
    for bad in ([SIG],[PROFILE,SIG],[PROFILE,CORE,SIG,SIG],
                [PROFILE,CORE,SENSOR,SIG],[PROFILE,CORE,SENSOR,PORT,CIS,SIG],
                [PROFILE,CORE,'E850_DVS_POWER enabled=1',SIG],
                [PROFILE,CORE,'E850_DVS_CIS op=0 state=1',SIG],
                [PROFILE,CORE,'[@][ERR]is_3xc_video_open:199:is_resource_open is fail(-11)']):
        reject(lambda:feed(bad))
    for x in (SIG.replace('149','150'),SIG.replace('-11','-5'),SIG.replace('vc0','vc4'),
              SIG+' extra',(1,SIG),(6,SIG),SIG+' CSIS_ERR_CRC',SIG.replace('open:','stop:')):
        reject(lambda:feed([PROFILE,CORE,x]))


def archive(raw):
    rows=[]
    active=False
    for line in raw.decode(errors='replace').splitlines():
        if 'E850_DVS_PROFILE ' in line:
            active=True
        if not active:
            continue
        fields=re.match(r'^\[ *\d+\.\d+\] \[[^]]+\] (.*)$',line)
        if fields:
            text=fields[1]
            rows.append((3 if 'is_resource_open is fail' in text else 6,text))
        if PORT in line:
            break
    return rows


def rebuild(obj,match):
    rows=obj.output.getvalue().splitlines(keepends=True)
    ix=next(n for n,row in enumerate(rows) if SIG.encode() in row)
    meta=dict(boot=BOOT,initial=17,stop=18+ix,uart=match)
    template=[]
    for i,row in enumerate(rows,18):
        parts=row.split(b',',2)
        template.append(parts[0]+b','+str(i).encode()+b','+parts[-1])
    meta['hash']=hashlib.sha256(b''.join(template[:ix+1])).hexdigest()
    archive=[f'6,{i},50,-;boot\n'.encode() for i in range(18)]
    source=b''.join(archive)
    def test(data,proof):
        guard=p.Guard(BOOT,POLICY,None,'REGISTER',proof)
        guard.history=[0,len(template)+17]
        guard.records=p.Records(POLICY,io.BytesIO(),True)
        guard.wire=41
        guard.startup=dict(startup_sha=hashlib.sha256(source).hexdigest())
        sequence=[archive[3],BrokenPipeError(),*archive[8:],*data]
        with patch.object(Path,'read_bytes',return_value=source),patch.object(p.os,'lseek'), \
                patch.object(p.os,'read',side_effect=sequence):
            guard.reconstruct()
        assert guard.overlap['rotated']==[3]
        return guard.records
    log=test(template,meta)
    assert log.summary()['early_core']==23 and log.summary()['early_sensor']==5
    reject(lambda:test(template,dict(meta,hash='9'*64)))
    reject(lambda:test(template[:ix]+template[ix+1:],meta))
    reject(lambda:test(template,dict(meta,uart='1'*64)))
    reject(lambda:test(template,dict(meta,boot='2'*64)))
    reject(lambda:test([BrokenPipeError(),*template],meta))
    return log


def registration_only(log):
    observed=[]
    notes={'e850_dvs_ports':'ports','fimc_is':'provider','is_cis_s5krc1s':'sensor'}
    policy={'modules':{name:'sha' for name,_,_ in boot.COMMANDS},'notes':notes}
    guard=SimpleNamespace(policy=policy,review=True,records=log,rail=None,checkpoint=lambda:None)
    def load(g,name,module,path,args):
        observed.append(module)
        log.accept(f'6,{log.last+1},970,-;{CIS}\n'.encode())
    def actual(path):
        if path.name=='ports.dtb':
            return log.binding[0].split('=')[1].split()[0]
        return notes[path.parent.parent.name] if path.name=='.note.gnu.build-id' else 'sha'
    def read(path):
        if str(path).endswith('register_devices'):return 'Y'
        if path.name=='initstate':return 'live'
        if path.name=='name' and path.parent.name=='7-0010':return 'e850-dvs-cis'
        return boot.capture.NAMES[int(path.parent.name[5:])]
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        root=Path(tmp)
        for item in ('SENSOR','CORE','PLATFORM','MODULE','I2C'):
            stack.enter_context(patch.object(p,item,root/item))
        (p.MODULE/'fimc_is').mkdir(parents=True)
        for node in (p.CORE,p.SENSOR,p.PLATFORM/'e850-dvs-port'):
            (node/'driver').mkdir(parents=True)
            (node/'driver/module').symlink_to(p.MODULE/'fimc_is')
        stack.enter_context(patch.object(Path,'is_char_device',lambda _:True))
        stack.enter_context(patch.multiple(boot,load=load,actual=actual,read=read))
        stack.enter_context(patch.multiple(p,csi=lambda:None,modules=lambda *_:None,
                                         idle=lambda _:None,cis=lambda:0))
        boot.links(guard)
        assert observed==['is_cis_s5krc1s']


def exercise_exchange():
    scope={}
    source=registration.CORRECT.split('def correct(')[0]
    exec('import os\n'+source,scope)
    with tempfile.TemporaryDirectory() as d:
        a,b=Path(d)/'original',Path(d)/'candidate'
        a.mkdir()
        b.mkdir()
        (a/'service').write_bytes(b'A')
        (b/'service').write_bytes(b'B')
        scope['swap'](a,b)
        assert (a/'service').read_bytes()==b'B' and (b/'service').read_bytes()==b'A'


def main():
    negative()
    exercise_exchange()
    assert 'app.installed(NEW)' not in registration.CORRECT
    assert "'start','e850-dvs.service'" not in registration.CORRECT
    assert 'stopped(details,True)' in registration.CONTINUE
    assert 'swap(' not in registration.CONTINUE and 'os.rename(' not in registration.CONTINUE
    assert registration.CONTINUE.count("'start','e850-dvs.service'")==1
    print('EARLY_BOUNDARIES_PASS rejects=17 directory_exchange=verified stages=separate')
    if sys.argv[1:]==['--private']:
        log,=tuple(p.read_bytes() for p in (ROOT/'evidence-private').glob('run-rehearse-*/serial.uart')
                   if hashlib.sha256(p.read_bytes()).hexdigest()==registration.UART)
        match=registration.correlate(log)
        rows=archive(log)
        initial=feed(rows)
        assert initial.summary()['early_core']==23 and initial.summary()['early_sensor']==5
        log=rebuild(initial,match)
        registration_only(log)
        print('REAL_UART_REPLAY_PASS roles=23+5 rejected_histories=5 load_count=1',match)
    else:
        assert not sys.argv[1:]


if __name__=='__main__':
    main()
