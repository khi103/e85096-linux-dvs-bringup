"""Build two host-only DTBs from the pinned OV board and DVS sensor descriptions."""

from collections import Counter
import re
import struct
import subprocess


SENSOR = "is_sensor_s5krc1s@42"
CLIENT = "s5krc1s@10"
BUS = "hsi2c@138C0000"
CORE = "exynos_is@14440000"
PORT = "is_sensor1@14410000"
ISOLATED = (CORE, PORT, SENSOR, BUS + "/" + CLIENT)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def once(source, before, after):
    need(source.count(before) == 1 and before != after, "ambiguous input " + before[:64])
    return source.replace(before, after, 1)


def node(source, name, depth=1):
    """Match an entire node at its exact indentation in dtc's canonical output."""
    indent = "\t" * depth
    start = "\n" + indent + name + " {\n"
    need(source.count(start) == 1, "expected a single node " + name)
    i = source.index(start)
    end = "\n" + indent + "};"
    return source[i:source.index(end, i) + len(end)]


def disable(source, name):
    item = node(source, name, 2 if name == CLIENT else 1)
    if name == CLIENT:
        need("status =" not in item, "unexpected client status")
        replacement = once(item, " {\n", ' {\n\t\t\tstatus = "disabled";\n')
    else:
        before = 'status = "ok";' if name == CORE else 'status = "okay";'
        replacement = once(item, before, 'status = "disabled";')
    return once(source, item, replacement)


def graft(board, donor):
    # The two images use the same sensor phandle and GPIO controller. No other
    # subtree (in particular the older ITMON and DVFS settings) is imported.
    for source, sensor in ((board, "is_sensor_ov5647@36"), (donor, SENSOR)):
        need("phandle = <0x195>;" in node(source, sensor), "sensor phandle")
        need("phandle = <0xce>;" in node(node(source, "pinctrl@139b0000"), "gpc0", 2),
             "GPC0 phandle")
    module = node(donor, SENSOR)
    client = node(node(donor, BUS), CLIENT, 2)
    old_client = node(node(board, BUS), "ov5647@36", 2)
    need('compatible = "samsung,exynos-is-cis-s5krc1s";' in client and
         "reg = <0x10>;" in client and "id = <0x01>;" in client, "DVS I2C client")
    need("sensor_id = <0x2a>;" in module and "bitwidth = <0x08>;" in module and
         "active_width = <0x3c0>;" in module and "active_height = <0x2d0>;" in module,
         "DVS physical geometry")
    mode = node(module, "mode0", 3)
    need("vc0 = <0x00 0x2a 0x2000 0x7f 0x2a 0x00 0x2000 0x7f>;" in mode and
         "common = <0x2000 0x7f 0x1e 0x00 0x00 0x01 0x640 0x02 0x00 0x05 0x00>;" in mode,
         "DVS mode0 RAW8 transport")
    seq = node(module, "power_seq", 2)
    need(seq.count("gpio = <0xce 0x02 0x01>;") == 6 and
         'gpio_mclk = <0xce 0x02 0x01>;' in seq and
         seq.count('pname = "vdd_ldo32";') == 4, "CN4 reset or power differs")
    result = once(board, node(board, "is_sensor_ov5647@36"), module)
    result = once(result, old_client, client)
    result = once(result, 'is_sensor_ov5647 = "/is_sensor_ov5647@36";',
                  'is_sensor_s5krc1s = "/is_sensor_s5krc1s@42";')
    result = once(result, "front_sensor_id = <0xdb>;", "front_sensor_id = <0x2a>;")
    need("ov5647" not in result.lower(), "OV node or symbol remains")
    return result


def convert(data, fmt, name, logs):
    src = "dtb" if fmt == "dts" else "dts"
    run = subprocess.run(["dtc", "-I", src, "-O", fmt], input=data, capture_output=True,
                         timeout=20)
    logs[name] = run.stderr
    need(run.returncode == 0, "dtc failed " + name + " " + run.stderr.decode()[:220])
    return run.stdout


def warnings(raw):
    # dtc sees numeric phandles in the decompiled inputs. Compare diagnostics
    # including the node and property, discarding only source line coordinates.
    normalized = Counter()
    for line in raw.decode().splitlines():
        line = re.sub(r"^<stdin>:[\d.\-]+: ", "", line)
        normalized[line.replace(SENSOR, "is_sensor_ov5647@36")] += 1
    return normalized


def make_profiles(ov, dvs, logs):
    board = convert(ov, "dts", "ov.dts", logs).decode()
    donor = convert(dvs, "dts", "donor.dts", logs).decode()
    need("samsung,exynos3830-static-itmon;" in node(board, "ITMON@0") and
         "is_dvfs {" in node(board, CORE) and "front_preview_cam = <0xa3930>;" in board,
         "missing current platform protection or camera DVFS")
    for name in ("is_sensor0@14400000", "is_sensor2@14420000"):
        need('status = "disabled";' in node(board, name), "inactive sensor port")
    active = graft(board, donor)
    isolated = active
    for path in ISOLATED:
        isolated = disable(isolated, path.split("/")[-1])
    isolated = once(isolated, "\n\tchosen {\n",
                    '\n\tchosen {\n\t\te850,dvs-profile = "isolated-v1";\n')
    results = {}
    for name, text in (("ov-control", board), ("review", active), ("isolated", isolated)):
        blob = convert(text.encode(), "dtb", name + ".dtb", logs)
        check = convert(blob, "dts", name + ".check", logs)
        need(check == text.encode(), "unexpected DT roundtrip " + name)
        # The pinned board has a single empty memory reservation terminator.
        need(struct.unpack_from(">III", blob) == (0xd00dfeed, len(blob), 56) and
             blob[16:32] == ov[16:32] and blob[40:56] == ov[40:56] == bytes(16),
             "DT header, boot CPU or memory reservation changed")
        for suffix in (".dtb", ".check"):
            extra = warnings(logs[name + suffix]) - warnings(logs["ov-control" + suffix])
            need(not extra, "new DT diagnostic " + str(list(extra)[:2]))
        if name != "ov-control":
            results[name] = blob
    return results
