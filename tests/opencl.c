/* SPDX-License-Identifier: MIT */
/* CPU-only ABI double, built only for host tests. Not included in a release. */
#include <assert.h>
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include "../tools/runtime/events.h"

typedef unsigned char uchar;
typedef unsigned int uint;
typedef void *handle;
typedef uint64_t wide;
static size_t job[2];
static size_t get_global_id(int dim) { return job[dim]; }
#define __kernel
#define __global
#include "../tools/runtime/events.cl"

static unsigned live, jobs, fault;
static handle source, target;
static int platform, device;
static handle create(int *out) { ++live; *out=0; return malloc(8); }
static int dispose(handle ptr) { assert(live && ptr); --live; free(ptr); return 0; }
int outstanding(void) { return (int)live; }
int calls(void) { return (int)jobs; }
void inject(uint n) { fault=n; }

int clGetPlatformIDs(uint n, handle *array, uint *count)
{
    if (count) *count=1;
    if (n) array[0]=&platform;
    return 0;
}
int clGetDeviceIDs(handle p, wide type, uint n, handle *array, uint *count)
{
    assert(p==&platform && type==4);
    if (count) *count=1;
    if (n) array[0]=&device;
    return 0;
}
int clGetDeviceInfo(handle d, uint id, size_t len, void *value, size_t *size)
{
    assert(d==&device && !size);
    if (id==0x1000) {
        assert(len==8);
        *(wide *)value = fault==1 ? 2 : 4;
    } else {
        assert(len>=16);
        strcpy(value,id==0x102b ? "Mali-G52" : id==0x102c ? "ARM" : "ABI_MOCK");
    }
    return 0;
}
handle clCreateContext(intptr_t *p,uint n,handle *d,void *notify,void *user,int *err)
{
    assert(p[0]==0x1084 && p[1]==(intptr_t)&platform && !p[2]);
    assert(n==1 && d[0]==&device && !notify && !user);
    return create(err);
}
handle clCreateCommandQueue(handle c,handle d,wide props,int *err)
{
    assert(c && d==&device && props==2);
    return create(err);
}
handle clCreateProgramWithSource(handle c,uint n,const char **s,size_t *lens,int *err)
{
    assert(c && n==1 && strstr(s[0],"void polarity(") && lens[0]==strlen(s[0]));
    return create(err);
}
int clBuildProgram(handle p,uint n,handle *d,const char *args,void *notify,void *user)
{
    assert(p && n==1 && d[0]==&device && !args[0] && !notify && !user);
    return fault==2 ? -11 : 0;
}
int clGetProgramBuildInfo(handle p,handle d,uint id,size_t n,char *buf,size_t *size)
{
    assert(p && d==&device && id==0x1183 && n>=10 && !size);
    strcpy(buf,"fixture");
    return 0;
}
handle clCreateKernel(handle p,const char *name,int *err)
{
    assert(p && !strcmp(name,"polarity"));
    return create(err);
}
handle clCreateBuffer(handle ctx,wide flags,size_t n,void *host,int *err)
{
    assert(ctx && !host && ((flags==4 && n==PIXELS) || (flags==2 && n==PIXELS*3)));
    ++live;
    *err=0;
    return malloc(n);
}
int clSetKernelArg(handle k,uint i,size_t len,handle *obj)
{
    assert(k && i<2 && len==sizeof(handle) && *obj);
    if (i==0) source=*obj;
    else target=*obj;
    return 0;
}
int clEnqueueNDRangeKernel(handle q,handle k,uint dims,size_t *off,size_t *shape,
                           size_t *local,uint n,handle *wait,handle *event)
{
    int err;
    assert(q && k && dims==2 && !off && shape[0]==480 && shape[1]==360);
    assert(!local && !n && !wait && event);
    if (fault==3) return -5;
    *event=create(&err);
    for (job[1]=0; job[1]<shape[1]; ++job[1])
        for (job[0]=0; job[0]<shape[0]; ++job[0])
            polarity(source,target);
    if (fault==6) ((uchar *)target)[0]^=1;
    ++jobs;
    return 0;
}
#define COPY_ARGS handle q,handle buf,uint block,size_t off,size_t len,void *host, \
                  uint n,handle *wait,handle *ev
int clEnqueueWriteBuffer(COPY_ARGS)
{
    assert(q && buf==source && block && !off && len==PIXELS && !n && !wait && !ev);
    memcpy(buf,host,len);
    return 0;
}
int clEnqueueReadBuffer(COPY_ARGS)
{
    assert(q && buf==target && block && !off && len==PIXELS*3 && !n && !wait && !ev);
    memcpy(host,buf,len);
    return 0;
}
int clGetEventInfo(handle ev,uint id,size_t len,int *value,size_t *size)
{
    assert(ev && id==0x11d3 && len==4 && !size);
    *value = fault==4;
    return 0;
}
int clGetEventProfilingInfo(handle ev,uint id,size_t len,wide *value,size_t *size)
{
    assert(ev && len==8 && (id==0x1282 || id==0x1283) && !size);
    *value = id==0x1282 ? 1 : fault==5 ? 0 : 1001;
    return 0;
}
int clFinish(handle q) { assert(q); return 0; }
int clReleaseEvent(handle h) { return dispose(h); }
int clReleaseMemObject(handle h) { return dispose(h); }
int clReleaseKernel(handle h) { return dispose(h); }
int clReleaseProgram(handle h) { return dispose(h); }
int clReleaseCommandQueue(handle h) { return dispose(h); }
int clReleaseContext(handle h) { return dispose(h); }
