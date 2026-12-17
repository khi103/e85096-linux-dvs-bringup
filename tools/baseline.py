"""Read-only inventory of the 74bba0b platform and the last paired DVS build."""

import csv
import gzip
import hashlib
import io
import json
import lzma
import os
from pathlib import Path
import re
import stat
import subprocess
import tarfile
import zlib

from profile_dtb import need


REVISION = "74bba0b3289ffc761673adaab732f4a1a10777a5"
REL = "5.10.157-debian-r3-g3b6b9ca51034-dirty"
KIT = "/boot/e850-r3-tmu-trial/"
INITRD = "trial-initramfs.cpio.gz"
PROVIDER = "284f77c9ce9e6cf9f9e606a7bc219adc8259d04844ae34fb70002563e128e949"
CIS = "3aac686f0949fcd8b046854bff4a868a5f1e6325a5420df8c29d4013e368338a"
SYMVERS = "cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6"
ROLLBACK = "b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643"
PLATFORM = "release/ov5647/"
PINS = {
    "boot-files.tsv": "b6653a63001a2fb494bf3a7af4856c413e299aacf3b283273e1550b509289151",
    "initramfs-files.tsv": "588b60716419c7d655ac6ee3a7814fb58e60c46ee2142cee5348151006d66d47",
    "modules.tsv": "74e0f7ae1d71ee24d5b2900f4e4413ec04c23ce7afa1f30690680dd8fc7d6fe9",
    "services.tsv": "8e0f19c34b4daf10cd6f2aefe4977f25e549d825f1788caad512668cc4996eb7",
    "platform/uboot-reference.txt": "af493d3fe9effba26b1bfffda2c983eb569d8fd6d5ce5d433d5a226ca5c866c8",
    "platform/startup-plan.json": "e6ac98335ac9f6ebca48073a86a36631868ed45b5cf7e3764edaa5492d225a9a",
    "platform/startup.py": "c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f",
    "tools/platform/e850-debug-kinfo.py": "7717b8a93a16684f2c37273c4ec662bca5a509f236cffe074bb55de6e00720d8",
    "tools/platform/e850-thermal-policy.py": "7b1cc45b8b7ea04f1d7ecc69cbfb7620fb435f2bc5b1319bbad34e1c14277efb",
    "tools/desktop/e850-power.py": "b5b79c59f41a9411e9e06f5b68f593b4211a8182f30cc876fefab31b03f9a79f",
    "tools/debian-rootfs/e850-fix-storage-initramfs.py":
        "14c35f348390aa486be907226ea20756f0be6603ec7d66ae56dfd8389f95a6b0",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def record(data):
    return {"bytes": len(data), "sha256": sha(data), "crc32": f"{zlib.crc32(data):08x}"}


def check_file(path, digest, size=None):
    path = path.absolute()
    need(path.resolve(strict=True) == path and stat.S_ISREG(path.lstat().st_mode),
         "input is missing, redirected or not a file " + path.name)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
        info = os.fstat(f.fileno())
        need(stat.S_ISREG(info.st_mode) and 0 < info.st_size <= 64 << 20 and
             (size is None or info.st_size == size), "wrong size " + path.name)
        raw = f.read(info.st_size + 1)
    need(len(raw) == info.st_size and sha(raw) == digest, "hash mismatch " + path.name)
    return raw


def reference(repo, name, digest):
    path = name if name.startswith("tools/") else PLATFORM + name
    data = subprocess.check_output(
        ["git", "--no-optional-locks", "-C", repo, "cat-file", "blob", REVISION + ":" + path],
        timeout=15)
    need(sha(data) == digest, "baseline reference mismatch " + path)
    return data


def table(raw, key, count):
    rows = list(csv.DictReader(raw.decode().splitlines(), delimiter="\t"))
    indexed = {row[key]: row for row in rows}
    need(len(rows) == len(indexed) == count, "table membership " + key)
    return indexed


def read_baseline(repo, kernel, snapshot, rollback):
    files = {name: reference(repo, name, pin) for name, pin in PINS.items()}
    boot = table(files["boot-files.tsv"], "path", 21)
    modules = table(files["modules.tsv"], "module", 77)
    units = table(files["services.tsv"], "unit", 17)
    need({n for n, r in boot.items() if r["use"] == "부팅"} ==
         {"/boot/Image-r3", KIT + "ov5647.dtb", KIT + INITRD}, "boot triplet")
    for name, row in boot.items():
        if name == "/boot/Image-r3":
            key, path = "Image-r3", kernel / "arch/arm64/boot/Image"
        else:
            need(name.startswith(KIT), "unexpected boot prefix")
            key = name[len(KIT):]
            path = snapshot / key
        files[key] = check_file(path, row["sha256"], int(row["bytes"]))
    files["rollback.cpio.gz"] = check_file(rollback, ROLLBACK, 2764600)
    files["Module.symvers"] = check_file(kernel / "Module.symvers", SYMVERS)
    files["kernel.config"] = check_file(
        kernel / ".config", "ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777")
    config = files["kernel.config"].decode().splitlines()
    need({"CONFIG_RD_GZIP=y", "CONFIG_CMDLINE_EXTEND=y", "CONFIG_MODVERSIONS=y"} <= set(config),
         "kernel config")
    env = dict(line.split("=", 1) for line in files["platform/uboot-reference.txt"].decode().splitlines())
    plan = json.loads(files["platform/startup-plan.json"])
    need(plan["release"] == REL and env["bootdelay"] == "5" and
         plan["bootargs"].endswith(" " + env["bootargs"]), "cmdline or baseline")
    need(len(plan["modules"]) == 21 and plan["snapshot_sha"] ==
         modules["e850_tmu_init_read"]["file_sha256"], "platform plan")
    for item in plan["modules"]:
        row = modules[item["name"]]
        need(row["phase"] == "platform" and row["file_sha256"] == item["sha256"]
             and int(row["file_bytes"]) == item["bytes"], "platform " + row["module"])
    return files, modules, units, plan, env


def initramfs(files, modules):
    # Only the two pure newc helpers from the exact historical tool are used.
    name = "tools/debian-rootfs/e850-fix-storage-initramfs.py"
    need(sha(files[name]) == PINS[name], "untrusted archive parser")
    cpio = {"__name__": "pinned_newc"}
    exec(compile(files[name], name, "exec"), cpio)
    entries = cpio["parse"](gzip.decompress(files[INITRD]))
    members = {n: (f, data) for n, _, f, data in entries if stat.S_ISREG(f[1])}
    inventory = table(files["initramfs-files.tsv"], "path", 74)
    empty = "lib/modules/" + REL + "/modules.devname"
    need(members.keys() == inventory.keys() | {empty} and members[empty][1] == b"",
         "initramfs inventory")
    for n, item in inventory.items():
        f, data = members[n]
        need((stat.S_IMODE(f[1]), f[2], f[3], len(data), sha(data)) ==
             (int(item["mode"], 8), int(item["uid"]), int(item["gid"]),
              int(item["bytes"]), item["sha256"]), "initramfs " + n)
    early = [m for m in modules.values() if m["phase"] == "initramfs"]
    need(len(early) == 48, "early module count")
    for item in early:
        payload = members[item["path"]][1]
        need(sha(payload) == item["file_sha256"], "early module " + item["module"])
    return {n: data for n, (_, data) in members.items()}, cpio


def symbols(lines, fields):
    result = {}
    for line in lines.decode().splitlines():
        parts = line.split()
        need(len(parts) in fields and re.fullmatch("0x[0-9a-fA-F]{8}", parts[0])
             and parts[1] not in result, "duplicate or malformed symbol")
        result[parts[1]] = (int(parts[0], 16), *parts[2:])
    return result


def module_abi(path, name, symvers, count, depends, softdep):
    def query(*command):
        p = subprocess.run([*command, path], capture_output=True, timeout=15, check=True)
        need(not p.stderr, "module metadata diagnostic " + name)
        return p.stdout

    def field(key):
        return query("modinfo", "-F", key).decode().strip()

    header = path.read_bytes()[:20]
    need(header[:6] == b"\x7fELF\x02\x01" and header[16:20] == b"\x01\x00\xb7\x00",
         "not AArch64 REL " + name)
    need(field("name") == name and field("vermagic") == REL + " SMP preempt mod_unload modversions aarch64"
         and not field("signer") and not field("firmware") and field("softdep") == softdep,
         "module metadata " + name)
    names = field("depends").replace("-", "_")
    need((set(names.split(",")) if names else set()) == set(depends),
         "module dependencies " + name)
    imports = symbols(query("modprobe", "--dump-modversions"), {2})
    need(len(imports) == count and "module_layout" in imports and
         all(k in symvers and symvers[k][0] == crc for k, (crc,) in imports.items()),
         "module import CRC " + name)
    owners = {Path(symvers[k][1]).name.replace("-", "_") for k in imports}
    need(owners == set(depends) | {"vmlinux"}, "import owner " + name)
    result = {"imports": count, "owners": sorted(owners), "softdep": softdep}
    if name == "fimc_is":
        exports = symbols(query("modprobe", "--show-exports"), {2})
        want = {k: (v[0],) for k, v in symvers.items() if v[1].endswith("/fimc-is")}
        need(len(want) == 52 and exports == want, "provider export CRC")
        result["exports"] = len(exports)
    return result


def audit_dvs(files, modules, provider, legacy, out):
    # Neither retained XZ is taken as a boot input. Only inspect verified bytes.
    previous = lzma.decompress(files["dvs/fimc-is.ko.xz"])
    cis = lzma.decompress(files["dvs/is-cis-s5krc1s.ko.xz"])
    need(sha(previous) == "39381890e63fbc5419efa3b49ed8d328496f2a8c9ab384cd525766a9be11ce33"
         and sha(cis) == CIS, "retained modules")
    old = check_file(legacy, "9d0d410990512dd0034bb1d3a27d7bfa4ab8222645dabcb8162e6a9b26396a04")
    with tarfile.open(fileobj=io.BytesIO(old), mode="r:gz") as archive:
        profile = json.load(archive.extractfile("boot-profile.json"))
        plan = json.load(archive.extractfile("startup-plan.json"))
        need(sha(archive.extractfile("fimc-is.ko").read()) ==
             "d914f0b7815f1925fb9f7c10b61210c5a0b3b0e4f104a73f37a13288d6985df4"
             and archive.extractfile("is-cis-s5krc1s.ko").read() == cis
             and archive.extractfile("dvs.dtb").read() == files["dvs.dtb"], "legacy artifacts")
    need("systemd.mask=e850-platform.service" in profile["linux_args"].split()
         and profile["boot_files"][-1]["sha256"] != sha(files[INITRD])
         and plan["snapshot_sha"] != modules["e850_tmu_init_read"]["file_sha256"],
         "unexpected legacy profile")
    symvers = symbols(files["Module.symvers"], {4, 5})
    legacy_mods = {m["name"]: m for m in plan["modules"]}
    current = json.loads(files["platform/startup-plan.json"])
    provider_spec, = [m for m in current["modules"] if m["name"] == "fimc_is"]
    need(legacy_mods["fimc_is"]["softdep"] == provider_spec["softdep"]
         and not legacy_mods["is_cis_s5krc1s"]["softdep"], "legacy module softdep")
    review = out / "review"
    review.mkdir()
    abi = {}
    for filename, data, name, count, deps in (
        ("fimc-is.ko", check_file(provider, PROVIDER, 7652416), "fimc_is", 309,
         modules["fimc_is"]["depends"].split(",")),
        ("is-cis-s5krc1s.ko", cis, "is_cis_s5krc1s", 24, ["fimc_is"]),
    ):
        path = review / filename
        with path.open("xb") as dst:
            dst.write(data)
        check_file(path, sha(data), len(data))
        abi[name] = module_abi(path, name, symvers, count, deps, legacy_mods[name]["softdep"])
    return {"abi": abi, "old_initrd": profile["boot_files"][-1]["sha256"],
            "old_snapshot": plan["snapshot_sha"], "retained_provider": record(previous),
            "historical_package": record(old), "activation": "blocked"}
