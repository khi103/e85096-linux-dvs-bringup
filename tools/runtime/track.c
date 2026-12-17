/* SPDX-License-Identifier: MIT */
/* Robust foreground estimate on the two 160 x 120 event count planes.
 * No previous image or human template is required. Coordinates in grid cells.
 */
#include "events.h"
#include <string.h>

enum { X=80, Y=60, CELLS=X*Y, LIMIT=4095 };

static unsigned rank_value(const uint16_t *hist, unsigned rank)
{
    for (unsigned k=0; k<=LIMIT; ++k) {
        if (rank < hist[k]) return k;
        rank -= hist[k];
    }
    return LIMIT;
}

static unsigned boundary(const uint32_t *h, unsigned n, unsigned rank)
{
    for (unsigned i=0; i<n; ++i) {
        if (rank < h[i]) return i;
        rank -= h[i];
    }
    return n-1;
}

/* 0 quiet, 1 a single cluster, 2 multiple or diffuse sources. */
int dvs_track(const uint32_t *grid, size_t bytes, float *out)
{
    if (!grid || !out || bytes != 2*GRID*sizeof *grid)
        return -1;
    memset(out,0,10*sizeof *out);
    uint16_t weight[CELLS], hist[LIMIT+1]={0};
    uint16_t todo[CELLS], best[CELLS];
    uint8_t seen[CELLS]={0};
    for (int y=0; y<Y; ++y)
        for (int x=0; x<X; ++x) {
            unsigned j = 2*y*INPUT_X + 2*x;
            uint64_t sum=0;
            for (unsigned off=0; off<2*GRID; off+=GRID)
                for (unsigned row=0; row<=INPUT_X; row+=INPUT_X) {
                    sum += grid[j+off+row];
                    sum += grid[j+off+row+1];
                }
            unsigned q=sum>LIMIT ? LIMIT : (unsigned)sum;
            weight[y*X+x]=(uint16_t)q;
            ++hist[q];
        }
    unsigned center=rank_value(hist,CELLS/2);
    unsigned spread=rank_value(hist,CELLS*3/4)-rank_value(hist,CELLS/4);
    unsigned floor=center+3*spread+center/3+3;
    if (floor<7) floor=7;
    out[8]=(float)center;
    out[9]=(float)floor;
    unsigned foreground=0;
    for (unsigned i=0; i<CELLS; ++i) {
        weight[i]=(weight[i]>floor) ? weight[i]-floor : 0;
        if (weight[i]) ++foreground;
    }
    if (foreground > CELLS*2/5 || floor >= LIMIT)
        return 2;
    unsigned first=0, second=0, size=0;
    for (int i=0; i<CELLS; ++i) {
        if (seen[i] || !weight[i]) continue;
        unsigned score=0, n=1;
        todo[0]=(uint16_t)i;
        seen[i]=1;
        for (unsigned t=0; t<n; ++t) {
            int z=todo[t], x=z%X, y=z/X;
            score+=weight[z]>256 ? 256 : weight[z];
            for (int dy=-1; dy<=1; ++dy)
                for (int dx=-1; dx<=1; ++dx) {
                    if ((unsigned)(x+dx)>=X || (unsigned)(y+dy)>=Y) continue;
                    int k=z+dy*X+dx;
                    if (!seen[k] && weight[k]) {
                        seen[k]=1;
                        todo[n++]=(uint16_t)k;
                    }
                }
        }
        if (n<6 || score<45) continue;
        if (score>first) {
            second=first;
            first=score;
            size=n;
            memcpy(best,todo,n*sizeof *best);
        } else if (score>second) second=score;
    }
    if (!size) return 0;
    if (second*2 >= first) return 2;

    uint32_t hx[X]={0},hy[Y]={0};
    uint64_t sx=0,sy=0;
    for (unsigned j=0; j<size; ++j) {
        unsigned z=best[j], x=z%X, y=z/X;
        unsigned w=weight[z]>256 ? 256 : weight[z];
        hx[x]+=w;
        hy[y]+=w;
        sx+=(2*x+1)*w;
        sy+=(2*y+1)*w;
    }
    unsigned l=boundary(hx,X,first/50), r=boundary(hx,X,first-1-first/50);
    unsigned t=boundary(hy,Y,first/50), b=boundary(hy,Y,first-1-first/50);
    if (r-l<2 || b-t<2) return 0;
    out[0]=(float)sx/(float)first;
    out[1]=(float)sy/(float)first;
    out[2]=(float)(2*l);
    out[3]=(float)(2*t);
    out[4]=(float)(2*r+2);
    out[5]=(float)(2*b+2);
    out[6]=(float)size;
    out[7]=(float)first;
    return 1;
}
