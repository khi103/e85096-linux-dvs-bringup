"""Offline verification of the single registered PC path. No device access."""
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/runtime')]
import boot

CLIENT='d260234fea46a964294aa893207d5b1ad8c38e04f5a025a70487ffc3ad53967b'
LOCAL='100.64.0.1'
PC='100.64.0.2'


def exercise(expected, *, ping=False, online=True, idle=True, owner=1, count=1, late=False, rc=0,
             mode=0o755, pair=0o600):
    calls=[]
    def run(argv,**kwargs):
        assert kwargs['capture_output'] and argv[0]=='/opt/e850-remote/tailscale'
        calls.append(argv)
        if argv[1]=='status':
            assert argv[2:]==['--json'] and kwargs['timeout']==4
            row=dict(TailscaleIPs=[PC],UserID=owner,Online=online,Active=not idle,RxBytes=0 if idle else 10)
            data=dict(BackendState='Running',Self=dict(UserID=1),TailscaleIPs=[LOCAL],
                      Peer={str(i):row for i in range(count)})
            return SimpleNamespace(stdout=json.dumps(data).encode(),stderr=b'',returncode=0)
        assert argv[1:]==['ping','--c=1','--timeout=4s','--until-direct=false',PC]
        assert kwargs['timeout']==7
        if late:
            raise subprocess.TimeoutExpired('ping',7)
        return SimpleNamespace(stdout=b'pong from registered',stderr=b'',returncode=rc)
    def permissions(p):
        return SimpleNamespace(st_mode=mode if p.name=='e850-remote' else pair)
    with patch.object(Path,'lstat',permissions),patch.object(boot.selector,'safe'),patch.object(boot.selector,'trusted'),\
         patch.object(boot,'actual',return_value=CLIENT),patch.object(boot,'read',return_value=LOCAL+' '+PC),\
         patch.object(boot.subprocess,'run',run):
        assert boot.registered_peer()==expected
    assert len(calls)==1+int(ping)


exercise('reply',ping=True)
exercise('pc-offline',online=False)
exercise('connected',idle=False,mode=0o700)
exercise('no-reply',ping=True,rc=1)
exercise('unavailable',ping=True,late=True)
exercise('peer-unavailable',count=0)
exercise('peer-unavailable',count=2)
exercise('peer-unavailable',owner=2)
for args in (dict(mode=0o775),dict(mode=0o777),dict(pair=0o644)):
    try:
        exercise(None,**args)
    except RuntimeError as exc:
        assert str(exc) in ('remote directory permissions','private endpoint file')
    else:
        raise AssertionError('permissions')
print('PEER_MOCK_PASS cases=11 max_ping=1 external=0')
