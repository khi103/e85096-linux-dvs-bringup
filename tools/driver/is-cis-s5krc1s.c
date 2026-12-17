// SPDX-License-Identifier: GPL-2.0
/* E850 single-port Pablo client. The register table is a private build input. */
#include <linux/delay.h>
#include <linux/i2c.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/slab.h>
#include <media/v4l2-subdev.h>
#include <exynos-is-sensor.h>
#include "is-core.h"
#include "is-device-sensor.h"
#include "is-device-sensor-peri.h"
#include "is-cis-s5krc1s-setA.h"
#include "dvs-transfer.h"
#include "e850-dvs-profile.h"

static DEFINE_MUTEX(dvs_lock);
static const struct v4l2_subdev_ops dvs_subdev_ops = { };

static int read_byte(void *data, u16 reg, u8 *value)
{
	struct i2c_client *client = data;
	u8 addr[] = { reg >> 8, reg & 0xff };
	struct i2c_msg msg[] = {
		{ .addr = DVS_ADDR, .len = 2, .buf = addr },
		{ .addr = DVS_ADDR, .flags = I2C_M_RD, .len = 1, .buf = value },
	};

	return i2c_transfer(client->adapter, msg, ARRAY_SIZE(msg));
}

static int write_byte(void *data, u16 reg, u8 value)
{
	struct i2c_client *client = data;
	u8 bytes[] = { reg >> 8, reg & 0xff, value };
	struct i2c_msg msg = { .addr = DVS_ADDR, .len = 3, .buf = bytes };

	return i2c_transfer(client->adapter, &msg, 1);
}

static struct dvs_link dvs_bus = {
	.read = read_byte,
	.write = write_byte,
};

static int read_status(char *buf, const struct kernel_param *param)
{
	int n;

	mutex_lock(&dvs_lock);
	n = scnprintf(buf, PAGE_SIZE, "%u %d %04x %u\n",
		      dvs_bus.state, dvs_bus.error, dvs_bus.failed_reg, dvs_bus.stream_attempted);
	mutex_unlock(&dvs_lock);
	return n;
}

static const struct kernel_param_ops status_ops = { .get = read_status };
module_param_cb(dvs_status, &status_ops, NULL, 0444);

enum e850_cis_request { E850_IDENTIFY, E850_GLOBAL, E850_MODE, E850_START, E850_STOP, E850_STATUS };

static int operate(struct v4l2_subdev *sd, enum e850_cis_request request, u32 mode)
{
	struct is_cis *cis;
	int ret = -ENODEV;

	if (!sd)
		return ret;
	cis = v4l2_get_subdevdata(sd);
	if (!cis || !cis->cis_data || !cis->client || cis->client != dvs_bus.device)
		return ret;
	mutex_lock(&dvs_lock);
	switch (request) {
	case E850_IDENTIFY:
		ret = dvs_identify(&dvs_bus);
		if (!ret) {
			memset(cis->cis_data, 0, sizeof(*cis->cis_data));
			cis->cis_data->cur_width = 960;
			cis->cis_data->cur_height = 720;
			cis->cis_data->max_fps = 30;
			cis->need_mode_change = false;
		}
		break;
	case E850_GLOBAL:
		cis->stream_state = CIS_STREAM_INIT;
		usleep_range(3000, 3500);
		ret = dvs_global(&dvs_bus, sensor_s5krc1s_setfile_A_Global,
				 ARRAY_SIZE(sensor_s5krc1s_setfile_A_Global));
		cis->stream_state = ret ? CIS_STREAM_SET_ERR : CIS_STREAM_SET_DONE;
		break;
	case E850_MODE:
		usleep_range(3000, 3500);
		ret = dvs_mode(&dvs_bus, mode);
		cis->stream_state = ret ? CIS_STREAM_SET_ERR : CIS_STREAM_SET_DONE;
		if (!ret) {
			cis->cis_data->cur_width = DVS_COLUMNS;
			cis->cis_data->cur_height = DVS_ROWS;
		}
		break;
	case E850_START:
		ret = dvs_start(&dvs_bus);
		if (!ret)
			cis->cis_data->stream_on = true;
		else if (dvs_bus.stream_attempted)
			dvs_stop(&dvs_bus);
		break;
	case E850_STOP:
		ret = dvs_stop(&dvs_bus);
		if (!ret)
			cis->cis_data->stream_on = false;
		break;
	case E850_STATUS:
		/* Error handlers can request a log after the rail is off. */
		ret = dvs_bus.error;
		break;
	}
	if (ret)
		pr_err("E850_DVS_STOP cis op=%d reg=%04x ret=%d\n", request, dvs_bus.failed_reg, ret);
	else
		pr_info("E850_DVS_CIS op=%d state=%u\n", request, dvs_bus.state);
	mutex_unlock(&dvs_lock);
	return ret;
}

static int identify(struct v4l2_subdev *sd) { return operate(sd, E850_IDENTIFY, 0); }
static int global_table(struct v4l2_subdev *sd) { return operate(sd, E850_GLOBAL, 0); }
static int select_mode(struct v4l2_subdev *sd, u32 m) { return operate(sd, E850_MODE, m); }
static int start_stream(struct v4l2_subdev *sd) { return operate(sd, E850_START, 0); }
static int stop_stream(struct v4l2_subdev *sd) { return operate(sd, E850_STOP, 0); }
static int print_status(struct v4l2_subdev *sd) { return operate(sd, E850_STATUS, 0); }

static struct is_cis_ops dvs_ops = {
	.cis_init = identify,
	.cis_log_status = print_status,
	.cis_set_global_setting = global_table,
	.cis_mode_change = select_mode,
	.cis_stream_on = start_stream,
	.cis_stream_off = stop_stream,
};

static int bind_dvs(struct i2c_client *client, const struct i2c_device_id *id)
{
	struct e850_dvs_profile *profile = dev_get_platdata(&client->dev);
	struct is_core *core;
	struct is_device_sensor *device;
	struct is_device_sensor_peri *peri;
	struct is_cis *cis;
	struct v4l2_subdev *sd;
	cis_shared_data *data;
	const char *setfile;

	BUILD_BUG_ON(SENSOR_NAME_S5KRC1S != DVS_ID);
	if (!id || strcmp(client->name, DVS_CIS_NAME) ||
	    client->addr != DVS_ADDR || client->adapter->nr != DVS_BUS ||
	    client->dev.of_node || !dvs_valid(profile) ||
	    of_property_read_string(profile->client, "setfile", &setfile) ||
	    strcmp(setfile, "setA") || !is_dev || dvs_bus.device)
		return -ENODEV;
	core = dev_get_drvdata(is_dev);
	if (!core)
		return -ENODEV;
	device = &core->sensor[DVS_PORT];
	peri = find_peri_by_cis_id(device, DVS_ID);
	if (!peri || !peri->module || peri->module->sensor_id != DVS_ID ||
	    peri->subdev_cis || peri->module->client)
		return -ENODEV;
	sd = devm_kzalloc(&client->dev, sizeof(*sd), GFP_KERNEL);
	data = devm_kzalloc(&client->dev, sizeof(*data), GFP_KERNEL);
	if (!sd || !data)
		return -ENOMEM;
	cis = &peri->cis;
	cis->id = DVS_ID;
	cis->device = DVS_PORT;
	cis->subdev = sd;
	cis->client = client;
	cis->cis_data = data;
	cis->cis_ops = &dvs_ops;
	cis->ctrl_delay = N_PLUS_ONE_FRAME;
	cis->bayer_order = OTF_INPUT_ORDER_BAYER_GR_BG;
	cis->use_dgain = false;
	cis->hdr_ctrl_by_again = false;
	peri->subdev_cis = sd;
	peri->module->client = client;
	dvs_bus.device = client;
	v4l2_i2c_subdev_init(sd, client, &dvs_subdev_ops);
	v4l2_set_subdevdata(sd, cis);
	v4l2_set_subdev_hostdata(sd, device);
	snprintf(sd->name, sizeof(sd->name), "cis-subdev.%u", DVS_ID);
	pr_info("E850_DVS_CIS_BOUND port=1 addr=10 no transfer\n");
	return 0;
}

static const struct i2c_device_id ids[] = { { DVS_CIS_NAME, 0 }, { } };
static struct i2c_driver dvs_driver = {
	.driver = { .name = DVS_CIS_NAME, .suppress_bind_attrs = true },
	.id_table = ids,
	.probe = bind_dvs,
};

static int __init register_dvs(void)
{
	return i2c_add_driver(&dvs_driver);
}

/* No modalias autoload or hot unbind. A normal power cycle releases the port. */
module_init(register_dvs);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("E850 S5KRC1S single-port event sensor");
