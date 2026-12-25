#include "protocol.h"
#include "common.h"

#include <stdio.h>
#include <string.h>

static int hex_nibble(uint8_t b)
{
    if (b >= '0' && b <= '9') {
        return (int)(b - '0');
    }
    return -1;
}

int proto_digits_to_bcd(const char *digits, uint8_t out[6])
{
    char tmp[13];
    size_t len;
    int i;

    if (!digits || !out) {
        return -1;
    }
    len = strlen(digits);
    if (len == 11) {
        tmp[0] = '0';
        memcpy(tmp + 1, digits, 11);
        tmp[12] = '\0';
    } else if (len == 12) {
        memcpy(tmp, digits, 13);
    } else {
        return -1;
    }
    for (i = 0; i < 12; i++) {
        if (tmp[i] < '0' || tmp[i] > '9') {
            return -1;
        }
    }
    for (i = 0; i < 6; i++) {
        out[i] = (uint8_t)((tmp[i * 2] - '0') << 4) | (uint8_t)(tmp[i * 2 + 1] - '0');
    }
    return 0;
}

void proto_bcd_to_digits(const uint8_t in[6], char out[13])
{
    static const char hex[] = "0123456789";
    int i;
    if (!out) {
        return;
    }
    for (i = 0; i < 6; i++) {
        out[i * 2] = hex[(in[i] >> 4) & 0x0F];
        out[i * 2 + 1] = hex[in[i] & 0x0F];
    }
    out[12] = '\0';
}

static int bcd_valid(const uint8_t in[6])
{
    int i;
    for (i = 0; i < 6; i++) {
        if ((in[i] >> 4) > 9 || (in[i] & 0x0F) > 9) {
            return 0;
        }
    }
    return 1;
}

int proto_identity_from_digits(const char *phone, const char *terminal_id,
                               proto_identity_t *out)
{
    if (!out) {
        return -1;
    }
    if (proto_digits_to_bcd(phone, out->phone) != 0) {
        return -1;
    }
    if (proto_digits_to_bcd(terminal_id, out->terminal_id) != 0) {
        return -1;
    }
    return 0;
}

void proto_put_u16(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)(v >> 8);
    p[1] = (uint8_t)(v & 0xFF);
}

void proto_put_u32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)(v >> 24);
    p[1] = (uint8_t)(v >> 16);
    p[2] = (uint8_t)(v >> 8);
    p[3] = (uint8_t)(v & 0xFF);
}

uint16_t proto_get_u16(const uint8_t *p)
{
    return (uint16_t)(((uint16_t)p[0] << 8) | p[1]);
}

uint32_t proto_get_u32(const uint8_t *p)
{
    return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) |
           ((uint32_t)p[2] << 8) | (uint32_t)p[3];
}

int proto_build_frame(const proto_identity_t *id, uint16_t msg_id, uint16_t seq,
                      const uint8_t *body, size_t body_len,
                      uint8_t *out, size_t out_cap)
{
    uint8_t raw[GEO_HEADER_LEN + GEO_MAX_BODY + 1];
    uint8_t escaped[GEO_MAX_FRAME];
    size_t raw_len;
    size_t pos = 0;
    uint8_t cs = 0;
    size_t i;

    if (!id || !out || body_len > GEO_MAX_BODY || body_len > 0x3FF) {
        return -1;
    }
    if (body_len > 0 && !body) {
        return -1;
    }

    proto_put_u16(raw + 0, msg_id);
    proto_put_u16(raw + 2, (uint16_t)body_len);
    memcpy(raw + 4, id->phone, 6);
    memcpy(raw + 10, id->terminal_id, 6);
    proto_put_u16(raw + 16, seq);
    memset(raw + 18, 0, 4); /* no sub-package, package item is zero */
    if (body_len) {
        memcpy(raw + GEO_HEADER_LEN, body, body_len);
    }
    raw_len = GEO_HEADER_LEN + body_len + 1;
    for (i = 0; i < raw_len - 1; i++) {
        cs ^= raw[i];
    }
    raw[raw_len - 1] = cs;

    /* escape and frame */
    escaped[pos++] = GEO_FRAME_FLAG;
    for (i = 0; i < raw_len; i++) {
        uint8_t b = raw[i];
        if (b == GEO_FRAME_FLAG) {
            if (pos + 2 >= sizeof(escaped)) {
                return -1;
            }
            escaped[pos++] = GEO_FRAME_ESC;
            escaped[pos++] = 0x02;
        } else if (b == GEO_FRAME_ESC) {
            if (pos + 2 >= sizeof(escaped)) {
                return -1;
            }
            escaped[pos++] = GEO_FRAME_ESC;
            escaped[pos++] = 0x01;
        } else {
            if (pos + 1 >= sizeof(escaped)) {
                return -1;
            }
            escaped[pos++] = b;
        }
    }
    if (pos + 1 > sizeof(escaped)) {
        return -1;
    }
    escaped[pos++] = GEO_FRAME_FLAG;
    if (pos > out_cap) {
        return -1;
    }
    memcpy(out, escaped, pos);
    return (int)pos;
}

int proto_parse_frame(const uint8_t *frame, size_t frame_len, proto_frame_t *out)
{
    uint8_t raw[GEO_MAX_FRAME];
    size_t raw_len = 0;
    size_t i;
    uint16_t attr;
    size_t body_len;
    uint8_t cs = 0;
    uint8_t phone[6];
    uint8_t terminal[6];

    if (!frame || !out || frame_len < GEO_MIN_FRAME || frame_len > GEO_MAX_FRAME) {
        return -1;
    }
    if (frame[0] != GEO_FRAME_FLAG || frame[frame_len - 1] != GEO_FRAME_FLAG) {
        return -1;
    }
    for (i = 1; i + 1 < frame_len; i++) {
        uint8_t b = frame[i];
        if (b == GEO_FRAME_FLAG) {
            return -1; /* unescaped delimiter inside frame is invalid */
        }
        if (b == GEO_FRAME_ESC) {
            if (i + 2 >= frame_len - 1) {
                return -1;
            }
            if (frame[i + 1] == 0x01) {
                b = GEO_FRAME_ESC;
            } else if (frame[i + 1] == 0x02) {
                b = GEO_FRAME_FLAG;
            } else {
                return -1;
            }
            i++;
        }
        if (raw_len >= sizeof(raw)) {
            return -1;
        }
        raw[raw_len++] = b;
    }
    if (raw_len < GEO_HEADER_LEN + 1) {
        return -1;
    }
    attr = proto_get_u16(raw + 2);
    if ((attr & 0xFC00) != 0) {
        return -1; /* encryption / sub-package / reserved bits not supported */
    }
    body_len = attr & 0x03FF;
    if (raw_len != GEO_HEADER_LEN + body_len + 1 || body_len > GEO_MAX_BODY) {
        return -1;
    }
    for (i = 0; i < GEO_HEADER_LEN + body_len; i++) {
        cs ^= raw[i];
    }
    if (cs != raw[GEO_HEADER_LEN + body_len]) {
        return -1;
    }

    memset(out, 0, sizeof(*out));
    out->msg_id = proto_get_u16(raw + 0);
    out->msg_attr = attr;
    memcpy(phone, raw + 4, 6);
    memcpy(terminal, raw + 10, 6);
    if (!bcd_valid(phone) || !bcd_valid(terminal)) {
        return -1;
    }
    proto_bcd_to_digits(phone, out->phone);
    proto_bcd_to_digits(terminal, out->terminal_id);
    out->seq = proto_get_u16(raw + 16);
    out->package = proto_get_u32(raw + 18);
    out->body_len = body_len;
    if (body_len) {
        memcpy(out->body, raw + GEO_HEADER_LEN, body_len);
    }
    return (int)frame_len;
}

int proto_build_ack_body(uint16_t resp_seq, uint16_t resp_msg_id, uint8_t result,
                         uint8_t *out, size_t cap)
{
    if (!out || cap < 5) {
        return -1;
    }
    proto_put_u16(out + 0, resp_seq);
    proto_put_u16(out + 2, resp_msg_id);
    out[4] = result;
    return 5;
}

int proto_build_threshold_ack_body(uint16_t resp_seq, uint8_t result,
                                   int max_x100, int min_x100,
                                   uint8_t *out, size_t cap)
{
    if (!out || cap < 9) {
        return -1;
    }
    proto_put_u16(out + 0, resp_seq);
    proto_put_u16(out + 2, MSG_TEMP_THRESHOLD);
    out[4] = result;
    proto_put_u16(out + 5, (uint16_t)(int16_t)max_x100);
    proto_put_u16(out + 7, (uint16_t)(int16_t)min_x100);
    return 9;
}

int proto_build_position_body(const proto_position_t *pos, uint8_t *out, size_t cap)
{
    size_t n = 28;
    if (!pos || !out) {
        return -1;
    }
    if (cap < n) {
        return -1;
    }
    proto_put_u32(out + 0, pos->alarm);
    proto_put_u32(out + 4, pos->status);
    proto_put_u32(out + 8, (uint32_t)pos->lat_e6);
    proto_put_u32(out + 12, (uint32_t)pos->lon_e6);
    proto_put_u16(out + 16, pos->altitude_m);
    proto_put_u16(out + 18, pos->speed_x10);
    proto_put_u16(out + 20, pos->direction);
    memcpy(out + 22, pos->utc_time_bcd, 6);

    if (pos->has_mileage) {
        if (cap < n + 6) {
            return -1;
        }
        out[n++] = 0x01;
        out[n++] = 0x04;
        proto_put_u32(out + n, pos->mileage_x10);
        n += 4;
    }
    if (pos->has_temperature) {
        if (cap < n + 4) {
            return -1;
        }
        out[n++] = 0xE1;
        out[n++] = 0x02;
        proto_put_u16(out + n, (uint16_t)(int16_t)pos->temperature_x100);
        n += 2;
    }
    return (int)n;
}

int proto_parse_position_body(const uint8_t *body, size_t len,
                              proto_position_decoded_t *out)
{
    size_t p;
    if (!body || !out || len < 28) {
        return -1;
    }
    memset(out, 0, sizeof(*out));
    out->alarm = proto_get_u32(body + 0);
    out->status = proto_get_u32(body + 4);
    out->lat_e6 = (int32_t)proto_get_u32(body + 8);
    out->lon_e6 = (int32_t)proto_get_u32(body + 12);
    out->altitude_m = proto_get_u16(body + 16);
    out->speed_x10 = proto_get_u16(body + 18);
    out->direction = proto_get_u16(body + 20);
    memcpy(out->utc_time_bcd, body + 22, 6);

    p = 28;
    while (p < len) {
        uint8_t id;
        uint8_t sublen;
        if (p + 2 > len) {
            return -1;
        }
        id = body[p];
        sublen = body[p + 1];
        if (p + 2 + sublen > len) {
            return -1;
        }
        if (id == 0x01 && sublen == 4) {
            out->has_mileage = true;
            out->mileage_x10 = proto_get_u32(body + p + 2);
        } else if (id == 0xE1 && sublen == 2) {
            out->has_temperature = true;
            out->temperature_x100 = (int16_t)proto_get_u16(body + p + 2);
        }
        p += 2 + sublen;
    }
    return 0;
}

void proto_current_utc_bcd(uint8_t out[6])
{
    time_t now = time(NULL);
    struct tm tmv;
    os_gmtime(now, &tmv);
    proto_bcd_from_utc(tmv.tm_year + 1900, tmv.tm_mon + 1, tmv.tm_mday,
                       tmv.tm_hour, tmv.tm_min, tmv.tm_sec, out);
}

int proto_bcd_from_utc(int year, int month, int day, int hour, int minute, int sec,
                       uint8_t out[6])
{
    char tmp[13];
    int i;
    if (year < 2000 || year > 2099 || month < 1 || month > 12 ||
        day < 1 || day > 31 || hour < 0 || hour > 23 ||
        minute < 0 || minute > 59 || sec < 0 || sec > 60) {
        return -1;
    }
    snprintf(tmp, sizeof(tmp), "%02d%02d%02d%02d%02d%02d",
             year % 100, month, day, hour, minute, sec);
    for (i = 0; i < 6; i++) {
        out[i] = (uint8_t)((tmp[i * 2] - '0') << 4) | (uint8_t)(tmp[i * 2 + 1] - '0');
    }
    return 0;
}

const char *proto_msg_name(uint16_t msg_id)
{
    switch (msg_id) {
    case MSG_TERMINAL_ACK:   return "0x0001 TerminalAck";
    case MSG_HEARTBEAT:      return "0x0002 Heartbeat";
    case MSG_POSITION:       return "0x0200 Position";
    case MSG_TEMP_ACK:       return "0x0019 TempThresholdAck";
    case MSG_PLATFORM_ACK:   return "0x8001 PlatformAck";
    case MSG_DOOR_ALARM:     return "0x8811 DoorAlarm";
    case MSG_FAN_CTRL:       return "0x8812 FanControl";
    case MSG_PHONE_CTRL:     return "0x8813 Phone";
    case MSG_FATIGUE_CTRL:   return "0x8818 Fatigue/FieldTimeout";
    case MSG_TEMP_THRESHOLD: return "0x8819 TempThreshold";
    default:                 return "Unknown";
    }
}
