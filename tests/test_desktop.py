"""Offline only. No display, socket, selector, systemd or serial device is opened."""
import ast
import base64
import contextlib
import io
import os
from pathlib import Path
import socket
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import rollout as r
import desktop_evidence as d
import panel


def protocol(parts,expected,uid=1000):
    sent=[]
    out=io.StringIO()
    class Socket:
        def __init__(self,kind):
            assert kind==socket.AF_UNIX
        def __enter__(self):
            return self
        def __exit__(self,*_):
            pass
        def settimeout(self,t):
            assert t==12
        def connect(self,path):
            assert path=='/run/e850-poweroff.sock'
        def sendall(self,data):
            sent.append(data)
        def recv(self,_):
            return parts.pop(0)
        def shutdown(self,mode):
            assert mode==socket.SHUT_WR
    with patch.object(socket,'socket',Socket),patch.object(os,'geteuid',lambda:uid),contextlib.redirect_stdout(out):
        status=0
        try:
            exec(d.CLIENT,{})
        except SystemExit as exc:
            status=exc.code
    assert status==expected and sent==([b'CHECK\n'] if uid==1000 else [])
    assert '123456789abcdef' not in out.getvalue()
    if expected==0:
        assert out.getvalue()=='CHECK_CANCELLED\n'


def isolation():
    before={'generation':6,'phase':'READY','boot':'a'*64,'release':'b'*64}
    calls=[]
    def update(old,phase,boot,*,path):
        assert old==before and boot==old['boot'] and phase=='ARMED' and path==box['local']
        calls.append('temporary')
        box['data']=dict(old,generation=7,phase=phase)
        return box['data']
    def atomic(file,data):
        assert file.name=='selection.json' and file.parent.parent==Path('/tmp') and data==before
        box.update(local=file.parent,data=data)
    def confirm(callback):
        calls.append('checks')
        standin.update(before,'ARMED',before['boot'])
        return callback()
    def load(path=None):
        if path is None:
            return before
        assert path==box['local']
        return box['data']
    box={}
    standin=SimpleNamespace(load=load,update=update,boot_id=lambda:before['boot'],
                            atomic=atomic,poweroff_confirmed=confirm)
    with patch.dict(sys.modules,selector=standin),patch.object(sys,'path',list(sys.path)),\
            patch.object(tempfile,'tempdir','/tmp'),contextlib.redirect_stdout(io.StringIO()) as out:
        exec(d.DRY,dict(RELEASE=before['release']))
    assert calls==['checks','temporary'] and before['phase']=='READY'
    assert out.getvalue()=='PRIVATE_STATE_OK\n' and not box['local'].exists()


def images():
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        raw=panel.png(bytes(766*500*3),766,500)
        for fake in (raw+b'\n',raw[:40],raw[:90]+b'X'+raw[91:],panel.png(bytes(9),1,3)):
            try:
                d.save_panel(root,base64.b64encode(fake))
            except ValueError as exc:
                assert any(s in str(exc) for s in ('PNG','canvas'))
            else:
                raise AssertionError('unreviewed image')
            assert not list(root.iterdir())
        assert d.save_panel(root,base64.b64encode(raw))==r.sha(raw)
        assert (root/'ready.png').read_bytes()==raw


if __name__=='__main__':
    release=r.PINS['install'][1]
    for target in (d.CLIENT,d.DRY,r.panel_code('1'*64),*(d.standby_program(release,mode)
                  for mode in ('power-dry','power-check'))):
        ast.parse(target,feature_version=(3,11))
    assert 'ReadOnlyPaths=/var/lib/e850-dvs' in d.CHECK and 'ReadWritePaths=/' not in d.CHECK
    assert 'OFF ' not in d.CLIENT+d.DRY and 'systemctl' not in d.DRY
    token=b'0123456789abcdef'*2
    protocol([b'READ',b'Y '+token,b'\n',b''],0)
    protocol([b'READY '+token+b'\n',b'!'],5)
    for bad in (b'HOLD busy\n',b'READY 1\n',b'READY '+token+b'\n!\n',b''):
        protocol([bad],4)
    protocol([],3,0)
    isolation()
    images()
    print('DVS_DESKTOP_TEST_PASS socket=7 dry=temporary image=5')
