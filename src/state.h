#ifndef GEO_STATE_H
#define GEO_STATE_H

#include <stdbool.h>
#include <stdint.h>

#include "protocol.h"

typedef struct geo_state geo_state_t;

typedef struct {
    int temp_x100;
    bool temp_valid;
    int temp_max_x100;
    int temp_min_x100;
    bool temp_alarm;

    bool door_open;
    uint64_t door_open_since_ms;
    bool door_alarm_requested;
    bool door_alarm;

    bool fan_on;
    bool fan_temp_auto;
    bool fan_manual;
    bool buzzer_on;
    bool output_fault;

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

    uint32_t alarm_bits;
    uint32_t status_bits;
    uint32_t door_open_seconds;
} geo_snapshot_t;

geo_state_t *state_create(int temp_max_x100, int temp_min_x100,
                          const char *phone, const char *terminal_id);
void state_destroy(geo_state_t *s);

void state_set_temp(geo_state_t *s, int temp_x100, bool valid);
void state_set_door(geo_state_t *s, bool open);
void state_set_net_ok(geo_state_t *s, bool ok);
void state_set_platform_fan(geo_state_t *s, bool on);
void state_set_door_alarm(geo_state_t *s, bool on);
void state_set_fatigue(geo_state_t *s, int mode);
void state_set_phone(geo_state_t *s, const char *phone);
void state_set_mileage(geo_state_t *s, uint32_t mileage_x10);
void state_set_gps(geo_state_t *s, bool available, bool fix,
                   double lat, double lon, int alt_m, double speed_kmh,
                   int course, int sats);
void state_set_gps_time(geo_state_t *s, bool valid,
                        int year, int month, int day,
                        int hour, int minute, int second);
bool state_set_thresholds(geo_state_t *s, int max_x100, int min_x100);

void state_snapshot(geo_state_t *s, geo_snapshot_t *out);
void state_get_identity(geo_state_t *s, char *phone, char *terminal_id,
                        size_t terminal_size);

/* format 8 numeric characters for the 7-segment display */
void state_display_text(const geo_snapshot_t *snap, int page, char out[9]);

#endif /* GEO_STATE_H */
