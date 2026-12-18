/* SPDX-License-Identifier: MIT
 * Read seven visible strokes from two 160x120 supported event-count planes.
 * All targets have identical corner marks. No source order or timing input.
 */
#include "events.h"
#include <string.h>
#include <stdlib.h>

enum { W=INPUT_X, H=INPUT_Y, STRIDE=W+1, KEEP=12 };
typedef struct { float x,y; } Point;
typedef struct { int x,y,h,slope; float score; } Candidate;
static const int glyph[10]={63,6,91,79,102,109,125,7,127,111};
static int lo(int a,int b) { return a<b?a:b; }
static int hi(int a,int b) { return a>b?a:b; }
static float minf(float a,float b) { return a<b?a:b; }
static float maxf(float a,float b) { return a>b?a:b; }
static int quantile(const int *hist,int n)
{
    for(int i=0;i<255;i++) {
        n-=hist[i];
        if(n<0) return i;
    }
    return 255;
}
static inline int box(const int *sum,int x,int y,int r)
{
    int l=hi(0,x-r),a=hi(0,y-r)*STRIDE;
    int u=lo(W,x+r+1),b=lo(H,y+r+1)*STRIDE;
    if(l>=u || a>=b) return 0;
    return sum[b+u]-sum[a+u]-sum[b+l]+sum[a+l];
}
static float mean(const int *s,Point p,int r)
{
    return box(s,(int)p.x,(int)p.y,r)/(float)((2*r+1)*(2*r+1));
}
static Point refine(const unsigned char *mass,Point p,int r)
{
    int sx=0,sy=0,n=0;
    for(int j=hi(0,(int)p.y-r);j<=lo(H-1,(int)p.y+r);j++)
        for(int i=hi(0,(int)p.x-r);i<=lo(W-1,(int)p.x+r);i++){
            int v=mass[j*W+i];
            sx+=v*i;
            sy+=v*j;
            n+=v;
        }
    if(n) return (Point){.5f+sx/(float)n,.5f+sy/(float)n};
    return p;
}
static Point at(const Point *q,float x,float y)
{
    float u=(x-12)/76, v=(y-20)/120;
    return (Point){(1-v)*((1-u)*q[0].x+u*q[1].x)+v*((1-u)*q[2].x+u*q[3].x),
                   (1-v)*((1-u)*q[0].y+u*q[1].y)+v*((1-u)*q[2].y+u*q[3].y)};
}
/* Locate four joint maxima over a small range of camera roll and target size. */
static void find(const int *s,Candidate *best)
{
    for(int h=23;h<=99;h+=hi(2,h/11)) {
        int w=(h*76+60)/120, r=hi(1,(h+7)/16), stride=hi(1,h/19);
        float scale=1.f/((2*r+1)*(2*r+1));
        for(int slope=-1;slope<=1;slope++) {
            int u=slope*((h+6)/12),v=slope*((w+6)/12);
            for(int y=r+hi(0,-v);y+h+hi(v,0)<H-r;y+=stride)
                for(int x=r+hi(0,u);x+w+hi(-u,0)<W-r;x+=stride) {
                    int a=box(s,x,y,r);
                    if(a<4*r) continue;
                    int b=box(s,x+w,y+v,r), c=box(s,x-u,y+h,r);
                    int d=box(s,x+w-u,y+h+v,r);
                    int low=lo(lo(a,b),lo(c,d));
                    if(low<4*r) continue;
                    float score=(4*low+lo(2*low,a)+lo(2*low,b)+lo(2*low,c)+lo(2*low,d))*scale;
                    if(score<=best[KEEP-1].score) continue;
                    int k=KEEP-1;
                    while(k && best[k-1].score<score) {
                        best[k]=best[k-1];
                        --k;
                    }
                    best[k]=(Candidate){x,y,h,slope,score};
                }
        }
    }
}
static float decode(const int *s,const unsigned char *mass,Candidate c,float *out)
{
    int h=c.h, w=(h*76+60)/120;
    int u=c.slope*((h+6)/12),v=c.slope*((w+6)/12);
    float x=c.x+.5f, y=c.y+.5f;
    Point q[4]={{x,y},{x+w,y+v},{x-u,y+h},{x+w-u,y+h+v}};
    int r=hi(1,h/15), b=hi(1,h/25);
    float corner=0,least=1e6f;
    for(int i=0;i<4;i++) {
        q[i]=refine(mass,q[i],hi(2,h/10));
        q[i]=refine(mass,q[i],hi(2,h/11));
        float val=mean(s,q[i],r);
        least=minf(least,val);
        corner+=val*.25f;
    }
    if(least<.32f*corner || corner<.9f) return 0;
    /* Same asymmetric mark at the top left on every card. Also handles a
     * horizontal or vertical inversion of the optical assembly. */
    int key=0;
    float top=0,runner=0;
    for(int i=0;i<4;i++) {
        float value=mean(s,at(q,(i&1)?69:31,(i&2)?140:20),b);
        if(value>top) { runner=top; top=value; key=i; }
        else runner=maxf(runner,value);
    }
    if(top<.28f*corner || runner>.72f*top) return 0;
    Point z[4];
    for(int i=0;i<4;i++) z[i]=q[i^key];
    const int blank[][2]={{12,56},{88,56},{12,104},{88,104},{50,56},{50,104},
                          {50,20},{50,140},{2,80},{98,80}};
    float floor=0;
    for(unsigned i=0;i<sizeof blank/sizeof blank[0];i++)
        floor+=mean(s,at(z,blank[i][0],blank[i][1]),b);
    floor*=.1f;
    if(floor>.42f*corner || top<2*floor) return 0;
    static const int pos[7][2]={{50,36},{74,58},{74,102},{50,124},{26,102},{26,58},{50,80}};
    float val[7],max=0;
    for(int j=0;j<7;j++) {
        float t=0;
        for(int i=-1;i<=1;i++) {
            int a=pos[j][0],d=pos[j][1];
            Point p=at(z,a+(a==50?9*i:0),d+(a==50?0:9*i));
            t+=mean(s,p,b);
        }
        val[j]=maxf(0,t/3-floor);
        max=maxf(max,val[j]);
    }
    if(max<.39f*corner) return 0;
    float threshold=.36f*max;
    int bits=0;
    for(int i=0;i<7;i++) if(val[i]>threshold) bits|=1<<i;
    int number=-1;
    for(int i=0;i<10;i++) if(bits==glyph[i]) number=i;
    Point center=at(z,50,80);
    out[0]=center.x; out[1]=center.y; out[2]=h;
    out[3]=number; out[4]=key;
    for(int j=0;j<7;j++) out[5+j]=val[j]/max;
    return c.score*(corner-floor);
}

/* 0 no trustworthy card, 1 localized. A negative digit leaves direction usable. */
int dvs_digit(const uint32_t *grid,size_t bytes,float *out)
{
    if(!grid || !out || bytes!=2*GRID*sizeof *grid) return -1;
    memset(out,0,12*sizeof *out);
    int hist[256]={0},sum[(H+1)*STRIDE]={0};
    unsigned char mass[GRID];
    for(int i=0;i<GRID;i++) {
        uint64_t n=(uint64_t)grid[i]+grid[GRID+i];
        mass[i]=(n>255)?255:(unsigned char)n;
        hist[mass[i]]++;
    }
    int mid=quantile(hist,GRID/2);
    int cut=mid+2*(quantile(hist,3*GRID/4)-mid)+1;
    int count=0;
    for(int y=0;y<H;y++){
        int row=0;
        for(int x=0;x<W;x++) {
            int i=y*W+x;
            int v=lo(48,hi(0,(int)mass[i]-cut));
            mass[i]=(unsigned char)v;
            row+=v;
            count+=v>0;
            sum[(y+1)*STRIDE+x+1]=row+sum[y*STRIDE+x+1];
        }
    }
    if(count<24 || count>GRID/2) return 0;
    Candidate best[KEEP]={0};
    find(sum,best);
    float score=0,observed[12];
    for(int i=0;i<KEEP && best[i].score>0;i++) {
        float s=decode(sum,mass,best[i],observed);
        if(s>score) {
            score=s;
            memcpy(out,observed,sizeof observed);
        }
    }
    return score>0;
}
