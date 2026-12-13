// SPDX-License-Identifier: MPL-2.0
/* One-slot mailbox: the protocol permits exactly one outstanding token. */
#include <pthread.h>
#include <assert.h>

typedef struct { int unused; } message;
typedef struct { message msg; int rc; } death_notice;
typedef struct {
    pthread_mutex_t lock;
    pthread_cond_t available;
    message *pending;
} port;

static port *new_port(void)
{
    port *p = calloc(1, sizeof(*p));
    if (!p) return NULL;
    if (pthread_mutex_init(&p->lock, NULL)) { free(p); return NULL; }
    if (pthread_cond_init(&p->available, NULL)) {
        pthread_mutex_destroy(&p->lock);
        free(p);
        return NULL;
    }
    return p;
}

static void free_port(port *p)
{
    pthread_cond_destroy(&p->available);
    pthread_mutex_destroy(&p->lock);
    free(p);
}

static void send_token(port *p, message *m)
{
    pthread_mutex_lock(&p->lock);
    assert(!p->pending);
    p->pending = m;
    pthread_cond_signal(&p->available);
    pthread_mutex_unlock(&p->lock);
}

static message *receive(port *p)
{
    pthread_mutex_lock(&p->lock);
    while (!p->pending) pthread_cond_wait(&p->available, &p->lock);
    message *m = p->pending;
    p->pending = NULL;
    pthread_mutex_unlock(&p->lock);
    return m;
}

static int break_requested(void)
{
    static unsigned polls;
    const char *limit = getenv("AMB_BREAK_AFTER");
    return getenv("AMB_BREAK") != NULL || (limit && polls++ >= strtoul(limit, NULL, 10));
}
