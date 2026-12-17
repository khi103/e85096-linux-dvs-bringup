/* SPDX-License-Identifier: MIT */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../tools/runtime/events.h"

static unsigned char frame[DMA_BYTES], rgb[3*PIXELS];
static unsigned slices;

static int receive(const struct stream *s, uint64_t ts, void *arg)
{
    ++slices;
    assert(ts == (uint64_t)slices*60000);
    assert(dvs_metrics(s)[ELAPSED_US] >= ts && dvs_metrics(s)[ELAPSED_US] < ts+494);
    uint64_t sum = 0;
    for (unsigned i=0; i<2*GRID; ++i)
        sum += dvs_grid(s)[i];
    assert(sum == dvs_metrics(s)[SUPPORTED]-*(uint64_t *)arg);
    *(uint64_t *)arg += sum;
    return slices == 3;
}

static void put(unsigned y, unsigned j, uint32_t word)
{
    unsigned char *p = frame + y*ROW_BYTES + j*4;
    p[0] = word >> 24;
    p[1] = word >> 16;
    p[2] = word >> 8;
    p[3] = word;
}

static void make(unsigned start)
{
    memset(frame, 0, sizeof(frame));
    for (unsigned i=0; i<ROW_COUNT; ++i) {
        unsigned n = start+i;
        uint64_t t = (4194304000ULL - 500 + (uint64_t)n*494) % 4194304000ULL;
        put(i, 0, 0x08000000U | (uint32_t)(t/1000));
        put(i, 1, 0x08800000U | (uint32_t)(t%1000));
        put(i, 2, 0x04000000U | (n%2 ? 959 : 0));
        /* Single group at rows 712,713,719, and two groups at rows 0 and 15. */
        put(i, 3, 0x80000000U | (89U<<18) | 0x8003U);
        put(i, 4, 0x84000000U | (1U<<17) | 0x8001U);
        put(i, 5, 0x0c000000U | (((n+253)&255)<<11));
    }
}

int main(void)
{
    struct stream *s = malloc(dvs_size());
    assert(s != NULL);
    dvs_init(s);
    const uint64_t *m = dvs_metrics(s);
    for (unsigned n=0; n<4; ++n) {
        make(n*ROW_COUNT);
        assert(dvs_feed(s,frame,sizeof(frame)) == CLEAN);
        assert(m[ENDS] == (n+1)*128 && m[SUBS] == m[ENDS]);
        assert(m[ON] == m[ENDS]*3 && m[OFF] == m[ENDS]*2);
    }
    assert(m[BUFFERS]==4 && m[WRAPS]==1 && m[ELAPSED_US]==511*494);
    assert(m[MIN_STEP]==494 && m[MAX_STEP]==494);
    assert(dvs_map(s)[0]==1 && dvs_map(s)[PIXELS-1]==2);
    assert(dvs_grid(s)[(713/6)*INPUT_X] && m[SUPPORTED] > 0);
    dvs_rgb(dvs_map(s),rgb);
    assert(rgb[0]==16 && rgb[1]==74 && rgb[2]==81);
    dvs_clear(s);
    assert(!dvs_map(s)[0] && !dvs_grid(s)[(713/6)*INPUT_X] && m[ENDS]==512);
    make(513);
    assert(dvs_feed(s,frame,sizeof(frame)) == CLOCK_GAP);
    make(512);
    assert(dvs_feed(s,frame,sizeof(frame)) == CLOCK_GAP);
    dvs_init(s);
    assert(dvs_feed(s,frame,sizeof(frame)-ROW_BYTES)==LENGTH);
    struct injection { unsigned row,index; uint32_t value; int status; };
    const struct injection cases[] = {
        {127,0,0,EMPTY_ROW}, {1,1,0x00800008,BAD_TYPE}, {1,2,0x040003c0,BAD_COLUMN},
        {3,3,0x80000001U | (90U<<18),BAD_GROUP},
        {3,4,0x84000100U | (89U<<18),BAD_GROUP}, {1,1,0x088003e8,BAD_SUB},
        {2,1,0x088003e7,CLOCK_GAP}, {6,5,0x0c000000,FRAME_GAP}, {67,8,1,BAD_PADDING},
        {1,2,0x80000001,SYNC_LOST}
    };
    for (unsigned i=0; i<sizeof(cases)/sizeof(cases[0]); ++i) {
        dvs_init(s);
        make(0);
        const struct injection *c=cases+i;
        put(c->row,c->index,c->value);
        int result=dvs_feed(s,frame,sizeof(frame));
        if (result!=c->status)
            fprintf(stderr,"case %u rc=%d at %lu/%lu\n",i,result,(unsigned long)m[BAD_ROW],
                    (unsigned long)m[BAD_WORD]);
        assert(result==c->status && m[BAD_ROW]==c->row && m[BAD_WORD]==c->index);
        assert(dvs_feed(s,frame,sizeof(frame))==c->status);
    }
    dvs_init(s);
    memset(frame,0,sizeof(frame));
    for (unsigned i=0;i<ROW_COUNT;i++) put(i,0,0x04000005);
    assert(!dvs_feed(s,frame,sizeof(frame)));
    assert(!dvs_feed(s,frame,sizeof(frame)));
    assert(dvs_feed(s,frame,sizeof(frame))==NO_CLOCK);
    dvs_init(s);
    uint64_t seen = 0;
    dvs_bind(s,receive,&seen);
    make(0);
    /* First scan is a fragment until reference and sub are both known. */
    put(0,0,0x04000000);
    assert(!dvs_feed(s,frame,sizeof(frame)));
    assert(m[UNANCHORED] == 5 && m[WRAPS] == 1);
    make(128);
    assert(!dvs_feed(s,frame,sizeof(frame)));
    make(256);
    assert(dvs_feed(s,frame,sizeof(frame)) == SINK_FAILED);
    assert(slices == 3 && seen > 0 && m[BUFFERS] == 2);
    /* A hot pixel has no neighbor. Adjacent groups and columns do. */
    dvs_init(s);
    make(0);
    for (unsigned i=0; i<ROW_COUNT; ++i) {
        put(i,2,0x04000005);
        put(i,3,0x80000080);
        put(i,4,0x80000000);
    }
    assert(!dvs_feed(s,frame,sizeof(frame)) && !m[SUPPORTED]);
    make(128);
    put(0,2,0x04000006);
    put(0,3,0x80040001);
    assert(!dvs_feed(s,frame,sizeof(frame)) && dvs_grid(s)[INPUT_X+1] == 1);
    free(s);
    puts("PACKETS_PASS rows=512 events=2560 wraps=1 errors=14 buckets=3 hot=0");
    return 0;
}
