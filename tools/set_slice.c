#define _GNU_SOURCE
#include <errno.h>
#include <linux/sched.h>
#include <linux/sched/types.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    if (argc != 3) {
        fprintf(stderr, "usage: %s <pid|tid> <slice_us>\n", argv[0]);
        return 2;
    }

    pid_t pid = (pid_t)atoi(argv[1]);
    long us = atol(argv[2]);
    if (pid <= 0 || us <= 0) {
        fprintf(stderr, "invalid pid or slice: %s %s\n", argv[1], argv[2]);
        return 2;
    }

    struct sched_attr attr;
    memset(&attr, 0, sizeof(attr));
    attr.size = sizeof(attr);
    attr.sched_policy = SCHED_OTHER;
    attr.sched_runtime = (unsigned long long)us * 1000ULL; /* nanoseconds */

    if (syscall(SYS_sched_setattr, pid, &attr, 0) != 0) {
        fprintf(stderr, "sched_setattr(%d, %lu us) failed: %s\n",
                pid, us, strerror(errno));
        return 1;
    }
    return 0;
}
