/* SPDX-License-Identifier: GPL-2.0 */
/* The same sequencing code as Pablo, with no system headers for hardware. */
#include <assert.h>
#include <stdbool.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>

#define E850_DVS_PROFILE_H
#define DVS_ID 42
#define DVS_PORT 1
#define PIN_OUTPUT 1
#define PIN_REGULATOR 5
#define PIN_I2C 6
#define SENSOR_SCENARIO_NORMAL 0
#define SENSOR_SCENARIO_VISION 1
#define GPIO_SCENARIO_ON 0
#define GPIO_SCENARIO_OFF 1
#define DEFINE_MUTEX(n) int n
#define IS_ERR_OR_NULL(p) (!(p))
#define PTR_ERR(p) (-EIO)
#define GPIOF_OUT_INIT_LOW 0
#define pr_info(...) ((void)0)
#define pr_err(...) ((void)0)
typedef unsigned int u32;

struct regulator { int on, uv, users; };
struct exynos_sensor_pin { int act, value, pin, delay, voltage; const char *name; };
struct exynos_platform_is_module {
	unsigned id, sensor_id;
	unsigned pinctrl_index[2][2];
	struct exynos_sensor_pin pin_ctrls[2][2][4];
};
struct is_module_enum {
	int sensor_id;
	void *client, *dev;
	struct exynos_platform_is_module *pdata;
};

static struct regulator rail;
static int pin_used, level, fail, toggles, enables;
static void mutex_lock(int *n) { assert((*n)++ == 0); }
static void mutex_unlock(int *n) { assert((*n)-- == 1); }
static void usleep_range(int lo, int hi) { assert(lo > 0 && hi >= lo); }
static int gpio_is_valid(int pin) { return pin == 110; }
static int gpio_request_one(int pin, int initial, const char *owner)
{
	assert(gpio_is_valid(pin) && !initial && owner && !level);
	if (pin_used || fail == 2)
		return -EBUSY;
	pin_used++;
	return 0;
}
static int gpio_direction_output(int pin, int state)
{
	assert(pin_used && gpio_is_valid(pin));
	if (state)
		assert(rail.on && rail.users == 1);
	if ((fail == 4 && state) || (fail == 7 && !state))
		return -EIO;
	level = state;
	toggles++;
	return 0;
}
static void gpio_free(int pin)
{
	assert(gpio_is_valid(pin) && pin_used && !rail.on);
	--pin_used;
}
static struct regulator *regulator_get_optional(void *dev, const char *name)
{
	assert(dev && !strcmp(name, "vdd_ldo32"));
	if (fail == 1)
		return NULL;
	rail.users++;
	return &rail;
}
static int regulator_is_enabled(struct regulator *r) { return fail == 9 ? -EIO : r->on; }
static int regulator_get_voltage(struct regulator *r) { return fail == 10 && r->on ? 3100000 : r->uv; }
static int regulator_enable(struct regulator *r)
{
	assert(!r->on && pin_used && !level);
	if (fail == 3)
		return -EIO;
	r->on = 1;
	enables++;
	return 0;
}
static int regulator_disable(struct regulator *r)
{
	assert(r->on && r->users && pin_used);
	if (fail == 8)
		return -EIO;
	r->on = 0;
	return 0;
}
static void regulator_put(struct regulator *r) { assert(r->users == 1); r->users--; }
static int is_i2c_pin_control(struct is_module_enum *m, unsigned scenario, int on)
{
	assert(m->client && scenario < 2 && pin_used && rail.on && level);
	return fail == (on ? 5 : 6) ? -EIO : 0;
}

#include "../tools/driver/dvs-power.h"

static void clear(int stage)
{
	dvs_enabled = false;
	dvs_rail = NULL;
	dvs_power_fault = 0;
	dvs_reset = -1;
	rail = (struct regulator){0,3300000,0};
	pin_used = toggles = enables = level = 0;
	fail = stage;
}
int main(void)
{
	struct exynos_platform_is_module p = {
		.id=1, .sensor_id=42, .pinctrl_index = {{4,3},{4,3}},
		.pin_ctrls = {{
			{{5,1,0,2000,0,"vdd_ldo32"}, {1,0,110,10000,0,"low"},
			 {1,1,110,10000,0,"high"}, {6,1,0,0,0,"on"}},
			{{6,0,0,0,0,"off"}, {1,0,110,1000,0,"low"}, {5,0,0,0,0,"vdd_ldo32"}}
		}},
	};
	struct is_module_enum m = {42,&p,&p,&p};
	int i;
	for (i = 0; i <= 10; ++i) {
		int ret, count;
		clear(i);
		ret = exynos_is_module_pins_cfg(&m, 0, GPIO_SCENARIO_ON);
		if (!ret)
			ret = exynos_is_module_pins_cfg(&m, 0, GPIO_SCENARIO_OFF);
		assert((ret == 0) == (i == 0));
		if (i == 8)
			assert(rail.on && rail.users && pin_used && !level);
		else
			assert(!rail.on && !rail.users && !pin_used);
		count = enables;
		if (i) {
			assert(exynos_is_module_pins_cfg(&m,0,0) < 0);
			assert(enables == count);
		}
	}
	clear(0);
	rail.on = 1;
	assert(exynos_is_module_pins_cfg(&m,0,0) == -EBUSY);
	assert(rail.on && !rail.users && !enables && !toggles);
	clear(0);
	rail.uv = 3000000;
	assert(exynos_is_module_pins_cfg(&m,0,0) < 0 && !enables);
	clear(0);
	p.pin_ctrls[0][0][1].pin++;
	assert(exynos_is_module_pins_cfg(&m,0,0) < 0 && !enables);
	puts("MOCK_POWER_PASS normal=1 faults=10 conflicts=3");
	return 0;
}
