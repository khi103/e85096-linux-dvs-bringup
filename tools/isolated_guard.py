"""Included in the RAM-only platform and shutdown handlers, never a camera loader."""


def require_isolation(root, cmdline, disabled):
    """Use the live DT and kernel state. Missing files and unknown states fail closed."""
    from pathlib import Path

    root = Path(root)
    dt = root / "sys/firmware/devicetree/base"
    if (root / "proc/cmdline").read_text().strip() != cmdline:
        raise RuntimeError("unexpected Linux arguments")
    if (dt / "chosen/e850,dvs-profile").read_bytes() != b"isolated-v1\0":
        raise RuntimeError("unexpected DT profile")
    for path in disabled:
        if (dt / path / "status").read_bytes() != b"disabled\0":
            raise RuntimeError("camera DT node active " + path)
    for name in ("is_sensor_ov5647@36", "hsi2c@138C0000/ov5647@36"):
        if (dt / name).exists():
            raise RuntimeError("OV5647 DT node present")
    for name in ("fimc_is", "is_cis_ov5647", "is_cis_s5krc1s", "dvs", "dvs_power"):
        if (root / "sys/module" / name).exists():
            raise RuntimeError("unexpected camera module " + name)
    for name in ("exynos_itmon", "exynos_thermal", "exynos_acme", "exynos_dm", "ems"):
        if not (root / "sys/module" / name).is_dir():
            raise RuntimeError("missing platform protection " + name)
    if (dt / "ITMON@0/samsung,exynos3830-static-itmon").read_bytes() != b"":
        raise RuntimeError("ITMON table")
    if (root / "sys/fs/ext4/mmcblk0p24/errors_count").read_text().strip() != "0":
        raise RuntimeError("root filesystem errors")
    policies = root / "sys/devices/system/cpu/cpufreq"
    if {p.name for p in policies.glob("policy*")} != {"policy0", "policy4"}:
        raise RuntimeError("CPU frequency policy count")
    for name in ("policy0", "policy4"):
        policy = policies / name
        if (policy / "scaling_governor").read_text().strip() != "schedutil":
            raise RuntimeError("CPU clock policy " + name)
        values = (policy / "scaling_available_frequencies").read_text().split()
        if list(map(int, values)) != [546000, 650000, 806000, 949000, 1053000, 1157000,
                                     1300000, 1456000, 1586000, 1742000, 1846000, 2002000]:
            raise RuntimeError("CPU frequency table " + name)


def require_masks(units):
    import subprocess

    for unit in units:
        text = subprocess.check_output(
            ["/usr/bin/systemctl", "show", unit, "-p", "LoadState", "-p", "ActiveState"],
            text=True, timeout=5)
        if sorted(text.splitlines()) != ["ActiveState=inactive", "LoadState=masked"]:
            raise RuntimeError("OV service not isolated " + unit)
