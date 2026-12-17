/* SPDX-License-Identifier: GPL-2.0 */
/* Only the CN4 reset, single supply, and default I2C pin state are supported. */
#include "e850-dvs-profile.h"

static DEFINE_MUTEX(dvs_power_lock);
static struct regulator *dvs_rail;
static int dvs_reset = -1;
static bool dvs_enabled;
static int dvs_power_fault;

static bool dvs_pins_valid(struct exynos_platform_is_module *pdata, u32 scenario)
{
	struct exynos_sensor_pin *on, *off;

	if (!pdata || pdata->sensor_id != DVS_ID || pdata->id != DVS_PORT ||
	    (scenario != SENSOR_SCENARIO_NORMAL && scenario != SENSOR_SCENARIO_VISION) ||
	    pdata->pinctrl_index[scenario][GPIO_SCENARIO_ON] != 4 ||
	    pdata->pinctrl_index[scenario][GPIO_SCENARIO_OFF] != 3)
		return false;
	on = pdata->pin_ctrls[scenario][GPIO_SCENARIO_ON];
	off = pdata->pin_ctrls[scenario][GPIO_SCENARIO_OFF];
	return on[0].act == PIN_REGULATOR && on[0].value == 1 &&
		!strcmp(on[0].name, "vdd_ldo32") && !on[0].voltage && on[0].delay == 2000 &&
		on[1].act == PIN_OUTPUT && !on[1].value && on[1].delay == 10000 &&
		on[2].act == PIN_OUTPUT && on[2].value == 1 && on[2].delay == 10000 &&
		on[3].act == PIN_I2C && on[3].value == 1 &&
		off[0].act == PIN_I2C && !off[0].value &&
		off[1].act == PIN_OUTPUT && !off[1].value && off[1].delay == 1000 &&
		off[2].act == PIN_REGULATOR && !off[2].value &&
		!strcmp(off[2].name, on[0].name) && gpio_is_valid(on[1].pin) &&
		on[1].pin == on[2].pin && on[1].pin == off[1].pin;
}

static int dvs_release(void)
{
	int ret = 0, rc;

	if (gpio_is_valid(dvs_reset)) {
		ret = gpio_direction_output(dvs_reset, 0);
		usleep_range(1000, 1200);
	}
	if (dvs_enabled) {
		rc = regulator_disable(dvs_rail);
		if (rc) {
			pr_err("E850_DVS_STOP regulator_disable %d\n", rc);
			return rc;
		}
		dvs_enabled = false;
		rc = regulator_is_enabled(dvs_rail);
		if (rc)
			ret = rc < 0 ? rc : -EBUSY;
	}
	if (dvs_rail) {
		regulator_put(dvs_rail);
		dvs_rail = NULL;
	}
	if (gpio_is_valid(dvs_reset)) {
		gpio_free(dvs_reset);
		dvs_reset = -1;
	}
	return ret;
}

static int dvs_supply_on(struct is_module_enum *module, u32 scenario)
{
	struct exynos_sensor_pin *on = module->pdata->pin_ctrls[scenario][GPIO_SCENARIO_ON];
	struct regulator *rail;
	int rc, cleanup;

	if (dvs_rail || dvs_enabled || gpio_is_valid(dvs_reset))
		return -EBUSY;
	rail = regulator_get_optional(module->dev, on[0].name);
	if (IS_ERR_OR_NULL(rail))
		return rail ? PTR_ERR(rail) : -ENODEV;
	dvs_rail = rail;
	rc = regulator_is_enabled(rail);
	if (rc || regulator_get_voltage(rail) != 3300000) {
		rc = rc < 0 ? rc : -EBUSY;
		goto failed;
	}
	/* Hold reset asserted throughout rail startup. */
	rc = gpio_request_one(on[1].pin, GPIOF_OUT_INIT_LOW, "E850_DVS_RSTN");
	if (rc)
		goto failed;
	dvs_reset = on[1].pin;
	rc = regulator_enable(rail);
	if (rc)
		goto failed;
	dvs_enabled = true;
	usleep_range(2000, 2200);
	if (regulator_is_enabled(rail) != 1 || regulator_get_voltage(rail) != 3300000) {
		rc = -EIO;
		goto failed;
	}
	usleep_range(10000, 10500);
	rc = gpio_direction_output(dvs_reset, 1);
	if (rc)
		goto failed;
	usleep_range(10000, 10500);
	rc = is_i2c_pin_control(module, scenario, 1);
	if (!rc)
		return 0;
failed:
	cleanup = dvs_release();
	if (cleanup)
		pr_err("E850_DVS_STOP power cleanup %d\n", cleanup);
	return rc;
}

int exynos_is_module_pins_cfg(struct is_module_enum *module, u32 scenario, u32 direction)
{
	int rc, release;

	if (!module || module->sensor_id != DVS_ID || !module->client ||
	    !dvs_pins_valid(module->pdata, scenario))
		return -ENODEV;
	mutex_lock(&dvs_power_lock);
	if (dvs_power_fault) {
		rc = dvs_power_fault;
	} else if (direction == GPIO_SCENARIO_ON) {
		rc = dvs_supply_on(module, scenario);
	} else if (direction == GPIO_SCENARIO_OFF && dvs_enabled) {
		rc = is_i2c_pin_control(module, scenario, 0);
		release = dvs_release();
		if (!rc)
			rc = release;
	} else {
		rc = -EINVAL;
	}
	if (rc) {
		dvs_power_fault = rc;
		pr_err("E850_DVS_STOP power direction=%u rc=%d\n", direction, rc);
	} else {
		pr_info("E850_DVS_POWER enabled=%d\n", dvs_enabled);
	}
	mutex_unlock(&dvs_power_lock);
	return rc;
}
