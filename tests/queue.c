/* SPDX-License-Identifier: GPL-2.0 */
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
typedef uint32_t u32;
#include "../tools/driver/dvs-queue.h"

struct slot {
	bool leader, issued, dma;
	u32 tag;
	unsigned returns;
};

/* Interrupt ordering model using the predicates built into Pablo. */
static unsigned complete(struct slot *s, bool dma, u32 count)
{
	assert(s->issued);
	if (dma) {
		assert(s->dma && s->tag == count);
		s->dma = false;
	} else {
		assert(dvs_fend_due(s->leader, s->issued, s->tag, count));
		s->leader = false;
	}
	assert(!dvs_new_request(s->leader, s->issued));
	if (s->dma || s->leader)
		return 0;
	s->returns++;
	s->issued = false;
	return 1;
}

static unsigned run(u32 start, unsigned seq)
{
	struct slot q[DVS_LEADERS] = {0};
	unsigned active = 0, done = 0;
	unsigned long long pending = 0;
	for (unsigned i=0; i<=1024; ++i) {
		u32 n = start+i;
		if (i < 1024) {
			unsigned next = (i+1)%DVS_LEADERS;
			assert(!q[next].issued && !q[next].dma);
			q[next].leader = true;
			assert(dvs_new_request(q[next].leader, q[next].issued));
			assert(!dvs_fend_due(true, false, n, n));
			unsigned long long addr = 0x80000000ULL + next*DVS_PAYLOAD;
			assert(!dvs_can_arm(i>0,true,false,i>0,pending,addr));
			pending = addr;
			q[next].issued = q[next].dma = true;
			q[next].tag = n+1;
			assert(!dvs_fend_due(true,true,q[next].tag,n));
			assert(dvs_can_arm(1+(i>0),true,true,i>0,pending,addr) == -EAGAIN);
		}
		if (i) {
			bool first = (seq>>(i%8)) & 1;
			assert(!complete(&q[active],first,n));
			done += complete(&q[active],!first,n);
		}
		active = (active+1)%DVS_LEADERS;
	}
	assert(done == 1024 && q[0].returns + q[1].returns + q[2].returns == done);
	return done;
}

int main(void)
{
	unsigned pairs = 0;
	for (int mode=0; mode<=1; ++mode) {
		assert(!dvs_dq_error(mode, 0));
		assert(dvs_dq_error(mode, -EAGAIN) == !mode);
		assert(dvs_dq_error(mode, -EIO));
		assert(dvs_dq_error(mode, -EINVAL));
		assert(dvs_dq_error(mode, -EPIPE));
		for (unsigned outstanding=0; outstanding<4; ++outstanding)
			assert(dvs_cancel_pending(mode, outstanding&1, outstanding&2) ==
			       (!mode && outstanding!=0));
	}
	for (unsigned seq=0; seq<256; ++seq)
		pairs += run(UINT32_MAX-17,seq);
	assert(!dvs_can_arm(0,true,false,false,0,0xfff00000));
	assert(dvs_can_arm(0,true,false,false,0,0xfff00004) == -EINVAL);
	assert(dvs_can_arm(0,true,false,false,0,0) == -EINVAL);
	assert(dvs_can_arm(0,true,false,false,0,1) == -EINVAL);
	assert(dvs_can_arm(0,true,false,true,0,4) == -EAGAIN);
	assert(dvs_can_arm(1,true,false,false,4,4) == -EAGAIN);
	assert(dvs_can_arm(0,false,false,false,0,4) == -EAGAIN);
	assert(dvs_can_arm(1,true,false,true,4,4) == -EINVAL);
	assert(dvs_can_arm(1,true,false,true,8,4) == -EINVAL);
	assert(dvs_can_arm(1,true,false,true,4,8) == -EINVAL);
	assert(dvs_can_arm(1,true,false,true,0,8) == -EINVAL);
	assert(dvs_can_arm(2,true,false,true,4,4+DVS_PAYLOAD) == -EAGAIN);
	assert(dvs_can_arm(3,true,false,true,4,4+DVS_PAYLOAD) == -EINVAL);
	printf("QUEUE_MODEL_PASS pairs=%u orders=256 invalid=12\n",pairs);
}
