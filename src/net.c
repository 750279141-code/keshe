#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#else
#include <sys/socket.h>
#include <sys/select.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <arpa/inet.h>
#include <netdb.h>
#include <unistd.h>
#include <fcntl.h>
#endif

#include "net.h"
#include "protocol.h"
#include "common.h"
#include "os.h"

#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>

#ifdef _WIN32
typedef SOCKET net_sock_t;
typedef int net_socklen_t;
#define NET_INVALID INVALID_SOCKET
#define NET_CLOSE(s) closesocket(s)
#define NET_SHUTDOWN(s) shutdown((s), SD_BOTH)
#else
typedef int net_sock_t;
typedef socklen_t net_socklen_t;
#define NET_INVALID (-1)
#define NET_CLOSE(s) close(s)
#define NET_SHUTDOWN(s) shutdown((s), SHUT_RDWR)
#endif

#define NET_RX_BUF_SIZE (GEO_MAX_FRAME * 3)

static os_mutex_t g_lock;
static int g_lock_ready = 0;
static char g_mode[16];
static char g_host[128];
static int g_port;
static char g_peer[64];
static char g_last_error[160];
static int g_is_server;
static net_sock_t g_listen = NET_INVALID;
static net_sock_t g_conn = NET_INVALID;
static uint8_t g_rx[NET_RX_BUF_SIZE];
static size_t g_rx_len;
static int g_started = 0;

static void set_error(const char *msg)
{
    snprintf(g_last_error, sizeof(g_last_error), "%s", msg ? msg : "");
}

static int sock_would_block(void)
{
#ifdef _WIN32
    int e = WSAGetLastError();
    return e == WSAEWOULDBLOCK || e == WSAEINPROGRESS || e == WSAEINTR;
#else
    return errno == EAGAIN || errno == EWOULDBLOCK || errno == EINPROGRESS ||
           errno == EINTR;
#endif
}

static int set_nonblocking(net_sock_t s)
{
#ifdef _WIN32
    u_long one = 1;
    return ioctlsocket(s, FIONBIO, &one) == 0 ? 0 : -1;
#else
    int flags = fcntl(s, F_GETFL, 0);
    if (flags < 0) {
        return -1;
    }
    return fcntl(s, F_SETFL, flags | O_NONBLOCK) == 0 ? 0 : -1;
#endif
}

static void close_locked(void)
{
    if (g_conn != NET_INVALID) {
        NET_SHUTDOWN(g_conn);
        NET_CLOSE(g_conn);
    }
    g_conn = NET_INVALID;
    g_peer[0] = '\0';
    g_rx_len = 0;
}

static void fill_peer(net_sock_t s)
{
    struct sockaddr_in addr;
    net_socklen_t len = (net_socklen_t)sizeof(addr);
    char ip[64];

    g_peer[0] = '\0';
    if (getpeername(s, (struct sockaddr *)&addr, &len) != 0) {
        return;
    }
    ip[0] = '\0';
#ifdef _WIN32
    if (!inet_ntop(AF_INET, &addr.sin_addr, ip, sizeof(ip))) {
        return;
    }
#else
    if (!inet_ntop(AF_INET, &addr.sin_addr, ip, sizeof(ip))) {
        return;
    }
#endif
    snprintf(g_peer, sizeof(g_peer), "%s:%u", ip, (unsigned)ntohs(addr.sin_port));
}

static int wait_writable(net_sock_t s, int timeout_ms)
{
    fd_set wfds;
    struct timeval tv;
    int rc;

    FD_ZERO(&wfds);
    FD_SET(s, &wfds);
    tv.tv_sec = timeout_ms / 1000;
    tv.tv_usec = (timeout_ms % 1000) * 1000;
#ifdef _WIN32
    rc = select(0, NULL, &wfds, NULL, &tv);
#else
    rc = select((int)s + 1, NULL, &wfds, NULL, &tv);
#endif
    if (rc <= 0) {
        return rc;
    }
    return FD_ISSET(s, &wfds) ? 1 : 0;
}

static int connect_socket(net_sock_t s, const struct sockaddr *addr,
                          net_socklen_t addr_len)
{
    int rc;
    int err = 0;
    net_socklen_t errlen = (net_socklen_t)sizeof(err);

    rc = connect(s, addr, addr_len);
    if (rc == 0) {
        return 0;
    }
    if (!sock_would_block()) {
        return -1;
    }
    rc = wait_writable(s, 1000);
    if (rc <= 0) {
        return -1;
    }
    if (getsockopt(s, SOL_SOCKET, SO_ERROR, (char *)&err, &errlen) != 0) {
        return -1;
    }
    if (err != 0) {
        return -1;
    }
    return 0;
}

static void set_nodelay(net_sock_t s)
{
    int one = 1;
    setsockopt(s, IPPROTO_TCP, TCP_NODELAY, (const char *)&one, sizeof(one));
}

int net_init(const char *mode, const char *host, int port)
{
    if (!g_lock_ready) {
        os_mutex_init(&g_lock);
        g_lock_ready = 1;
    }
    os_mutex_lock(&g_lock);
    g_is_server = (mode && strcmp(mode, "server") == 0);
    snprintf(g_mode, sizeof(g_mode), "%s", mode ? mode : "server");
    snprintf(g_host, sizeof(g_host), "%s", host ? host : "");
    g_port = port;
    g_peer[0] = '\0';
    g_last_error[0] = '\0';
    g_rx_len = 0;
    g_conn = NET_INVALID;
    g_listen = NET_INVALID;
    g_started = 0;
    os_mutex_unlock(&g_lock);

#ifdef _WIN32
    {
        WSADATA wsa;
        if (WSAStartup(MAKEWORD(2, 2), &wsa) != 0) {
            set_error("WSAStartup failed");
            return -1;
        }
    }
#endif

#ifndef _WIN32
    signal(SIGPIPE, SIG_IGN);
#endif

    if (g_is_server) {
        struct sockaddr_in addr;
        net_sock_t s;
        int one = 1;

        s = socket(AF_INET, SOCK_STREAM, 0);
        if (s == NET_INVALID) {
            set_error("socket() failed");
            return -1;
        }
        setsockopt(s, SOL_SOCKET, SO_REUSEADDR, (const char *)&one, sizeof(one));
        memset(&addr, 0, sizeof(addr));
        addr.sin_family = AF_INET;
        addr.sin_addr.s_addr = htonl(INADDR_ANY);
        addr.sin_port = htons((unsigned short)g_port);
        if (bind(s, (struct sockaddr *)&addr, sizeof(addr)) != 0) {
            set_error("bind() failed (port in use?)");
            NET_CLOSE(s);
            return -1;
        }
        if (listen(s, 2) != 0) {
            set_error("listen() failed");
            NET_CLOSE(s);
            return -1;
        }
        if (set_nonblocking(s) != 0) {
            set_error("cannot set listening socket nonblocking");
            NET_CLOSE(s);
            return -1;
        }
        os_mutex_lock(&g_lock);
        g_listen = s;
        os_mutex_unlock(&g_lock);
        LOG_INFO("NET listening on TCP port %d", g_port);
    } else {
        LOG_INFO("NET client target %s:%d", g_host[0] ? g_host : "(none)", g_port);
    }

    os_mutex_lock(&g_lock);
    g_started = 1;
    os_mutex_unlock(&g_lock);
    return 0;
}

void net_shutdown(void)
{
    if (!g_lock_ready) {
        return;
    }
    os_mutex_lock(&g_lock);
    close_locked();
    if (g_listen != NET_INVALID) {
        NET_CLOSE(g_listen);
        g_listen = NET_INVALID;
    }
    g_started = 0;
    os_mutex_unlock(&g_lock);
#ifdef _WIN32
    WSACleanup();
#endif
    LOG_INFO("NET shutdown");
}

int net_open_connection(void)
{
    int rc = 0;

    if (!g_lock_ready) {
        return 0;
    }
    os_mutex_lock(&g_lock);
    if (!g_started) {
        os_mutex_unlock(&g_lock);
        return 0;
    }
    if (g_conn != NET_INVALID) {
        os_mutex_unlock(&g_lock);
        return 1;
    }
    if (g_is_server) {
        net_sock_t s;
        s = accept(g_listen, NULL, NULL);
        if (s != NET_INVALID) {
            set_nodelay(s);
            set_nonblocking(s);
            g_conn = s;
            g_rx_len = 0;
            fill_peer(s);
            rc = 1;
            LOG_INFO("NET accepted peer %s", g_peer);
        } else if (!sock_would_block()) {
            set_error("accept() failed");
        }
        os_mutex_unlock(&g_lock);
        return rc;
    } else {
        struct addrinfo hints;
        struct addrinfo *res = NULL;
        struct addrinfo *it;
        char port_s[16];
        net_sock_t s;

        snprintf(port_s, sizeof(port_s), "%d", g_port);
        memset(&hints, 0, sizeof(hints));
        hints.ai_family = AF_INET;
        hints.ai_socktype = SOCK_STREAM;
        if (!g_host[0]) {
            set_error("no host configured");
            os_mutex_unlock(&g_lock);
            return 0;
        }
        if (getaddrinfo(g_host, port_s, &hints, &res) != 0) {
            set_error("getaddrinfo() failed");
            os_mutex_unlock(&g_lock);
            return 0;
        }
        for (it = res; it != NULL; it = it->ai_next) {
            s = socket(it->ai_family, it->ai_socktype, it->ai_protocol);
            if (s == NET_INVALID) {
                continue;
            }
            if (set_nonblocking(s) != 0) {
                NET_CLOSE(s);
                continue;
            }
            if (connect_socket(s, it->ai_addr, (net_socklen_t)it->ai_addrlen) == 0) {
                set_nodelay(s);
                g_conn = s;
                g_rx_len = 0;
                fill_peer(s);
                rc = 1;
                LOG_INFO("NET connected to %s", g_peer);
                break;
            }
            NET_CLOSE(s);
        }
        freeaddrinfo(res);
        if (!rc) {
            set_error("connect failed");
        }
        os_mutex_unlock(&g_lock);
        return rc;
    }
}

bool net_connected(void)
{
    bool ok;
    if (!g_lock_ready) {
        return false;
    }
    os_mutex_lock(&g_lock);
    ok = g_conn != NET_INVALID;
    os_mutex_unlock(&g_lock);
    return ok;
}

void net_disconnect(void)
{
    if (!g_lock_ready) {
        return;
    }
    os_mutex_lock(&g_lock);
    if (g_conn != NET_INVALID) {
        LOG_WARN("NET peer disconnected");
        close_locked();
    }
    os_mutex_unlock(&g_lock);
}

int net_send_frame(const uint8_t *frame, size_t len)
{
    size_t sent = 0;
    int flags = 0;

    if (!frame || len == 0 || len > GEO_MAX_FRAME) {
        return -1;
    }
    if (!g_lock_ready) {
        return -1;
    }
    os_mutex_lock(&g_lock);
    if (g_conn == NET_INVALID) {
        set_error("not connected");
        os_mutex_unlock(&g_lock);
        return -1;
    }
#ifdef MSG_NOSIGNAL
    flags |= MSG_NOSIGNAL;
#endif
    while (sent < len) {
        int n;
#ifdef _WIN32
        n = send(g_conn, (const char *)(frame + sent), (int)(len - sent), flags);
#else
        n = (int)send(g_conn, frame + sent, len - sent, flags);
#endif
        if (n > 0) {
            sent += (size_t)n;
            continue;
        }
        if (n < 0 && sock_would_block()) {
            if (wait_writable(g_conn, 500) > 0) {
                continue;
            }
        }
        set_error("send failed");
        close_locked();
        os_mutex_unlock(&g_lock);
        return -1;
    }
    os_mutex_unlock(&g_lock);
    return 0;
}

int net_recv_frame(uint8_t *out, size_t cap, size_t *out_len)
{
    uint8_t tmp[1024];
    int n = 0;
    size_t i;

    if (!out || !out_len || !g_lock_ready) {
        return -1;
    }
    os_mutex_lock(&g_lock);
    if (g_conn == NET_INVALID) {
        set_error("not connected");
        os_mutex_unlock(&g_lock);
        return 0;
    }

#ifdef _WIN32
    n = recv(g_conn, (char *)tmp, (int)sizeof(tmp), 0);
#else
    n = (int)recv(g_conn, tmp, sizeof(tmp), 0);
#endif
    if (n == 0) {
        set_error("peer closed connection");
        close_locked();
        os_mutex_unlock(&g_lock);
        return -1;
    }
    if (n < 0 && !sock_would_block()) {
        set_error("recv failed");
        close_locked();
        os_mutex_unlock(&g_lock);
        return -1;
    }
    if (n > 0) {
        if (g_rx_len + (size_t)n > sizeof(g_rx)) {
            g_rx_len = 0;
        }
        if ((size_t)n <= sizeof(g_rx) - g_rx_len) {
            memcpy(g_rx + g_rx_len, tmp, (size_t)n);
            g_rx_len += (size_t)n;
        }
    }

    for (;;) {
        uint8_t *start;
        uint8_t *end;
        size_t flen;
        size_t offset;

        start = (uint8_t *)memchr(g_rx, GEO_FRAME_FLAG, g_rx_len);
        if (!start) {
            g_rx_len = 0;
            break;
        }
        offset = (size_t)(start - g_rx);
        if (offset > 0) {
            memmove(g_rx, g_rx + offset, g_rx_len - offset);
            g_rx_len -= offset;
        }
        end = (uint8_t *)memchr(g_rx + 1, GEO_FRAME_FLAG, g_rx_len - 1);
        if (!end) {
            break;
        }
        flen = (size_t)(end - g_rx) + 1;
        if (flen < GEO_MIN_FRAME || flen > GEO_MAX_FRAME) {
            memmove(g_rx, g_rx + 1, g_rx_len - 1);
            g_rx_len--;
            continue;
        }
        if (cap < flen) {
            set_error("output frame buffer too small");
            os_mutex_unlock(&g_lock);
            return 0;
        }
        for (i = 0; i < flen; i++) {
            out[i] = g_rx[i];
        }
        *out_len = flen;
        memmove(g_rx, g_rx + flen, g_rx_len - flen);
        g_rx_len -= flen;
        os_mutex_unlock(&g_lock);
        return 1;
    }

    os_mutex_unlock(&g_lock);
    return 0;
}

const char *net_peer(void)
{
    return g_peer;
}

const char *net_last_error(void)
{
    return g_last_error;
}
