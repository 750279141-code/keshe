#include "common.h"
#include "os.h"

#include <ctype.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#include <process.h>
#else
#include <errno.h>
#include <unistd.h>
#endif

static os_mutex_t g_log_mutex;
static int g_log_mutex_ready = 0;

void geo_log_init(void)
{
    if (!g_log_mutex_ready) {
        os_mutex_init(&g_log_mutex);
        g_log_mutex_ready = 1;
    }
}

void os_mutex_init(os_mutex_t *m)
{
#ifdef _WIN32
    InitializeCriticalSection(m);
#else
    pthread_mutex_init(m, NULL);
#endif
}

void os_mutex_destroy(os_mutex_t *m)
{
#ifdef _WIN32
    DeleteCriticalSection(m);
#else
    pthread_mutex_destroy(m);
#endif
}

void os_mutex_lock(os_mutex_t *m)
{
#ifdef _WIN32
    EnterCriticalSection(m);
#else
    pthread_mutex_lock(m);
#endif
}

void os_mutex_unlock(os_mutex_t *m)
{
#ifdef _WIN32
    LeaveCriticalSection(m);
#else
    pthread_mutex_unlock(m);
#endif
}

uint64_t os_now_ms(void)
{
#ifdef _WIN32
    return (uint64_t)GetTickCount64();
#else
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000ULL + (uint64_t)ts.tv_nsec / 1000000ULL;
#endif
}

void os_sleep_ms(unsigned int ms)
{
#ifdef _WIN32
    Sleep(ms);
#else
    struct timespec ts;
    ts.tv_sec = (time_t)(ms / 1000U);
    ts.tv_nsec = (long)(ms % 1000U) * 1000000L;
    while (nanosleep(&ts, &ts) != 0 && errno == EINTR) {
        /* retry remaining time */
    }
#endif
}

int os_timegm(struct tm *tm)
{
#ifdef _WIN32
    return (int)_mkgmtime(tm);
#else
    return (int)timegm(tm);
#endif
}

void os_gmtime(time_t t, struct tm *out)
{
#ifdef _WIN32
    gmtime_s(out, &t);
#else
    gmtime_r(&t, out);
#endif
}

void os_localtime(time_t t, struct tm *out)
{
#ifdef _WIN32
    localtime_s(out, &t);
#else
    localtime_r(&t, out);
#endif
}

void geo_log(const char *level, const char *fmt, ...)
{
    time_t now = time(NULL);
    struct tm tmv;
    char timebuf[24];
    char msgbuf[1024];
    va_list ap;

    os_localtime(now, &tmv);
    strftime(timebuf, sizeof(timebuf), "%Y-%m-%d %H:%M:%S", &tmv);
    va_start(ap, fmt);
    vsnprintf(msgbuf, sizeof(msgbuf), fmt, ap);
    va_end(ap);

    geo_log_init();
    os_mutex_lock(&g_log_mutex);
    fprintf(stdout, "[%s] %-5s %s\n", timebuf, level, msgbuf);
    fflush(stdout);
    os_mutex_unlock(&g_log_mutex);
}

char *geo_trim(char *s)
{
    char *start = s;
    char *end;

    while (*start && isspace((unsigned char)*start)) {
        start++;
    }
    end = start + strlen(start);
    while (end > start && isspace((unsigned char)end[-1])) {
        end--;
    }
    *end = '\0';
    return start;
}

int geo_ieq(const char *a, const char *b)
{
    while (*a && *b) {
        if (tolower((unsigned char)*a) != tolower((unsigned char)*b)) {
            return 0;
        }
        a++;
        b++;
    }
    return *a == '\0' && *b == '\0';
}

#ifdef _WIN32
typedef struct {
    void *(*fn)(void *);
    void *arg;
    HANDLE handle;
} win_thread_ctx_t;

static unsigned __stdcall win_thread_entry(void *p)
{
    win_thread_ctx_t *ctx = (win_thread_ctx_t *)p;
    void *(*fn)(void *) = ctx->fn;
    void *arg = ctx->arg;
    free(ctx);
    fn(arg);
    return 0;
}

int os_thread_start(os_thread_t *t, void *(*fn)(void *), void *arg)
{
    win_thread_ctx_t *ctx = (win_thread_ctx_t *)calloc(1, sizeof(*ctx));
    if (!ctx) {
        return -1;
    }
    ctx->fn = fn;
    ctx->arg = arg;
    ctx->handle = (HANDLE)_beginthreadex(NULL, 0, win_thread_entry, ctx, 0, NULL);
    if (ctx->handle == NULL) {
        free(ctx);
        return -1;
    }
    *t = ctx->handle;
    return 0;
}

void os_thread_join(os_thread_t *t)
{
    if (*t) {
        WaitForSingleObject(*t, INFINITE);
        CloseHandle(*t);
        *t = NULL;
    }
}
#else
int os_thread_start(os_thread_t *t, void *(*fn)(void *), void *arg)
{
    return pthread_create(t, NULL, fn, arg) == 0 ? 0 : -1;
}

void os_thread_join(os_thread_t *t)
{
    pthread_join(*t, NULL);
}
#endif
