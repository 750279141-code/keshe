#ifndef GEO_NET_H
#define GEO_NET_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* mode: "server" or "client". host is only used by client. */
int net_init(const char *mode, const char *host, int port);
void net_shutdown(void);

/* Try to establish a connection. Returns 1 when connected, 0 when not yet. */
int net_open_connection(void);
bool net_connected(void);
void net_disconnect(void);

/* Send one complete 7E...7E frame. Returns 0 on success, -1 on error. */
int net_send_frame(const uint8_t *frame, size_t len);

/* Return the next complete frame: 1 frame, 0 none, -1 connection closed. */
int net_recv_frame(uint8_t *out, size_t cap, size_t *out_len);

const char *net_peer(void);
const char *net_last_error(void);

#endif /* GEO_NET_H */
