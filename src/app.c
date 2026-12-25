#include "app.h"
#include "common.h"
#include "os.h"
#include "hal.h"
#include "state.h"
#include "gps.h"
#include "net.h"
#include "protocol.h"

#include <ctype.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#include <windows.h>
#endif

#define APP_PAGE_COUNT 10
#define APP_DEFAULT_ROUTE "data/route_museum_to_cugb.txt"

typedef struct {
    char hal_mode[16];
    char gps_mode[16];
    char gps_port[128];
    int gps_baud;
    char route[256];
    char net_mode[16];
    char host[128];
    int port;
    bool role_platform;
    bool net_enabled;
    char phone[13];
    char terminal_id[13];
    char dial_phone[13];
    int temp_max_x100;
    int temp_min_x100;
    int door_timeout_sec;
    int position_ms;
    int heartbeat_ms;
} app_config_t;

typedef struct {
    app_config_t cfg;
    geo_state_t *state;
    proto_identity_t id;
    bool role_platform;
    os_mutex_t send_lock;
    uint16_t seq;
    uint64_t start_ms;

    /* Platform-side automatic long-door alarm state. */
    bool remote_door_open;
    uint64_t remote_door_since_ms;
    bool auto_door_sent;
} app_t;

static volatile sig_atomic_t g_running = 1;
static app_t *g_app = NULL;

static void on_signal(int sig)
{
    (void)sig;
    g_running = 0;
}

static void install_signals(void)
{
#ifndef _WIN32
    struct sigaction sa;
    memset(&sa, 0, sizeof(sa));
    sa.sa_handler = on_signal;
    sigemptyset(&sa.sa_mask);
    sa.sa_flags = 0;
    sigaction(SIGINT, &sa, NULL);
    sigaction(SIGTERM, &sa, NULL);
#else
    signal(SIGINT, on_signal);
    signal(SIGTERM, on_signal);
#endif
}

static int app_round_x100(double v)
{
    return (int)(v * 100.0 + (v >= 0.0 ? 0.5 : -0.5));
}

static int32_t app_round_e6(double v)
{
    double s = v * 1000000.0;
    return (int32_t)(s >= 0.0 ? s + 0.5 : s - 0.5);
}

static void app_set_str(char *dst, size_t cap, const char *src)
{
    snprintf(dst, cap, "%s", src ? src : "");
}

static void app_usage(void)
{
    printf("用法: geo-term [选项]\n");
    printf("  --role device|platform     协议角色，默认 device\n");
    printf("  --net server|client|none   TCP 角色；平台默认 server，终端默认 client\n");
    printf("  --host IP                  客户端连接的平台/终端地址，默认 127.0.0.1\n");
    printf("  --port PORT                TCP 端口，默认 7000\n");
    printf("  --hal sim|linux            硬件抽象层，默认 sim\n");
    printf("  --gps sim|serial           GPS 后端，默认 sim\n");
    printf("  --gps-port DEVICE          串口设备，如 /dev/ttyS3（EC20 常用 /dev/ttyUSB1）\n");
    printf("  --gps-baud RATE            GPS 串口波特率，默认 115200\n");
    printf("  --route FILE               模拟/历史轨迹文件，默认 %s\n", APP_DEFAULT_ROUTE);
    printf("  --phone DIGITS             终端手机号（11或12位），默认 091111222201\n");
    printf("  --terminal DIGITS          终端ID（11或12位），默认 091111222201\n");
    printf("  --dial-phone DIGITS        平台下发的报警电话号码\n");
    printf("  --max-temp C               初始温度上限，默认 12.50\n");
    printf("  --min-temp C               初始温度下限，默认 -6.00\n");
    printf("  --door-timeout SEC         平台自动开门报警阈值，0 关闭，默认 10\n");
    printf("  --pos-interval-ms MS       终端位置上报周期，默认 3000\n");
    printf("  --heartbeat-interval-ms MS 终端心跳周期，默认 10000\n");
    printf("  --no-auto-door-alarm       平台端不自动下发 0x8811\n");
    printf("  --help, -h                 显示本帮助\n");
}

static int app_has_arg_value(int argc, char **argv, int *i, const char **out)
{
    if (*i + 1 >= argc) {
        fprintf(stderr, "选项 %s 缺少参数\n", argv[*i]);
        return -1;
    }
    *i += 1;
    *out = argv[*i];
    return 0;
}

static int app_parse_args(app_config_t *cfg, int argc, char **argv)
{
    int i;
    bool net_explicit = false;

    memset(cfg, 0, sizeof(*cfg));
    app_set_str(cfg->hal_mode, sizeof(cfg->hal_mode), "sim");
    app_set_str(cfg->gps_mode, sizeof(cfg->gps_mode), "sim");
    app_set_str(cfg->gps_port, sizeof(cfg->gps_port), "");
    cfg->gps_baud = 115200;
    app_set_str(cfg->route, sizeof(cfg->route), APP_DEFAULT_ROUTE);
    app_set_str(cfg->net_mode, sizeof(cfg->net_mode), "");
    app_set_str(cfg->host, sizeof(cfg->host), "127.0.0.1");
    cfg->port = 7000;
    cfg->role_platform = false;
    cfg->net_enabled = true;
    app_set_str(cfg->phone, sizeof(cfg->phone), "091111222201");
    app_set_str(cfg->terminal_id, sizeof(cfg->terminal_id), "091111222201");
    app_set_str(cfg->dial_phone, sizeof(cfg->dial_phone), "18000000000");
    cfg->temp_max_x100 = 1250;
    cfg->temp_min_x100 = -600;
    cfg->door_timeout_sec = 10;
    cfg->position_ms = 3000;
    cfg->heartbeat_ms = 10000;

    for (i = 1; i < argc; i++) {
        const char *opt = argv[i];
        const char *v = NULL;

        if (strcmp(opt, "--help") == 0 || strcmp(opt, "-h") == 0) {
            app_usage();
            return 1;
        } else if (strcmp(opt, "--role") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            if (strcmp(v, "platform") == 0) {
                cfg->role_platform = true;
            } else if (strcmp(v, "device") == 0) {
                cfg->role_platform = false;
            } else {
                fprintf(stderr, "无效角色: %s\n", v);
                return -1;
            }
        } else if (strcmp(opt, "--net") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            if (strcmp(v, "none") != 0 && strcmp(v, "server") != 0 &&
                strcmp(v, "client") != 0) {
                fprintf(stderr, "无效网络模式: %s\n", v);
                return -1;
            }
            app_set_str(cfg->net_mode, sizeof(cfg->net_mode), v);
            net_explicit = true;
            cfg->net_enabled = (strcmp(v, "none") != 0);
        } else if (strcmp(opt, "--host") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            app_set_str(cfg->host, sizeof(cfg->host), v);
        } else if (strcmp(opt, "--port") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            cfg->port = atoi(v);
            if (cfg->port <= 0 || cfg->port > 65535) {
                fprintf(stderr, "无效端口: %s\n", v);
                return -1;
            }
        } else if (strcmp(opt, "--hal") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            app_set_str(cfg->hal_mode, sizeof(cfg->hal_mode), v);
        } else if (strcmp(opt, "--gps") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            app_set_str(cfg->gps_mode, sizeof(cfg->gps_mode), v);
        } else if (strcmp(opt, "--gps-port") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            app_set_str(cfg->gps_port, sizeof(cfg->gps_port), v);
        } else if (strcmp(opt, "--gps-baud") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            cfg->gps_baud = atoi(v);
            if (cfg->gps_baud <= 0) {
                fprintf(stderr, "无效波特率: %s\n", v);
                return -1;
            }
        } else if (strcmp(opt, "--route") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            app_set_str(cfg->route, sizeof(cfg->route), v);
        } else if (strcmp(opt, "--phone") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            app_set_str(cfg->phone, sizeof(cfg->phone), v);
        } else if (strcmp(opt, "--terminal") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            app_set_str(cfg->terminal_id, sizeof(cfg->terminal_id), v);
        } else if (strcmp(opt, "--dial-phone") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            app_set_str(cfg->dial_phone, sizeof(cfg->dial_phone), v);
        } else if (strcmp(opt, "--max-temp") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            cfg->temp_max_x100 = app_round_x100(atof(v));
        } else if (strcmp(opt, "--min-temp") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            cfg->temp_min_x100 = app_round_x100(atof(v));
        } else if (strcmp(opt, "--door-timeout") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            cfg->door_timeout_sec = atoi(v);
        } else if (strcmp(opt, "--pos-interval-ms") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            cfg->position_ms = atoi(v);
        } else if (strcmp(opt, "--heartbeat-interval-ms") == 0) {
            if (app_has_arg_value(argc, argv, &i, &v) != 0) return -1;
            cfg->heartbeat_ms = atoi(v);
        } else if (strcmp(opt, "--no-auto-door-alarm") == 0) {
            cfg->door_timeout_sec = 0;
        } else {
            fprintf(stderr, "未知选项: %s\n", opt);
            return -1;
        }
    }

    if (!net_explicit) {
        app_set_str(cfg->net_mode, sizeof(cfg->net_mode),
                    cfg->role_platform ? "server" : "client");
    }
    cfg->net_enabled = (strcmp(cfg->net_mode, "none") != 0);

    if (cfg->temp_max_x100 <= cfg->temp_min_x100) {
        fprintf(stderr, "温度上限必须大于下限\n");
        return -1;
    }
    if (cfg->dial_phone[0] && strlen(cfg->dial_phone) > 12) {
        fprintf(stderr, "dial-phone 最多12位\n");
        return -1;
    }
    return 0;
}

static const char *app_page_name(int page)
{
    static const char *names[APP_PAGE_COUNT] = {
        "温度(摄氏度)", "箱门(1开/0关)", "风扇(1开/0关)",
        "蜂鸣器(1响/0静)", "温度上限(摄氏度)", "温度下限(摄氏度)",
        "GPS定位(1有效/0无效)", "网络(1在线/0离线)",
        "累计里程(km)", "报警汇总(1有/0无)"
    };
    if (page < 0 || page >= APP_PAGE_COUNT) {
        return "未知";
    }
    return names[page];
}

static void app_show_page(app_t *a, int page, bool announce)
{
    geo_snapshot_t snap;
    char text[9];

    state_snapshot(a->state, &snap);
    state_display_text(&snap, page, text);
    hal_display(text);
    if (announce) {
        LOG_INFO("显示页 %d/%d 类型=%s 数码管=[%s]", page + 1, APP_PAGE_COUNT,
                 app_page_name(page), text);
    }
}

static void app_reset_remote(app_t *a)
{
    a->remote_door_open = false;
    a->remote_door_since_ms = 0;
    a->auto_door_sent = false;
}

static int app_send_body(app_t *a, uint16_t msg_id, const uint8_t *body, size_t len,
                         bool verbose, const char *tag)
{
    uint8_t frame[GEO_MAX_FRAME];
    int n;
    uint16_t seq;

    os_mutex_lock(&a->send_lock);
    a->seq++;
    if (a->seq == 0) {
        a->seq = 1;
    }
    seq = a->seq;
    n = proto_build_frame(&a->id, msg_id, seq, body, len, frame, sizeof(frame));
    if (n < 0) {
        os_mutex_unlock(&a->send_lock);
        LOG_ERR("构建报文失败: %s", proto_msg_name(msg_id));
        return -1;
    }
    if (net_send_frame(frame, (size_t)n) != 0) {
        os_mutex_unlock(&a->send_lock);
        if (verbose) {
            LOG_WARN("发送失败: %s seq=%u (%s)", proto_msg_name(msg_id), seq,
                     net_last_error());
        }
        return -1;
    }
    os_mutex_unlock(&a->send_lock);
    if (verbose) {
        LOG_INFO("TX %s seq=%u body=%zu%s%s", proto_msg_name(msg_id), seq, len,
                 tag ? " " : "", tag ? tag : "");
    }
    return 0;
}

static void app_send_position(app_t *a, bool verbose)
{
    geo_snapshot_t s;
    proto_position_t p;
    uint8_t body[64];
    int n;

    state_snapshot(a->state, &s);
    memset(&p, 0, sizeof(p));
    p.alarm = s.alarm_bits;
    p.status = s.status_bits;
    if (s.gps_fix) {
        p.lat_e6 = app_round_e6(s.lat);
        p.lon_e6 = app_round_e6(s.lon);
        p.altitude_m = (uint16_t)(s.alt_m < 0 ? 0 : s.alt_m);
        p.speed_x10 = (uint16_t)(s.speed_kmh * 10.0 + 0.5);
        p.direction = (uint16_t)(s.course < 0 ? 0 : s.course);
    }
    if (s.utc_time_valid) {
        if (proto_bcd_from_utc(s.year, s.month, s.day, s.hour, s.minute,
                               s.second, p.utc_time_bcd) != 0) {
            proto_current_utc_bcd(p.utc_time_bcd);
        }
    } else {
        proto_current_utc_bcd(p.utc_time_bcd);
    }
    p.has_mileage = true;
    p.mileage_x10 = s.mileage_x10;
    if (s.temp_valid) {
        p.has_temperature = true;
        p.temperature_x100 = s.temp_x100;
    }
    n = proto_build_position_body(&p, body, sizeof(body));
    if (n < 0) {
        LOG_ERR("构建0x0200位置体失败");
        return;
    }
    app_send_body(a, MSG_POSITION, body, (size_t)n, verbose, "位置");
}

static void app_send_heartbeat(app_t *a, bool verbose)
{
    app_send_body(a, MSG_HEARTBEAT, NULL, 0, verbose, "心跳");
}

static void app_send_response(app_t *a, uint16_t resp_seq, uint16_t resp_msg_id,
                              uint8_t result, uint16_t response_msg_id, const char *tag)
{
    uint8_t body[8];
    int n;

    n = proto_build_ack_body(resp_seq, resp_msg_id, result, body, sizeof(body));
    if (n < 0) {
        return;
    }
    app_send_body(a, response_msg_id, body, (size_t)n, true, tag);
}

static void app_send_ack(app_t *a, uint16_t resp_seq, uint16_t resp_msg_id, uint8_t result)
{
    app_send_response(a, resp_seq, resp_msg_id, result, MSG_TERMINAL_ACK, "终端通用应答");
}

static void app_send_platform_ack(app_t *a, uint16_t resp_seq, uint16_t resp_msg_id,
                                  uint8_t result)
{
    app_send_response(a, resp_seq, resp_msg_id, result, MSG_PLATFORM_ACK,
                      "平台通用应答");
}

static void app_send_temp_ack(app_t *a, uint16_t resp_seq, uint8_t result)
{
    geo_snapshot_t s;
    uint8_t body[12];
    int n;

    state_snapshot(a->state, &s);
    n = proto_build_threshold_ack_body(resp_seq, result, s.temp_max_x100,
                                       s.temp_min_x100, body, sizeof(body));
    if (n < 0) {
        return;
    }
    app_send_body(a, MSG_TEMP_ACK, body, (size_t)n, true, "阈值应答");
}

static int app_send_platform_byte(app_t *a, uint16_t msg_id, uint8_t value, const char *desc)
{
    if (!a->role_platform) {
        LOG_WARN("当前终端角色不能主动下发 0x%04X", msg_id);
        return -1;
    }
    return app_send_body(a, msg_id, &value, 1, true, desc);
}

static int app_send_platform_fan(app_t *a, bool on)
{
    return app_send_platform_byte(a, MSG_FAN_CTRL, on ? 1 : 0, on ? "平台风扇开" : "平台风扇关");
}

static int app_send_platform_alarm(app_t *a, bool on)
{
    return app_send_platform_byte(a, MSG_DOOR_ALARM, on ? 1 : 0, on ? "平台开门报警" : "平台开门解除");
}

static int app_send_platform_fatigue(app_t *a, int mode)
{
    if (mode < 0 || mode > 2) {
        return -1;
    }
    return app_send_platform_byte(a, MSG_FATIGUE_CTRL, (uint8_t)mode, "平台作业状态");
}

static int app_send_platform_phone(app_t *a, const char *phone)
{
    uint8_t body[12];
    size_t len;
    size_t i;

    if (!a->role_platform) {
        LOG_WARN("当前终端角色不能主动下发 0x8813");
        return -1;
    }
    if (!phone) {
        return -1;
    }
    len = strlen(phone);
    if (len == 0 || len > 12) {
        return -1;
    }
    for (i = 0; i < len; i++) {
        if (!isdigit((unsigned char)phone[i])) {
            return -1;
        }
    }
    memset(body, 0, sizeof(body));
    memcpy(body, phone, len);
    return app_send_body(a, MSG_PHONE_CTRL, body, sizeof(body), true, "平台电话号码");
}

static int app_send_platform_threshold(app_t *a, int max_x100, int min_x100)
{
    uint8_t body[4];

    if (!a->role_platform) {
        LOG_WARN("当前终端角色不能主动下发 0x8819");
        return -1;
    }
    proto_put_u16(body + 0, (uint16_t)(int16_t)max_x100);
    proto_put_u16(body + 2, (uint16_t)(int16_t)min_x100);
    return app_send_body(a, MSG_TEMP_THRESHOLD, body, sizeof(body), true, "平台温度阈值");
}

static void app_format_bcd_time(const uint8_t bcd[6], char *out, size_t cap)
{
    char digits[13];
    int yy, mo, dd, hh, mi, ss;

    proto_bcd_to_digits(bcd, digits);
    if (sscanf(digits, "%2d%2d%2d%2d%2d%2d", &yy, &mo, &dd, &hh, &mi, &ss) != 6) {
        snprintf(out, cap, "无效时间");
        return;
    }
    snprintf(out, cap, "20%02d-%02d-%02d %02d:%02d:%02d UTC", yy, mo, dd, hh, mi, ss);
}

static bool app_parse_bool(const char *s, bool *out)
{
    if (!s || !out) {
        return false;
    }
    if (geo_ieq(s, "1") || geo_ieq(s, "on") || geo_ieq(s, "true") ||
        geo_ieq(s, "open")) {
        *out = true;
        return true;
    }
    if (geo_ieq(s, "0") || geo_ieq(s, "off") || geo_ieq(s, "false") ||
        geo_ieq(s, "close")) {
        *out = false;
        return true;
    }
    return false;
}

static bool app_valid_digits(const char *s)
{
    size_t i;
    if (!s || !s[0]) {
        return false;
    }
    for (i = 0; s[i]; i++) {
        if (!isdigit((unsigned char)s[i])) {
            return false;
        }
    }
    return true;
}

static void app_handle_position_for_platform(app_t *a, const proto_frame_t *f,
                                             const proto_position_decoded_t *pos)
{
    char tbuf[40];
    uint64_t now = os_now_ms();
    bool door_open;

    app_format_bcd_time(pos->utc_time_bcd, tbuf, sizeof(tbuf));
    LOG_INFO("位置 seq=%u alarm=0x%08X status=0x%08X lat=%.6f lon=%.6f alt=%um "
             "speed=%.1fkm/h dir=%u time=%s",
             f->seq, pos->alarm, pos->status,
             (double)pos->lat_e6 / 1000000.0, (double)pos->lon_e6 / 1000000.0,
             (unsigned)pos->altitude_m, (double)pos->speed_x10 / 10.0,
             (unsigned)pos->direction, tbuf);
    if (pos->has_temperature) {
        LOG_INFO("  温度附加项: %.2f C", pos->temperature_x100 / 100.0);
    }
    if (pos->has_mileage) {
        LOG_INFO("  里程附加项: %.1f km", pos->mileage_x10 / 10.0);
    }

    door_open = (pos->status & (1UL << 22)) != 0;
    if (a->cfg.door_timeout_sec > 0) {
        if (door_open) {
            if (!a->remote_door_open) {
                a->remote_door_open = true;
                a->remote_door_since_ms = now;
            }
            if (!a->auto_door_sent &&
                now - a->remote_door_since_ms >= (uint64_t)a->cfg.door_timeout_sec * 1000ULL) {
                LOG_INFO("平台判定箱门长时间开启，自动下发 0x8811 开报警");
                if (app_send_platform_alarm(a, true) == 0) {
                    a->auto_door_sent = true;
                }
            }
        } else if (a->remote_door_open) {
            if (a->auto_door_sent) {
                LOG_INFO("平台检测箱门关闭，自动下发 0x8811 解除");
                app_send_platform_alarm(a, false);
            }
            app_reset_remote(a);
        }
    }
}

static void app_handle_device_frame(app_t *a, const proto_frame_t *f)
{
    switch (f->msg_id) {
    case MSG_DOOR_ALARM: {
        bool on;
        if (f->body_len < 1) {
            app_send_ack(a, f->seq, f->msg_id, 1);
            return;
        }
        on = f->body[0] != 0;
        state_set_door_alarm(a->state, on);
        LOG_INFO("平台控制: 箱门报警=%s", on ? "开" : "解除");
        app_send_ack(a, f->seq, f->msg_id, 0);
        break;
    }
    case MSG_FAN_CTRL: {
        bool on;
        if (f->body_len < 1) {
            app_send_ack(a, f->seq, f->msg_id, 1);
            return;
        }
        on = f->body[0] != 0;
        state_set_platform_fan(a->state, on);
        LOG_INFO("平台控制: 风扇=%s（高温自动联动仍然有效）", on ? "开" : "关");
        app_send_ack(a, f->seq, f->msg_id, 0);
        break;
    }
    case MSG_PHONE_CTRL: {
        char phone[13];
        size_t n = f->body_len;
        size_t i;
        bool ok = true;
        if (n > 12) {
            n = 12;
        }
        memcpy(phone, f->body, n);
        phone[n] = '\0';
        if (strlen(phone) == 0) {
            ok = false;
        }
        for (i = 0; i < strlen(phone); i++) {
            if (!isdigit((unsigned char)phone[i])) {
                ok = false;
                break;
            }
        }
        if (ok) {
            state_set_phone(a->state, phone);
            LOG_INFO("平台下发电话号码: %s", phone);
        }
        app_send_ack(a, f->seq, f->msg_id, ok ? 0 : 1);
        break;
    }
    case MSG_FATIGUE_CTRL: {
        int mode;
        if (f->body_len < 1 || f->body[0] > 2) {
            app_send_ack(a, f->seq, f->msg_id, 1);
            return;
        }
        mode = f->body[0];
        state_set_fatigue(a->state, mode);
        LOG_INFO("平台控制: 作业状态=%s",
                 mode == 0 ? "解除" : (mode == 1 ? "疲劳驾驶" : "野外超时作业"));
        app_send_ack(a, f->seq, f->msg_id, 0);
        break;
    }
    case MSG_TEMP_THRESHOLD: {
        int max_x100, min_x100;
        bool ok;
        if (f->body_len < 4) {
            app_send_temp_ack(a, f->seq, 1);
            return;
        }
        max_x100 = (int16_t)proto_get_u16(f->body + 0);
        min_x100 = (int16_t)proto_get_u16(f->body + 2);
        ok = state_set_thresholds(a->state, max_x100, min_x100);
        LOG_INFO("平台设置温度阈值: 上限=%.2f 下限=%.2f 结果=%s",
                 max_x100 / 100.0, min_x100 / 100.0, ok ? "成功" : "失败");
        app_send_temp_ack(a, f->seq, ok ? 0 : 1);
        break;
    }
    case MSG_PLATFORM_ACK: {
        if (f->body_len >= 5) {
            LOG_INFO("平台通用应答: resp_seq=%u resp_id=0x%04X result=%u",
                     proto_get_u16(f->body + 0), proto_get_u16(f->body + 2),
                     (unsigned)f->body[4]);
        }
        break;
    }
    case MSG_TERMINAL_ACK:
        if (f->body_len >= 5) {
            LOG_INFO("收到终端通用应答(反向): resp_seq=%u resp_id=0x%04X result=%u",
                     proto_get_u16(f->body + 0), proto_get_u16(f->body + 2),
                     (unsigned)f->body[4]);
        }
        break;
    default:
        LOG_INFO("终端未处理消息: 0x%04X %s", f->msg_id, proto_msg_name(f->msg_id));
        break;
    }
}

static void app_handle_platform_frame(app_t *a, const proto_frame_t *f)
{
    switch (f->msg_id) {
    case MSG_POSITION: {
        proto_position_decoded_t pos;
        if (proto_parse_position_body(f->body, f->body_len, &pos) == 0) {
            app_handle_position_for_platform(a, f, &pos);
            app_send_platform_ack(a, f->seq, f->msg_id, 0);
        } else {
            LOG_WARN("位置报文解析失败 seq=%u", f->seq);
            app_send_platform_ack(a, f->seq, f->msg_id, 1);
        }
        break;
    }
    case MSG_HEARTBEAT:
        LOG_INFO("收到终端心跳 seq=%u", f->seq);
        app_send_platform_ack(a, f->seq, f->msg_id, 0);
        break;
    case MSG_TERMINAL_ACK:
        if (f->body_len >= 5) {
            LOG_INFO("终端通用应答: resp_seq=%u resp_id=0x%04X result=%u",
                     proto_get_u16(f->body + 0), proto_get_u16(f->body + 2),
                     (unsigned)f->body[4]);
        }
        break;
    case MSG_TEMP_ACK:
        if (f->body_len >= 9) {
            int max_x100 = (int16_t)proto_get_u16(f->body + 5);
            int min_x100 = (int16_t)proto_get_u16(f->body + 7);
            LOG_INFO("温度阈值应答: resp_seq=%u result=%u 上限=%.2f 下限=%.2f",
                     proto_get_u16(f->body + 0), (unsigned)f->body[4],
                     max_x100 / 100.0, min_x100 / 100.0);
        } else {
            LOG_WARN("温度阈值应答长度错误: %zu", f->body_len);
        }
        break;
    case MSG_PLATFORM_ACK:
        if (f->body_len >= 5) {
            LOG_INFO("平台通用应答(反向): resp_seq=%u resp_id=0x%04X result=%u",
                     proto_get_u16(f->body + 0), proto_get_u16(f->body + 2),
                     (unsigned)f->body[4]);
        }
        break;
    default:
        LOG_INFO("平台未处理消息: 0x%04X %s", f->msg_id, proto_msg_name(f->msg_id));
        break;
    }
}

static void app_handle_frame(app_t *a, const uint8_t *frame, size_t len)
{
    proto_frame_t f;
    int n;

    n = proto_parse_frame(frame, len, &f);
    if (n < 0 || (size_t)n != len) {
        LOG_WARN("收到无法解析的帧 (%zu 字节)", len);
        return;
    }
    LOG_INFO("RX 0x%04X %s seq=%u body=%zu", f.msg_id, proto_msg_name(f.msg_id),
             f.seq, f.body_len);
    if (a->role_platform) {
        app_handle_platform_frame(a, &f);
    } else {
        app_handle_device_frame(a, &f);
    }
}

static void *sensor_thread(void *arg)
{
    app_t *a = (app_t *)arg;
    bool last_temp_alarm = false;
    bool last_door_alarm = false;
    bool last_temp_valid = true;

    while (g_running) {
        int temp = 0;
        bool door = false;
        geo_snapshot_t s;

        if (hal_read_temperature(&temp) == 0) {
            state_set_temp(a->state, temp, true);
        } else {
            state_set_temp(a->state, 0, false);
        }
        if (hal_read_door(&door) == 0) {
            state_set_door(a->state, door);
        }
        state_snapshot(a->state, &s);
        hal_set_fan(s.fan_on);
        hal_set_buzzer(s.buzzer_on);

        if (s.temp_valid != last_temp_valid) {
            if (!s.temp_valid) {
                LOG_WARN("温度传感器采集失败，温度显示无效");
            } else {
                LOG_INFO("温度传感器恢复采集");
            }
            last_temp_valid = s.temp_valid;
        }
        if (s.temp_alarm && !last_temp_alarm) {
            LOG_WARN("温度越界报警: %.2fC，范围[%.2f, %.2f]C",
                     s.temp_x100 / 100.0, s.temp_min_x100 / 100.0,
                     s.temp_max_x100 / 100.0);
        } else if (!s.temp_alarm && last_temp_alarm) {
            LOG_INFO("温度恢复正常，温度报警解除");
        }
        if (s.door_alarm && !last_door_alarm) {
            LOG_WARN("箱门报警: 平台请求且箱门开启");
        } else if (!s.door_alarm && last_door_alarm) {
            LOG_INFO("箱门报警解除");
        }
        last_temp_alarm = s.temp_alarm;
        last_door_alarm = s.door_alarm;
        os_sleep_ms(200);
    }
    return NULL;
}

static void *gps_thread(void *arg)
{
    app_t *a = (app_t *)arg;
    bool last_avail = true;
    bool last_fix = false;

    while (g_running) {
        gps_data_t d;
        gps_poll();
        gps_get(&d);
        state_set_gps(a->state, d.available, d.fix, d.lat, d.lon, d.alt_m,
                      d.speed_kmh, d.course, d.sats);
        state_set_gps_time(a->state, d.time_valid, d.year, d.month, d.day,
                           d.hour, d.minute, d.second);
        state_set_mileage(a->state, d.mileage_x10);

        if (d.available != last_avail) {
            LOG_INFO("GPS 模块%s", d.available ? "恢复可用" : "不可用");
            last_avail = d.available;
        }
        if (d.fix != last_fix) {
            if (d.fix) {
                LOG_INFO("GPS 定位成功: %.6f,%.6f 卫星=%d", d.lat, d.lon, d.sats);
            } else {
                LOG_WARN("GPS 未定位/失锁");
            }
            last_fix = d.fix;
        }
        os_sleep_ms(200);
    }
    return NULL;
}

static void *display_thread(void *arg)
{
    app_t *a = (app_t *)arg;
    uint64_t now = os_now_ms();
    uint64_t last_key_ms = now;
    uint64_t page_since = now;
    int page = 0;
    bool manual = false;

    app_show_page(a, page, false);
    while (g_running) {
        int key;

        now = os_now_ms();
        while ((key = hal_poll_key()) >= 0) {
            if (key == 4 || key == 6) {
                manual = true;
                last_key_ms = now;
                if (key == 4) {
                    page = (page + APP_PAGE_COUNT - 1) % APP_PAGE_COUNT;
                } else {
                    page = (page + 1) % APP_PAGE_COUNT;
                }
                app_show_page(a, page, true);
            }
        }
        if (manual && now - last_key_ms >= 10000ULL) {
            manual = false;
            page = 0;
            page_since = now;
            app_show_page(a, page, false);
            LOG_INFO("10秒无按键，数码管进入默认循环（每项3秒，不打印控制台）");
        }
        if (!manual && now - page_since >= 3000ULL) {
            page = (page + 1) % APP_PAGE_COUNT;
            page_since = now;
            app_show_page(a, page, false);
        }
        os_sleep_ms(20);
    }
    return NULL;
}

static led_color_t app_led_sequence(uint64_t t, const int *durations,
                                    const led_color_t *colors, int count, int *period)
{
    int i;
    uint64_t pos;
    int total = 0;

    for (i = 0; i < count; i++) {
        total += durations[i];
    }
    *period = total;
    if (total <= 0) {
        return LED_OFF;
    }
    pos = t % (uint64_t)total;
    for (i = 0; i < count; i++) {
        if (pos < (uint64_t)durations[i]) {
            return colors[i];
        }
        pos -= (uint64_t)durations[i];
    }
    return LED_OFF;
}

static void *led_thread(void *arg)
{
    app_t *a = (app_t *)arg;
    int last_mode = -1;

    while (g_running) {
        static const int alarm_dur[] = {
            100, 50, 100, 50, 100, 50, 100, 50, 100, 50, 100, 50, 100, 350
        };
        static const led_color_t alarm_col[] = {
            LED_RED, LED_OFF, LED_RED, LED_OFF, LED_GREEN, LED_OFF,
            LED_GREEN, LED_OFF, LED_BLUE, LED_OFF, LED_BLUE, LED_OFF,
            LED_BLUE, LED_OFF
        };
        static const int fault_dur[] = {300, 200, 300, 200, 300, 200};
        static const led_color_t fault_col[] = {
            LED_RED, LED_OFF, LED_GREEN, LED_OFF, LED_BLUE, LED_OFF
        };
        static const int normal_dur[] = {200, 1000};
        static const led_color_t normal_col[] = {LED_GREEN, LED_OFF};

        geo_snapshot_t s;
        uint64_t now = os_now_ms();
        uint64_t elapsed = now - a->start_ms;
        int period = 1;
        int mode;
        static const char *const mode_names[] = {
            "启动(绿200/灭300)", "报警(红红绿绿蓝蓝蓝)", "故障(无网/无GPS)",
            "正常(绿200/灭1000)"
        };
        led_color_t color;

        state_snapshot(a->state, &s);
        if (elapsed < 500ULL) {
            color = (elapsed < 200ULL) ? LED_GREEN : LED_OFF;
            mode = 0;
        } else if (s.temp_alarm || s.door_alarm || s.fatigue_alarm) {
            color = app_led_sequence(elapsed, alarm_dur, alarm_col,
                                     (int)(sizeof(alarm_dur) / sizeof(alarm_dur[0])),
                                     &period);
            mode = 1;
        } else if (!s.net_ok || !s.gps_available || !s.gps_fix) {
            color = app_led_sequence(elapsed, fault_dur, fault_col,
                                     (int)(sizeof(fault_dur) / sizeof(fault_dur[0])),
                                     &period);
            mode = 2;
        } else {
            color = app_led_sequence(elapsed, normal_dur, normal_col,
                                     (int)(sizeof(normal_dur) / sizeof(normal_dur[0])),
                                     &period);
            mode = 3;
        }
        if (mode != last_mode) {
            LOG_INFO("LED图形切换: %s", mode_names[mode]);
            last_mode = mode;
        }
        hal_set_led(color);
        os_sleep_ms(10);
    }
    return NULL;
}

static void *net_thread(void *arg)
{
    app_t *a = (app_t *)arg;
    uint64_t last_pos = 0;
    uint64_t last_hb = 0;

    while (g_running) {
        uint64_t now;

        if (!a->cfg.net_enabled) {
            state_set_net_ok(a->state, false);
            os_sleep_ms(200);
            continue;
        }
        if (!net_connected()) {
            state_set_net_ok(a->state, false);
            if (net_open_connection() != 1) {
                os_sleep_ms(200);
                continue;
            }
            state_set_net_ok(a->state, true);
            app_reset_remote(a);
            now = os_now_ms();
            last_pos = now;
            last_hb = now;
            if (!a->role_platform) {
                app_send_position(a, true);
            }
        }
        {
            uint8_t frame[GEO_MAX_FRAME];
            size_t frame_len = 0;
            int rc = net_recv_frame(frame, sizeof(frame), &frame_len);
            if (rc < 0) {
                net_disconnect();
                state_set_net_ok(a->state, false);
                app_reset_remote(a);
                os_sleep_ms(200);
                continue;
            }
            if (rc == 1) {
                app_handle_frame(a, frame, frame_len);
            }
        }
        now = os_now_ms();
        if (net_connected() && !a->role_platform) {
            if (a->cfg.position_ms > 0 &&
                now - last_pos >= (uint64_t)a->cfg.position_ms) {
                app_send_position(a, true);
                last_pos = now;
            }
            if (a->cfg.heartbeat_ms > 0 &&
                now - last_hb >= (uint64_t)a->cfg.heartbeat_ms) {
                app_send_heartbeat(a, true);
                last_hb = now;
            }
        }
        os_sleep_ms(20);
    }
    state_set_net_ok(a->state, false);
    return NULL;
}

static void app_print_help(const app_t *a)
{
    LOG_INFO("命令帮助：");
    LOG_INFO("  help | ?                  显示本帮助");
    LOG_INFO("  info | status             显示当前传感器、执行器和网络状态");
    LOG_INFO("  uppath [FILE]             上传历史轨迹文件（默认 %s）", a->cfg.route);
    LOG_INFO("  sim temp <C>              模拟温度传感器输入（仅 sim HAL）");
    LOG_INFO("  sim door open|close       模拟箱门开关（仅 sim HAL）");
    LOG_INFO("  sim gps on|off            模拟 GPS 可用性（仅 sim GPS）");
    LOG_INFO("  sim key <0-9>             注入按键：4=上一页 6=下一页");
    LOG_INFO("  net                       显示网络连接状态");
    if (a->role_platform) {
        LOG_INFO("  alarm on|off              下发 0x8811 开门报警/解除");
        LOG_INFO("  fan on|off                下发 0x8812 风扇开/关");
        LOG_INFO("  phone <号码>              下发 0x8813 电话号码");
        LOG_INFO("  fatigue <0|1|2>           下发 0x8818 解除/疲劳/野外超时");
        LOG_INFO("  threshold <max> <min>     下发 0x8819 温度阈值（摄氏度）");
    } else {
        LOG_INFO("  （本进程为终端角色；平台控制命令请在 --role platform 的进程输入）");
    }
    LOG_INFO("  quit | exit               退出程序");
    LOG_INFO("键盘：4 上一页，6 下一页；10秒无按键后自动循环显示，每项3秒。");
}

static void app_cmd_info(app_t *a)
{
    geo_snapshot_t s;

    state_snapshot(a->state, &s);
    if (s.temp_valid) {
        LOG_INFO("温度: %.2f C | 上限 %.2f C | 下限 %.2f C | 越界=%s",
                 s.temp_x100 / 100.0, s.temp_max_x100 / 100.0,
                 s.temp_min_x100 / 100.0, s.temp_alarm ? "是" : "否");
    } else {
        LOG_INFO("温度: 采集无效 | 上限 %.2f C | 下限 %.2f C",
                 s.temp_max_x100 / 100.0, s.temp_min_x100 / 100.0);
    }
    LOG_INFO("箱门=%s 已开=%us 平台请求=%s 门报警=%s",
             s.door_open ? "开" : "关", (unsigned)s.door_open_seconds,
             s.door_alarm_requested ? "是" : "否", s.door_alarm ? "是" : "否");
    LOG_INFO("风扇=%s (自动=%s 手动=%s) 蜂鸣器=%s 作业状态=%s",
             s.fan_on ? "开" : "关", s.fan_temp_auto ? "是" : "否",
             s.fan_manual ? "是" : "否", s.buzzer_on ? "响" : "静",
             s.fatigue_alarm ? "报警" : "正常");
    if (s.gps_available && s.gps_fix) {
        LOG_INFO("GPS: 可用=是 定位=是 lat=%.6f lon=%.6f 高度=%dm 速度=%.1fkm/h 卫星=%d",
                 s.lat, s.lon, s.alt_m, s.speed_kmh, s.sats);
    } else {
        LOG_INFO("GPS: 可用=%s 定位=%s 卫星=%d",
                 s.gps_available ? "是" : "否", s.gps_fix ? "是" : "否", s.sats);
    }
    if (s.utc_time_valid) {
        LOG_INFO("GPS时间=%04d-%02d-%02d %02d:%02d:%02d UTC",
                 s.year, s.month, s.day, s.hour, s.minute, s.second);
    } else {
        LOG_INFO("GPS时间=无效");
    }
    LOG_INFO("网络=%s 角色=%s 对端=%s",
             s.net_ok ? "在线" : "离线", a->role_platform ? "平台" : "终端",
             net_connected() ? net_peer() : "-");
    LOG_INFO("里程=%.1fkm 报警标志=0x%08X 状态位=0x%08X 平台号码=%s",
             s.mileage_x10 / 10.0, s.alarm_bits, s.status_bits, s.phone);
}

static int app_cmd_uppath(app_t *a, const char *path)
{
    FILE *fp;
    char line[512];
    int sent = 0;
    int total = 0;

    if (!net_connected()) {
        LOG_WARN("网络未连接，无法上传历史轨迹");
        return -1;
    }
    if (!path || !path[0]) {
        path = a->cfg.route;
    }
    fp = fopen(path, "r");
    if (!fp) {
        LOG_ERR("无法打开轨迹文件: %s", path);
        return -1;
    }
    LOG_INFO("开始上传历史轨迹: %s", path);
    while (g_running && fgets(line, sizeof(line), fp)) {
        char date_s[16], time_s[16];
        double lon, lat, alt, speed, mileage;
        int course, sats;
        int yy, mm, dd, hh, mi, ss;
        struct tm tmv;
        time_t t;
        struct tm utc;
        proto_position_t pos;
        uint8_t body[64];
        int n;

        if (!isdigit((unsigned char)line[0])) {
            continue;
        }
        if (sscanf(line, "%15s %15s %lf %lf %lf %lf %d %d %lf",
                   date_s, time_s, &lon, &lat, &alt, &speed,
                   &course, &sats, &mileage) != 9) {
            continue;
        }
        (void)sats;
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
        t -= 8 * 3600;
        os_gmtime(t, &utc);

        memset(&pos, 0, sizeof(pos));
        pos.alarm = 0;
        pos.status = (1UL << 1);
        pos.lat_e6 = app_round_e6(lat);
        pos.lon_e6 = app_round_e6(lon);
        pos.altitude_m = (uint16_t)(alt < 0 ? 0 : alt + 0.5);
        pos.speed_x10 = (uint16_t)(speed * 10.0 + 0.5);
        pos.direction = (uint16_t)(course < 0 ? 0 : course);
        if (proto_bcd_from_utc(utc.tm_year + 1900, utc.tm_mon + 1, utc.tm_mday,
                               utc.tm_hour, utc.tm_min, utc.tm_sec,
                               pos.utc_time_bcd) != 0) {
            continue;
        }
        pos.has_mileage = true;
        pos.mileage_x10 = (uint32_t)(mileage * 10.0 + 0.5);
        pos.has_temperature = false;

        n = proto_build_position_body(&pos, body, sizeof(body));
        if (n < 0) {
            continue;
        }
        total++;
        if (app_send_body(a, MSG_POSITION, body, (size_t)n, false, "历史轨迹") != 0) {
            break;
        }
        sent++;
        os_sleep_ms(40);
    }
    fclose(fp);
    LOG_INFO("历史轨迹上传结束: 成功=%d 解析=%d", sent, total);
    return sent > 0 ? 0 : -1;
}

static void app_cmd_sim(app_t *a, char *sub, char *arg)
{
    if (!geo_ieq(hal_backend_name(), "sim")) {
        LOG_WARN("当前 HAL 不是 sim，不能使用 sim 命令");
        return;
    }
    if (!sub) {
        LOG_WARN("用法: sim temp <C> | sim door open|close | sim gps on|off | sim key <0-9>");
        return;
    }
    if (geo_ieq(sub, "temp")) {
        double v;
        if (!arg) {
            LOG_WARN("用法: sim temp <C>");
            return;
        }
        v = atof(arg);
        hal_sim_set_temp(app_round_x100(v));
        LOG_INFO("模拟温度输入: %.2f C", v);
    } else if (geo_ieq(sub, "door")) {
        bool open;
        if (!arg || !app_parse_bool(arg, &open)) {
            LOG_WARN("用法: sim door open|close 或 1|0");
            return;
        }
        hal_sim_set_door(open);
        LOG_INFO("模拟箱门: %s", open ? "开" : "关");
    } else if (geo_ieq(sub, "gps")) {
        bool on;
        if (!arg || !app_parse_bool(arg, &on)) {
            LOG_WARN("用法: sim gps on|off 或 1|0");
            return;
        }
        gps_set_available(on);
        LOG_INFO("模拟GPS可用性: %s", on ? "开" : "关");
    } else if (geo_ieq(sub, "key")) {
        int key;
        if (!arg) {
            LOG_WARN("用法: sim key <0-9>");
            return;
        }
        key = atoi(arg);
        if (key < 0 || key > 9) {
            LOG_WARN("按键范围 0-9");
            return;
        }
        hal_sim_inject_key(key);
        LOG_INFO("注入按键: %d", key);
    } else {
        LOG_WARN("未知 sim 子命令: %s", sub);
    }
}

static void app_cmd_platform(app_t *a, const char *cmd, char *arg1, char *arg2)
{
    bool on;
    double max_c, min_c;
    int mode;

    if (!a->role_platform) {
        LOG_WARN("平台控制命令只能在 --role platform 的进程中使用");
        return;
    }
    if (!net_connected()) {
        LOG_WARN("网络未连接，命令未发送");
        return;
    }
    if (geo_ieq(cmd, "alarm")) {
        if (!arg1 || !app_parse_bool(arg1, &on)) {
            LOG_WARN("用法: alarm on|off");
            return;
        }
        app_send_platform_alarm(a, on);
    } else if (geo_ieq(cmd, "fan")) {
        if (!arg1 || !app_parse_bool(arg1, &on)) {
            LOG_WARN("用法: fan on|off");
            return;
        }
        app_send_platform_fan(a, on);
    } else if (geo_ieq(cmd, "phone")) {
        if (!arg1 || app_send_platform_phone(a, arg1) != 0) {
            LOG_WARN("用法: phone <1-12位数字>");
        }
    } else if (geo_ieq(cmd, "fatigue")) {
        if (!arg1) {
            LOG_WARN("用法: fatigue 0|1|2");
            return;
        }
        mode = atoi(arg1);
        if (app_send_platform_fatigue(a, mode) != 0) {
            LOG_WARN("疲劳/超时状态范围 0-2");
        }
    } else if (geo_ieq(cmd, "threshold")) {
        if (!arg1 || !arg2) {
            LOG_WARN("用法: threshold <max> <min>");
            return;
        }
        max_c = atof(arg1);
        min_c = atof(arg2);
        if (app_round_x100(max_c) <= app_round_x100(min_c)) {
            LOG_WARN("上限必须大于下限");
            return;
        }
        app_send_platform_threshold(a, app_round_x100(max_c), app_round_x100(min_c));
    } else {
        LOG_WARN("未知平台命令: %s", cmd);
    }
}

static void app_cmd(app_t *a, char *line)
{
    char *cmd = strtok(line, " \t\r\n");
    char *arg1;
    char *arg2;

    if (!cmd) {
        return;
    }
    arg1 = strtok(NULL, " \t\r\n");
    arg2 = strtok(NULL, " \t\r\n");

    if (geo_ieq(cmd, "help") || strcmp(cmd, "?") == 0) {
        app_print_help(a);
    } else if (geo_ieq(cmd, "info") || geo_ieq(cmd, "status")) {
        app_cmd_info(a);
    } else if (geo_ieq(cmd, "uppath")) {
        app_cmd_uppath(a, arg1);
    } else if (geo_ieq(cmd, "sim")) {
        app_cmd_sim(a, arg1, arg2);
    } else if (geo_ieq(cmd, "net")) {
        LOG_INFO("网络模式=%s 已连接=%s 对端=%s 最后错误=%s",
                 a->cfg.net_mode, net_connected() ? "是" : "否",
                 net_connected() ? net_peer() : "-", net_last_error());
    } else if (geo_ieq(cmd, "alarm") || geo_ieq(cmd, "fan") ||
               geo_ieq(cmd, "phone") || geo_ieq(cmd, "fatigue") ||
               geo_ieq(cmd, "threshold")) {
        app_cmd_platform(a, cmd, arg1, arg2);
    } else if (geo_ieq(cmd, "quit") || geo_ieq(cmd, "exit")) {
        g_running = 0;
    } else {
        LOG_WARN("未知命令: %s（输入 help 查看帮助）", cmd);
    }
}

static void app_initial_gps(app_t *a)
{
    gps_data_t d;
    gps_poll();
    gps_get(&d);
    state_set_gps(a->state, d.available, d.fix, d.lat, d.lon, d.alt_m,
                  d.speed_kmh, d.course, d.sats);
    state_set_gps_time(a->state, d.time_valid, d.year, d.month, d.day,
                       d.hour, d.minute, d.second);
    state_set_mileage(a->state, d.mileage_x10);
}

int app_run(int argc, char **argv)
{
    app_t app;
    app_config_t cfg;
    os_thread_t threads[5];
    int parse_rc;
    int started_count = 0;
    int i;

#ifdef _WIN32
    SetConsoleOutputCP(65001);
    SetConsoleCP(65001);
#endif

    memset(&app, 0, sizeof(app));
    parse_rc = app_parse_args(&cfg, argc, argv);
    if (parse_rc != 0) {
        return parse_rc > 0 ? 0 : 1;
    }
    app.cfg = cfg;
    app.role_platform = cfg.role_platform;
    app.start_ms = os_now_ms();
    app.seq = 0;
    os_mutex_init(&app.send_lock);
    g_app = &app;
    g_running = 1;
    install_signals();

    geo_log_init();
    LOG_INFO("地质样品运输监控终端 %s", GEO_VERSION);
    LOG_INFO("角色=%s HAL=%s GPS=%s 网络=%s",
             cfg.role_platform ? "platform" : "device", cfg.hal_mode,
             cfg.gps_mode, cfg.net_mode);

    if (hal_init(cfg.hal_mode) != 0) {
        LOG_ERR("HAL 初始化失败");
        return 1;
    }
    app.state = state_create(cfg.temp_max_x100, cfg.temp_min_x100,
                             cfg.dial_phone, cfg.terminal_id);
    if (!app.state) {
        LOG_ERR("状态模块初始化失败");
        hal_shutdown();
        return 1;
    }
    if (proto_identity_from_digits(cfg.phone, cfg.terminal_id, &app.id) != 0) {
        LOG_ERR("终端手机号/终端ID 必须是11或12位数字");
        state_destroy(app.state);
        hal_shutdown();
        return 1;
    }
    if (gps_init(cfg.gps_mode, cfg.route, cfg.gps_port, cfg.gps_baud) != 0) {
        LOG_ERR("GPS 初始化失败");
        state_destroy(app.state);
        hal_shutdown();
        return 1;
    }
    app_initial_gps(&app);

    if (cfg.net_enabled) {
        if (net_init(cfg.net_mode, cfg.host, cfg.port) != 0) {
            LOG_ERR("网络初始化失败: %s", net_last_error());
            gps_shutdown();
            state_destroy(app.state);
            hal_shutdown();
            return 1;
        }
    }

    if (os_thread_start(&threads[0], sensor_thread, &app) != 0) goto thread_failed;
    started_count = 1;
    if (os_thread_start(&threads[1], gps_thread, &app) != 0) goto thread_failed;
    started_count = 2;
    if (os_thread_start(&threads[2], display_thread, &app) != 0) goto thread_failed;
    started_count = 3;
    if (os_thread_start(&threads[3], led_thread, &app) != 0) goto thread_failed;
    started_count = 4;
    if (os_thread_start(&threads[4], net_thread, &app) != 0) goto thread_failed;
    started_count = 5;
    (void)g_app;
    goto threads_started;

thread_failed:
    LOG_ERR("线程启动失败");
    g_running = 0;
    for (i = 0; i < started_count; i++) {
        os_thread_join(&threads[i]);
    }
    if (cfg.net_enabled) {
        net_shutdown();
    }
    gps_shutdown();
    state_destroy(app.state);
    hal_shutdown();
    return 1;

threads_started:
    ;

    LOG_INFO("程序已启动。主线程等待命令；输入 help 查看命令，quit 退出。");
    app_print_help(&app);

    {
        char line[512];
        while (g_running && fgets(line, sizeof(line), stdin)) {
            char *trimmed = geo_trim(line);
            if (!trimmed[0]) {
                continue;
            }
            app_cmd(&app, trimmed);
        }
    }
    g_running = 0;

    for (i = started_count - 1; i >= 0; i--) {
        os_thread_join(&threads[i]);
    }
    if (cfg.net_enabled) {
        net_shutdown();
    } else {
        LOG_INFO("网络已禁用");
    }
    gps_shutdown();
    hal_shutdown();
    state_destroy(app.state);
    os_mutex_destroy(&app.send_lock);
    LOG_INFO("程序退出");
    return 0;
}
