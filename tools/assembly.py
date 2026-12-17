"""Assemble and inspect private, camera-free boot artifacts. Runs on the host only."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import baseline
from baseline import INITRD, record, sha
import profile_dtb
from profile_dtb import need
import ram_profile as ram

ROOT = HERE.parent


def base_options(parser):
    parser.add_argument("--ov", type=Path, default=ROOT.parent / "e85096-linux-camera-bringup")
    parser.add_argument("--kernel", type=Path, required=True, help="5.10 r3 build with Image and symvers")
    parser.add_argument("--active", type=Path, required=True, help="verified 1517cafd kit")
    parser.add_argument("--rollback", type=Path, required=True, help="previous b6609ba6 initramfs file")


def private_build(label):
    os.umask(0o077)
    dest = ROOT / "build"
    dest.mkdir(mode=0o700, exist_ok=True)
    need(dest.resolve(strict=True) == dest and dest.stat().st_uid == os.getuid()
         and not dest.stat().st_mode & 0o077, "private build directory permissions")
    out = Path(tempfile.mkdtemp(prefix=label + "-", dir=dest))
    print("PRIVATE_BUILD", out.relative_to(ROOT), flush=True)
    return out


def save(path, data, mode=0o600):
    with path.open("xb") as f:
        need(f.write(data) == len(data), "short local write")
    path.chmod(mode)
    need(path.read_bytes() == data, "readback " + path.name)


def read(args):
    return baseline.read_baseline(*(Path(os.path.abspath(p)) for p in
                                    (args.ov, args.kernel, args.active, args.rollback)))


def busybox_check(out, members, additions):
    """Run only --list, argument parser, cmp and sha256sum under ARM emulation."""
    bb = out / "busybox"
    save(bb, members["bin/busybox"], 0o700)
    def command(*argv, data=b""):
        r = subprocess.run(["qemu-aarch64-static", bb, *argv], input=data, capture_output=True,
                           timeout=10, cwd=out)
        need(r.returncode == 0 and not r.stderr, "ARM BusyBox " + str(argv[:1]) + str(r.stderr[:160]))
        return r.stdout
    applets = set(command("--list").decode().splitlines())
    required = set("sh cmp mount mkdir cp sha256sum readlink cut chmod switch_root umount".split())
    need(not required - applets, "missing BusyBox applet " + str(required - applets))
    for n in ("dvs-init", "bin/dvs-storage"):
        command("sh", "-n", data=additions[n])
    save(out / "payload", additions["dvs/profile"])
    command("cmp", "payload", "-", data=additions["dvs/profile"])
    data = (sha(additions["dvs/profile"]) + "  payload\n").encode()
    save(out / "check.sha256", data)
    need(command("sha256sum", "-c", "check.sha256") == b"payload: OK\n", "checksum parser")
    return {"busybox": record(members["bin/busybox"]), "applets": sorted(required)}


def check_masks(out, cmdline):
    generator = Path("/usr/lib/systemd/system-generators/systemd-debug-generator")
    dirs = [out / n for n in ("normal", "early", "late")]
    for d in dirs:
        d.mkdir()
    r = subprocess.run([generator, *dirs], capture_output=True, timeout=10,
                       env={"SYSTEMD_PROC_CMDLINE": cmdline, "PATH": "/usr/bin:/bin"})
    save(out / "generator.stderr", r.stderr)
    need(r.returncode == 0 and not r.stdout and not r.stderr, "systemd generator diagnostic")
    links = {p.name for p in dirs[1].iterdir() if p.is_symlink() and p.readlink() == Path("/dev/null")}
    need(links == set(ram.MASKS) and sum(len(list(d.iterdir())) for d in dirs) == len(links),
         "systemd mask generation")
    return sorted(links)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    base_options(parser)
    args = parser.parse_args()
    out = private_build("isolation")
    files, modules, units, original, env = read(args)
    members, cpio = baseline.initramfs(files, modules)
    logs = {}
    try:
        profiles = profile_dtb.make_profiles(files["ov5647.dtb"], files["dvs.dtb"], logs)
    finally:
        for name, data in logs.items():
            save(out / (name + ".log"), data)
    plan, args = ram.common_plan(original, units, env)
    delta, additions = ram.overlay(files, members, cpio, plan)
    dtb = profiles["isolated"]
    for path, data in (("isolated.dtb", dtb), ("isolated.cpio.gz", delta)):
        save(out / path, data)
    metadata = ram.ram_map(files, dtb, delta, args)
    metadata["baseline"] = {n: record(files[n]) for n in ("ov5647.dtb", "dvs.dtb", INITRD,
                                                             "rollback.cpio.gz", "Module.symvers")}
    metadata["review_only"] = record(profiles["review"])
    metadata["overlay"] = {n: record(d) for n, d in additions.items()}
    metadata["check"] = busybox_check(out, members, additions)
    metadata["host_generator"] = check_masks(out, plan["bootargs"])
    raw = ram.encoded(metadata)
    save(out / "metadata.json", raw)
    print("HOST_ISOLATION_ONLY", sha(raw), record(delta), len(plan["modules"]))


if __name__ == "__main__":
    main()
