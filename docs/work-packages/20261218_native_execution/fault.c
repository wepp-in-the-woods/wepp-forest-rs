// Linux scratch process only. Inject faults at real filesystem boundaries.
// Build with cc -shared -fPIC fault.c -o fault.so -ldl.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int matches(int fd, const char *suffix) {
    char name[64], path[4096];
    snprintf(name, sizeof name, "/proc/self/fd/%d", fd);
    ssize_t n = readlink(name, path, sizeof path);
    size_t len = strlen(suffix);
    return n > 0 && (size_t)n >= len && !memcmp(path+n-len, suffix, len);
}

ssize_t write(int fd, const void *buf, size_t size) {
    ssize_t (*real_write)(int,const void*,size_t) = dlsym(RTLD_NEXT, "write");
    const char *mode = getenv("PROBE");
    if (mode && fd > 2) {
        if (!strcmp(mode,"local") && matches(fd,"/H2.hbp")) {
            errno = ENOSPC;
            return -1;
        }
        if (matches(fd,"/H.wq.daily.parquet")) {
            if (!strcmp(mode,"shared")) {
                errno = ENOSPC;
                return -1;
            }
            if (!strcmp(mode,"slow")) usleep(75000);
        }
        if (!strcmp(mode,"pause") && matches(fd,"/H1.hbp")) usleep(400000);
    }
    return real_write(fd,buf,size);
}

int linkat(int a, const char *src, int b, const char *dst, int flags) {
    int (*real_link)(int,const char*,int,const char*,int) = dlsym(RTLD_NEXT, "linkat");
    int result = real_link(a,src,b,dst,flags);
    const char *mode = getenv("PROBE");
    if (!result && mode && !strcmp(mode,"kill")) raise(SIGKILL);
    return result;
}
