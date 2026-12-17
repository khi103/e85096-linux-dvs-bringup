/* SPDX-License-Identifier: GPL-2.0 */
/* Host test for the exact transaction state machine compiled into the CIS. */
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
#define ARRAY_SIZE(a) (sizeof(a) / sizeof((a)[0]))
#include "../tools/driver/dvs-transfer.h"

struct fixture {
	u8 registers[65536];
	unsigned int transfers, writes, short_at, bad_at, nack_at;
};

static int get(void *ptr, u16 reg, u8 *value)
{
	struct fixture *f = ptr;
	unsigned int pos = ++f->transfers;
	if (pos == f->nack_at)
		return -ENXIO;
	*value = f->registers[reg] ^ (pos == f->bad_at);
	return pos == f->short_at ? 1 : 2;
}

static int set(void *ptr, u16 reg, u8 value)
{
	struct fixture *f = ptr;
	unsigned int pos = ++f->transfers;
	assert(reg != 0x0100);
	f->writes++;
	if (pos == f->nack_at)
		return -EREMOTEIO;
	if (pos == f->short_at)
		return 0;
	f->registers[reg] = value;
	return 1;
}

static struct dvs_link reset(struct fixture *f)
{
	static const u8 seq[] = {0, 0x27, 0x20, 0, 3, 7, 0xd0};
	memset(f, 0, sizeof(*f));
	memcpy(&f->registers[0x3000], seq, sizeof(seq));
	f->registers[0x3091] = 0x6c;
	f->registers[0x3915] = 0x24;
	return (struct dvs_link){.device = f, .read = get, .write = set};
}

static const u32 table[] = {
	0x30a5,0,1, 0x30a6,0x8b,1, 0x30a7,0xb0,1,
	0x30a0,1,1, 0x30a2,0x11,1, 0x30a3,0x1f,1,
};

static int cycle(struct dvs_link *link)
{
	if (dvs_identify(link) || dvs_global(link, table, ARRAY_SIZE(table)) ||
	    dvs_mode(link, 0) || dvs_start(link)) {
		if (link->stream_attempted)
			dvs_stop(link);
		return link->error;
	}
	assert(link->state == DVS_STREAMING);
	return dvs_stop(link);
}

int main(void)
{
	struct fixture f;
	struct dvs_link link = reset(&f);
	unsigned int total, i, faults = 0;
	int kind;
	u32 illegal[] = {0x30a5,0,1, 0x0100,0,1};

	assert(cycle(&link) == 0);
	assert(link.state == DVS_STOPPED && !link.stream_attempted);
	assert(f.registers[0x3000] == 0 && f.registers[0x3915] == 0x26);
	total = f.transfers;
	for (i = 1; i <= total; i++) {
		for (kind = 0; kind < 3; kind++) {
			unsigned int stopped;
			int ret;
			link = reset(&f);
			if (kind == 0)
				f.short_at = i;
			if (kind == 1)
				f.nack_at = i;
			if (kind == 2)
				f.bad_at = i;
			ret = cycle(&link);
			if (kind == 2 && ret == 0)
				continue; /* a write has no input data to corrupt */
			assert(ret < 0 && link.state == DVS_FAILED && !link.stream_attempted);
			if (i <= 9)
				assert(f.writes == 0);
			assert(f.transfers <= i + 2); /* at most one standby and its read */
			stopped = f.transfers;
			assert(cycle(&link) == ret);
			assert(f.transfers == stopped);
			++faults;
		}
	}
	link = reset(&f);
	assert(!dvs_identify(&link));
	assert(dvs_global(&link, illegal, ARRAY_SIZE(illegal)) == -EINVAL);
	assert(f.writes == 0);
	link = reset(&f);
	assert(dvs_mode(&link, 1) == -EPROTO && !f.transfers);
	link = reset(&f);
	assert(dvs_start(&link) == -EPROTO && !f.transfers);
	printf("MOCK_CIS_PASS steps=%u injected=%u ordering=3\n", total, faults);
	return 0;
}
