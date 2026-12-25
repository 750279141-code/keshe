#include "hal.h"
#include "common.h"
#include "os.h"

#include <stdio.h>
#include <string.h>

static hal_sim_state_t g_sim;
static os_mutex_t g_sim_lock;
static int g_sim_lock_ready = 0;

static void sim_lock(void)
{
    if (g_sim_lock_ready) {
        os_mutex_lock(&g_sim_lock);
    }
}

static void sim_unlock(void)
{
    if (g_sim_lock_ready) {
        os_mutex_unlock(&g_sim_lock);
    }
}

static int sim_init(void)
{
    if (!g_sim_lock_ready) {
        os_mutex_init(&g_sim_lock);
        g_sim_lock_ready = 1;
    }
    memset(&g_sim, 0, sizeof(g_sim));
    g_sim.temp_x100 = 450;
    g_sim.temp_valid = true;
    g_sim.led = LED_OFF;
    snprintf(g_sim.display, sizeof(g_sim.display), "%8s", "");
    LOG_INFO("SIM HAL initialized: temp=4.50C door=closed");
    return 0;
}

static int sim_read_temperature(int *x100)
{
    int rc = 0;
    sim_lock();
    if (!g_sim.temp_valid) {
        rc = -1;
    } else if (x100) {
        *x100 = g_sim.temp_x100;
    }
    sim_unlock();
    return rc;
}

static int sim_read_door(bool *open)
{
    sim_lock();
    if (open) {
        *open = g_sim.door_open;
    }
    sim_unlock();
    return 0;
}

static void sim_set_fan(bool on)
{
    sim_lock();
    if (g_sim.fan_on != on) {
        g_sim.fan_on = on;
        g_sim.fan_edges++;
        sim_unlock();
        LOG_INFO("HAL fan -> %s", on ? "ON" : "OFF");
        return;
    }
    sim_unlock();
}

static void sim_set_buzzer(bool on)
{
    sim_lock();
    if (g_sim.buzzer_on != on) {
        g_sim.buzzer_on = on;
        g_sim.buzzer_edges++;
        sim_unlock();
        LOG_INFO("HAL buzzer -> %s", on ? "ON" : "OFF");
        return;
    }
    sim_unlock();
}

static void sim_set_led(led_color_t color)
{
    sim_lock();
    g_sim.led = color;
    sim_unlock();
}

static void sim_display(const char *digits)
{
    sim_lock();
    snprintf(g_sim.display, sizeof(g_sim.display), "%.8s", digits ? digits : "        ");
    sim_unlock();
}

static int sim_poll_key(void)
{
    int key = -1;
    sim_lock();
    if (g_sim.key_count > 0) {
        key = g_sim.key_queue[g_sim.key_head];
        g_sim.key_head = (g_sim.key_head + 1) % 32;
        g_sim.key_count--;
    }
    sim_unlock();
    return key;
}

static void sim_shutdown(void)
{
    sim_lock();
    g_sim.fan_on = false;
    g_sim.buzzer_on = false;
    g_sim.led = LED_OFF;
    sim_unlock();
    LOG_INFO("SIM HAL shutdown");
}

static const hal_ops_t g_sim_ops = {
    "sim",
    sim_init,
    sim_read_temperature,
    sim_read_door,
    sim_set_fan,
    sim_set_buzzer,
    sim_set_led,
    sim_display,
    sim_poll_key,
    sim_shutdown
};

const hal_ops_t *hal_sim_ops(void)
{
    return &g_sim_ops;
}

void hal_sim_init(void)
{
    sim_init();
}

void hal_sim_set_temp(int x100)
{
    sim_lock();
    g_sim.temp_x100 = x100;
    g_sim.temp_valid = true;
    sim_unlock();
}

void hal_sim_set_temp_valid(bool valid)
{
    sim_lock();
    g_sim.temp_valid = valid;
    sim_unlock();
}

void hal_sim_set_door(bool open)
{
    sim_lock();
    g_sim.door_open = open;
    sim_unlock();
}

void hal_sim_inject_key(int key)
{
    sim_lock();
    if (key >= 0 && key <= 9 && g_sim.key_count < 32) {
        g_sim.key_queue[g_sim.key_tail] = key;
        g_sim.key_tail = (g_sim.key_tail + 1) % 32;
        g_sim.key_count++;
    }
    sim_unlock();
}

void hal_sim_get_state(hal_sim_state_t *out)
{
    if (!out) {
        return;
    }
    sim_lock();
    *out = g_sim;
    sim_unlock();
}
