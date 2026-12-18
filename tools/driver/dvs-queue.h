/* SPDX-License-Identifier: GPL-2.0 */
#ifndef E850_DVS_QUEUE_H
#define E850_DVS_QUEUE_H

/* One active transfer and one programmed for the next start. One more
 * leader may be waiting for a line IRQ while DMA completion is scheduled.
 * The third leader is never a third DMA address.
 */
#define DVS_LEADERS 3
#define DVS_PAYLOAD (8192U * 128U)

static inline bool dvs_dq_error(bool nonblock, int result)
{
	return result && (!nonblock || result != -EAGAIN);
}

static inline bool dvs_cancel_pending(bool front, bool requests, bool processing)
{
	return !front && (requests || processing);
}

static inline bool dvs_new_request(bool leader, bool issued)
{
	return leader && !issued;
}

static inline bool dvs_fend_due(bool leader, bool issued, u32 tag, u32 end)
{
	return leader && issued && (int)(end - tag) >= 0;
}

static inline int dvs_can_arm(unsigned int count, bool running,
		bool programmed, bool active, unsigned long long pending,
		unsigned long long addr)
{
	if (count > 2 || !addr || addr > 0x100000000ULL - DVS_PAYLOAD ||
	    (addr & 3) || (count && !pending))
		return -EINVAL;
	if (!running || programmed || count == 2 || active != (count == 1))
		return -EAGAIN;
	if (count && (pending > 0x100000000ULL - DVS_PAYLOAD ||
		      (pending < addr + DVS_PAYLOAD && addr < pending + DVS_PAYLOAD)))
		return -EINVAL;
	return 0;
}
#endif
