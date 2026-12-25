/*
 * Linux hardware backend for the Geo-Terminal teaching project.
 *
 * Board auto-detection is deliberately conservative.  Explicit GEO_* variables
 * always win, which keeps the generic sysfs/file mode usable on a PC:
 *
 *   GEO_TEMP_FILE       millidegree-C file (overrides auto temperature sensor)
 *   GEO_GPIO_DIR        sysfs GPIO root, default /sys/class/gpio
 *   GEO_DOOR_GPIO       GPIO whose value is 1 when the door is open
 *   GEO_DOOR_VALUE      direct path to a door value file
 *   GEO_DOOR_ACTIVE_LOW=1  invert the raw value of a door value file
 *   GEO_DOOR_INVERT=1   flip the final open/closed meaning (all door backends)
 *   GEO_LM75_ADDR       LM75 I2C address, default 0x4F
 *   GEO_FAN_GPIO        GPIO for the fan relay
 *   GEO_BUZZER_GPIO     GPIO for the buzzer
 *   GEO_LED_R/G/B_GPIO  GPIOs for the three status lamps
 *   GEO_LED_ACTIVE_LOW=1  status LED is on when brightness is 0 (M4 RGB)
 *   GEO_DISPLAY_FILE    text file for the 8-digit display
 *   GEO_KEY_DEVICE      text/FIFO device returning ASCII '0'..'9'
 *   GEO_LINUX_STRICT=1  fail init when a required sensor node is absent
 *
 * With no environment variables the adapter follows the FS6818 course kit:
 *
 *   /dev/dht11            temp[0].digits, temp[1].integer, hum[2].digits...
 *   /dev/i2c-2             LM75 at 0x4F (FS6818M4 alternative)
 *   /dev/light_E          photoelectric switch, 0 = beam free = door open
 *   /dev/infrared         FS6818B fallback switch, 0 = beam free
 *   /dev/zlg7290          FS6818B keypad/7-segment display: _IO('Z',0/1)
 *   /dev/zlg72xx          FS6818M4 keypad/7-segment display (minus shown as A)
 *   /dev/beep             FS6818M4 beep ioctls
 *   /sys/devices/platform/pwm/pwm.2   FS6818B PWM buzzer
 *   /dev/dc_motor or /dev/relay       fan / ventilation actuator
 *   /sys/class/leds/led1..3/brightness  RGB (or three) status lamps; B high, M4 low
 */
#ifndef _WIN32

#include "hal.h"
#include "common.h"

#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>

#ifdef __linux__
#include <linux/i2c-dev.h>
#include <linux/i2c.h>
#endif

#define LINUX_PATH_LEN 512

/* ZLG7290 / ZLG72xx keypad and 8-digit display ioctls. */
#define ZLG_SET_VAL _IO('Z', 0)
#define ZLG_GET_KEY _IO('Z', 1)

/* FS6818M4 beep and relay drivers. */
#define BEEP_ON _IO('B', 0)
#define BEEP_OFF _IO('B', 1)
#define RELAY_ON _IO('R', 0)
#define RELAY_OFF _IO('R', 1)

/* FS6818M4 DC motor driver. */
#define DC_MOTOR_ON _IO('D', 0)
#define DC_MOTOR_OFF _IO('D', 1)

enum temp_mode { TEMP_NONE = 0, TEMP_SYSFS, TEMP_DHT11, TEMP_LM75 };
enum door_mode { DOOR_NONE = 0, DOOR_SYSFS, DOOR_LIGHT_E, DOOR_INFRARED };
enum fan_mode { FAN_NONE = 0, FAN_SYSFS, FAN_MOTOR, FAN_RELAY };
enum buzzer_mode { BUZZER_NONE = 0, BUZZER_SYSFS, BUZZER_BEEP, BUZZER_PWM };
enum led_mode { LED_NONE = 0, LED_SYSFS, LED_GPIO };
enum key_mode { KEY_NONE = 0, KEY_TEXT, KEY_ZLG7290, KEY_ZLG72XX };

static enum temp_mode g_temp_mode;
static char g_temp_path[LINUX_PATH_LEN];
static enum door_mode g_door_mode;
static char g_door_path[LINUX_PATH_LEN];
static enum fan_mode g_fan_mode;
static char g_fan_path[LINUX_PATH_LEN];
static enum buzzer_mode g_buzzer_mode;
static char g_buzzer_path[LINUX_PATH_LEN];
static enum led_mode g_led_mode;
static char g_led_path[3][LINUX_PATH_LEN];
static int g_led_fd[3] = {-1, -1, -1};
static int g_led_active_low = 0;
static char g_display_path[LINUX_PATH_LEN];
static enum key_mode g_key_mode;
static char g_key_path[LINUX_PATH_LEN];
static int g_key_fd = -1;
static int g_zlg_fd = -1;
static int g_door_active_low = 0;
static int g_door_invert = 0;
static int g_strict = 0;

/* DHT11/LM75 descriptors and caches. */
static int g_temp_fd = -1;
static int g_temp_last_x100 = 0;
static int g_temp_last_valid = 0;
static int g_temp_failures = 0;
static uint64_t g_temp_attempt_ms = 0;
static int g_lm75_addr = 0x4f;

static void linux_hw_set_fan(bool on);
static void linux_hw_set_buzzer(bool on);
static void linux_hw_set_led(led_color_t color);

static int env_true(const char *name)
{
    const char *v = getenv(name);
    if (!v) {
        return 0;
    }
    return strcmp(v, "1") == 0 || geo_ieq(v, "true") || geo_ieq(v, "yes") ||
           geo_ieq(v, "on");
}

static void set_path(char *dst, size_t cap, const char *value)
{
    if (value && value[0]) {
        snprintf(dst, cap, "%s", value);
    } else {
        dst[0] = '\0';
    }
}

static int path_exists(const char *path)
{
    return path && path[0] && access(path, F_OK) == 0;
}

static void resolve_gpio(const char *gpio_env, const char *value_env,
                         char *dst, size_t cap)
{
    const char *value_path = getenv(value_env);
    const char *gpio = getenv(gpio_env);
    const char *root = getenv("GEO_GPIO_DIR");

    if (value_path && value_path[0]) {
        snprintf(dst, cap, "%s", value_path);
        return;
    }
    if (!gpio || !gpio[0]) {
        dst[0] = '\0';
        return;
    }
    if (!root || !root[0]) {
        root = "/sys/class/gpio";
    }
    snprintf(dst, cap, "%s/gpio%s/value", root, gpio);
}

static int read_int_file(const char *path, long *value)
{
    FILE *fp;
    long v;

    if (!path || !path[0] || !value) {
        return -1;
    }
    fp = fopen(path, "r");
    if (!fp) {
        return -1;
    }
    if (fscanf(fp, "%ld", &v) != 1) {
        fclose(fp);
        return -1;
    }
    fclose(fp);
    *value = v;
    return 0;
}

static void write_gpio(const char *path, int on)
{
    int fd;
    const char *text = on ? "1\n" : "0\n";

    if (!path || !path[0]) {
        return;
    }
    fd = open(path, O_WRONLY);
    if (fd >= 0) {
        (void)write(fd, text, 2);
        close(fd);
    }
}

static void write_led_fd(int fd, int on)
{
    char value = (char)((g_led_active_low ? !on : on) ? '1' : '0');
    if (fd >= 0) {
        (void)lseek(fd, 0, SEEK_SET);
        (void)write(fd, &value, 1);
    }
}

static uint64_t monotonic_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000ULL + (uint64_t)ts.tv_nsec / 1000000ULL;
}

static int dht11_read_once(int *x100)
{
    unsigned char buf[4];
    ssize_t n;
    int temp_x100;

    n = read(g_temp_fd, buf, sizeof(buf));
    if (n != 4) {
        return -1;
    }
    /* DHT11 buffer: [0]=temp decimal, [1]=temp integer, [2]/[3]=humidity. */
    if (buf[1] > 125) {
        return -1;
    }
    temp_x100 = (int)buf[1] * 100 + (int)buf[0] * 10;
    *x100 = temp_x100;
    return 0;
}

static int lm75_read_once(int *x100)
{
#ifdef __linux__
    unsigned char reg = 0;
    unsigned char data[2] = {0, 0};
    struct i2c_msg msgs[2];
    struct i2c_rdwr_ioctl_data io;

    msgs[0].addr = (unsigned short)g_lm75_addr;
    msgs[0].flags = 0;
    msgs[0].len = 1;
    msgs[0].buf = &reg;
    msgs[1].addr = (unsigned short)g_lm75_addr;
    msgs[1].flags = I2C_M_RD;
    msgs[1].len = 2;
    msgs[1].buf = data;
    io.msgs = msgs;
    io.nmsgs = 2;
    if (ioctl(g_temp_fd, I2C_RDWR, &io) < 0) {
        return -1;
    }
    {
        int16_t raw = (int16_t)(((uint16_t)data[0] << 8) | data[1]);
        /* LM75 is left justified with 0.5 C resolution. */
        *x100 = (int)(raw >> 7) * 50;
    }
    return 0;
#else
    (void)x100;
    return -1;
#endif
}

static int linux_hw_init(void)
{
    const char *temp_env = getenv("GEO_TEMP_FILE");
    const char *key_env = getenv("GEO_KEY_DEVICE");
    const char *display_env = getenv("GEO_DISPLAY_FILE");
    const char *lm75_text = getenv("GEO_LM75_ADDR");
    int missing = 0;
    int key_explicit = key_env && key_env[0];
    int display_explicit = display_env && display_env[0];
    int use_zlg = 0;

    /* -------- display and keypad -------- */
    if ((key_explicit && strstr(key_env, "zlg")) ||
        (display_explicit && strstr(display_env, "zlg"))) {
        const char *zlg_path =
            (key_explicit && strstr(key_env, "zlg")) ? key_env : display_env;
        use_zlg = 1;
        set_path(g_key_path, sizeof(g_key_path), zlg_path);
        g_key_mode = strstr(g_key_path, "72xx") ? KEY_ZLG72XX : KEY_ZLG7290;
    } else if (!key_explicit && !display_explicit) {
        if (path_exists("/dev/zlg7290")) {
            use_zlg = 1;
            set_path(g_key_path, sizeof(g_key_path), "/dev/zlg7290");
            g_key_mode = KEY_ZLG7290;
        } else if (path_exists("/dev/zlg72xx")) {
            use_zlg = 1;
            set_path(g_key_path, sizeof(g_key_path), "/dev/zlg72xx");
            g_key_mode = KEY_ZLG72XX;
        }
    }
    if (use_zlg) {
        g_zlg_fd = open(g_key_path, O_RDWR);
        if (g_zlg_fd < 0) {
            LOG_WARN("Linux HAL: cannot open keypad/display %s", g_key_path);
            g_key_mode = KEY_NONE;
        } else {
            char blank[8] = {' ', ' ', ' ', ' ', ' ', ' ', ' ', ' '};
            (void)ioctl(g_zlg_fd, ZLG_SET_VAL, blank);
        }
    } else {
        if (key_explicit) {
            set_path(g_key_path, sizeof(g_key_path), key_env);
            g_key_mode = KEY_TEXT;
        } else {
            g_key_mode = KEY_NONE;
        }
        if (display_explicit) {
            set_path(g_display_path, sizeof(g_display_path), display_env);
        }
    }
    if (g_key_mode == KEY_NONE && !use_zlg) {
        LOG_WARN("Linux HAL: keypad not configured");
    }
    if (g_key_mode == KEY_TEXT) {
        g_key_fd = open(g_key_path, O_RDONLY | O_NONBLOCK);
        if (g_key_fd < 0) {
            LOG_WARN("Linux HAL: cannot open key device %s", g_key_path);
            g_key_mode = KEY_NONE;
        }
    }
    if (g_zlg_fd < 0 && !g_display_path[0]) {
        LOG_WARN("Linux HAL: display disabled (no zlg device or GEO_DISPLAY_FILE)");
    }

    /* -------- temperature -------- */
    if (temp_env && temp_env[0]) {
        g_temp_mode = TEMP_SYSFS;
        set_path(g_temp_path, sizeof(g_temp_path), temp_env);
    } else if (path_exists("/dev/dht11")) {
        g_temp_mode = TEMP_DHT11;
        set_path(g_temp_path, sizeof(g_temp_path), "/dev/dht11");
        g_temp_fd = open(g_temp_path, O_RDWR);
    } else if (path_exists("/dev/i2c-2")) {
        g_temp_mode = TEMP_LM75;
        set_path(g_temp_path, sizeof(g_temp_path), "/dev/i2c-2");
        g_temp_fd = open(g_temp_path, O_RDWR);
        if (lm75_text && lm75_text[0]) {
            g_lm75_addr = (int)strtol(lm75_text, NULL, 0);
        }
    } else if (path_exists("/sys/class/thermal/thermal_zone0/temp")) {
        g_temp_mode = TEMP_SYSFS;
        set_path(g_temp_path, sizeof(g_temp_path),
                 "/sys/class/thermal/thermal_zone0/temp");
    } else {
        g_temp_mode = TEMP_NONE;
    }
    if (g_temp_mode == TEMP_SYSFS && !path_exists(g_temp_path)) {
        LOG_WARN("Linux HAL: temperature node unavailable (%s)", g_temp_path);
        missing++;
        g_temp_mode = TEMP_NONE;
    }
    if ((g_temp_mode == TEMP_DHT11 || g_temp_mode == TEMP_LM75) && g_temp_fd < 0) {
        LOG_WARN("Linux HAL: cannot open temperature device %s", g_temp_path);
        missing++;
        g_temp_mode = TEMP_NONE;
    }

    /* -------- door -------- */
    resolve_gpio("GEO_DOOR_GPIO", "GEO_DOOR_VALUE", g_door_path,
                 sizeof(g_door_path));
    g_door_active_low = env_true("GEO_DOOR_ACTIVE_LOW");
    g_door_invert = env_true("GEO_DOOR_INVERT");
    if (g_door_path[0]) {
        g_door_mode = DOOR_SYSFS;
    } else if (path_exists("/dev/light_E")) {
        g_door_mode = DOOR_LIGHT_E;
        set_path(g_door_path, sizeof(g_door_path), "/dev/light_E");
    } else if (path_exists("/dev/infrared")) {
        g_door_mode = DOOR_INFRARED;
        set_path(g_door_path, sizeof(g_door_path), "/dev/infrared");
    } else {
        g_door_mode = DOOR_NONE;
    }
    if (g_door_mode == DOOR_NONE) {
        LOG_WARN("Linux HAL: door sensor not found; set GEO_DOOR_GPIO");
        missing++;
    }

    /* -------- fan / relay -------- */
    resolve_gpio("GEO_FAN_GPIO", "GEO_FAN_VALUE", g_fan_path, sizeof(g_fan_path));
    if (g_fan_path[0]) {
        g_fan_mode = FAN_SYSFS;
    } else if (path_exists("/dev/dc_motor")) {
        g_fan_mode = FAN_MOTOR;
        set_path(g_fan_path, sizeof(g_fan_path), "/dev/dc_motor");
    } else if (path_exists("/dev/relay")) {
        g_fan_mode = FAN_RELAY;
        set_path(g_fan_path, sizeof(g_fan_path), "/dev/relay");
    } else {
        g_fan_mode = FAN_NONE;
    }
    /* -------- buzzer -------- */
    resolve_gpio("GEO_BUZZER_GPIO", "GEO_BUZZER_VALUE", g_buzzer_path,
                 sizeof(g_buzzer_path));
    if (g_buzzer_path[0]) {
        g_buzzer_mode = BUZZER_SYSFS;
    } else if (path_exists("/dev/beep")) {
        g_buzzer_mode = BUZZER_BEEP;
        set_path(g_buzzer_path, sizeof(g_buzzer_path), "/dev/beep");
    } else if (path_exists("/sys/devices/platform/pwm/pwm.2")) {
        g_buzzer_mode = BUZZER_PWM;
        set_path(g_buzzer_path, sizeof(g_buzzer_path),
                 "/sys/devices/platform/pwm/pwm.2");
    } else {
        g_buzzer_mode = BUZZER_NONE;
    }

    /* -------- status lamps -------- */
    if (getenv("GEO_LED_R_GPIO") || getenv("GEO_LED_R_VALUE")) {
        g_led_mode = LED_GPIO;
        g_led_active_low = 0;
        resolve_gpio("GEO_LED_R_GPIO", "GEO_LED_R_VALUE", g_led_path[0],
                     sizeof(g_led_path[0]));
        resolve_gpio("GEO_LED_G_GPIO", "GEO_LED_G_VALUE", g_led_path[1],
                     sizeof(g_led_path[1]));
        resolve_gpio("GEO_LED_B_GPIO", "GEO_LED_B_VALUE", g_led_path[2],
                     sizeof(g_led_path[2]));
    } else if (path_exists("/sys/class/leds/led1/brightness") &&
               path_exists("/sys/class/leds/led2/brightness") &&
               path_exists("/sys/class/leds/led3/brightness")) {
        int i;
        g_led_mode = LED_SYSFS;
        /* FS6818B LEDs are active high; the M4 RGB LEDs are active low. */
        g_led_active_low = getenv("GEO_LED_ACTIVE_LOW")
            ? env_true("GEO_LED_ACTIVE_LOW")
            : path_exists("/dev/zlg72xx");
        for (i = 0; i < 3; ++i) {
            snprintf(g_led_path[i], sizeof(g_led_path[i]),
                     "/sys/class/leds/led%d/brightness", i + 1);
            g_led_fd[i] = open(g_led_path[i], O_WRONLY);
        }
        if (g_led_fd[0] < 0) {
            g_led_mode = LED_NONE;
        }
    } else {
        g_led_mode = LED_NONE;
    }
    if (g_led_mode == LED_NONE) {
        LOG_WARN("Linux HAL: status LED not found");
    }

    if (g_fan_mode == FAN_SYSFS && !path_exists(g_fan_path)) {
        LOG_WARN("Linux HAL: fan GPIO unavailable; set GEO_FAN_GPIO");
        g_fan_mode = FAN_NONE;
    }
    if (g_buzzer_mode == BUZZER_NONE) {
        LOG_WARN("Linux HAL: buzzer output not found; set GEO_BUZZER_GPIO");
    }

    g_strict = env_true("GEO_LINUX_STRICT");
    if (g_strict && missing > 0) {
        LOG_ERR("Linux HAL strict mode: required hardware nodes are missing");
        return -1;
    }

    /* Drive all actuators to a safe initial state. */
    linux_hw_set_fan(false);
    linux_hw_set_buzzer(false);
    linux_hw_set_led(LED_OFF);
    LOG_INFO("Linux HAL initialized (temp=%s door=%s key=%s fan=%s buzzer=%s led=%s)",
             g_temp_mode == TEMP_SYSFS ? "sysfs" :
             g_temp_mode == TEMP_DHT11 ? "dht11" :
             g_temp_mode == TEMP_LM75 ? "lm75" : "none",
             g_door_mode == DOOR_SYSFS ? "sysfs" :
             g_door_mode == DOOR_LIGHT_E ? "light_E" :
             g_door_mode == DOOR_INFRARED ? "infrared" : "none",
             g_key_mode == KEY_TEXT ? "text" :
             g_key_mode == KEY_ZLG7290 ? "zlg7290" :
             g_key_mode == KEY_ZLG72XX ? "zlg72xx" : "none",
             g_fan_mode == FAN_SYSFS ? "sysfs" :
             g_fan_mode == FAN_MOTOR ? "motor" :
             g_fan_mode == FAN_RELAY ? "relay" : "none",
             g_buzzer_mode == BUZZER_SYSFS ? "sysfs" :
             g_buzzer_mode == BUZZER_BEEP ? "beep" :
             g_buzzer_mode == BUZZER_PWM ? "pwm" : "none",
             g_led_mode == LED_GPIO ? "gpio" :
             g_led_mode == LED_SYSFS ? "sysfs" : "none");
    return 0;
}

static int linux_hw_read_temperature(int *x100)
{
    uint64_t now;
    int rc;

    if (!x100) {
        return -1;
    }
    if (g_temp_mode == TEMP_SYSFS) {
        long millideg;
        if (read_int_file(g_temp_path, &millideg) != 0) {
            return -1;
        }
        *x100 = (int)(millideg / 10);
        return 0;
    }
    if (g_temp_mode != TEMP_DHT11 && g_temp_mode != TEMP_LM75) {
        return -1;
    }
    now = monotonic_ms();
    if (g_temp_last_valid && g_temp_attempt_ms != 0 &&
        now - g_temp_attempt_ms < 900) {
        *x100 = g_temp_last_x100;
        return 0;
    }
    g_temp_attempt_ms = now;
    rc = (g_temp_mode == TEMP_DHT11) ? dht11_read_once(x100) :
                                      lm75_read_once(x100);
    if (rc == 0) {
        g_temp_last_x100 = *x100;
        g_temp_last_valid = 1;
        g_temp_failures = 0;
        return 0;
    }
    if (g_temp_last_valid && g_temp_failures < 5) {
        g_temp_failures++;
        *x100 = g_temp_last_x100;
        return 0;
    }
    g_temp_failures++;
    return -1;
}

static int linux_hw_read_door(bool *open)
{
    long value;
    int raw = 0;
    ssize_t n;

    if (!open) {
        return -1;
    }
    if (g_door_mode == DOOR_SYSFS) {
        if (read_int_file(g_door_path, &value) != 0) {
            return -1;
        }
        if (g_door_active_low) {
            value = !value;
        }
        *open = value != 0;
        if (g_door_invert) {
            *open = !*open;
        }
        return 0;
    }
    if (g_door_mode == DOOR_LIGHT_E || g_door_mode == DOOR_INFRARED) {
        int fd = open(g_door_path, O_RDONLY);
        if (fd < 0) {
            return -1;
        }
        n = read(fd, &raw, sizeof(raw));
        close(fd);
        if (n != (ssize_t)sizeof(raw)) {
            return -1;
        }
        *open = (raw == 0);
        if (g_door_invert) {
            *open = !*open;
        }
        return 0;
    }
    return -1;
}

static void linux_hw_set_fan(bool on)
{
    if (g_fan_mode == FAN_SYSFS) {
        write_gpio(g_fan_path, on ? 1 : 0);
    } else if (g_fan_mode == FAN_MOTOR || g_fan_mode == FAN_RELAY) {
        int fd = open(g_fan_path, O_RDWR);
        if (fd >= 0) {
            if (g_fan_mode == FAN_MOTOR) {
                (void)ioctl(fd, on ? DC_MOTOR_ON : DC_MOTOR_OFF);
            } else {
                (void)ioctl(fd, on ? RELAY_ON : RELAY_OFF);
            }
            close(fd);
        }
    }
}

static void linux_hw_set_buzzer(bool on)
{
    if (g_buzzer_mode == BUZZER_SYSFS) {
        write_gpio(g_buzzer_path, on ? 1 : 0);
    } else if (g_buzzer_mode == BUZZER_BEEP) {
        int fd = open(g_buzzer_path, O_RDWR);
        if (fd >= 0) {
            (void)ioctl(fd, on ? BEEP_ON : BEEP_OFF);
            close(fd);
        }
    } else if (g_buzzer_mode == BUZZER_PWM) {
        int fd = open(g_buzzer_path, O_WRONLY);
        if (fd >= 0) {
            char buf[10];
            if (on) {
                strcpy(buf, "20,10");
            } else {
                strcpy(buf, "0,0");
            }
            (void)write(fd, buf, strlen(buf));
            close(fd);
        }
    }
}

static void linux_hw_set_led(led_color_t color)
{
    int on[3] = {color == LED_RED, color == LED_GREEN, color == LED_BLUE};
    int i;

    if (g_led_mode == LED_GPIO) {
        write_gpio(g_led_path[0], on[0]);
        write_gpio(g_led_path[1], on[1]);
        write_gpio(g_led_path[2], on[2]);
    } else if (g_led_mode == LED_SYSFS) {
        for (i = 0; i < 3; ++i) {
            write_led_fd(g_led_fd[i], on[i]);
        }
    }
}

static void linux_hw_display(const char *digits)
{
    int fd;
    char line[16];

    if (!digits) {
        return;
    }
    if (g_zlg_fd >= 0) {
        char buf[8];
        size_t len = strlen(digits);
        size_t i;
        for (i = 0; i < 8; ++i) {
            char ch = (i < len) ? digits[i] : ' ';
            /* The M4 ZLG72128 driver does not map '-'; A is our sign marker. */
            if (g_key_mode == KEY_ZLG72XX && ch == '-') {
                ch = 'A';
            }
            buf[i] = ch;
        }
        (void)ioctl(g_zlg_fd, ZLG_SET_VAL, buf);
        return;
    }
    if (!g_display_path[0]) {
        return;
    }
    fd = open(g_display_path, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) {
        return;
    }
    snprintf(line, sizeof(line), "%.8s\n", digits);
    (void)write(fd, line, strlen(line));
    close(fd);
}

static int linux_hw_poll_key(void)
{
    if (g_key_mode == KEY_TEXT) {
        char buf[16];
        ssize_t n;
        ssize_t i;

        if (g_key_fd < 0) {
            return -1;
        }
        n = read(g_key_fd, buf, sizeof(buf));
        if (n <= 0) {
            return -1;
        }
        for (i = 0; i < n; i++) {
            if (buf[i] >= '0' && buf[i] <= '9') {
                return buf[i] - '0';
            }
        }
        return -1;
    }
    if (g_zlg_fd >= 0 &&
        (g_key_mode == KEY_ZLG7290 || g_key_mode == KEY_ZLG72XX)) {
        int key = 0;
        if (ioctl(g_zlg_fd, ZLG_GET_KEY, &key) != 0) {
            return -1;
        }
        if (g_key_mode == KEY_ZLG72XX) {
            switch (key) {
            case 28: return 1;
            case 27: return 2;
            case 26: return 3;
            case 20: return 4;
            case 19: return 5;
            case 18: return 6;
            case 12: return 7;
            case 11: return 8;
            case 10: return 9;
            case 3:  return 0;
            default: return -1;
            }
        }
        return (key >= 1 && key <= 9) ? key : -1;
    }
    return -1;
}

static void linux_hw_shutdown(void)
{
    int i;
    linux_hw_set_fan(false);
    linux_hw_set_buzzer(false);
    linux_hw_set_led(LED_OFF);
    if (g_key_fd >= 0) {
        close(g_key_fd);
        g_key_fd = -1;
    }
    if (g_zlg_fd >= 0) {
        close(g_zlg_fd);
        g_zlg_fd = -1;
    }
    if (g_temp_fd >= 0) {
        close(g_temp_fd);
        g_temp_fd = -1;
    }
    for (i = 0; i < 3; ++i) {
        if (g_led_fd[i] >= 0) {
            close(g_led_fd[i]);
            g_led_fd[i] = -1;
        }
    }
    LOG_INFO("Linux HAL shutdown");
}

const hal_ops_t hal_linux_ops = {
    "linux",
    linux_hw_init,
    linux_hw_read_temperature,
    linux_hw_read_door,
    linux_hw_set_fan,
    linux_hw_set_buzzer,
    linux_hw_set_led,
    linux_hw_display,
    linux_hw_poll_key,
    linux_hw_shutdown
};

#else

typedef int geo_hal_linux_unused_on_windows;

#endif /* !_WIN32 */
