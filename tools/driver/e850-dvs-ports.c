// SPDX-License-Identifier: GPL-2.0
/*
 * Dedicated DVS platform and I2C device descriptions for an unchanged r3 boot.
 * No OF overlay, GPIO, regulator, clock programming or I2C transfer here.
 * Device registration is separate from driver loading and hardware access.
 */
#include <linux/i2c.h>
#include <linux/init.h>
#include <linux/module.h>
#include <linux/of_fdt.h>
#include <linux/pinctrl/machine.h>
#include <linux/platform_device.h>
#include <linux/slab.h>

#include "e850-dvs-profile.h"
#include "dvs-blob.h"

static struct e850_dvs_profile profile;
static bool register_devices;
module_param(register_devices, bool, 0400);
MODULE_PARM_DESC(register_devices, "Register only the isolated DVS port and I2C client");

/* The four states are empty in both reviewed board descriptions. */
static const struct pinctrl_map port_states[] = {
	PIN_MAP_DUMMY_STATE(DVS_PORT_NAME, "pin0"),
	PIN_MAP_DUMMY_STATE(DVS_PORT_NAME, "pin1"),
	PIN_MAP_DUMMY_STATE(DVS_PORT_NAME, "pin2"),
	PIN_MAP_DUMMY_STATE(DVS_PORT_NAME, "release"),
};

static bool valid_mode(struct device_node *sensor)
{
	struct device_node *modes = of_get_child_by_name(sensor, "modes");
	struct device_node *mode;
	u32 common[11], vc[8];
	unsigned int i;
	int len;
	const char *state;
	char prop[] = "pinctrl-0";

	if (!modes || of_get_child_count(modes) != 1 ||
	    !dvs_u32(sensor, "bitwidth", 8) || !dvs_u32(sensor, "position", 1) ||
	    !dvs_u32(sensor, "active_width", 960) || !dvs_u32(sensor, "active_height", 720) ||
	    of_get_child_by_name(sensor, "match_seq") ||
	    of_property_count_strings(sensor, "pinctrl-names") != ARRAY_SIZE(port_states))
		return false;
	for (i = 0; i < ARRAY_SIZE(port_states); i++) {
		prop[sizeof(prop) - 2] = '0' + i;
		if (of_property_read_string_index(sensor, "pinctrl-names", i, &state) ||
		    strcmp(state, port_states[i].name) ||
		    !of_find_property(sensor, prop, &len) || len)
			return false;
	}
	mode = of_get_child_by_name(modes, "mode0");
	return mode &&
		!of_property_read_u32_array(mode, "common", common, ARRAY_SIZE(common)) &&
		!of_property_read_u32_array(mode, "vc0", vc, ARRAY_SIZE(vc)) &&
		common[0] == DVS_COLUMNS && common[1] == DVS_ROWS &&
		common[2] == 30 && common[3] == 0 && common[5] == 1 && common[6] == 1600 &&
		vc[0] == 0 && vc[1] == 0x2a && vc[2] == DVS_COLUMNS &&
		vc[3] == DVS_ROWS && vc[4] == 0x2a && !vc[5] &&
		vc[6] == DVS_COLUMNS && vc[7] == DVS_ROWS;
}

static bool valid_tree(struct device_node *root)
{
	struct device_node *bus, *isp, *power, *live_gpio, *live_bus;
	struct of_phandle_args gpio;
	const char *pin;
	bool ok;

	if (!root || !of_node_check_flag(root, OF_DETACHED))
		return false;
	profile.cookie = DVS_COOKIE;
	profile.sensor = of_get_child_by_name(root, "is_sensor_s5krc1s");
	bus = of_get_child_by_name(root, "dvs-controller");
	if (!bus || !profile.sensor)
		return false;
	profile.client = of_get_child_by_name(bus, "s5krc1s");
	isp = of_get_child_by_name(root, "dvs-vendor");
	if (!dvs_valid(&profile) || !valid_mode(profile.sensor) ||
	    !dvs_u32(isp, "front_sensor_id", DVS_ID))
		return false;
	power = of_get_child_by_name(profile.sensor, "power_seq");
	if (!dvs_u32(power, "use", 1) ||
	    of_parse_phandle_with_args(power, "gpio_mclk", "#gpio-cells", 0, &gpio))
		return false;
	live_gpio = of_find_node_by_path("/pinctrl@139b0000/gpc0");
	live_bus = of_find_node_by_path("/hsi2c@138C0000");
	ok = live_gpio && live_gpio == gpio.np && gpio.args_count == 2 &&
		gpio.args[0] == 2 && gpio.args[1] == 1 && live_bus &&
		of_property_count_strings(live_bus, "pinctrl-names") == 1 &&
		!of_property_read_string(live_bus, "pinctrl-names", &pin) &&
		!strcmp(pin, "default") && dvs_u32(live_bus, "clock-frequency", 400000);
	of_node_put(gpio.np);
	of_node_put(live_gpio);
	of_node_put(live_bus);
	return ok;
}

static int add_ports(void)
{
	struct i2c_adapter *adap;
	struct i2c_board_info info = {
		I2C_BOARD_INFO(DVS_CIS_NAME, DVS_ADDR),
		.platform_data = &profile,
	};
	struct platform_device *port;
	struct i2c_client *client;
	struct device_node *bus;
	int ret = -ENODEV;

	adap = i2c_get_adapter(DVS_BUS);
	if (!adap)
		return -ENODEV;
	bus = of_find_node_by_path("/hsi2c@138C0000");
	if (!bus || adap->dev.of_node != bus || !i2c_check_functionality(adap, I2C_FUNC_I2C))
		goto out;
	ret = pinctrl_register_mappings(port_states, ARRAY_SIZE(port_states));
	if (ret)
		goto out;
	port = platform_device_register_data(NULL, DVS_PORT_NAME, PLATFORM_DEVID_NONE,
					     &profile, sizeof(profile));
	if (IS_ERR(port)) {
		ret = PTR_ERR(port);
		goto remove_maps;
	}
	client = i2c_new_client_device(adap, &info);
	if (IS_ERR(client)) {
		ret = PTR_ERR(client);
		platform_device_unregister(port);
		goto remove_maps;
	}
	goto out;
remove_maps:
	pinctrl_unregister_mappings(port_states);
out:
	of_node_put(bus);
	i2c_put_adapter(adap);
	return ret;
}

static int __init dvs_init(void)
{
	struct device_node *root = NULL;
	void *memory;
	int ret = 0;

	memory = of_fdt_unflatten_tree((const unsigned long *)dvs_dtb, NULL, &root);
	if (!memory)
		return -EINVAL;
	if (!valid_tree(root))
		ret = -EINVAL;
	else if (register_devices)
		ret = add_ports();
	if (ret || !register_devices) {
		memset(&profile, 0, sizeof(profile));
		kfree(memory);
	}
	if (ret)
		pr_err("E850_DVS_STOP profile %d\n", ret);
	else
		pr_info("E850_DVS_PROFILE sha256=%s devices=%d\n",
			DVS_DTB_HASH, register_devices);
	return ret;
}

/* Keep all private node pointers valid until normal shutdown. */
module_init(dvs_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("E850 single DVS port with private device tree");
