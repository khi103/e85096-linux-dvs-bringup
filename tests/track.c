/* SPDX-License-Identifier: MIT */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "../tools/runtime/events.h"

extern int dvs_track(const uint32_t *, size_t, float *);
static uint32_t grid[2*GRID];
static float obs[10];
static int run(void) { return dvs_track(grid,sizeof grid,obs); }

static void cluster(int x,int y, int pol)
{
    for (int i=x; i<x+18; ++i)
        for (int j=y; j<y+28; ++j)
            grid[pol*GRID+j*INPUT_X+i]=128;
}

int main(void)
{
    assert(dvs_track(NULL,sizeof grid,obs)==-1);
    assert(dvs_track(grid,sizeof grid,NULL)==-1);
    assert(dvs_track(grid,sizeof grid-1,obs)==-1);
    assert(!run());
    grid[GRID]=UINT32_MAX;
    assert(!run());
    cluster(0,0,1);
    assert(run()==1 && !obs[2] && !obs[3] && obs[4]==18 && obs[5]==28);
    cluster(142,92,0);
    assert(run()==2);
    memset(grid,0,sizeof grid);
    cluster(142,92,0);
    assert(run()==1 && obs[4]==160 && obs[5]==120);
    memset(grid,0xff,sizeof grid);
    assert(run()==2);
    for (unsigned i=0; i<2*GRID; ++i) grid[i]=9;
    assert(!run() && obs[8]==72);
    cluster(12,21,0);
    assert(run()==1 && obs[8]==72);
    puts("TRACK_PASS invalid=3 quiet=3 edge=2 ambiguous=2 background=1");
}
