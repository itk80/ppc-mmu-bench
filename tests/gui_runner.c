// SPDX-License-Identifier: MPL-2.0
#include "../guest/amigaos4/gui_runner.h"
#include <assert.h>
#include <time.h>

static struct event saved[16];
static unsigned retained, summaries, retries, probes;
static uint32_t cancel;
static int collect(void *ctx, enum event_kind kind, const struct event *e)
{
    (void)ctx;
    if (kind == TRIAL_RESULT) { assert(retained < sizeof saved / sizeof *saved); saved[retained++] = *e; }
    if (kind == CASE_SUMMARY) { assert(e->valid); summaries++; }
    if (kind == RETRY_CASE) { retained = 0; retries++; }
    if (kind == CALIBRATING) probes++;
    return 1;
}

static unsigned scripted_index;
static int scripted_trial(struct event *e)
{
    /* First probe is short; a later measured trial also forces a case restart. */
    static const unsigned microseconds[] = {100000, 610000, 620000, 490000, 710000, 550000, 650000};
    assert(scripted_index < sizeof microseconds / sizeof *microseconds);
    e->pair.count = 1;
    e->pair.samples[0] = (struct sample){microseconds[scripted_index++],1024,1,"PASS"};
    e->pair.variants[0] = "default";
    return 0;
}
static pthread_t stopper;
static void *request_stop(void *arg)
{
    (void)arg;
    struct timespec delay = {0, 10000000};
    nanosleep(&delay,NULL);
    __atomic_store_n(&cancel,1,__ATOMIC_RELEASE);
    return NULL;
}
static int during_run(void *ctx, enum event_kind kind, const struct event *e)
{
    if (kind == BEGIN_CASE) assert(pthread_create(&stopper,NULL,request_stop,NULL) == 0);
    return collect(ctx,kind,e);
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    assert(same(unit(7),"ns/access") && same(unit(10),"ns/pair") && same(unit(12),"ns/call")
           && same(unit(11),"MiB/s"));
    output = fopen(argv[1],"wb");
    assert(output);
    hz = 1000000;
    for (unsigned id = 1; id <= 12; ++id) {
        struct settings w = {id,4096,id == 8 ? 1u : 2u,UINT32_MAX,3};
        retained = summaries = 0;
        assert(execute_plan(SELECTION,w,&cancel,collect,NULL) == FINISHED);
        assert(retained == 3 && summaries == 1);
        for (unsigned i = 0; i < retained; ++i) {
            assert(saved[i].trial == i+1 && saved[i].done == i+1);
            assert(save_pair(saved+i));
        }
    }
    assert(fclose(output) == 0);
    uint32_t seed = 0;
    assert(decimal("4294967295",&seed) && seed == UINT32_MAX && !decimal("4294967296",&seed));
    assert(!valid_settings(&(struct settings){8,4096,2,41,1}));
    assert(!valid_settings(&(struct settings){12,65*4096,1,41,1}));
    assert(!valid_settings(&(struct settings){10,8192,1,41,1}));
    assert(calibrate(10,100000000) == 70 && calibrate(1,1) == 32);
    assert(calibrate(99999999,1) == 100000000 && !calibrate(100000000,1));
    struct settings w = {1,4096,10,41,2};
    struct event e = {.settings=w,.total=2};
    double v[4];
    retained = summaries = 0;
    assert(run_case(&e,1,v,collect,NULL,scripted_trial) == FINISHED);
    assert(retries == 1 && probes == 3 && summaries == 1 && retained == 2);
    assert(saved[0].settings.iterations == 100 && saved[1].done == 2);
    double unordered[] = {2,7,9,0,1,8,6,3,5,4};
    struct distribution stats = summarise_values(unordered,10);
    assert(stats.median == 4.5 && stats.iqr == 4.5 && stats.minimum == 0 && stats.maximum == 9);
    stats = summarise_values(unordered,1);
    assert(stats.iqr == 0 && stats.minimum == stats.median);
    struct g07_reference ref = {0};
    struct settings boundary = {7,16*MIB,1,41,3};
    assert(compare_g07(&ref,&boundary,190) == 0);
    boundary.bytes *= 2;
    assert(compare_g07(&ref,&boundary,1900) == 10);
    boundary.seed++;
    assert(compare_g07(&ref,&boundary,1900) == 0);
    const unsigned long_runs[] = {1, 10, 12};
    for (unsigned i = 0; i < sizeof long_runs / sizeof *long_runs; ++i) {
        retained = summaries = cancel = 0;
        w.id = long_runs[i];
        w.iterations = 100000000;
        assert(execute_plan(SELECTION,w,&cancel,during_run,NULL) == STOPPED);
        assert(pthread_join(stopper,NULL) == 0 && !retained && !summaries && !cancel_flag);
    }
    cancel = 0;
    assert(execute_plan(QUICK,w,&cancel,collect,NULL) == FINISHED);
    assert(retained == 9 && summaries == 3 && saved[8].done == saved[8].total);
    for (unsigned i = 0; i < sizeof full_plan / sizeof *full_plan; ++i)
        printf("%u %u %u %u %u\n",full_plan[i].id,full_plan[i].bytes,full_plan[i].iterations,
               full_plan[i].seed,full_plan[i].trials);
    assert(sizeof quick_plan / sizeof *quick_plan == 3 && quick_plan[1].bytes == 16*MIB &&
           quick_plan[2].bytes == 32*MIB && quick_plan[0].trials == 3);
    return 0;
}
