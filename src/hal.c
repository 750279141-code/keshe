#include "hal.h"
#include "common.h"

#include <string.h>

extern const hal_ops_t *hal_sim_ops(void);

static const hal_ops_t *g_ops = NULL;

int hal_init(const char *mode)
{
    const char *m = mode ? mode : "sim";
    if (geo_ieq(m, "linux")) {
#ifdef _WIN32
        LOG_ERR("HAL linux backend is not available on Windows; use --hal sim");
        return -1;
#else
        g_ops = &hal_linux_ops;
#endif
    } else if (geo_ieq(m, "sim")) {
        g_ops = hal_sim_ops();
    } else {
        LOG_ERR("unknown HAL mode '%s' (use sim or linux)", m);
        return -1;
    }
    if (!g_ops || !g_ops->init) {
        return -1;
    }
    if (g_ops->init() != 0) {
        LOG_ERR("HAL '%s' init failed", g_ops->name ? g_ops->name : "?");
        return -1;
    }
    LOG_INFO("HAL backend: %s", g_ops->name ? g_ops->name : "?");
    return 0;
}

void hal_shutdown(void)
{
    if (g_ops && g_ops->shutdown) {
        g_ops->shutdown();
    }
    g_ops = NULL;
}

const char *hal_backend_name(void)
{
    return (g_ops && g_ops->name) ? g_ops->name : "none";
}

int hal_read_temperature(int *x100)
{
    if (!g_ops || !g_ops->read_temperature || !x100) {
        return -1;
    }
    return g_ops->read_temperature(x100);
}

int hal_read_door(bool *open)
{
    if (!g_ops || !g_ops->read_door || !open) {
        return -1;
    }
    return g_ops->read_door(open);
}

void hal_set_fan(bool on)
{
    if (g_ops && g_ops->set_fan) {
        g_ops->set_fan(on);
    }
}

void hal_set_buzzer(bool on)
{
    if (g_ops && g_ops->set_buzzer) {
        g_ops->set_buzzer(on);
    }
}

void hal_set_led(led_color_t color)
{
    if (g_ops && g_ops->set_led) {
        g_ops->set_led(color);
    }
}

void hal_display(const char *digits)
{
    if (g_ops && g_ops->display && digits) {
        g_ops->display(digits);
    }
}

int hal_poll_key(void)
{
    if (!g_ops || !g_ops->poll_key) {
        return -1;
    }
    return g_ops->poll_key();
}
