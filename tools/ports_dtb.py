"""Compile one private DVS sensor DTB. It cannot boot a board or replace the live OF tree."""
from profile_dtb import BUS, CLIENT, SENSOR, convert, graft, need, node, once
from baseline import sha

HEIGHT = 128


def profile(ov, dvs, logs):
    board = convert(ov, "dts", "board", logs).decode()
    donor = convert(dvs, "dts", "sensor", logs).decode()
    merged = graft(board, donor)
    # On CSIS v1.2 enforce the full DMA height. The packet field 0x7f in
    # the sensor register file stays unchanged. No short-frame mode.
    module = node(merged, SENSOR)
    module = once(module, node(module, "mode1", 3), "")
    module = once(module, "\n\t\tphandle = <0x195>;", "")
    mode = node(module, "mode0", 3)
    need(mode.count("0x7f") == 3 and mode.count("0x2000") == 3, "unexpected mode configuration")
    module = once(module, mode, mode.replace("0x7f", hex(HEIGHT)))
    module = once(module, SENSOR, "is_sensor_s5krc1s")
    client = node(node(merged, BUS), CLIENT, 2)
    live_bus = node(board, BUS)
    need('pinctrl-names = "default";' in live_bus and "clock-frequency = <0x61a80>;" in live_bus,
         "CN4 I2C controller")
    # The isolated GPIO descriptor makes the phandle contract visible to dtc.
    # Linux resolves phandles against the live tree. The module checks the
    # actual GPC0 provider, pin and flags before it registers either device.
    source = ("/dts-v1/;\n\n/ {\n"
              '\tcompatible = "e850,dvs-profile-v1";\n'
              "\tdvs-gpio-reference {\n\t\tgpio-controller;\n\t\t#gpio-cells = <0x02>;\n"
              "\t\tphandle = <0xce>;\n\t};\n"
              "\tdvs-vendor {\n\t\tfront_sensor_id = <0x2a>;\n\t};\n"
              "\tdvs-controller {\n\t\t#address-cells = <0x01>;\n\t\t#size-cells = <0x00>;\n" +
              client + "\n\t};\n" + module + "\n};\n").encode()
    def label(raw):
        src = once(raw.decode(), "dvs-gpio-reference {", "dvs_gpc0: dvs-gpio-reference {").encode()
        need(src.count(b"<0xce 0x02 0x01>") == 7, "GPIO bindings")
        return src.replace(b"<0xce 0x02 0x01>", b"<&dvs_gpc0 0x02 0x01>")

    source = label(source)
    data = convert(source, "dtb", "ports", logs)
    text = convert(data, "dts", "ports-back", logs).decode()
    need("ov5647" not in text.lower() and "mode1 {" not in text and
         text.count("mode0 {") == 1 and text.count("0x2000 0x80") == 3 and
         text.count("0xce 0x02 0x01") == 7 and "match_seq {" not in text and
         all(s not in text for s in ("bootargs =", "chosen {", "memory@")), "private DT readback")
    need(data == convert(label(text.encode()), "dtb", "ports-again", logs), "private DT data changed")
    need(not any(logs[tag] for tag in ("ports", "ports-back","ports-again")),
         "private DT diagnostic")
    return source, data


def as_header(data):
    rows = [", ".join(f"0x{b:02x}" for b in data[i:i+16]) for i in range(0,len(data),16)]
    return (f'#define DVS_DTB_HASH "{sha(data)}"\n'
            'static const unsigned char dvs_dtb[] __aligned(8) = {\n\t'
            + ",\n\t".join(rows) + "\n};\n").encode()
