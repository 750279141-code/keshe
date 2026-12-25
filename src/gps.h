#ifndef GEO_GPS_H
#define GEO_GPS_H

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    bool available;
    bool fix;
    double lat;
    double lon;
    int alt_m;
    double speed_kmh;
    int course;
    int sats;
    bool time_valid; /* UTC */
    int year, month, day, hour, minute, second;
    uint32_t mileage_x10;
} gps_data_t;

int gps_init(const char *mode, const char *route_file, const char *serial_port, int serial_baud);
void gps_shutdown(void);

/* Poll the backend. Returns true when a new position sample was consumed. */
bool gps_poll(void);
void gps_get(gps_data_t *out);

/* Simulated availability switch used by interactive lab commands. */
void gps_set_available(bool available);

#endif /* GEO_GPS_H */
