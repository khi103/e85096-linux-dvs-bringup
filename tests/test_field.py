"""Host exercises using generated counters and only the published X11 examples."""
import ast
import copy
import hashlib
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import rollout as r
import field_check as field
import panel

PRIOR,NEW='1'*64,'2'*64


def reject(fn,why):
    try:
        fn()
    except ValueError as exc:
        assert why in str(exc),exc
    else:
        raise AssertionError('accepted '+why)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def surface(path,approve):
    image=(ROOT/'docs/evidence'/path).read_bytes()
    assert image[37:41]==b'IDAT'
    raw=zlib.decompress(image[41:41+int.from_bytes(image[33:37],'big')])
    stride=1+3*766
    assert len(raw)==500*stride and not any(raw[::stride])
    calls=[]
    def pixels(_,x,y,w,h,*,own=False):
        assert own and 0<=x<=766-w and 0<=y<=500-h
        assert x>=495 or y+h<=63 or y>=423
        calls.append((x,y,w,h))
        return b''.join(raw[k*stride+1+3*x:k*stride+1+3*(x+w)] for k in range(y,y+h))
    with patch.dict(field.__dict__,dict(panel=panel,digest=digest)),patch.object(panel,'pixels',pixels):
        if approve:
            outcome=field.status_strips(None)
            assert set(outcome)=={'clock','counter'} and all(len(h)==64 for h in outcome.values())
        else:
            reject(lambda:field.status_strips(None),'mode')
    assert calls==[(370,8,120,35),(518,8,100,35),(522,462,228,23)]


def fixture(stage):
    live=stage==4
    def sample(i):
        row=dict(time_ns=(i+1)*550000000,crc=0,temps=dict(G3D=37000,LITTLE0=42000,LITTLE1=39000),
                 khz=[546000,2002000],gpu_khz=377000,gpu=4,load=list(range(8)))
        if i not in (0,6) and stage!=5:
            row.update(clock=digest(str(i//2).encode()),counter=digest(str(i if live else 0).encode()))
        return row
    unit=dict(ActiveState='active',SubState='running',NRestarts='0',Result='success',MainPID='1200',
              ExecMainStartTimestampMonotonic='450005')
    paths=dict(nodes=dict.fromkeys(('video102','video214','dma_heap/system','dma_heap/system-uncached',
                                    'cam_throughput')),preview=670000,governor='interactive')
    return dict(stage=stage,boot=PRIOR if not stage else NEW,unit=unit,initial=sample(0),end=sample(6),
                rows=[sample(i) for i in range(1,4 if stage==5 else 6)],paths=paths)


def failures():
    n=0
    for stage in (0,4,5):
        original=fixture(stage)
        check=lambda data:field.accepted(data,stage,original['boot'],PRIOR)
        result=check(original)
        assert result['mode']==field.MODES[stage] and result['peak_mC']==42000 and result['crc']==0
        cases=[(('rows',1,'temps','G3D'),76000,'TMU'),
               (('initial','temps','LITTLE1'),10000,'TMU'),
               (('end','temps','LITTLE0'),0,'TMU'),
               (('end','crc'),1,'clock or CSI'),
               (('rows',1,'time_ns'),1,'clock or CSI'),
               (('rows',2,'load'),[1]*7,'usage'),
               (('rows',1,'gpu'),101,'usage'),
               (('initial','khz'),[0,546000],'usage'),
               (('paths','governor'),'performance','dependencies'),
               (('paths','preview'),690000,'dependencies'),
               (('unit','NRestarts'),'1','service'),
               (('unit','SubState'),'dead','service'),
               (('stage',),2,'separate'),
               (('boot',),NEW if stage==0 else PRIOR,'separate')]
        for path,value,why in cases:
            obj=copy.deepcopy(original)
            parent=obj
            for key in path[:-1]:
                parent=parent[key]
            parent[path[-1]]=value
            reject(lambda:check(obj),why)
            n+=1
        if stage!=5:
            for key in ('counter','clock'):
                obj=copy.deepcopy(original)
                for i,row in enumerate(obj['rows']):
                    row[key]=digest(str(i if key=='counter' and stage==0 else 1).encode())
                reject(lambda:check(obj),'display')
                n+=1
    return n


def checks():
    for stage in (0,4,5):
        code=r.field_code(NEW if stage else PRIOR,PRIOR,stage)
        tree=ast.parse(code,feature_version=(3,11))
        prohibited={'open','write','write_bytes','write_text','sendall','Popen','system','ioctl'}
        for node in ast.walk(tree):
            if isinstance(node,ast.Call):
                assert getattr(node.func,'id',None) not in prohibited
                assert getattr(node.func,'attr',None) not in prohibited
        assert (b'panel.pixels(' in code)==(stage!=5)
        assert b"'systemctl','show','e850-dvs.service'" in code
        assert b'serial.' not in code
        env={}
        exec(r.staging.USER+field.readers(),env)
        assert env['CAMERA_MODULES']==field.protection.CAMERA_MODULES
    with patch.object(r.observe_ov,'local_script',lambda:'checked'),\
         patch.object(subprocess,'check_output',return_value='X:\\E850Remote\\ssh_config\nACM=0\nVIEWERS=1\nTERMINALS=0\n'):
        assert r.options(network=True)[-1]=='e850'
        reject(lambda:r.options(),'console/viewer')
    fixture_board=dict(boot=r.recovery.COLD,modules=['fimc_is','is_cis_s5krc1s','e850_dvs_ports'],
                       active={'serial-getty@ttyGS0':'inactive','e850-dvs':'active'})
    deployed=dict(boot=r.recovery.COLD,phase='TESTED',generation=63,prior=r.grepair.PRIOR)
    with patch.object(r,'receipt',return_value=deployed),\
         patch.object(r,'ssh',side_effect=AssertionError('no active trial on same boot')):
        assert r.desktop_origin(NEW,'3'*64)==r.recovery.COLD
        reject(lambda:r.observe('view-live',fixture_board,'3'*64,None,None),'new boot')
        deployed['generation']=60
        reject(lambda:r.desktop_origin(NEW,'3'*64),'passive repair')


if __name__=='__main__':
    surface('dvs-ready-20261218.png',True)
    surface('dvs-replay-20261217.png',False)
    checks()
    print('DVS_FIELD_TEST_PASS statuses=3 views=2 faults='+str(failures()))
