#include "gps.h"
#include "common.h"
#include "os.h"

#include <ctype.h>
#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#define GEO_SERIAL_SUPPORTED 0
#else
#include <fcntl.h>
#include <termios.h>
#include <unistd.h>
#define GEO_SERIAL_SUPPORTED 1
#endif

typedef struct {
    double lat;
    double lon;
    int alt_m;
    double speed_kmh;
    int course;
    int sats;
    bool time_valid;
    int year, month, day, hour, minute, second;
    uint32_t mileage_x10;
} gps_point_t;

#define GEO_MAX_ROUTE_POINTS 512

static os_mutex_t g_lock;
static int g_lock_ready = 0;
static char g_mode[8] = "sim";
static bool g_available = false;
static gps_data_t g_data;
static gps_point_t g_points[GEO_MAX_ROUTE_POINTS];
static int g_point_count = 0;
static int g_point_next = 0;

static int g_serial_fd = -1;
static int g_serial_baud = 115200;
static char g_serial_buf[1024];
static size_t g_serial_len = 0;
static uint64_t g_last_rx_ms = 0;
static uint64_t g_last_mileage_ms = 0;
static double g_last_mileage_lat = 0.0;
static double g_last_mileage_lon = 0.0;
static bool g_last_mileage_valid = false;

static void lock_state(void)
{
    if (g_lock_ready) {
        os_mutex_lock(&g_lock);
    }
}

static void unlock_state(void)
{
    if (g_lock_ready) {
        os_mutex_unlock(&g_lock);
    }
}

static void clear_data(void)
{
    memset(&g_data, 0, sizeof(g_data));
    g_data.alt_m = 0;
}

static int load_route(const char *path)
{
    FILE *fp = NULL;
    char line[512];
    int count = 0;

    if (!path || !path[0]) {
        return -1;
    }
    fp = fopen(path, "r");
    if (!fp) {
        LOG_ERR("cannot open GPS route file: %s", path);
        return -1;
    }

    while (fgets(line, sizeof(line), fp)) {
        char date_s[16];
        char time_s[16];
        double lon, lat, alt, speed, mileage;
        int course, sats;
        int yy, mm, dd, hh, mi, ss;
        struct tm tmv;
        time_t t;
        struct tm utc;
        gps_point_t *p;

        if (!isdigit((unsigned char)line[0])) {
            continue;
        }
        if (sscanf(line, "%15s %15s %lf %lf %lf %lf %d %d %lf",
                   date_s, time_s, &lon, &lat, &alt, &speed,
                   &course, &sats, &mileage) != 9) {
            continue;
        }
        if (count >= GEO_MAX_ROUTE_POINTS) {
            break;
        }
        if (sscanf(date_s, "%2d%2d%2d", &yy, &mm, &dd) != 3 ||
            sscanf(time_s, "%2d%2d%2d", &hh, &mi, &ss) != 3) {
            continue;
        }

        memset(&tmv, 0, sizeof(tmv));
        tmv.tm_year = 2000 + yy - 1900;
        tmv.tm_mon = mm - 1;
        tmv.tm_mday = dd;
        tmv.tm_hour = hh;
        tmv.tm_min = mi;
        tmv.tm_sec = ss;
        t = os_timegm(&tmv);
        if (t == (time_t)-1) {
            continue;
        }
        t -= 8 * 3600; /* route timestamps are Beijing time (UTC+8) */
        os_gmtime(t, &utc);

        p = &g_points[count];
        memset(p, 0, sizeof(*p));
        p->lat = lat;
        p->lon = lon;
        p->alt_m = (int)(alt >= 0 ? alt + 0.5 : alt - 0.5);
        p->speed_kmh = speed;
        p->course = course;
        p->sats = sats;
        p->mileage_x10 = (uint32_t)(mileage * 10.0 + 0.5);
        p->time_valid = true;
        p->year = utc.tm_year + 1900;
        p->month = utc.tm_mon + 1;
        p->day = utc.tm_mday;
        p->hour = utc.tm_hour;
        p->minute = utc.tm_min;
        p->second = utc.tm_sec;
        count++;
    }
    fclose(fp);

    if (count <= 0) {
        LOG_ERR("GPS route file has no usable points: %s", path);
        return -1;
    }
    g_point_count = count;
    g_point_next = 0;
    LOG_INFO("GPS route loaded: %d points from %s", count, path);
    return 0;
}

static void apply_point_locked(const gps_point_t *p)
{
    g_data.available = true;
    g_data.fix = true;
    g_data.lat = p->lat;
    g_data.lon = p->lon;
    g_data.alt_m = p->alt_m;
    g_data.speed_kmh = p->speed_kmh;
    g_data.course = p->course;
    g_data.sats = p->sats;
    g_data.time_valid = p->time_valid;
    g_data.year = p->year;
    g_data.month = p->month;
    g_data.day = p->day;
    g_data.hour = p->hour;
    g_data.minute = p->minute;
    g_data.second = p->second;
    g_data.mileage_x10 = p->mileage_x10;
}

#if GEO_SERIAL_SUPPORTED
static bool parse_checksum(const char *line)
{
    const char *star;
    unsigned int expected = 0;
    unsigned int actual = 0;
    const char *p;

    if (line[0] != '$') {
        return false;
    }
    star = strchr(line, '*');
    if (!star || star[1] == '\0' || star[2] == '\0') {
        return false;
    }
    for (p = line + 1; p < star; p++) {
        actual ^= (unsigned char)*p;
    }
    if (sscanf(star + 1, "%2x", &expected) != 1) {
        return false;
    }
    return actual == expected;
}

static bool parse_utc_time(const char *s, int *hh, int *mm, int *ss)
{
    int h, m, sec;
    if (!s || sscanf(s, "%2d%2d%2d", &h, &m, &sec) != 3) {
        return false;
    }
    if (h < 0 || h > 23 || m < 0 || m > 59 || sec < 0 || sec > 60) {
        return false;
    }
    *hh = h;
    *mm = m;
    *ss = sec;
    return true;
}

static bool parse_utc_date(const char *s, int *yy, int *mm, int *dd)
{
    int y, m, d;
    if (!s || sscanf(s, "%2d%2d%2d", &d, &m, &y) != 3) {
        return false;
    }
    if (y < 0 || m < 1 || m > 12 || d < 1 || d > 31) {
        return false;
    }
    *yy = 2000 + y;
    *mm = m;
    *dd = d;
    return true;
}

static bool parse_coordinate(const char *value, const char *hemi,
                             bool is_lon, double *out)
{
    char *end = NULL;
    double raw;
    int deg;
    double minutes;
    double result;

    if (!value || !value[0] || !hemi || !hemi[0]) {
        return false;
    }
    raw = strtod(value, &end);
    if (end == value || raw < 0.0) {
        return false;
    }
    deg = (int)(raw / 100.0);
    minutes = raw - (double)deg * 100.0;
    if (minutes < 0.0 || minutes >= 60.0) {
        return false;
    }
    result = (double)deg + minutes / 60.0;
    if (is_lon) {
        if (result > 180.0) {
            return false;
        }
        if (hemi[0] == 'W' || hemi[0] == 'w') {
            result = -result;
        } else if (hemi[0] != 'E' && hemi[0] != 'e') {
            return false;
        }
    } else {
        if (result > 90.0) {
            return false;
        }
        if (hemi[0] == 'S' || hemi[0] == 's') {
            result = -result;
        } else if (hemi[0] != 'N' && hemi[0] != 'n') {
            return false;
        }
    }
    *out = result;
    return true;
}

static bool baud_to_speed(int baud, speed_t *out)
{
    switch (baud) {
    case 4800:   *out = B4800;   return true;
    case 9600:   *out = B9600;   return true;
    case 19200:  *out = B19200;  return true;
    case 38400:  *out = B38400;  return true;
    case 57600:  *out = B57600;  return true;
    case 115200: *out = B115200; return true;
    case 230400: *out = B230400; return true;
    case 460800: *out = B460800; return true;
    case 921600: *out = B921600; return true;
    default: return false;
    }
}

static double approx_distance_m(double lat1, double lon1,
                                double lat2, double lon2)
{
    const double pi = 3.14159265358979323846;
    const double meters_per_deg = 111320.0;
    double mid_lat = (lat1 + lat2) * 0.5 * pi / 180.0;
    double dy = (lat2 - lat1) * meters_per_deg;
    double dx = (lon2 - lon1) * meters_per_deg * cos(mid_lat);
    return sqrt(dx * dx + dy * dy);
}

/* Called with g_lock held. GGA and RMC for the same epoch arrive together;
   the 400 ms guard prevents counting that epoch twice. */
static void accumulate_mileage_locked(double lat, double lon)
{
    uint64_t now = os_now_ms();
    double dist_m;

    if (!g_last_mileage_valid) {
        g_last_mileage_lat = lat;
        g_last_mileage_lon = lon;
        g_last_mileage_ms = now;
        g_last_mileage_valid = true;
        return;
    }
    if (now - g_last_mileage_ms < 400) {
        return;
    }
    dist_m = approx_distance_m(g_last_mileage_lat, g_last_mileage_lon, lat, lon);
    if (dist_m > 0.2 && dist_m < 50000.0) {
        g_data.mileage_x10 += (uint32_t)(dist_m * 10.0 + 0.5);
    }
    g_last_mileage_lat = lat;
    g_last_mileage_lon = lon;
    g_last_mileage_ms = now;
}

static void handle_gga(char **fields, int n)
{
    int quality;
    int sats = 0;
    double lat, lon, alt = 0.0;
    bool coords_ok;
    int hh, mi, ss;

    if (n < 10) {
        return;
    }
    quality = atoi(fields[6]);
    if (quality > 0) {
        coords_ok = parse_coordinate(fields[2], fields[3], false, &lat) &&
                    parse_coordinate(fields[4], fields[5], true, &lon);
        if (coords_ok) {
            sats = atoi(fields[7]);
            alt = atof(fields[9]);
            lock_state();
            g_data.lat = lat;
            g_data.lon = lon;
            g_data.sats = sats;
            g_data.alt_m = (int)(alt >= 0 ? alt + 0.5 : alt - 0.5);
            g_data.fix = true;
            if (parse_utc_time(fields[1], &hh, &mi, &ss)) {
                g_data.hour = hh;
                g_data.minute = mi;
                g_data.second = ss;
            }
            accumulate_mileage_locked(lat, lon);
            unlock_state();
        } else {
            lock_state();
            g_data.fix = false;
            unlock_state();
        }
    } else {
        lock_state();
        g_data.fix = false;
        unlock_state();
    }
}

static void handle_rmc(char **fields, int n)
{
    int hh, mi, ss, yy, mm, dd;
    double lat, lon, speed_knots, course;
    bool valid;

    if (n < 10) {
        return;
    }
    valid = (fields[2][0] == 'A');
    if (!parse_utc_date(fields[9], &yy, &mm, &dd) ||
        !parse_utc_time(fields[1], &hh, &mi, &ss)) {
        return;
    }

    lock_state();
    g_data.time_valid = true;
    g_data.year = yy;
    g_data.month = mm;
    g_data.day = dd;
    g_data.hour = hh;
    g_data.minute = mi;
    g_data.second = ss;
    g_data.fix = valid;
    if (valid &&
        parse_coordinate(fields[3], fields[4], false, &lat) &&
        parse_coordinate(fields[5], fields[6], true, &lon)) {
        speed_knots = atof(fields[7]);
        course = atof(fields[8]);
        g_data.lat = lat;
        g_data.lon = lon;
        g_data.speed_kmh = speed_knots * 1.852;
        g_data.course = (int)(course + 0.5);
        accumulate_mileage_locked(lat, lon);
    } else if (valid) {
        g_data.fix = false;
    }
    unlock_state();
}

static bool handle_nmea(char *line)
{
    char *star;
    char *fields[32];
    int n = 0;
    char *p;
    bool is_gga = false;
    bool is_rmc = false;

    if (!parse_checksum(line)) {
        return false;
    }
    star = strchr(line, '*');
    if (star) {
        *star = '\0';
    }
    p = line + 1; /* skip '$' */
    while (n < 32) {
        fields[n++] = p;
        p = strchr(p, ',');
        if (!p) {
            break;
        }
        *p++ = '\0';
    }
    if (strstr(fields[0], "GGA")) {
        is_gga = true;
    } else if (strstr(fields[0], "RMC")) {
        is_rmc = true;
    }
    if (is_gga) {
        handle_gga(fields, n);
    } else if (is_rmc) {
        handle_rmc(fields, n);
    }
    return is_gga || is_rmc;
}

static bool serial_poll(void)
{
    char buf[256];
    ssize_t r;
    char line[512];
    size_t line_len = 0;
    char *nl;
    uint64_t now;

    if (g_serial_fd < 0) {
        return false;
    }
    now = os_now_ms();
    r = read(g_serial_fd, buf, sizeof(buf));
    if (r > 0) {
        if (g_serial_len + (size_t)r >= sizeof(g_serial_buf)) {
            g_serial_len = 0;
        }
        if ((size_t)r > sizeof(g_serial_buf) - 1 - g_serial_len) {
            r = (ssize_t)(sizeof(g_serial_buf) - 1 - g_serial_len);
        }
        memcpy(g_serial_buf + g_serial_len, buf, (size_t)r);
        g_serial_len += (size_t)r;
        g_serial_buf[g_serial_len] = '\0';
        g_last_rx_ms = now;
    } else if (now - g_last_rx_ms > 3000) {
        bool was_fix;
        lock_state();
        was_fix = g_data.fix;
        g_data.fix = false;
        unlock_state();
        if (was_fix) {
            LOG_WARN("GPS: no NMEA data for 3s, fix lost");
        }
        return false;
    }

    nl = memchr(g_serial_buf, '\n', g_serial_len);
    if (!nl) {
        return false;
    }
    line_len = (size_t)(nl - g_serial_buf);
    if (line_len >= sizeof(line)) {
        line_len = sizeof(line) - 1;
    }
    memcpy(line, g_serial_buf, line_len);
    line[line_len] = '\0';
    if (line_len > 0 && line[line_len - 1] == '\r') {
        line[line_len - 1] = '\0';
    }
    {
        size_t used = (size_t)(nl - g_serial_buf) + 1;
        if (used > g_serial_len) {
            used = g_serial_len;
        }
        memmove(g_serial_buf, g_serial_buf + used, g_serial_len - used);
        g_serial_len -= used;
        g_serial_buf[g_serial_len] = '\0';
    }
    return handle_nmea(line);
}

static bool open_serial(const char *port)
{
    struct termios tio;
    speed_t speed;
    int fd;

    if (!port || !port[0]) {
        return false;
    }
    if (!baud_to_speed(g_serial_baud, &speed)) {
        LOG_ERR("unsupported GPS serial baud rate: %d", g_serial_baud);
        return false;
    }
    fd = open(port, O_RDWR | O_NOCTTY | O_NONBLOCK);
    if (fd < 0) {
        LOG_ERR("cannot open GPS serial port %s: %s", port, strerror(errno));
        return false;
    }
    if (tcgetattr(fd, &tio) != 0) {
        LOG_ERR("tcgetattr failed on %s: %s", port, strerror(errno));
        close(fd);
        return false;
    }
    cfmakeraw(&tio);
    cfsetispeed(&tio, speed);
    cfsetospeed(&tio, speed);
    tio.c_cflag |= (CLOCAL | CREAD);
    tio.c_cflag &= ~(CSTOPB | PARENB | CSIZE);
    tio.c_cflag |= CS8;
    tio.c_cc[VMIN] = 0;
    tio.c_cc[VTIME] = 0;
    if (tcsetattr(fd, TCSANOW, &tio) != 0) {
        LOG_ERR("tcsetattr failed on %s: %s", port, strerror(errno));
        close(fd);
        return false;
    }
    g_serial_fd = fd;
    g_serial_len = 0;
    g_serial_buf[0] = '\0';
    g_last_rx_ms = os_now_ms();
    LOG_INFO("GPS serial opened: %s (%d 8N1)", port, g_serial_baud);
    return true;
}
#endif /* GEO_SERIAL_SUPPORTED */

static bool sim_poll(void)
{
    gps_point_t p;
    bool ok = false;

    lock_state();
    if (g_available && g_point_count > 0) {
        p = g_points[g_point_next];
        g_point_next = (g_point_next + 1) % g_point_count;
        apply_point_locked(&p);
        ok = true;
    }
    unlock_state();
    return ok;
}

int gps_init(const char *mode, const char *route_file, const char *serial_port,
             int serial_baud)
{
    if (!g_lock_ready) {
        os_mutex_init(&g_lock);
        g_lock_ready = 1;
    }
    lock_state();
    clear_data();
    g_available = false;
    g_point_count = 0;
    g_point_next = 0;
    g_serial_baud = (serial_baud > 0) ? serial_baud : 115200;
    g_last_mileage_ms = 0;
    g_last_mileage_lat = 0.0;
    g_last_mileage_lon = 0.0;
    g_last_mileage_valid = false;
    if (mode) {
        snprintf(g_mode, sizeof(g_mode), "%s", mode);
    } else {
        snprintf(g_mode, sizeof(g_mode), "sim");
    }
    unlock_state();

    if (strcmp(g_mode, "sim") == 0) {
        if (load_route(route_file) != 0) {
            return -1;
        }
        lock_state();
        g_available = true;
        unlock_state();
        LOG_INFO("GPS backend: simulation");
        return 0;
    }
    if (strcmp(g_mode, "serial") == 0) {
#if GEO_SERIAL_SUPPORTED
        if (open_serial(serial_port)) {
            lock_state();
            g_available = true;
            unlock_state();
            LOG_INFO("GPS backend: serial");
            return 0;
        }
        return -1;
#else
        LOG_ERR("GPS serial mode is not supported on this Windows build");
        return -1;
#endif
    }
    LOG_ERR("unknown GPS mode: %s", g_mode);
    return -1;
}

void gps_shutdown(void)
{
#if GEO_SERIAL_SUPPORTED
    if (g_serial_fd >= 0) {
        close(g_serial_fd);
        g_serial_fd = -1;
    }
#endif
    lock_state();
    g_available = false;
    g_data.fix = false;
    unlock_state();
    LOG_INFO("GPS shutdown");
}

bool gps_poll(void)
{
    bool ok = false;
    if (strcmp(g_mode, "sim") == 0) {
        return sim_poll();
    }
    if (strcmp(g_mode, "serial") == 0) {
#if GEO_SERIAL_SUPPORTED
        lock_state();
        ok = g_available;
        unlock_state();
        if (!ok) {
            return false;
        }
        return serial_poll();
#else
        return false;
#endif
    }
    return false;
}

void gps_get(gps_data_t *out)
{
    if (!out) {
        return;
    }
    lock_state();
    *out = g_data;
    out->available = g_available;
    if (!g_available) {
        out->fix = false;
    }
    unlock_state();
}

void gps_set_available(bool available)
{
    lock_state();
    g_available = available;
    if (!available) {
        g_data.fix = false;
    }
    unlock_state();
    LOG_INFO("GPS simulated availability -> %s", available ? "on" : "off");
}
