#ifndef GEO_PROTOCOL_H
#define GEO_PROTOCOL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define GEO_FRAME_FLAG 0x7E
#define GEO_FRAME_ESC  0x7D
#define GEO_HEADER_LEN 22
#define GEO_MIN_FRAME  25 /* 22-byte header + checksum + two 0x7E flags */
#define GEO_MAX_FRAME  2400
#define GEO_MAX_BODY   1024

/* Message IDs (protocol V2.1) */
#define MSG_TERMINAL_ACK   0x0001
#define MSG_HEARTBEAT      0x0002
#define MSG_POSITION       0x0200
#define MSG_TEMP_ACK       0x0019
#define MSG_PLATFORM_ACK   0x8001
#define MSG_DOOR_ALARM     0x8811
#define MSG_FAN_CTRL       0x8812
#define MSG_PHONE_CTRL     0x8813
#define MSG_FATIGUE_CTRL   0x8818
#define MSG_TEMP_THRESHOLD 0x8819

typedef struct {
    uint8_t phone[6];
    uint8_t terminal_id[6];
} proto_identity_t;

typedef struct {
    uint16_t msg_id;
    uint16_t msg_attr;
    char phone[13];         /* 12 decimal digits */
    char terminal_id[13];   /* 12 decimal digits */
    uint16_t seq;
    uint32_t package;
    uint8_t body[GEO_MAX_BODY];
    size_t body_len;
} proto_frame_t;

typedef struct {
    uint32_t alarm;
    uint32_t status;
    int32_t lat_e6;
    int32_t lon_e6;
    uint16_t altitude_m;
    uint16_t speed_x10;
    uint16_t direction;
    uint8_t utc_time_bcd[6]; /* YYMMDD hhmmss, UTC */
    bool has_mileage;
    uint32_t mileage_x10;    /* unit 0.1 km */
    bool has_temperature;
    int temperature_x100;    /* signed, 1/100 degC */
} proto_position_t;

typedef struct {
    uint32_t alarm;
    uint32_t status;
    int32_t lat_e6;
    int32_t lon_e6;
    uint16_t altitude_m;
    uint16_t speed_x10;
    uint16_t direction;
    uint8_t utc_time_bcd[6];
    bool has_mileage;
    uint32_t mileage_x10;
    bool has_temperature;
    int temperature_x100;
} proto_position_decoded_t;

/* Convert 12 ASCII digits to/from 6-byte BCD used by the protocol. */
int proto_digits_to_bcd(const char *digits, uint8_t out[6]);
void proto_bcd_to_digits(const uint8_t in[6], char out[13]);
int proto_identity_from_digits(const char *phone, const char *terminal_id,
                               proto_identity_t *out);

/* Build/parse a complete 7E...7E frame. Return frame length, or -1 on error. */
int proto_build_frame(const proto_identity_t *id, uint16_t msg_id, uint16_t seq,
                      const uint8_t *body, size_t body_len,
                      uint8_t *out, size_t out_cap);
int proto_parse_frame(const uint8_t *frame, size_t frame_len, proto_frame_t *out);

/* Builders for message bodies. Return body length or -1. */
int proto_build_ack_body(uint16_t resp_seq, uint16_t resp_msg_id, uint8_t result,
                         uint8_t *out, size_t cap);
int proto_build_threshold_ack_body(uint16_t resp_seq, uint8_t result,
                                   int max_x100, int min_x100,
                                   uint8_t *out, size_t cap);
int proto_build_position_body(const proto_position_t *pos, uint8_t *out, size_t cap);

int proto_parse_position_body(const uint8_t *body, size_t len,
                              proto_position_decoded_t *out);

/* BCD UTC time helpers. */
void proto_current_utc_bcd(uint8_t out[6]);
int proto_bcd_from_utc(int year, int month, int day, int hour, int minute, int sec,
                       uint8_t out[6]);

/* Convert signed 1/100 degC to/from the 16-bit two's complement field. */
void proto_put_u16(uint8_t *p, uint16_t v);
void proto_put_u32(uint8_t *p, uint32_t v);
uint16_t proto_get_u16(const uint8_t *p);
uint32_t proto_get_u32(const uint8_t *p);

const char *proto_msg_name(uint16_t msg_id);

#endif /* GEO_PROTOCOL_H */
