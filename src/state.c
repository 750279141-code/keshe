#include "state.h"
#include "common.h"
#include "os.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct geo_state {
    os_mutex_t lock;
    int temp_x100;
    bool temp_valid;
    int temp_max_x100;
    int temp_min_x100;
    bool temp_alarm;

    bool door_open;
    uint64_t door_open_since_ms;
    bool door_alarm_requested;
    bool door_alarm;

    bool fan_temp_auto;
    bool fan_manual;
    bool fan_on;
    bool buzzer_on;
    bool fatigue;
    bool fatigue_alarm;

    bool gps_available;
    bool gps_fix;
    double lat;
    double lon;
    int alt_m;
    double speed_kmh;
    int course;
    int sats;
    bool utc_time_valid;
    int year, month, day, hour, minute, second;

    bool net_ok;
    uint32_t mileage_x10;
    bool relay_on;

    char phone[13];
    char terminal_id[13];

    uint32_t alarm_bits;
    uint32_t status_bits;
};

static void recompute_locked(geo_state_t *s)
{
    s->temp_alarm = s->temp_valid &&
                    (s->temp_x100 > s->temp_max_x100 || s->temp_x100 < s->temp_min_x100);
    /* The fan can only cool; low temperature raises an alarm but does not start it. */
    s->fan_temp_auto = s->temp_valid && s->temp_x100 > s->temp_max_x100;
    s->fan_on = s->fan_temp_auto || s->fan_manual;
    s->door_alarm = s->door_alarm_requested && s->door_open;
    s->fatigue_alarm = s->fatigue != 0;
    s->buzzer_on = s->temp_alarm || s->door_alarm || s->fatigue_alarm;

    s->alarm_bits = 0;
    if (s->fatigue_alarm) {
        s->alarm_bits |= (1UL << 2);  /* fatigue / field timeout */
    }
    if (!s->gps_available || !s->gps_fix) {
        s->alarm_bits |= (1UL << 4);  /* GNSS fault */
    }
    if (s->buzzer_on) {
        s->alarm_bits |= (1UL << 15); /* buzzer */
    }

    s->status_bits = 0;
    if (s->gps_available && s->gps_fix) {
        s->status_bits |= (1UL << 1); /* positioning */
    }
    if (s->door_open) {
        s->status_bits |= (1UL << 22); /* sample box door */
    }
    if (s->fan_on) {
        s->status_bits |= (1UL << 23); /* fan */
    }
    if (s->relay_on) {
        s->status_bits |= (1UL << 24);
    }
}

geo_state_t *state_create(int temp_max_x100, int temp_min_x100,
                          const char *phone, const char *terminal_id)
{
    geo_state_t *s = (geo_state_t *)calloc(1, sizeof(*s));
    if (!s) {
        return NULL;
    }
    os_mutex_init(&s->lock);
    s->temp_max_x100 = temp_max_x100;
    s->temp_min_x100 = temp_min_x100;
    s->temp_x100 = 450;
    s->temp_valid = true;
    s->fan_manual = false;
    s->net_ok = false;
    s->gps_available = true;
    s->gps_fix = false;
    if (phone) {
        snprintf(s->phone, sizeof(s->phone), "%.12s", phone);
    }
    if (terminal_id) {
        snprintf(s->terminal_id, sizeof(s->terminal_id), "%.12s", terminal_id);
    }
    recompute_locked(s);
    return s;
}

void state_destroy(geo_state_t *s)
{
    if (s) {
        os_mutex_destroy(&s->lock);
        free(s);
    }
}

void state_set_temp(geo_state_t *s, int temp_x100, bool valid)
{
    if (!s) {
        return;
    }
    os_mutex_lock(&s->lock);
    s->temp_x100 = temp_x100;
    s->temp_valid = valid;
    recompute_locked(s);
    os_mutex_unlock(&s->lock);
}

void state_set_door(geo_state_t *s, bool open)
{
    if (!s) {
        return;
    }
    os_mutex_lock(&s->lock);
    if (open && !s->door_open) {
        s->door_open_since_ms = os_now_ms();
    }
    if (!open) {
        s->door_open_since_ms = 0;
        /* Closing the box door always clears the platform door alarm. */
        s->door_alarm_requested = false;
    }
    s->door_open = open;
    recompute_locked(s);
    os_mutex_unlock(&s->lock);
}

void state_set_net_ok(geo_state_t *s, bool ok)
{
    if (!s) {
        return;
    }
    os_mutex_lock(&s->lock);
    s->net_ok = ok;
    os_mutex_unlock(&s->lock);
}

void state_set_platform_fan(geo_state_t *s, bool on)
{
    if (!s) {
        return;
    }
    os_mutex_lock(&s->lock);
    s->fan_manual = on;
    recompute_locked(s);
    os_mutex_unlock(&s->lock);
}

void state_set_door_alarm(geo_state_t *s, bool on)
{
    if (!s) {
        return;
    }
    os_mutex_lock(&s->lock);
    s->door_alarm_requested = on;
    recompute_locked(s);
    os_mutex_unlock(&s->lock);
}

void state_set_fatigue(geo_state_t *s, int mode)
{
    if (!s) {
        return;
    }
    os_mutex_lock(&s->lock);
    s->fatigue = mode != 0;
    recompute_locked(s);
    os_mutex_unlock(&s->lock);
}

void state_set_phone(geo_state_t *s, const char *phone)
{
    if (!s || !phone) {
        return;
    }
    os_mutex_lock(&s->lock);
    snprintf(s->phone, sizeof(s->phone), "%.12s", phone);
    os_mutex_unlock(&s->lock);
}

void state_set_mileage(geo_state_t *s, uint32_t mileage_x10)
{
    if (!s) {
        return;
    }
    os_mutex_lock(&s->lock);
    s->mileage_x10 = mileage_x10;
    os_mutex_unlock(&s->lock);
}

void state_set_gps(geo_state_t *s, bool available, bool fix,
                   double lat, double lon, int alt_m, double speed_kmh,
                   int course, int sats)
{
    if (!s) {
        return;
    }
    os_mutex_lock(&s->lock);
    s->gps_available = available;
    s->gps_fix = available && fix;
    if (s->gps_fix) {
        s->lat = lat;
        s->lon = lon;
        s->alt_m = alt_m;
        s->speed_kmh = speed_kmh;
        s->course = course;
        s->sats = sats;
    } else {
        s->sats = 0;
    }
    recompute_locked(s);
    os_mutex_unlock(&s->lock);
}

void state_set_gps_time(geo_state_t *s, bool valid,
                        int year, int month, int day,
                        int hour, int minute, int second)
{
    if (!s) {
        return;
    }
    os_mutex_lock(&s->lock);
    s->utc_time_valid = valid;
    if (valid) {
        s->year = year;
        s->month = month;
        s->day = day;
        s->hour = hour;
        s->minute = minute;
        s->second = second;
    }
    os_mutex_unlock(&s->lock);
}

bool state_set_thresholds(geo_state_t *s, int max_x100, int min_x100)
{
    bool ok;
    if (!s) {
        return false;
    }
    os_mutex_lock(&s->lock);
    ok = max_x100 > min_x100 && max_x100 <= 30000 && min_x100 >= -30000;
    if (ok) {
        s->temp_max_x100 = max_x100;
        s->temp_min_x100 = min_x100;
        recompute_locked(s);
    }
    os_mutex_unlock(&s->lock);
    return ok;
}

void state_snapshot(geo_state_t *s, geo_snapshot_t *out)
{
    uint64_t now_ms;
    if (!s || !out) {
        return;
    }
    now_ms = os_now_ms();
    os_mutex_lock(&s->lock);
    memset(out, 0, sizeof(*out));
    out->temp_x100 = s->temp_x100;
    out->temp_valid = s->temp_valid;
    out->temp_max_x100 = s->temp_max_x100;
    out->temp_min_x100 = s->temp_min_x100;
    out->temp_alarm = s->temp_alarm;
    out->door_open = s->door_open;
    out->door_open_since_ms = s->door_open_since_ms;
    out->door_alarm_requested = s->door_alarm_requested;
    out->door_alarm = s->door_alarm;
    out->fan_on = s->fan_on;
    out->fan_temp_auto = s->fan_temp_auto;
    out->fan_manual = s->fan_manual;
    out->buzzer_on = s->buzzer_on;
    out->fatigue = s->fatigue;
    out->fatigue_alarm = s->fatigue_alarm;
    out->gps_available = s->gps_available;
    out->gps_fix = s->gps_fix;
    out->lat = s->lat;
    out->lon = s->lon;
    out->alt_m = s->alt_m;
    out->speed_kmh = s->speed_kmh;
    out->course = s->course;
    out->sats = s->sats;
    out->utc_time_valid = s->utc_time_valid;
    out->year = s->year;
    out->month = s->month;
    out->day = s->day;
    out->hour = s->hour;
    out->minute = s->minute;
    out->second = s->second;
    out->net_ok = s->net_ok;
    out->mileage_x10 = s->mileage_x10;
    out->relay_on = s->relay_on;
    snprintf(out->phone, sizeof(out->phone), "%s", s->phone);
    out->alarm_bits = s->alarm_bits;
    out->status_bits = s->status_bits;
    if (s->door_open && s->door_open_since_ms != 0 && now_ms >= s->door_open_since_ms) {
        out->door_open_seconds = (uint32_t)((now_ms - s->door_open_since_ms) / 1000ULL);
    }
    os_mutex_unlock(&s->lock);
}

void state_get_identity(geo_state_t *s, char *phone, char *terminal_id,
                        size_t terminal_size)
{
    if (!s) {
        return;
    }
    os_mutex_lock(&s->lock);
    if (phone) {
        memcpy(phone, s->phone, 13);
    }
    if (terminal_id && terminal_size > 0) {
        snprintf(terminal_id, terminal_size, "%s", s->terminal_id);
    }
    os_mutex_unlock(&s->lock);
}

static int rounded_div(int value, int divisor)
{
    return value >= 0 ? (value + divisor / 2) / divisor
                      : (value - divisor / 2) / divisor;
}

void state_display_text(const geo_snapshot_t *snap, int page, char out[9])
{
    if (!snap || !out) {
        return;
    }
    out[0] = '\0';
    /*
     * The 8-digit 7-segment driver accepts digits, A-F and space only and has
     * no decimal point in its mapping.  Values are therefore shown as rounded
     * integers; the console and the protocol keep the full x100 precision.
     */
    switch (page) {
    case 0:
        if (!snap->temp_valid) {
            snprintf(out, 9, "        ");
        } else {
            snprintf(out, 9, "%8d", rounded_div(snap->temp_x100, 100));
        }
        break;
    case 1:
        snprintf(out, 9, "%8d", snap->door_open ? 1 : 0);
        break;
    case 2:
        snprintf(out, 9, "%8d", snap->fan_on ? 1 : 0);
        break;
    case 3:
        snprintf(out, 9, "%8d", snap->buzzer_on ? 1 : 0);
        break;
    case 4:
        snprintf(out, 9, "%8d", rounded_div(snap->temp_max_x100, 100));
        break;
    case 5:
        snprintf(out, 9, "%8d", rounded_div(snap->temp_min_x100, 100));
        break;
    case 6:
        snprintf(out, 9, "%8d", (snap->gps_available && snap->gps_fix) ? 1 : 0);
        break;
    case 7:
        snprintf(out, 9, "%8d", snap->net_ok ? 1 : 0);
        break;
    case 8:
        snprintf(out, 9, "%8d", rounded_div((int)snap->mileage_x10, 10));
        break;
    case 9:
        snprintf(out, 9, "%8d",
                 (snap->temp_alarm || snap->door_alarm || snap->fatigue_alarm) ? 1 : 0);
        break;
    default:
        snprintf(out, 9, "--------");
        break;
    }
}
