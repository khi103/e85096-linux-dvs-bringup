"""Pure host regressions. Never open the board, a tty, or a block device."""
from pathlib import Path
import base64
import json
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import acm
from device_health import APM, EXTRA, archived_rows, irq_counts, join_records, thermal
from device_health import early_mmc, verify_wifi_summary
import isolated_guard as guard
from profile_dtb import ISOLATED
import ram_profile as ram


class KernelTests(unittest.TestCase):
    def setUp(self):
        self.rows = [f"6,{i},120,-;record\n".encode() for i in range(6)]

    def join(self, supplied):
        seq = iter(supplied)
        def pull():
            entry = next(seq, BlockingIOError())
            if isinstance(entry, BaseException):
                raise entry
            return entry
        return list(join_records(self.rows[:4], pull, {"rotated": []}))

    def test_archive(self):
        self.assertEqual(archived_rows(b"".join(self.rows)), self.rows)
        for data in (b"".join(self.rows[1:]), b"".join(self.rows)[:-1], b"prefix\n" + self.rows[0]):
            with self.assertRaises(RuntimeError):
                archived_rows(data)

    def test_overlap(self):
        self.assertEqual(self.join([self.rows[0], BrokenPipeError(), *self.rows[2:]]), self.rows[4:])
        for stream in ([], [self.rows[0]], self.rows[4:], self.rows[3:4] + [BrokenPipeError()],
                       [self.rows[3], self.rows[5]], [self.rows[3], self.rows[3]],
                       [self.rows[2][:-2]+b"!\n",self.rows[3]], [OSError("I/O")]):
            with self.subTest(stream=stream), self.assertRaises((RuntimeError, OSError)):
                self.join(stream)

    def test_known_apm(self):
        row = "wlbt: 1111FFFF APM IPC -- CMD 10 VALID !"
        self.assertTrue(APM.fullmatch(row))
        for other in (row+" error", row.lower(), row.replace("10", "99"), row.replace("VALID", "INVALID")):
            self.assertIsNone(APM.fullmatch(other))

    def test_pending_irq(self):
        mounts='/dev/mmcblk0p24 / ext4 rw,noatime 0 0'
        latency=b'4,1,1100,-;dwmmc_exynos 12100000.dwmmc0: Unexpected interrupt latency\n'
        tail=b' SUBSYSTEM=platform\n DEVICE=+platform:12100000.dwmmc0\n'
        mounted=b'6,2,1300,-;EXT4-fs (mmcblk0p24): re-mounted. Opts: (null)\n'
        def check(row=latency,after=mounted,root=mounts,errors='0',first=self.rows[0]):
            return early_mmc([first,row,after],root,errors)
        self.assertEqual(check(),1)
        self.assertEqual(check(latency+tail),1)
        for row in (latency+tail+b' unknown\n',latency.replace(b'4,1',b'3,1'),
                    latency.replace(b'4,1',b'4,2'),latency.replace(b'dwmmc0',b'dwmmc2')):
            self.assertIsNone(check(row))
        for bad in (b'',latency,mounted+b'JBD2: abort\n',mounted+b'EXT4-fs warning\n',
                    mounted+b'mmc0: error -110\n',mounted+b'I/O error, dev mmcblk0\n'):
            self.assertIsNone(check(after=bad))
        self.assertIsNone(check(first=mounted))
        self.assertIsNone(check(errors='1'))
        self.assertIsNone(check(root=mounts.replace('rw','ro')))
        self.assertIsNone(check(root=mounts.replace('p24','p22')))
        self.assertIsNone(early_mmc(self.rows,mounts,'0'))

    def test_pending_corroboration(self):
        ok=('WLAN_KMSG_EARLY_MMC_REVIEW seq=1217\nWLAN_KMSG_REVIEW seq=1217 priority=4\n'
            'WLAN_KMSG_SUMMARY apm_progress=7 review=1\nWLAN_DRIVER_READY channel=1')
        verify_wifi_summary(ok,7,1217)
        verify_wifi_summary(ok.split('\n',2)[2].replace('review=1','review=0'),7,None)
        for line in (ok.replace('1217','1218'),ok.replace('priority=4','priority=3'),
                     ok.replace('review=1','review=0'),ok+'\nWLAN_MMC_PENDING seq=1400',
                     ok.split('\n',1)[1],ok+'\n'+ok,ok.replace('channel=1','channel=2')):
            with self.assertRaises(RuntimeError):
                verify_wifi_summary(line,7,1217)
        with self.assertRaises(RuntimeError):
            verify_wifi_summary(ok,7,None)

    def test_faults(self):
        for line in ("BUCK[2] OCP IRQ", "CSIS_ERR_VRESOL_MISMATCH", "CSIS_ERR_CRC_XXX",
                     "DTP detected", "Buffer I/O error", "EXT4-fs error", "ITMON fatal"):
            self.assertIsNotNone(EXTRA.search(line))

    def test_counts(self):
        self.assertEqual(irq_counts("19: 0 0 0 0 0 0 0 1  pmic BUCK_OCP_IRQ")["BUCK_OCP_IRQ"], [1])
        with self.assertRaises(RuntimeError):
            irq_counts("1: 0 0 0 BB_OCP_IRQ")


class HostCases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_thermal(self):
        for i, zone in enumerate(("LITTLE0", "LITTLE1", "G3D")):
            base = f"thermal_zone{i}/"
            self.write(base + "type", (zone + "_THERMAL").encode())
            self.write(base + "mode", b"enabled")
            self.write(base + "temp", b"75999")
        self.assertEqual(thermal(self.root)["G3D"], 75999)
        for temp in (b"76000", b"10000", b"4999", b"-1", b"", b"76543"):
            self.write(base+"temp", temp)
            with self.assertRaises((ValueError, RuntimeError)):
                thermal(self.root)

    def test_isolation(self):
        dt = "sys/firmware/devicetree/base/"
        self.write("proc/cmdline", b"test\n")
        self.write(dt+"chosen/e850,dvs-profile", b"isolated-v1\0")
        self.write(dt+"ITMON@0/samsung,exynos3830-static-itmon", b"")
        for key in ISOLATED:
            self.write(dt+key+"/status", b"disabled\0")
        for driver in ("exynos_itmon","exynos_thermal","exynos_acme","exynos_dm","ems"):
            (self.root/"sys/module"/driver).mkdir(parents=True)
        self.write("sys/fs/ext4/mmcblk0p24/errors_count", b"0")
        for policy in ("policy0","policy4"):
            path = "sys/devices/system/cpu/cpufreq/" + policy + "/"
            self.write(path+"scaling_governor", b"schedutil")
            self.write(path+"scaling_available_frequencies",
                       b"546000 650000 806000 949000 1053000 1157000 "
                       b"1300000 1456000 1586000 1742000 1846000 2002000")
        def check():
            guard.require_isolation(self.root, "test", ISOLATED)
        check()
        for key in ISOLATED:
            self.write(dt+key+"/status", b"okay\0")
            with self.assertRaises(RuntimeError):
                check()
            self.write(dt+key+"/status", b"disabled\0")
        self.write("sys/module/fimc_is/version", b"1")
        with self.assertRaises(RuntimeError):
            check()

    def test_cmdline_ambiguity(self):
        line = "maxcpus=8 rdinit=/init root=/dev/mmcblk0p24 e850.core_test=1"
        self.assertIn(ram.BLOCK, ram.arguments(line))
        for clash in (" rdinit=/init", " e850.dvs=x", " systemd.mask=unknown", " module_blacklist=x"):
            with self.assertRaises(ValueError):
                ram.arguments(line+clash)

    def test_serial_receipt(self):
        data = base64.b64encode(json.dumps({"ok": True}).encode())
        good = (b"ACM_DEVICES=1;FTDI_DEVICES=0\nSTEP=0:0\nSTEP=1:0\nDVS_DATA "+data+
                b"\nSTEP=2:0\nPHASE=COMPLETE\n")
        def parse(packet, err=b""):
            return acm.parse(subprocess.CompletedProcess([], 0, packet, err), 3)
        self.assertEqual(parse(good), {"ok": True})
        for packet, err in ((good.replace(b"STEP=0:0",b"STEP=0:1"),b""), (good,b"#< CLIXML"),
                            (good+b"extra\n", b""), (good.replace(b"STEP=1:0\n", b""), b"")):
            with self.assertRaises(ValueError):
                parse(packet,err)


if __name__ == "__main__":
    unittest.main()
