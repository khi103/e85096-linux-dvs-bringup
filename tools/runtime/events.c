/* SPDX-License-Identifier: MIT */
/* Decoder for the S5KRC1S RAW8 packet transport. A DMA buffer is not an image. */
#include "events.h"
#include <stdbool.h>
#include <string.h>

#define PERIOD_US (UINT64_C(4194304) * 1000)
#define WINDOW_US 60000U
#define GROUPS (SENSOR_Y / 8)

/* Two padding bytes after the last group keep each neighborhood read in bounds. */
typedef unsigned char plane[SENSOR_X+2][GROUPS+3];
enum { BANDS=4, COLUMNS_PER_BAND=SENSOR_X/BANDS };
_Static_assert(SENSOR_X % (6*BANDS)==0, "both output planes must align at band boundaries");

struct stream {
    uint64_t m[METRICS];
    uint32_t ref, col, slot;
    unsigned begin, end, preview_us, interval;
    uint64_t boundary;
    dvs_sink sink;
    void *user;
    bool have_ref, have_column, have_time, have_end;
    unsigned char view[PIXELS];
    uint32_t bins[2*GRID];
    plane recent[2];
};

size_t dvs_size(void) { return sizeof(struct stream); }
const uint64_t *dvs_metrics(const struct stream *s) { return s->m; }
const unsigned char *dvs_map(const struct stream *s) { return s->view; }
const uint32_t *dvs_grid(const struct stream *s) { return s->bins; }

void dvs_init(struct stream *s)
{
    memset(s, 0, sizeof *s);
    s->boundary = WINDOW_US;
    s->interval = WINDOW_US;
    s->end = SENSOR_X;
}

int dvs_band(struct stream *s, unsigned band)
{
    if (!s || band>=BANDS || s->m[BUFFERS] || s->m[ERROR]) return -1;
    s->begin = band*COLUMNS_PER_BAND;
    s->end = s->begin+COLUMNS_PER_BAND;
    return 0;
}

int dvs_preview(struct stream *s, unsigned us)
{
    if (!s || (us!=0 && us!=6000 && us!=3000)) return -1;
    s->preview_us=us;
    return 0;
}

int dvs_fast_view(struct stream *s)
{
    if (!s || s->m[BUFFERS] || s->m[ERROR] || s->have_time) return -1;
    s->boundary = s->interval = WINDOW_US/2;
    return 0;
}

int dvs_collect(unsigned band, const unsigned char *map, const unsigned char *grid,
                unsigned char *out, unsigned char *bins)
{
    if (band>=BANDS || !map || !grid || !out || !bins) return -1;
    for (unsigned y=0; y<FRAME_Y; ++y) {
        size_t at=y*FRAME_X+band*(FRAME_X/BANDS);
        memcpy(out+at, map+at, FRAME_X/BANDS);
    }
    for (unsigned y=0; y<2*INPUT_Y; ++y) {
        size_t at=sizeof(uint32_t)*(y*INPUT_X+band*(INPUT_X/BANDS));
        memcpy(bins+at, grid+at, sizeof(uint32_t)*(INPUT_X/BANDS));
    }
    return 0;
}

void dvs_bind(struct stream *s, dvs_sink fn, void *user)
{
    s->sink = fn;
    s->user = user;
}

void dvs_clear(struct stream *s)
{
    /* Keep link sequence, timing, motion history and the failure latch. */
    memset(s->view, 0, sizeof s->view);
    memset(s->bins, 0, sizeof s->bins);
}

static inline uint32_t word_at(const unsigned char *p)
{
    return (uint32_t)p[0]<<24 | (uint32_t)p[1]<<16 | (uint32_t)p[2]<<8 | p[3];
}

static inline unsigned neighborhood(const unsigned char *p)
{
#if __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__
    uint32_t window;
    memcpy(&window, p-1, sizeof window);
    return (window >> 7) & 1023u;
#else
    return (p[-1] >> 7) | ((unsigned)*p << 1) | ((unsigned)(p[1]&1) << 9);
#endif
}

static inline unsigned supported(const struct stream *s, unsigned x, unsigned y)
{
    /* Two millisecond buckets. Exclude the center even for repeated pixels. */
    unsigned edge = 0, center = 0;
    for (unsigned j=0; j<2; ++j) {
        edge |= neighborhood(&s->recent[j][x][y]) |
                neighborhood(&s->recent[j][x+2][y]);
        center |= neighborhood(&s->recent[j][x+1][y]);
    }
    return (edge >> 1) | edge | (edge >> 2) | center | (center >> 2);
}

static inline int emit(struct stream *s, unsigned base, unsigned mask, unsigned off)
{
    if (!mask)
        return CLEAN;
    if (base >= SENSOR_Y/8)
        return BAD_GROUP;
    if (!s->have_column || !s->have_time) {
        if (s->m[BUFFERS] || (s->have_time && s->have_end))
            return SYNC_LOST;
        s->m[UNANCHORED] += __builtin_popcount(mask);
        return CLEAN;
    }
    unsigned x = s->col;
    if (x < s->begin || x >= s->end) {
        /* Each neighbor contributes its raw history but never a second event. */
        s->recent[s->slot][x+1][base+1] |= (unsigned char)mask;
        return CLEAN;
    }
    unsigned neighbors = supported(s, x, base+1) | (mask << 1);
    bool show = !s->preview_us || s->m[ELAPSED_US]+s->preview_us >= s->boundary;
    s->recent[s->slot][x+1][base+1] |= (unsigned char)mask;
    while (mask) {
        unsigned bit = (unsigned)__builtin_ctz(mask);
        unsigned y = base*8 + bit;
        mask &= mask-1;
        unsigned pos = (y/2)*FRAME_X + x/2;
        ++s->m[off ? OFF : ON];
        if (!s->preview_us)
            s->view[pos] |= (unsigned char)(1U << off);
        if (neighbors & (1U<<bit)) {
            ++s->m[SUPPORTED];
            if (show)
                s->view[pos] |= (unsigned char)(4U | (1U << off));
            size_t j = off*GRID + (y/6)*INPUT_X + x/6;
            if (s->bins[j] == UINT32_MAX)
                return SYNC_LOST;
            ++s->bins[j];
        }
    }
    return CLEAN;
}

static int sub_time(struct stream *s, uint32_t sub)
{
    if (sub >= 1000)
        return BAD_SUB;
    if (!s->have_ref)
        return s->m[BUFFERS] ? SYNC_LOST : CLEAN;
    uint64_t t = (uint64_t)s->ref*1000 + sub;
    if (s->have_time) {
        uint64_t prev = s->m[LAST_US];
        uint64_t step = (t + PERIOD_US - prev) % PERIOD_US;
        /* The 2 kHz table has a nominal 494 us scan. Never repair a bit,
           reorder data, or advance a guessed time after a missing scan. */
        if (step < 247 || step > 741)
            return CLOCK_GAP;
        if (t < prev)
            ++s->m[WRAPS];
        if (!s->m[MIN_STEP] || step < s->m[MIN_STEP])
            s->m[MIN_STEP] = step;
        if (step > s->m[MAX_STEP])
            s->m[MAX_STEP] = step;
        s->m[ELAPSED_US] += step;
        unsigned slot = (unsigned)((s->m[ELAPSED_US]/1000) & 1);
        if (s->slot != slot) {
            s->slot = slot;
            memset(s->recent[slot]+s->begin, 0, (s->end-s->begin+2)*sizeof s->recent[slot][0]);
        }
        if (s->sink && s->m[ELAPSED_US] >= s->boundary) {
            if (s->sink(s, s->boundary, s->user))
                return SINK_FAILED;
            /* Keep the 60 ms analysis histogram intact across the display midpoint. */
            if (s->boundary % WINDOW_US)
                memset(s->view, 0, sizeof s->view);
            else
                dvs_clear(s);
            s->boundary += s->interval;
        }
    } else {
        s->m[FIRST_US] = t;
        s->have_time = true;
    }
    s->m[LAST_US] = t;
    ++s->m[SUBS];
    return CLEAN;
}

static inline int packet(struct stream *s, uint32_t w)
{
    if (w & 0x80000000U) {
        if (s->have_column && s->have_time && (s->col+1<s->begin || s->col>s->end))
            return CLEAN;
        unsigned base = (w>>18)&127U, offset = (w>>26)&31U;
        int rc = emit(s, base, w&255U, offset ? ((w>>16)&1U) : 0U);
        if (rc != CLEAN)
            return rc;
        return emit(s, base+offset, (w>>8)&255U, offset ? ((w>>17)&1U) : 1U);
    }
    switch (w>>26) {
    case 1:
        s->col = w & 2047U;
        if (s->col >= SENSOR_X)
            return BAD_COLUMN;
        s->have_column = true;
        ++s->m[COLUMNS];
        return CLEAN;
    case 2:
        if (w & (1U<<23))
            return sub_time(s, w&1023U);
        s->ref = w & 0x3fffffU;
        s->have_ref = true;
        ++s->m[REFS];
        return CLEAN;
    case 3: {
        uint32_t number = (w>>11)&255U;
        if (s->have_end && number != ((s->m[LAST_FRAME]+1U)&255U))
            return FRAME_GAP;
        s->m[LAST_FRAME] = number;
        s->have_end = true;
        s->have_column = false;
        ++s->m[ENDS];
        return CLEAN;
    }
    default:
        return BAD_TYPE;
    }
}

int dvs_feed(struct stream *s, const unsigned char *data, size_t len)
{
    uint64_t *m = s->m;
    if (m[ERROR])
        return (int)m[ERROR];
    if (!data || len != DMA_BYTES)
        return (int)(m[ERROR]=LENGTH);
    for (unsigned y=0; y<ROW_COUNT; ++y) {
        const unsigned char *row = data + ROW_BYTES*y;
        bool padding = false;
        for (unsigned i=0; i<ROW_BYTES; i+=4) {
            uint32_t w = word_at(row+i);
            if (!w && i) {
                padding = true;
                continue;
            }
            int rc = !w ? EMPTY_ROW : padding ? BAD_PADDING : packet(s, w);
            if (rc != CLEAN) {
                m[BAD_ROW] = y;
                m[BAD_WORD] = i/4;
                return (int)(m[ERROR]=rc);
            }
            ++m[WORDS];
        }
        ++m[ROWS];
    }
    ++m[BUFFERS];
    if (m[BUFFERS] >= 3 && (!s->have_time || !s->have_end))
        return (int)(m[ERROR]=NO_CLOCK);
    return CLEAN;
}

void dvs_rgb(const unsigned char *map, unsigned char *rgb)
{
    /* A 3x3 support test renders isolated pixels dimly. Same integer rule as the GPU. */
    for (int y=0; y<FRAME_Y; ++y) {
        for (int x=0; x<FRAME_X; ++x) {
            int i = y*FRAME_X+x;
            unsigned flags = map[i], neighbors = 0;
            if (flags) {
                for (int dy=-1; dy<=1; ++dy)
                    for (int dx=-1; dx<=1; ++dx)
                        if ((unsigned)(x+dx)<FRAME_X && (unsigned)(y+dy)<FRAME_Y)
                            neighbors += map[i+dy*FRAME_X+dx] != 0;
            }
            unsigned gain = flags&4U ? 4 : neighbors >= 3 ? 2 : 1;
            unsigned on = (flags&1U) != 0, off = (flags&2U) != 0;
            rgb[i*3]   = (unsigned char)(9  + gain*(off ? 60 : 7*on));
            rgb[i*3+1] = (unsigned char)(21 + gain*(on ? 53 : 22*off));
            rgb[i*3+2] = (unsigned char)(34 + gain*(on ? 47 : 14*off));
        }
    }
}
