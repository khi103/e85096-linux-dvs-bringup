"""Prepare the no-camera RAM overlay. No serial port or target access."""

import copy
import gzip
import json
from pathlib import Path
import stat
import subprocess

from baseline import INITRD, PINS, record, sha
from profile_dtb import ISOLATED, need, once


HERE = Path(__file__).resolve().parent
POWER = "tools/desktop/e850-power.py"
KINFO = "tools/platform/e850-debug-kinfo.py"
THERMAL = "tools/platform/e850-thermal-policy.py"
INSTALLED_KINFO = "dd4b6981ad2fc19fd14c7b38cdf63b495aea1c13e7e6fb229970d48112518646"
AUTH = "/opt/e850-isp-32dcebb7-25a25ef3/platform/authorized"
BASE_UNIT = "ff018d056d52e474b2871bff19c4737c50649a70b25c33dd47ac939467496ee2"
CAMERA = ("e850-isp", "e850-isp-icon", "e850-camera", "e850-camera-icon")
MASKS = tuple(unit + "@" + instance + ".service" for unit in CAMERA
              for instance in ("", "e850")) + ("e850-hdmi-init.service", "e850-hdmi.service")
BLOCK = "module_blacklist=fimc_is,is_cis_ov5647,is_cis_s5krc1s,dvs,dvs_power"
SELECT = "e850.dvs=isolated-v1"
SNAPSHOT = "bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a"


def encoded(obj):
    return (json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()


def arguments(original):
    words = original.split()
    need(words.count("rdinit=/init") == 1 and words.count("e850.core_test=1") == 1
         and words.count("maxcpus=8") == 1 and words.count("root=/dev/mmcblk0p24") == 1
         and not any(w.startswith(("systemd.", "e850.dvs=", "module_blacklist=")) for w in words),
         "ambiguous base arguments")
    words[words.index("rdinit=/init")] = "rdinit=/dvs-init"
    return " ".join(words + [SELECT, BLOCK] + ["systemd.mask=" + u for u in MASKS])


def common_plan(plan, units, env):
    result = copy.deepcopy(plan)
    need(all(unit in units for unit in MASKS if "@e850" not in unit) and
         "e850-platform.service" not in MASKS, "service inventory")
    result["bootargs"] = arguments(plan["bootargs"])
    bootargs = arguments(env["bootargs"])
    need(result["bootargs"].endswith(" " + bootargs) and len(result["bootargs"]) < 2048
         and len("setenv bootargs '" + bootargs + "'") + 1 < 1024, "argument length or prefix")
    cameras = [v for v in plan["modules"] if v["local"]]
    need([v["name"] for v in cameras] == ["fimc_is", "is_cis_ov5647"], "local platform modules")
    result["modules"] = [v for v in result["modules"] if not v["local"]]
    seen = set(result["baseline"]) | set(result["builtin"])
    for item in result["modules"]:
        name = item["name"]
        need(name not in seen and set(item["depends"]) <= seen and not name.startswith("is_cis_")
             and name != "fimc_is", "platform dependency " + name)
        seen.add(name)
    need(len(result["modules"]) == 19 and result["snapshot_sha"] == SNAPSHOT,
         "isolated platform count or TMU snapshot")
    return result, bootargs


def cut(source, start, end):
    # Anchor at the start of a line. An identical check can also occur inside
    # an inner loop with deeper indentation and must be preserved there.
    left, right = "\n" + start, "\n" + end
    need(source.count(left) == 1, "ambiguous start " + start)
    i = source.index(left)
    need(source.count(right, i) == 1, "ambiguous end " + end)
    return source[:i] + source[source.index(right, i):]


def runtime(files, plan):
    """Preserve the proven startup path except for OV-only consumers."""
    guard = (HERE / "isolated_guard.py").read_text()
    guard += "\ndef isolated_state():\n"
    guard += f"    require_isolation('/', {plan['bootargs']!r}, {ISOLATED!r})\n"
    guard += f"    require_masks({MASKS[1::2][:4] + MASKS[-2:]!r})\n\n"
    src = files["platform/startup.py"].decode()
    src = once(src, "def state(activate):", guard + "def state(activate):")
    src = once(src, "    dt_preflight();paths=files();",
               "    isolated_state();dt_preflight();paths=files();")
    # The original authorization covers only the unchanged common modules.
    src = src.replace("HERE/'authorized'", f"P('{AUTH}')")
    src = cut(src, "            if v['name']=='fimc_is':",
              "            if v['name']=='exynos_devfreq':")
    src = cut(src, "        need((P('/sys/bus/platform/devices/14410000.is_sensor1",
              "        need(P('/dev/fb0')")
    src = cut(src, "        need(any('E850_CAMERA_CORE_READY'",
              "        need(any('No memory group manager is configured'")
    src = once(src, "state(True);mon.drain();npu_status();print('AUTONOMOUS_DRIVER_INIT_PASS",
               "state(True);isolated_state();mon.drain();npu_status();print('DVS_ISOLATED_PLATFORM_PASS")
    need("E850_CAMERA_" not in src and "7-0036" not in src and
         src.count(f"P('{AUTH}')") == 2, "OV loader still active")
    startup = src.encode()
    plan_bytes = encoded(plan)

    # kinfo imports state(), temps() and Monitor from a hash-pinned directory.
    need(sha(files[THERMAL]) == PINS[THERMAL], "thermal migration identity")
    migration = {"__name__": "thermal_policy"}
    exec(compile(files[THERMAL], THERMAL, "exec"), migration)
    installed = migration["migrate"](Path(KINFO).name, files[KINFO])
    need(sha(installed) == INSTALLED_KINFO, "installed kinfo")
    kinfo = once(installed.decode(), "ROOT=P('/opt/e850-platform')", "ROOT=P('/run/e850-dvs')")
    kinfo = once(kinfo, PINS["platform/startup.py"], sha(startup))
    kinfo = once(kinfo, "422772c61eba655d92b2ef4a3dc2b80bda3e37e120d3906d1f4b6fa63af48d16",
                 sha(plan_bytes))
    kinfo = once(kinfo, "    platform['state'](False)",
                 "    platform['state'](False)\n    platform['isolated_state']()")

    # The two disabled platform devices have no runtime_status file. Require
    # actual isolation in place of that one OV-specific test, twice as before.
    power = once(files[POWER].decode(), "def reason():", guard + "def reason():")
    power = cut(power, "    if os.path.lexists('/run/e850-camera/latest')", "    if BUSY.intersection")
    power = once(power, "    if BUSY.intersection",
                 "    try:\n        isolated_state()\n"
                 "    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):\n"
                 "        return 'Cannot verify camera isolation. Keep DC connected.'\n"
                 "    if os.path.lexists('/run/e850-camera/latest'):\n"
                 "        return 'Camera request pending.'\n"
                 "    if BUSY.intersection")
    payload = {"platform.service": (HERE / "isolated-platform.service").read_bytes(),
               "startup.py": startup, "startup-plan.json": plan_bytes,
               "kinfo.py": kinfo.encode(), "power.py": power.encode()}
    for name, data in payload.items():
        if name.endswith(".py"):
            compile(data, name, "exec")
    return payload


def stage_scripts(members, plan, payload):
    args = plan["bootargs"]
    payload["cmdline"] = (args + "\n").encode()
    hashes = {n: sha(b) for n, b in payload.items()}
    hashes["snapshot.ko"] = SNAPSHOT
    payload["manifest"] = "".join(f"{h}  {n}\n" for n, h in sorted(hashes.items())).encode()
    stage = (HERE / "ram-stage.sh.in").read_text()
    for key, value in (("MANIFEST", sha(payload["manifest"])), ("SERVICE", BASE_UNIT),
                       ("SNAPSHOT", SNAPSHOT),
                       ("KINFO", INSTALLED_KINFO), ("POWER", PINS[POWER])):
        stage = once(stage, "@" + key + "@", value)
    storage = members["bin/stage1-storage"].decode()
    need(storage.count("isp_match \"$dest\" " + BASE_UNIT) == 2, "saved service identity")
    storage = cut(storage, "# Single-boot OV trial.", 'log "Handing PID1')
    # With /run and the three bind mounts present, the root is busy. After
    # undoing all moves leave it read-only for the existing ACM recovery path.
    storage = once(storage, '        "$BB" umount "$NR" || hold "Root rollback unmount failed"',
                   '        log "DVS handover cancelled, root retained read-only"')
    storage = once(storage, 'log "Moving mount trees to Debian root"',
                   stage + '\nlog "Moving mount trees to Debian root"')
    # Check the expected DT and command line after the original core and USB
    # setup but before loading MMC. Use exact binary comparisons including NUL.
    checks = ['"$BB" cmp /dvs/cmdline /proc/cmdline || recover "DVS cmdline mismatch"',
              'DT=/sys/firmware/devicetree/base',
              '"$BB" cmp /dvs/profile "$DT/chosen/e850,dvs-profile" || recover "DVS DT mismatch"']
    for path in ISOLATED:
        checks.append(f'"$BB" cmp /dvs/disabled "$DT/{path}/status" || recover "DVS DT active"')
    marker = '/bin/stage1-load mmc || recover "MMC module load failed"'
    storage = once(storage, marker, "\n".join(checks + [marker]))
    need("isp_unit" not in storage and "isp_candidate" not in storage and
         "ov5647" not in storage.lower(), "OV fallback in isolated storage")
    init = once(members["init"].decode(), "exec /bin/stage1-storage", "exec /bin/dvs-storage")
    for script in (init, storage):
        subprocess.run(["/bin/sh", "-n"], input=script.encode(), check=True, timeout=5)
    return {"dvs-init": init.encode(), "bin/dvs-storage": storage.encode()}


def overlay(files, members, cpio, plan):
    payload = runtime(files, plan)
    payload.update({"profile": b"isolated-v1\0", "disabled": b"disabled\0"})
    scripts = stage_scripts(members, plan, payload)
    # New archive members only. Keep the entire installed gzip as the prefix.
    additions = {"dvs": b"", **{"dvs/" + n: b for n, b in payload.items()}, **scripts}
    entries = []
    for inode, (name, data) in enumerate(additions.items(), 2000):
        need(name not in members and not name.endswith((".ko", ".xz", "authorized")), "overlay member")
        mode = stat.S_IFDIR | 0o700 if name == "dvs" else stat.S_IFREG | (0o755 if name in scripts else 0o600)
        fields = [inode, mode, 0, 0, 2 if name == "dvs" else 1, 0, len(data), 0, 1, 0, 0, len(name)+1, 0]
        entries.append((name, name.encode() + b"\0", fields, data))
    entries.append(("TRAILER!!!", b"TRAILER!!!\0", [0] * 13, b""))
    raw = cpio["encode"](entries)
    delta = gzip.compress(raw, compresslevel=9, mtime=0)
    need(gzip.decompress(files[INITRD] + delta) == gzip.decompress(files[INITRD]) + raw,
         "multi-archive boundary")
    check = cpio["parse"](gzip.decompress(delta))
    need({n: b for n, _, _, b in check[:-1]} == additions, "overlay readback")
    return delta, additions


def ram_map(files, isolated, delta, args):
    """Only data for a future independently checked transfer. No U-Boot command execution."""
    kernel, fdt, initrd = 0x80000000, 0x8c000000, 0x8c300000
    base = files[INITRD]
    need(kernel + len(files["Image-r3"]) < fdt and fdt + len(isolated) + 4096 < initrd and
         (initrd + len(base)) % 4 == 0 and initrd + len(base) + len(delta) < 0x90000000,
         "overlap or alignment")
    return {
        "status": "HOST_ONLY_NOT_FOR_BOOT",
        "sensor_enabled": False,
        "uboot_args_in_ram": args,
        "regions": {name: {"address": hex(addr), **record(data)} for name, addr, data in (
            ("Image-r3", kernel, files["Image-r3"]), ("isolated.dtb", fdt, isolated),
            ("base-initrd", initrd, base), ("isolated.cpio.gz", initrd + len(base), delta),
            ("joined-initrd", initrd, base + delta))},
        "masks": list(MASKS),
    }
