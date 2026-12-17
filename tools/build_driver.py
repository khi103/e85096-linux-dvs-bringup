"""Build DVS-only modules under build/. Never install, unload, or write a reference tree."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import assembly
import baseline
from baseline import check_file, record, sha
from profile_dtb import need
from ram_profile import encoded
import ports_dtb

CAMERA = Path("drivers/media/platform/exynos/camera")
CIS = Path("sensor/module_framework/cis")
DRIVER = HERE / "driver"
PROFILE = "3367578bdbf5843861af19d22320011261f5dc3e2b25265cde857d8c26110a99"
IMPORTS = {
    "fimc-is.ko": "5572c5c7a12a40210a84bc039a35fae5fe94d59d3e685ae6504d507558ef7049",
    "is-cis-s5krc1s.ko": "18b11e618f7a994deffbdc9bd1cb0a8ced3e8a52f20b2bc3827779488a15c255",
    "e850-dvs-ports.ko": "bc82c8af5659db487603c9b9fb2f0986f3067ee9dacf679b1296b3d6885802fb",
}
BUILD = {
    ".config": "d484986b42c6ef1d9792d50f613716f3c4393b559e6639f777d15d23e5072d3d",
    "Module.symvers": "8dcb0e4391f0e3afcbcd30f25523fc4cdcdfe9dddee97f33b1dc3e766221efb3",
    "include/config/kernel.release": "a930537968fdc9287f887c23d1a3183aa98a86319d4e0333e2640b4b315162d3",
    "include/generated/autoconf.h": "a0d669cf459eb63a0126681aedd0b6e992355f16f994f4f872a922cee7d20a67",
    "scripts/mod/modpost": "8ce670e605bf062f17389fc779633e39b9e09bcaf43f95665925f203ea50baa0",
}
LLVM = {
    "clang": "41131b03d674645836c23635a7e2ae478bd869b3b3da98204365c06610ec5438",
    "clang-14": "78778caa0f0e5ae1d5d83106b25a9b0b351703206ca4e3d1385d0c54948f6001",
    "ld.lld": "858eaed0308ad1da1d21ff1df1616130cfe4b96f2502fd7099086f9cd48dbb41",
    "llvm-strip": "611dc046eb2bb98d7ec80918355b977540399d38fca972b9d73309ab62fc5512",
}


def pristine(build):
    return {n: check_file(build / n, h) for n, h in BUILD.items()}


def copy_build(source, out, files):
    old = source / "build"
    pins = pristine(old)
    vendor = (old / "source").resolve(strict=True)
    need((vendor / "Makefile").is_file() and vendor.name == "vendor-src" and
         pins["include/config/kernel.release"].decode().strip() == baseline.REL, "kernel source tree")
    flag = b"CONFIG_CAMERA_CIS_S5KRC1S_OBJ=m\n"
    need(pins[".config"].count(flag) == 1 and pins[".config"].replace(flag,b"") == files["kernel.config"],
         "unrelated kernel configuration drift")
    need([p.relative_to(old).as_posix() for p in old.rglob("*") if p.is_symlink()] == ["source"],
         "unexpected symlink in prepared headers")
    shutil.copytree(old, out / "build", symlinks=True)
    pristine(out / "build")
    return vendor


def make(vendor, out, subdir, llvm, label):
    mod = out / subdir
    argv = ["make", "-C", str(vendor), "O=" + str(out / "build"), "ARCH=arm64", "LLVM=1",
            "LLVM_IAS=1", "CROSS_COMPILE=aarch64-linux-gnu-", "CROSS_COMPILE_COMPAT=arm-linux-gnueabi-",
            "CROSS_COMPILE_ARM32=arm-linux-gnueabi-", "TARGET_SOC=s5e3830",
            "KCFLAGS=-D__ANDROID_COMMON_KERNEL__", "M=" + str(mod), "-j2", "modules"]
    env = {"PATH": str(llvm) + ":/usr/bin:/bin", "LANG": "C", "LC_ALL": "C", "HOME": str(out),
           "KBUILD_BUILD_USER": "e850", "KBUILD_BUILD_HOST": "dvs", "TMPDIR": str(out)}
    result = subprocess.run(argv, cwd=out, env=env, capture_output=True, timeout=1200)
    for n, data in (("log",result.stdout),("err",result.stderr),("args",encoded(argv))):
        assembly.save(out / (label + "." + n), data)
    # Eight unused helpers in the unmodified RGB and ISP code of this SoC.
    # Keep every diagnostic. A different message, position, or count stops.
    reviewed = label == "pablo" and sha(result.stderr.replace((str(mod) + "/").encode(), b"")) == (
        "e426ca5e4edee5ba9d9aae47091cb9c9666829ca407494fefe8fb94ce09388c1")
    if reviewed:
        print("REVIEWED_UNUSED_RGB_ISP_HELPERS", 8, sha(result.stderr))
    need(result.returncode == 0 and (not result.stderr or reviewed) and
         not re.search(rb"(?:warning|error):", result.stdout, re.I),
         label + " build diagnostics " + result.stderr[:560].decode(errors="replace"))
    pristine(out / "build")


def strip(llvm, src, out):
    need(src.is_file() and not src.is_symlink() and not out.exists(), "module source")
    r = subprocess.run([llvm / "llvm-strip", "--strip-debug", "-o", out, src],
                       capture_output=True, timeout=90)
    need(r.returncode == 0 and not r.stderr and not r.stdout, "llvm-strip")
    versions = subprocess.check_output(["modprobe", "--dump-modversions", out], timeout=10)
    need(sha(b"".join(sorted(versions.splitlines(keepends=True)))) == IMPORTS[out.name],
         "unexpected imports or symbol versions " + out.name)
    return record(out.read_bytes())


def ports(files, out, vendor, llvm):
    logs = {}
    try:
        source, data = ports_dtb.profile(files["ov5647.dtb"], files["dvs.dtb"], logs)
    finally:
        for k, v in logs.items():
            assembly.save(out/(k+".dtc.log"), v)
    need(sha(data) == PROFILE, "private DTB identity")
    assembly.save(out/"ports.dts", source)
    assembly.save(out/"ports.dtb", data)
    target = out / "ports"
    target.mkdir()
    assembly.save(target/"dvs-blob.h", ports_dtb.as_header(data))
    assembly.save(target/"Makefile", b"obj-m := e850-dvs-ports.o\n")
    for file in ("e850-dvs-ports.c","e850-dvs-profile.h"):
        assembly.save(target / file, (DRIVER / file).read_bytes())
    make(vendor, out, "ports", llvm, "ports")
    name = "e850-dvs-ports.ko"
    return {name: strip(llvm, target/name, out/name), "ports.dtb": record(data)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    assembly.base_options(parser)
    parser.add_argument("--source", type=Path, required=True, help="paired DVS external module tree")
    parser.add_argument("--llvm", type=Path, required=True, help="clang r450784e bin directory")
    parser.add_argument("--setfile", type=Path, help="lawfully obtained register table")
    args = parser.parse_args()
    out = assembly.private_build("driver")
    source = Path(os.path.abspath(args.source))
    llvm = args.llvm.resolve(strict=True)
    need(source.resolve(strict=True) == source and " " not in str(out), "source/build path")
    for name, expected in LLVM.items():
        need(sha((llvm / name).read_bytes()) == expected, "LLVM " + name)
    files, modules, _, plan, _ = assembly.read(args)
    for suffix, digest in (
        ("protected","c918cb781b75b1d2dc0682b8c60a855fb744dcee6b942306fda57c3322ee51e6"),
        ("exported","8ce4500134c956e0c942017529adc99260312d80ac8c08a8e04256d92a2f88c8"),
    ):
        data = check_file(Path(os.path.abspath(args.kernel))/"kernel"/f"gki_module_{suffix}.h", digest)
        need(b" = {\n};" in data, "GKI symbol policy changed")
    vendor = copy_build(source, out, files)
    result = ports(files, out, vendor, llvm)
    symbols = baseline.symbols(files["Module.symvers"], {4,5})
    result["e850-dvs-ports.ko"]["abi"] = baseline.module_abi(
        out/"e850-dvs-ports.ko", "e850_dvs_ports", symbols, 25, [], "")
    if args.setfile:
        import build_pablo
        result.update(build_pablo.provider(source, out, vendor, llvm, args.setfile, modules, symbols, plan))
    pristine(source / "build")
    raw = encoded(result)
    assembly.save(out / "modules.json",raw)
    print("HOST_MODULES_ONLY",sha(raw),json.dumps(result,sort_keys=True))


if __name__ == "__main__":
    main()
