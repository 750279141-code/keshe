#ifndef GEO_OS_H
#define GEO_OS_H

#include <stdbool.h>
#include <stdint.h>

#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
typedef CRITICAL_SECTION os_mutex_t;
typedef HANDLE os_thread_t;
#else
#include <pthread.h>
typedef pthread_mutex_t os_mutex_t;
typedef pthread_t os_thread_t;
#endif

void os_mutex_init(os_mutex_t *m);
void os_mutex_destroy(os_mutex_t *m);
void os_mutex_lock(os_mutex_t *m);
void os_mutex_unlock(os_mutex_t *m);

/* The thread handle must be joined or detached by the caller. */
int os_thread_start(os_thread_t *t, void *(*fn)(void *), void *arg);
void os_thread_join(os_thread_t *t);

#endif /* GEO_OS_H */
