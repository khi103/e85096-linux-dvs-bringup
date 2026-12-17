"""Simulate failure diagnostics with no viewer, SSH connection, serial port or hardware."""
import ast
from contextlib import redirect_stdout
import copy
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_field import PRIOR, NEW, fixture, reject, r, field

LOADED = sorted(('is_cis_s5krc1s', 'fimc_is', 'e850_dvs_ports'))
BOARD = dict(boot=PRIOR, modules=LOADED, active={'e850-dvs': 'active'})
LATER = 3700 * 10**9


def inputs():
    first = fixture(0)
    last = copy.deepcopy(first)
    for row in [last['initial'], *last['rows'], last['end']]:
        row['time_ns'] += LATER
    unit = dict(first['unit'], LoadState='loaded', ExecMainCode='0', ExecMainStatus='0')
    info = dict(boot=PRIOR, unit=unit, clock=LATER, loaded=LOADED, temps=first['end']['temps'],
                crc='0', cis='0 0 0000 0', core='suspended', sensor='suspended',
                rail=dict(microvolts='3300000', state='disabled', num_users='0'))
    return first, last, info


def generated():
    header = r.user_code(field.readers(), PRIOR)
    code = header + field.DIAGNOSTIC.encode()
    tree = ast.parse(code, feature_version=(3, 11))
    forbidden = {'write_text', 'write_bytes', 'open', 'write', 'touch', 'ioctl', 'unlink', 'system',
                 'sendall', 'Popen', 'run', 'pixels', 'exec', 'eval'}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            assert getattr(node.func, 'id', None) not in forbidden
            assert getattr(node.func, 'attr', None) not in forbidden
    assert not any(s in code for s in (b'/dev/', b'panel.', b'poweroff', b'journalctl', b'COM12'))
    ns = {}
    exec(header, ns)
    _, _, want = inputs()
    supply = Path('/fake-supply')
    modules = Path('/fake-modules')
    values = {supply / k: v for k, v in want['rail'].items()}
    values.update({ns['CIS']: want['cis'], ns['SENSOR']/'power/runtime_status': 'suspended',
                   ns['CORE']/'power/runtime_status': 'suspended'})
    values.update({modules/'fimc_is/parameters'/('e850_csi_' + k): v for k, v in ns['PARAMETERS'].items()})

    def show(cmd, **kwargs):
        assert cmd[:-1] == ['systemctl', 'show', 'e850-dvs.service', '-p']
        assert set(cmd[-1].split(',')) == set(want['unit'])
        assert kwargs == dict(timeout=5, text=True)
        return '\n'.join(k+'='+v for k, v in want['unit'].items())

    ns.update(identity=lambda: PRIOR, MODULE=modules, read=values.__getitem__,
              irq=lambda: None, thermal=lambda: want['temps'], rail_path=lambda: supply,
              time=SimpleNamespace(monotonic_ns=lambda: LATER), subprocess=SimpleNamespace(check_output=show))
    calls = []

    def invoke(problem=None):
        stream = io.StringIO()
        with patch.object(Path, 'is_dir', lambda p: p.parent == modules and p.name in LOADED), \
             patch.object(Path, 'stat', lambda p: SimpleNamespace(st_mode=0o444)), redirect_stdout(stream):
            try:
                exec(field.DIAGNOSTIC, ns)
            except RuntimeError as exc:
                assert problem and problem in str(exc), exc
            else:
                assert not problem
        calls.append(json.loads(stream.getvalue()))
        return calls[-1]

    assert invoke() == want
    values[ns['CIS']] = '6 -19 3915 0'
    assert invoke('CIS stop')['cis'] == '6 -19 3915 0'
    values[ns['CIS']] = want['cis']
    values[modules/'fimc_is/parameters/e850_csi_crc_count'] = '1'
    assert invoke('CSI protection')['crc'] == '1'
    assert len(calls) == 3


def isolated():
    first, last, info = inputs()
    sink = io.StringIO()
    pc = 'X:\\E850Remote\\ssh_config\nACM=0\nVIEWERS=0\nTERMINALS=0\n'
    with patch.object(r.observe_ov, 'local_script', return_value='checked'), \
         patch.object(r.subprocess, 'check_output', return_value=pc), redirect_stdout(sink):
        assert r.options(False, network=True)[-1] == 'e850'
        reject(lambda: r.options(network=True), 'console/viewer')
    failed = copy.deepcopy(info)
    failed.update(loaded=[], cis=None, crc=None)
    failed['unit'].update(ActiveState='failed', SubState='failed', MainPID='0', Result='exit-code',
                          ExecMainCode='1', ExecMainStatus='1')
    board = dict(BOARD, modules=[], active={'e850-dvs': 'failed'})
    with patch.object(r, 'options', return_value=[]) as cfg, \
         patch.object(r, 'current', return_value=board), \
         patch.object(r, 'ssh', return_value=json.dumps(failed).encode()) as request, \
         patch.object(r.acm, 'save', side_effect=AssertionError('no receipts')), redirect_stdout(sink):
        r.run('diagnose', None)
        cfg.assert_called_once_with(False, network=True)
        assert request.call_count == 1 and request.call_args.args[2] == 'diagnostic'
    assert 'DIAGNOSTIC_ONLY' in sink.getvalue() and 'exit-code' in sink.getvalue()
    assert 'STEP_PASS' not in sink.getvalue()
    with patch.object(r, 'receipt', return_value=dict(phase='READY', boot=PRIOR)), \
         patch.object(r.baseline, 'check_file', return_value=json.dumps(first)), \
         patch.object(r, 'field_code', return_value=b'window'), \
         patch.object(r, 'ssh', side_effect=[json.dumps(info), json.dumps(last)]) as request, \
         redirect_stdout(sink):
        result = r.observe('standby-span', BOARD, '3'*64, [], None)
        assert [c.args[2] for c in request.call_args_list] == ['diagnostic', 'view']
        assert result['summary']['between_s'] == 3696 and result['summary']['service_s'] == 3703
        reject(lambda: r.observe('standby-span', dict(BOARD, boot=NEW), '3'*64, [], None), 'new boot')


def failures():
    bad = 0
    for keys, value, cause in [(('boot',), NEW, 'target'), (('clock',), 0, 'target'),
                               (('loaded',), [], 'module'), (('unit', 'MainPID'), '-1', 'service'),
                               (('unit', 'ActiveState'), 'failed', 'service'),
                               (('temps', 'G3D'), 76000, 'TMU'), (('temps', 'LITTLE0'), 10000, 'TMU'),
                               (('cis',), '6 -5 3000 0', 'CIS'), (('crc',), '7', 'CRC'),
                               (('rail', 'microvolts'), '1800000', 'rail'), (('sensor',), '?', 'runtime')]:
        _, _, data = inputs()
        parent = data if len(keys) == 1 else data[keys[0]]
        parent[keys[-1]] = value
        reject(lambda: field.diagnostic(data, BOARD), cause)
        bad += 1
    for key, value, cause in [('clock', LATER + 10**9, 'sample order'), ('clock', 1, 'sample order'),
                              ('core', 'active', 'camera'), ('cis', '4 0 0000 1', 'camera'),
                              ('boot', NEW, 'camera'), ('crc', '1', 'camera'),
                              ('MainPID', '1250', 'process'), ('NRestarts', '1', 'process'),
                              ('ExecMainStartTimestampMonotonic', '480000', 'process')]:
        earlier, later, data = inputs()
        (data if key in data else data['unit'])[key] = value
        reject(lambda: field.continuity(earlier, later, data, PRIOR), cause)
        bad += 1
    earlier, later, data = inputs()
    for row in later['rows']:
        row['counter'] = 'a' * 64
    reject(lambda: field.continuity(earlier, later, data, PRIOR), 'message changed')
    return bad + 1


if __name__ == '__main__':
    generated()
    isolated()
    print('DIAGNOSIS_MOCK_PASS failed_service=1 sensor_or_crc=2 no_viewer=1 faults=' + str(failures()))
