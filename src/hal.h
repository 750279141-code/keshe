#ifndef GEO_HAL_H
#define GEO_HAL_H

#include <stdbool.h>
#include <stddef.h>

typedef enum {
    LED_OFF = 0,
    LED_RED,
    LED_GREEN,
    LED_BLUE
} led_color_t;

typedef struct {
    const char *name;
    int (*init)(void);
    int (*read_temperature)(int *x100);
    int (*read_door)(bool *open);
    void (*set_fan)(bool on);
    void (*set_buzzer)(bool on);
    void (*set_led)(led_color_t color);
    void (*display)(const char *digits);
    int (*poll_key)(void); /* returns 0..9 or -1 */
    void (*shutdown)(void);
} hal_ops_t;

/* Dispatch layer. mode: "sim" or "linux". */
int hal_init(const char *mode);
void hal_shutdown(void);
const char *hal_backend_name(void);

int hal_read_temperature(int *x100);
int hal_read_door(bool *open);
void hal_set_fan(bool on);
void hal_set_buzzer(bool on);
void hal_set_led(led_color_t color);
void hal_display(const char *digits);
int hal_poll_key(void);

/* ---------- simulation backend (always linked) ---------- */
typedef struct {
    int temp_x100;
    bool temp_valid;
    bool door_open;
    bool fan_on;
    bool buzzer_on;
    led_color_t led;
    char display[9];
    int key_queue[32];
    int key_head;
    int key_tail;
    int key_count;
    int fan_edges;
    int buzzer_edges;
} hal_sim_state_t;

void hal_sim_init(void);
void hal_sim_set_temp(int x100);
void hal_sim_set_temp_valid(bool valid);
void hal_sim_set_door(bool open);
void hal_sim_inject_key(int key);
void hal_sim_get_state(hal_sim_state_t *out);

/* ---------- Linux hardware backend (empty on Windows builds) ---------- */
extern const hal_ops_t hal_linux_ops;

#endif /* GEO_HAL_H */
