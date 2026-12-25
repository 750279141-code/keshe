#ifndef GEO_COMMON_H
#define GEO_COMMON_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <time.h>

#ifndef GEO_VERSION
#define GEO_VERSION "1.0.0"
#endif

/* ---------- misc helpers ---------- */
uint64_t os_now_ms(void);
void os_sleep_ms(unsigned int ms);
int os_timegm(struct tm *tm);              /* UTC broken-down time -> time_t */
void os_gmtime(time_t t, struct tm *out);  /* thread-safe gmtime wrapper */
void os_localtime(time_t t, struct tm *out);

/* thread-safe logging to stdout */
void geo_log_init(void);
void geo_log(const char *level, const char *fmt, ...);
#define LOG_INFO(...)  geo_log("INFO",  __VA_ARGS__)
#define LOG_WARN(...)  geo_log("WARN",  __VA_ARGS__)
#define LOG_ERR(...)   geo_log("ERROR", __VA_ARGS__)
#define LOG_DEBUG(...) geo_log("DEBUG", __VA_ARGS__)

/* trim leading/trailing spaces in-place, returns pointer inside s */
char *geo_trim(char *s);
/* case-insensitive equality (ASCII) */
int geo_ieq(const char *a, const char *b);

#endif /* GEO_COMMON_H */
