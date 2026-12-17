/* SPDX-License-Identifier: GPL-2.0 */
#ifndef E850_DVS_TRANSFER_H
#define E850_DVS_TRANSFER_H

/* This state belongs to the single, serialized CN4 port. No implicit retries. */
enum dvs_state {
	DVS_OFF, DVS_STANDBY, DVS_CONFIGURED, DVS_READY, DVS_STREAMING, DVS_STOPPED, DVS_FAILED
};

struct dvs_reg {
	u16 address;
	u8 value;
};

struct dvs_link {
	void *device;
	int (*read)(void *, u16, u8 *);
	int (*write)(void *, u16, u8);
	enum dvs_state state;
	int error;
	u16 failed_reg;
	bool stream_attempted;
};

static int dvs_fail(struct dvs_link *link, u16 reg, int error)
{
	if (!link->error) {
		link->error = error < 0 ? error : -EIO;
		link->failed_reg = reg;
		link->state = DVS_FAILED;
	}
	return link->error;
}

static int dvs_expect(struct dvs_link *link, u16 reg, u8 expected)
{
	u8 value = 0;
	int n;

	if (link->error)
		return link->error;
	n = link->read(link->device, reg, &value);
	if (n != 2)
		return dvs_fail(link, reg, n);
	if (value != expected)
		return dvs_fail(link, reg, -ENODEV);
	return 0;
}

static int dvs_put(struct dvs_link *link, u16 reg, u8 value)
{
	int n;

	if (link->error)
		return link->error;
	n = link->write(link->device, reg, value);
	return n == 1 ? 0 : dvs_fail(link, reg, n);
}

static int dvs_match(struct dvs_link *link, const struct dvs_reg *table, unsigned int size)
{
	unsigned int i;

	for (i = 0; i < size; ++i)
		if (dvs_expect(link, table[i].address, table[i].value))
			return link->error;
	return 0;
}

static int dvs_identify(struct dvs_link *link)
{
	/* Reset-state fingerprint at primary address only. This is not a chip ID. */
	static const struct dvs_reg signature[] = {
		{0x3000, 0x00}, {0x3915, 0x24}, {0x3091, 0x6c},
		{0x3001, 0x27}, {0x3002, 0x20}, {0x3003, 0x00},
		{0x3004, 0x03}, {0x3005, 0x07}, {0x3006, 0xd0},
	};

	if (link->state != DVS_OFF && link->state != DVS_STOPPED)
		return dvs_fail(link, 0, -EPROTO);
	if (dvs_match(link, signature, ARRAY_SIZE(signature)))
		return link->error;
	link->state = DVS_STANDBY;
	return 0;
}

static int dvs_global(struct dvs_link *link, const u32 *table, unsigned int size)
{
	unsigned int i;
	static const struct dvs_reg pll[] = {
		{0x30a5, 0x00}, {0x30a6, 0x8b}, {0x30a7, 0xb0},
		{0x30a0, 1}, {0x30a2, 0x11}, {0x30a3, 0x1f},
	};

	if (link->state != DVS_STANDBY || !size || size % 3)
		return dvs_fail(link, 0, -EPROTO);
	for (i = 0; i < size; i += 3)
		if (table[i] > 0xffff || table[i] == 0x0100 || table[i] == 0x3000 ||
		    table[i+1] > 0xff || table[i+2] != 1)
			return dvs_fail(link, 0, -EINVAL);
	if (dvs_expect(link, 0x3000, 0))
		return link->error;
	for (i = 0; i < size; i += 3)
		if (dvs_put(link, table[i], table[i+1]))
			return link->error;
	if (dvs_match(link, pll, ARRAY_SIZE(pll)))
		return link->error;
	link->state = DVS_CONFIGURED;
	return 0;
}

static int dvs_mode(struct dvs_link *link, unsigned int mode)
{
	/* The sensor counts from zero. The receiver and allocation both use 128. */
	static const struct dvs_reg transport[] = {
		{0x3901, 0x2a}, {0x3902, 0}, {0x3903, 0x20},
		{0x391a, 0x7f}, {0x391b, 0}, {0x3915, 0x26},
	};
	unsigned int i;

	if (mode || link->state != DVS_CONFIGURED)
		return dvs_fail(link, 0, -EPROTO);
	if (dvs_expect(link, 0x3000, 0) || dvs_expect(link, 0x3915, 0x24))
		return link->error;
	for (i = 0; i < ARRAY_SIZE(transport); ++i)
		if (dvs_put(link, transport[i].address, transport[i].value))
			return link->error;
	if (dvs_match(link, transport, ARRAY_SIZE(transport)))
		return link->error;
	link->state = DVS_READY;
	return 0;
}

static int dvs_start(struct dvs_link *link)
{
	if (link->state != DVS_READY)
		return dvs_fail(link, 0x3000, -EPROTO);
	link->stream_attempted = true;
	if (dvs_put(link, 0x3000, 2) || dvs_expect(link, 0x3000, 2))
		return link->error;
	link->state = DVS_STREAMING;
	return 0;
}

static int dvs_stop(struct dvs_link *link)
{
	u8 value = 0xff;
	int n;

	if (!link->stream_attempted)
		return link->error;
	/* Once only, including ambiguous completion of the STREAM write. */
	link->stream_attempted = false;
	n = link->write(link->device, 0x3000, 0);
	if (n != 1)
		return dvs_fail(link, 0x3000, n);
	n = link->read(link->device, 0x3000, &value);
	if (n != 2 || value)
		return dvs_fail(link, 0x3000, n < 0 ? n : -EIO);
	if (!link->error)
		link->state = DVS_STOPPED;
	return link->error;
}
#endif
