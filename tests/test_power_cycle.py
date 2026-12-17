"""Offline only. Combine READY and a fresh, non-review start using passive UART evidence."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tests'))
import test_acquisition as acq
import test_registration as reg
from test_selector import fake_installer

boot, panel, protection = acq.boot, acq.panel, acq.p


class Close:
    """Use the actual Close callback, a simulated canvas and a deliberately fragmented reply."""
    def __init__(self):
        self.pending = bytearray(b'READY')
        self.ended = False
        self.done = False
        self.sock = self

    def recv(self, size):
        n = min(size, 3)
        data = self.pending[:n]
        del self.pending[:n]
        return bytes(data)

    def update(self, key, value):
        assert (key, value) == ('stop', 'Ending')

    def sendall(self, data):
        if data[:1] == b'P':
            size, = struct.unpack_from('<I', data, 1)
            frame = json.loads(data[5:5+size])
            assert frame['mode'] == 'READY' and frame['link'] == 'Camera off'
            assert not frame['verify'] and not frame['snapshot'] and not self.pending
            assert data[5+size:] == bytes((9, 21, 34)) * acq.decoder.PIXELS
            panel.View.stop(self)
            panel.View.stop(self)  # A second click must not send another X.
            assert self.pending == b'X'
            self.pending.extend(b'A' + struct.pack('<I32sI', frame['sequence'], bytes(32), 0))
        elif data == b'X':
            self.pending.extend(data)
        else:
            assert data == b'Q' and self.ended and not self.pending
            self.pending.extend(b'DONE')
            self.done = True

    @contextmanager
    def window(self, folder):
        link = panel.Link(self, folder)
        yield link
        assert link.stopped and link.sequence == 1
        link.close()
        assert self.done and not self.pending


def previous_boot(sel):
    before = sel.load()
    assert before['phase'] == 'READY' and before['generation'] == 6
    sel.boot_id = lambda: acq.B0
    view = Close()
    guard = SimpleNamespace(boot=acq.B0, meter=SimpleNamespace(value={}), check=lambda: None)
    pulses = []
    shutdown = SimpleNamespace(is_set=lambda: len(pulses) >= 2, wait=pulses.append)
    with patch.multiple(boot, selector=sel, RUN=sel.RUN), patch.object(panel, 'window', view.window):
        boot.standby(guard, shutdown, True)
    assert view.done and sel.load() == before
    sel.check_heartbeat(before)
    # No system power API, socket, sync or command is invoked. Write only in the fixture.
    order = []
    with patch.multiple(protection, state=lambda b: order.append(('state', b)), unowned=lambda: None,
                        modules=lambda notes,dvs: order.append(('modules', len(notes), dvs)),
                        rail_path=lambda: None, idle=lambda p: None, cis=lambda: 0), \
         patch.object(sel.os, 'sync', lambda: order.append('simulated sync')):
        sel.poweroff_confirmed(lambda: order.append(sel.load()['phase']))
    assert order == [('state', acq.B0), ('modules', 3, True), 'simulated sync', 'ARMED']
    assert sel.load() == dict(before, phase='ARMED', generation=7)
    sel.RUN.rename(sel.RUN.with_name('previous-run'))
    sel.RUN.mkdir(mode=0o700)


class Cold:
    def __init__(self, log):
        self.log = log
        self.carrier_reads = 0
        self.queries = []

    def prepare(self, sel, roots, events):
        previous_boot(sel)
        installer = fake_installer(sel, sel.ROOT)
        self.config = installer.additions(sel.ROOT)
        for file, data in self.config.items():
            assert file.is_relative_to(sel.UNIT)
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
        for kind, dt in [('SENSOR', 'is_sensor1@14410000'), ('CORE', 'exynos_is@14440000')]:
            base = roots[kind]
            (base/dt).mkdir(parents=True)
            (base/'of_node').symlink_to(base/dt)
        # First registration in a new boot. Keep all the console messages from
        # the observed profile to the actual port registration, including -EAGAIN.
        assert self.log[0][1] == events[0][0] and self.log[-1][1] == events[1][-1]
        events[0], events[1] = self.log[:1], self.log[1:]

    def actions(self, sel, read, node):
        carrier = sel.RUN/'carrier'
        carrier.write_text('0')

        def path(*parts):
            if parts == ('/sys/class/net/wlan0/carrier',):
                return carrier
            return node(*parts)

        def value(file):
            if file == carrier:
                self.carrier_reads += 1
                return '1' if self.carrier_reads == 3 else '0'
            if file == '/proc/sys/kernel/modules_disabled':
                return '0'
            if file == '/run/e850-platform-startup.log':
                return 'E850_DVS_COMMON_PASS'
            return read(file)

        def query(cmd, action, unit, *args):
            assert cmd == 'systemctl' and action in ('show', 'is-active')
            assert 'serial' not in unit and 'tty' not in unit
            self.queries.append((action, unit))
            if action == 'is-active':
                return 'active'
            name = unit.replace('@e850.', '@.')
            assert name in sel.BLOCKED
            conf = sel.UNIT/(name+'.d')/sel.DROPIN
            assert self.config[conf].startswith(b'[Unit]\nConditionPathExists=!')
            return 'DropInPaths='+str(conf)+'\nActiveState=inactive\nSubState=dead\nLoadState=loaded'
        return dict(command=query, Path=path, read=value)


def interlocks():
    # No real systemctl, network, kernel or clock. Verify rejection before any module load.
    def stopped(call, why):
        try:
            call()
        except RuntimeError as err:
            assert why in str(err), err
        else:
            raise AssertionError('unexpected approval ' + why)

    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        sel = acq.fake_files(base)
        sel.ROOT.mkdir()
        sel.RUN.mkdir()
        installer = fake_installer(sel, sel.ROOT)
        (sel.ROOT/installer.SERVICE).write_bytes((ROOT/'tools/runtime'/installer.SERVICE).read_bytes())
        case = Cold([])
        case.config = installer.additions(sel.ROOT)
        for file, data in case.config.items():
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
        roots = {k: base/k for k in ('MODULE','PLATFORM','CORE','SENSOR','I2C')}
        for key in roots:
            roots[key].mkdir()
        actions = case.actions(sel, None, None)
        entry = lambda: boot.gate(None)
        query = actions['command']
        def replaced(*args):
            return query(*args).replace('ActiveState=inactive', 'ActiveState=active')
        with patch.multiple(boot, selector=sel, **actions), patch.multiple(protection, **roots):
            with patch.object(boot, 'command', replaced):
                stopped(entry, 'OV conflict')
            with patch.object(boot, 'command', lambda *q: 'failed' if q[2]=='e850-wifi.service' else query(*q)):
                stopped(entry, 'inactive wifi')
            legacy = roots['MODULE']/'is_cis_ov5647'
            legacy.mkdir()
            stopped(entry, 'pre-existing camera')
            legacy.rename(base/'inactive')
            (roots['I2C']/'7-0036/driver').mkdir(parents=True)
            stopped(entry, 'port or nonpassive probe')
            with patch.object(boot.device, 'thermal', return_value=acq.TEMP), \
                 patch.object(protection, 'irq', return_value=None), \
                 patch.object(boot, 'time', SimpleNamespace(monotonic=iter([10, 100]).__next__)):
                stopped(lambda: boot.sleep_until_network(SimpleNamespace(wait=lambda _:False)),
                        'wireless not ready')
            with patch.object(boot.device, 'thermal', return_value=acq.TEMP), \
                 patch.object(protection, 'irq', side_effect=RuntimeError('PMIC stop')):
                stopped(lambda: boot.sleep_until_network(None), 'PMIC stop')
            with patch.object(boot.device, 'thermal', side_effect=RuntimeError('temperature STOP')):
                stopped(lambda: boot.sleep_until_network(None), 'temperature STOP')
    print('COLD_INTERLOCKS_PASS rejected=7 modules_loaded=0')


def main():
    if not __debug__ or not sys.flags.isolated or not sys.flags.dont_write_bytecode or sys.argv[1:] not in (
            [], ['--interlocks']):
        raise SystemExit('use python3 -IB tests/test_power_cycle.py [--interlocks]')
    if sys.argv[1:]:
        interlocks()
        return
    raw = acq.rollout.baseline.check_file(ROOT/'evidence-private/run-rehearse-682_5q8v/serial.uart',
                                         reg.registration.UART)
    expected = reg.registration.correlate(raw)
    startup = Cold(reg.archive(raw))
    package, _, release = acq.rollout.package('install')
    for name, wanted in acq.rollout.LIBS.items():
        acq.rollout.baseline.check_file(ROOT/'build/exercises'/name, wanted)
    lib = acq.decoder.native(ROOT/'build/exercises/host.so')
    with tempfile.TemporaryDirectory(dir=ROOT/'build') as tmp, \
         patch.object(boot.subprocess, 'Popen', side_effect=AssertionError('unexpected process')):
        rows, dtb = acq.exercise(Path(tmp), package, release, lib, None, startup=startup)
    assert startup.carrier_reads == 3 and len(set(startup.queries)) == len(startup.queries) == 13
    assert len(startup.log) == 327
    for data, journal in rows:
        d = json.loads(data)
        records = d['protection']['kernel']
        assert records['binding'][0] == 'E850_DVS_PROFILE sha256='+dtb+' devices=1'
        assert records['early_core'] == 23 and records['early_sensor'] == 5
        actual = b'\n'.join(r.split(b';',1)[1] for r in journal.splitlines() if b'is_resource_open is fail' in r)
        assert hashlib.sha256(actual).hexdigest() == expected
        assert records['hash'] == hashlib.sha256(journal[:records['bytes']]).hexdigest()
        print('SIMULATION_ONLY', d['state'], 'first_live', d['stats']['first_live'],
              'buffers', d['stats']['counters']['buffers'], 'report', hashlib.sha256(data).hexdigest())
    print('COLD_SIMULATION_PASS close=1 armed_copy=1 services=13 carrier_reads=3 uart_text=327 early=23+5',
          'first_registrations=3 hardware_commands=0')


if __name__ == '__main__':
    main()
