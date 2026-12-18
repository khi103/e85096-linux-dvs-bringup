"""Strict, single-sensor Pablo build transformations. Input source trees stay read-only."""
import os
from pathlib import Path
import re

from assembly import save
from baseline import check_file, module_abi, record, sha
from build_driver import CAMERA, CIS, DRIVER, make, strip
from profile_dtb import need, once
from ram_profile import encoded

SETFILE = "70188f285db1dd93e261297774367ff6e032ef14127bc10d20ed2c2ec05f55d2"
PORT = "sensor/module_framework/modules/is-device-module-base.c"
HW = "sensor/csi2/is-hw-csi-v1_2.c"
VENDOR = "vendor/default/is-vender.c"
POWER = "ischain/setup-is-module.c"
PINS = {
    "is-device-sensor_v2.c": "455a3bc41d8bad638ac48ce984e9c16b4f559708c6b852727cc0ce014f7bf313",
    "is-groupmgr.c": "bb7b90b4504cf6b05582e206c7d03c66afbcae7d04a7d488a0cf6f92c0af1ed5",
    POWER: "4ade6bc0a1863976287a3d1dc9a0fba03731e1fd4ac0b291c90b2e3b046b04aa",
    "is-video.c": "a51d73cb7ebc8b3773d7aba514f7a85b6f81cfb5fddad5e2cd2c3a35b6d1f49f",
    "is-video-ssvc0.c": "afdcc656309a08215d9312aeb206e2cb2d37facfc9a36be5a36bdc9418be7992",
    "is-device-ischain.c": "f7c1bdb31c34b3566301dadbab4ff3242938bf25b410c59592453ee6d6fb6077",
    "Makefile": "f3ccdd324d47f43cd3c59c6709a1eae1687d065701ef418ca8f049ba931dd1b4",
    "is-dt.c": "38853024665948eab11e2e9389629db69f36e38bc7be9c18315d261a8bf4ae56",
    PORT: "da2a04a27b0d0745a02b65851e519c1bfe53611c0c53fdbeaf02d1b4822f1b94",
    "is-i2c-config.c": "d10b8143d8f26057b49e642630937e511de75708edbd5a7012fbf1c0fc186be9",
    VENDOR: "a265e572657b1023b88879b23253a20304f4f753f9a31950a7531103a4cfc28b",
    HW: "9a107c077108b612359e9d51c79d5faae6bef77aeb91e1c3862e4fb50371de81",
    "is-device-csi_v4.c": "16415ffe78a1f6a6a6a6225c0e278af5bab798ea4a9303518361e817118789cc",
    "is-device-csi.h": "63f9caa84fa98fb2374242248dc8affd0ef99f16cae2c9d82b3f14f41b7ad052",
    "sensor/csi2/is-hw-csi-v1_2.h": "9510f13466ee887ba80095cb16755f3a2fbe5b264a2c258fcadc0ae9345683ff",
    "sensor/module_framework/cis/is-cis-s5krc1s.h":
        "4918873c05644280662693bbacad22baaf8cfb24735dcb8a077734f28cb25ab8",
}


def span(src, start, end, replacement):
    need(src.count(start) == 1, "start anchor " + start)
    i = src.index(start)
    j = src.index(end, i+len(start))
    return src[:i] + replacement + src[j:]


def port_driver(src):
    src = span(src, "static const struct of_device_id exynos_is_sensor_module_match[]",
               "struct platform_driver sensor_module_driver = {", "")
    src = once(src, '"FIMC-IS-SENSOR-MODULE"', 'DVS_PORT_NAME')
    src = once(src, ".of_match_table = exynos_is_sensor_module_match,",
               ".suppress_bind_attrs = true,")
    src = once(src, "\tdev = &pdev->dev;\n\n#ifdef CONFIG_OF\n\tis_module_parse_dt(dev, module_callback);",
               '''	dev = &pdev->dev;
	if (dev->of_node || strcmp(dev_name(dev), DVS_PORT_NAME) ||
	    !dvs_valid(dev_get_platdata(dev)))
		return -ENODEV;
#ifdef CONFIG_OF
	ret = is_module_parse_dt(dev, module_callback);
	if (ret)
		return ret;''')
    src = once(src, "pdata = dev_get_platdata(dev);\n\tdevice = &core->sensor[pdata->id];",
               '''pdata = dev_get_platdata(dev);
	if (!pdata || pdata->id != DVS_PORT || pdata->sensor_id != DVS_ID ||
	    !core->sensor[DVS_PORT].pdata ||
	    atomic_read(&core->sensor[DVS_PORT].module_count))
		return -ENODEV;
	device = &core->sensor[pdata->id];''')
    src = span(src, "\tatomic_inc(&device->module_count);\n\n\ts = pinctrl_lookup_state",
               '\tprobe_info("%s(%d)\\n", __func__, ret);',
               r'''	s = pinctrl_lookup_state(pdata->pinctrl, "release");
	if (IS_ERR(s))
		return PTR_ERR(s);
	ret = pinctrl_select_state(pdata->pinctrl, s);
	if (ret)
		return ret;
	atomic_inc(&device->module_count);
	pr_info("E850_DVS_PORT_READY device_id=1 sensor=42\n");
''')
    return once(src, "\tkfree(pdata);\n\n\treturn ret;", "\tdev->platform_data = NULL;\n\tkfree(pdata);\n\n\treturn ret;")


def module_data(src):
    src = once(src, '\tFIMC_BUG(!dev->of_node);\n\n\tdnode = dev->of_node;',
               '''	if (dev->of_node || !dvs_valid(dev_get_platdata(dev)))
		return -ENODEV;
	dnode = ((struct e850_dvs_profile *)dev_get_platdata(dev))->sensor;''')
    src = once(src, 'of_find_node_by_name(dnode, "eeprom")', 'of_get_child_by_name(dnode, "eeprom")')
    # Resolving an OF reference is passive. Only the stream owner acquires reset.
    src = span(src, '\tif (gpio_is_valid(gpio_mclk)) {',
               '\tfor_each_child_of_node(dnode, sn_np) {',
               '\tif (!gpio_is_valid(gpio_mclk))\n\t\treturn -EINVAL;\n\n')
    src = once(src, '\t\t\t\tgpio_request_one(gpio, GPIOF_OUT_INIT_LOW, "CAM_GPIO_OUTPUT_LOW");\n'
               '\t\t\t\tgpio_free(gpio);', '')
    src = once(src, '\t\t\tif (gpio_is_valid(gpio)) {\n\t\t\t\tpin->pin = gpio;',
               '''			if (of_find_property(node_table[i], "gpio", NULL) && gpio != gpio_mclk) {
				kfree(node_table);
				kfree(node_num);
				return -EINVAL;
			}
			if (gpio_is_valid(gpio)) {
				pin->pin = gpio;''')
    i = src.index('int is_module_parse_dt(')
    j = src.index('#ifdef CONFIG_SPI',i)
    part = src[i:j]
    part = once(part, 'probe_err("devm_pinctrl_get is fail");',
                'ret = PTR_ERR(pdata->pinctrl);\n\t\tprobe_err("devm_pinctrl_get is fail");')
    part = once(part, '\tdev->platform_data = pdata;',
                '\tkfree(dev->platform_data); /* platform_device_register_data copy */\n\tdev->platform_data = pdata;')
    part = once(part, 'p_err:\n\tkfree(pdata);\n\treturn ret;',
                'p_err:\n\tkfree(pdata);\n\treturn ret ? ret : -EINVAL;')
    return src[:i]+part+src[j:]


def i2c_config(src):
    # The bus has exactly one state. Validate its live controller and identity.
    src = span(src, '\tbool ov5647_default = false;', '\tpinctrl_i2c = devm_pinctrl_get_select',
               '''	const char *name;

	if (!client || !client->adapter || client->addr != DVS_ADDR ||
	    client->adapter->nr != DVS_BUS || strcmp(client->name, DVS_CIS_NAME) ||
	    !dvs_valid(dev_get_platdata(&client->dev)))
		return -ENODEV;
	i2c_dev = client->dev.parent->parent;
	if (!i2c_dev || !i2c_dev->of_node ||
	    of_property_count_strings(i2c_dev->of_node, "pinctrl-names") != 1 ||
	    of_property_read_string(i2c_dev->of_node, "pinctrl-names", &name) ||
	    strcmp(name, "default"))
		return -EINVAL;
	strcpy(pin_ctrl, "default");
''')
    return once(src, "\t\tif (ov5647_default)\n\t\t\tret =", "\t\tret =")


def guard_csi(src):
    src = span(src, '/* e850: 1 = a CRC error', '#define E850_CSI_CRC', r'''/* Fixed limits. Readback is available. Module arguments cannot disable checks. */
static int dvs_deny_override(const char *v, const struct kernel_param *p)
{
	return -EPERM;
}
static const struct kernel_param_ops dvs_counter_ops = {
	.set = dvs_deny_override,
	.get = param_get_uint,
};
''')
    for n in ("crc_keep", "crc_count", "err_stop", "speed", "settle"):
        key = "e850_csi_" + n
        perm = "0444" if n == "crc_count" else "0644"
        src = once(src, f"module_param({key}, uint, {perm});",
                   f"module_param_cb({key}, &dvs_counter_ops, &{key}, 0444);")
    need("static uint e850_csi_err_stop = CSI_ERR_COUNT;" in src and
         "static uint e850_csi_crc_keep;" in src and "e850_csi_crc_count++;" in src, "CSI protection")
    return span(src, "\t\t/* Caller owns the VC framemgr lock.", "\t\tcsi_s_buf_addr(csi, frame, vc);",
                '''		/* Both the VC and leader framemgr locks are held. The start IRQ
		 * disarms CTRL, ACT_CTRL still belongs to the active buffer. */
		struct is_frame *pending = peek_frame(framemgr, FS_PROCESS);
		u32 __iomem *reg = csi->vc_reg[csi->scm][vc];
		if (frame->state != FS_REQUEST || csi->dma_batch_num != 1 ||
		    csi->f_id_dec || test_bit(IS_SUBDEV_VOTF_USE, &dma_subdev->state))
			return -EINVAL;
		if (!test_bit(CSIS_START_STREAM, &csi->state))
			return -EAGAIN;
		ret = dvs_can_arm(framemgr->queued_count[FS_PROCESS],
			atomic_read(&csi->vvalid), csi_hw_g_output_dma_enable(reg, vc),
			csi_hw_g_output_cur_dma_enable(reg, vc),
			pending ? pending->dvaddr_buffer[0] : 0, frame->dvaddr_buffer[0]);
		if (ret)
			return ret;
''')


def stream_sensor(src):
    src = once(src, "if (!device || (device->sensor_id != SENSOR_NAME_OV5647 &&\n"
               "\t    device->sensor_id != SENSOR_NAME_S5KRC1S) || device->ischain)",
               "if (!device || device->sensor_id != SENSOR_NAME_S5KRC1S || device->ischain)")
    src = span(src, "\treturn !test_bit(sensor->group_sensor.leader.id, &frame->out_flag) ||",
               "\nstatic int is_sensor_start(", '''	struct is_device_csi *csi = v4l2_get_subdevdata(sensor->subdev_csi);
	return !csi || !dvs_fend_due(
		test_bit(sensor->group_sensor.leader.id, &frame->out_flag),
		test_bit(sensor->ssvc0.id, &frame->bak_flag),
		frame->fcount, atomic_read(&csi->vblank_count));
}

static ulong dvs_waiting_line(struct is_frame *frame, void *data)
{
	struct is_device_sensor *sensor = data;
	return !dvs_new_request(
		test_bit(sensor->group_sensor.leader.id, &frame->out_flag),
		test_bit(sensor->ssvc0.id, &frame->bak_flag));
}
''')
    src = once(src, "if (fm->queued_count[FS_PROCESS] > 1) {",
               "if (fm->queued_count[FS_PROCESS] > DVS_LEADERS) {")
    src = once(src, "frame = peek_frame(fm, FS_PROCESS);\n\tif (!frame || !test_bit(group->leader.id,",
               '''frame = fm->queued_count[FS_PROCESS] ?
		find_frame(fm, FS_PROCESS, dvs_waiting_line, device) : NULL;
	if (!frame || !test_bit(group->leader.id,''')
    return once(src, "\t/* Busy is a defer, not a failed shot or cancellation of other buffers. */",
                '''	/* The line IRQ programs the next frame. Link this exact tag to
	 * the VC before either the DMA or FEND callback can see it. */
	frame->fcount = READ_ONCE(device->fcount) + 1;''')


def modify(name, src):
    if name in ('is-video.c', 'is-video-ssvc0.c'):
        # Both callers pass O_NONBLOCK in the argument named "blocking".
        if name == 'is-video.c':
            anchor = 'int is_video_dqbuf('
            old = '\t\tmverr("vb2_dqbuf is fail(%d)", vctx,  video, ret);'
            src = once(src, old, '\t\tif (dvs_dq_error(blocking, ret))\n\t'+old)
        else:
            anchor = 'static int is_ssxvc0_video_dqbuf('
            old = 'if (ret)\n\t\tmerr("dqbuf is fail(%d)", device, ret);'
            src = once(src, old, old.replace('if (ret)', 'if (dvs_dq_error(blocking, ret))'))
        return once(src, anchor, '#include "dvs-queue.h"\n\n'+anchor)
    if name in ("is-device-sensor_v2.c", "is-device-csi_v4.c", "is-groupmgr.c"):
        anchor = '#include "is-core.h"'
        src = once(src, anchor, anchor + '\n#include "dvs-queue.h"')
    if name == "is-device-sensor_v2.c":
        return stream_sensor(src)
    if name == "is-groupmgr.c":
        # After STREAMOFF the sensor can no longer return a shot credit at FEND.
        # Latch cancellation before releasing any actual, quiescent RAW frame.
        anchor = 'device = group->device;\n\n\tretry = 150;\n\twhile (--retry && framemgr->queued_count[FS_REQUEST]) {'
        src = once(src, anchor, '''device = group->device;

	if (head == group && group->slot == GROUP_SLOT_SENSOR &&
	    group->id == GROUP_ID_SS1 && group->sensor == device->sensor &&
	    e850_raw_sensor_only(group->sensor) &&
	    dvs_cancel_pending(test_bit(IS_SENSOR_FRONT_START, &group->sensor->state),
			       framemgr->queued_count[FS_REQUEST],
			       framemgr->queued_count[FS_PROCESS])) {
		set_bit(IS_GROUP_FORCE_STOP, &group->state);
		is_sensor_group_force_stop(group->sensor, group->id);
	}

	retry = 150;
	while (--retry && framemgr->queued_count[FS_REQUEST]) {''')
        return span(src, "/* One pending shot credit,", "\n\t\t\t}",
                    '''/* Only one new VC0 address is programmed per line IRQ. */
				group->init_shots = 1;
				group->asyn_shots = 0;
				group->skip_shots = 1;
				group->sync_shots = DVS_LEADERS;''')
    if name == POWER:
        return span(src, "static int acquire_shared_rsc(", "static int exynos_is_module_pin_debug(",
                    '#include "dvs-power.h"\n\n')
    if name in (PORT, VENDOR, "is-dt.c", "is-i2c-config.c"):
        h = '#include "is-core.h"'
        src = once(src, h, h+'\n#include "e850-dvs-profile.h"')
    if name == PORT:
        return port_driver(src)
    if name == "is-dt.c":
        return module_data(src)
    if name == "is-i2c-config.c":
        return i2c_config(src)
    if name == VENDOR:
        return span(src, '\tret = of_property_read_u32(np, "front_sensor_id",',
                    '\tret = of_property_read_u32(np, "rear2_sensor_id",',
                    '\tif (!dvs_u32(np, "front_sensor_id", 0xdb))\n\t\treturn -EINVAL;\n'
                    '\tfront_sensor_id = DVS_ID;\n\n')
    if name == HW:
        return once(src, "/* e850: not an error, a DVS (S5KRC1S) frame length follows its events, not VRESOL */",
                    "err_id[i] |= (vresol_err & BIT(i)) ? BIT(CSIS_ERR_VRESOL_MISMATCH) : 0;")
    if name == "is-device-csi_v4.c":
        return guard_csi(src)
    if name == "Makefile":
        return (src + "\nccflags-y += -I$(src) -I$(src)/sensor/module_framework/cis\n"
                "obj-m += sensor/module_framework/cis/is-cis-s5krc1s.o\n")
    return src


def prepare(source, out, setfile):
    src = source/CAMERA
    dest = out/CAMERA
    need(src.resolve(strict=True) == src and not dest.exists(), "camera tree")
    before, after = {}, {}
    replacements = {str(CIS/"is-cis-s5krc1s.c"): (DRIVER/"is-cis-s5krc1s.c").read_bytes(),
                    str(CIS/"is-cis-s5krc1s-setA.h"): check_file(Path(os.path.abspath(setfile)),SETFILE)}
    for p in sorted(src.rglob("*")):
        need(not p.is_symlink(), "link in external module source")
        if not p.is_file() or p.name.endswith(".mod.c") or (p.suffix not in (".h",".S",".c") and
                                                           p.name not in ("Makefile","Kconfig","Kbuild")):
            continue
        name = p.relative_to(src).as_posix()
        data = check_file(p,PINS[name]) if name in PINS else p.read_bytes()
        before[name] = sha(data)
        if name in replacements:
            data = replacements[name]
        elif name in PINS:
            data = modify(name,data.decode()).encode()
        (dest/name).parent.mkdir(parents=True, exist_ok=True)
        save(dest/name,data)
        after[name] = sha(data)
    need(set(PINS) | set(replacements) <= set(after), "source inventory")
    for name in ("e850-dvs-profile.h","dvs-transfer.h","dvs-power.h","dvs-queue.h"):
        data = (DRIVER/name).read_bytes()
        save(dest/name,data)
        after[name] = sha(data)
    save(out/"inputs.json",encoded(before))
    need(sha(encoded(before)) == "d656404ee5e35c4d809c36be5917a746ca0f4cb73ce985714d6fa5d2d14d210a",
         "camera source manifest changed")
    save(out/"sources.json",encoded(after))
    return dest


def provider(source, out, vendor, llvm, setfile, modules, symbols, plan):
    dest = prepare(source, out, setfile)
    make(vendor,out,CAMERA,llvm,"pablo")
    module_files = {p.relative_to(dest) for p in dest.rglob("*.ko")}
    need(module_files == {Path("fimc-is.ko"),CIS/"is-cis-s5krc1s.ko"}, "unintended module")
    fimc = next(v for v in plan["modules"] if v["name"] == "fimc_is")
    result = {}
    for path, name, count, deps, softdep in (
        (Path("fimc-is.ko"),"fimc_is",306,modules["fimc_is"]["depends"].split(","),fimc["softdep"]),
        (CIS/"is-cis-s5krc1s.ko","is_cis_s5krc1s",20,["fimc_is"],""),
    ):
        target = out/path.name
        result[path.name] = strip(llvm,dest/path,target)
        result[path.name]["abi"] = module_abi(target,name,symbols,count,deps,softdep)
    return result
