/* SPDX-License-Identifier: GPL-2.0 */
#ifndef E850_DVS_PROFILE_H
#define E850_DVS_PROFILE_H

#include <linux/of.h>

#define DVS_PORT_NAME "e850-dvs-port"
#define DVS_CIS_NAME "e850-dvs-cis"
#define DVS_COOKIE 0x44565331U
#define DVS_ID 42U
#define DVS_ADDR 0x10
#define DVS_PORT 1U
#define DVS_BUS 7
#define DVS_COLUMNS 8192U
#define DVS_ROWS 128U

/* These nodes belong to a detached DTB. They never replace a live OF node. */
struct e850_dvs_profile {
	u32 cookie;
	struct device_node *sensor;
	struct device_node *client;
};

static inline bool dvs_u32(struct device_node *np, const char *key, u32 expected)
{
	u32 value;

	return np && !of_property_read_u32(np, key, &value) && value == expected;
}

static inline bool dvs_valid(const struct e850_dvs_profile *profile)
{
	return profile && profile->cookie == DVS_COOKIE &&
		dvs_u32(profile->sensor, "sensor_id", DVS_ID) &&
		dvs_u32(profile->sensor, "id", DVS_PORT) &&
		dvs_u32(profile->client, "id", DVS_PORT) &&
		dvs_u32(profile->client, "reg", DVS_ADDR) &&
		of_device_is_compatible(profile->client, "samsung,exynos-is-cis-s5krc1s");
}
#endif
