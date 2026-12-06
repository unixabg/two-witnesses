/* SPDX-FileCopyrightText: 2026 Richard Nelson
 * SPDX-License-Identifier: Apache-2.0 */
/*
 * tw_mod_mic.c - the microphone module (docs/MODULES.md, module 2; modules/mic/README.md).
 *
 * An I2S MEMS microphone (ICS-43434, INMP441: 24 bits in a 32-bit slot, left with its SEL/LR pin
 * to GND, right with it to 3V3) on the menu's pins. A task of its own reads it at 16 kHz in blocks
 * of 100 ms; each block's level feeds the room's usual level (down fast, up slowly) and counts as
 * a sudden sound when it is TW_MIC_EVENT_DB above it. Once a second the work task sends what that
 * second gave as a module record (subtype TW_MIC_SUB_LEVEL), 9 bytes:
 *
 *   0     flags: TW_MIC_F_RIGHT (the slot read), TW_MIC_F_SILENT (no signal that second: wiring,
 *         power), TW_MIC_F_EVENT (a sudden sound), TW_MIC_F_CLIP (at full scale)
 *   1-2   level, dBFS x10 (int16, low byte first): the second's rms
 *   3-4   peak, dBFS x10
 *   5-6   the usual level, dBFS x10
 *   7     blocks that second over the usual level by TW_MIC_EVENT_DB (0..10)
 *   8     blocks that second (10; fewer: the task fell behind)
 *
 * Sound itself is never kept or sent: only these numbers. Off on every board until turned on for
 * that board (key 9: module 2, own key 1, then on and slot; kept in flash), so one image serves a
 * group where only some boards have a microphone.
 */
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "driver/gpio.h"
#include "driver/i2s_std.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs.h"

#include "tw_module.h"

#define TW_MIC_ID           2
#define TW_MIC_KEY_STATE    1           /* its own key: on (0/1), slot (0 left, 1 right) */
#define TW_MIC_SUB_LEVEL    1
#define TW_MIC_F_RIGHT      0x01
#define TW_MIC_F_SILENT     0x02
#define TW_MIC_F_EVENT      0x04
#define TW_MIC_F_CLIP       0x08
#define TW_MIC_RATE         16000
#define TW_MIC_BLOCK        (TW_MIC_RATE / 10)      /* 100 ms */
#define TW_MIC_EVENT_DB     15.0
#define TW_MIC_DOWN_DB      0.5         /* the usual level, each block: down this much at most */
#define TW_MIC_UP_DB        0.02        /*   up this much at most (1.2 dB a minute) */
#define TW_MIC_FLOOR_DB     (-120.0)

static const char *TAG = "tw_node";

/* the settings: written by the work task, read by the microphone's task */
static volatile uint8_t s_on, s_right;
/* what the microphone's task gives each second (under s_lock) */
typedef struct {
    uint32_t sec;                       /* counts up each second it closes */
    double   energy;                    /* the second's mean square, of full scale */
    double   peak;                      /* the second's largest sample, of full scale */
    float    usual_db;
    uint8_t  events, blocks, silent, right;
} mic_sec_t;
static mic_sec_t s_sec;
static portMUX_TYPE s_lock = portMUX_INITIALIZER_UNLOCKED;
static uint32_t s_sent_sec;

static double db_of(double x)
{
    return x > 1e-12 ? 10.0 * log10(x) : TW_MIC_FLOOR_DB;      /* x: a power ratio */
}

static int16_t x10(double db)
{
    if (db < -3000.0 / 10.0) {
        db = -300.0;
    }
    return (int16_t)lrint(db * 10.0);
}

static i2s_chan_handle_t mic_open(int right)
{
    i2s_chan_handle_t rx = NULL;
    i2s_chan_config_t cc = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    if (i2s_new_channel(&cc, NULL, &rx) != ESP_OK) {
        return NULL;
    }
    i2s_std_config_t sc = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(TW_MIC_RATE),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_STEREO),
        .gpio_cfg = {.mclk = I2S_GPIO_UNUSED, .bclk = CONFIG_TW_MOD_MIC_BCLK, .ws = CONFIG_TW_MOD_MIC_WS,
                     .dout = I2S_GPIO_UNUSED, .din = CONFIG_TW_MOD_MIC_DATA, .invert_flags = {0}},
    };
    if (i2s_channel_init_std_mode(rx, &sc) != ESP_OK || i2s_channel_enable(rx) != ESP_OK) {
        i2s_del_channel(rx);
        return NULL;
    }
    gpio_pulldown_en(CONFIG_TW_MOD_MIC_DATA);  /* nothing on the data pin reads silent, not noise */
    ESP_LOGW(TAG, "microphone on: BCLK %d, WS %d, data %d, %s slot", CONFIG_TW_MOD_MIC_BCLK,
             CONFIG_TW_MOD_MIC_WS, CONFIG_TW_MOD_MIC_DATA, right ? "right" : "left");
    return rx;
}

static void mic_task(void *arg)
{
    (void)arg;
    static int32_t buf[2 * 320];        /* 20 ms of left/right pairs */
    i2s_chan_handle_t rx = NULL;
    int open_right = 0, skip = 0;
    double b_sum = 0, b_sum2 = 0, s_energy = 0, s_peak = 0;
    uint32_t b_n = 0, b_zero = 0, sec_no = 0;
    uint8_t events = 0, blocks = 0, silent_blocks = 0;
    float usual = NAN;
    int32_t b_peak = 0;
    for (;;) {
        if (!s_on || (rx && open_right != s_right)) {   /* off, or the other slot: close it */
            if (rx) {
                i2s_channel_disable(rx);
                i2s_del_channel(rx);
                rx = NULL;
                ESP_LOGW(TAG, "microphone off");
            }
            if (!s_on) {
                vTaskDelay(pdMS_TO_TICKS(200));
                continue;
            }
        }
        if (!rx) {
            open_right = s_right;
            rx = mic_open(open_right);
            if (!rx) {
                ESP_LOGE(TAG, "microphone: could not start I2S on its pins");
                vTaskDelay(pdMS_TO_TICKS(5000));
                continue;
            }
            b_sum = b_sum2 = s_energy = s_peak = 0;
            b_n = b_zero = 0;
            b_peak = 0;
            events = blocks = silent_blocks = 0;
            skip = 10;                  /* the first 200 ms after starting are not the room */
        }
        size_t got = 0;
        if (i2s_channel_read(rx, buf, sizeof(buf), &got, pdMS_TO_TICKS(500)) != ESP_OK || !got) {
            continue;
        }
        if (skip > 0) {
            skip--;
            continue;
        }
        for (size_t i = open_right; i < got / 4; i += 2) {
            int32_t raw = buf[i];
            int32_t v = raw >> 8;       /* the microphone's 24 bits */
            b_zero += raw == 0;
            b_sum += v;
            b_sum2 += (double)v * v;
            int32_t m = v < 0 ? -v : v;
            if (m > b_peak) {
                b_peak = m;
            }
            if (++b_n < TW_MIC_BLOCK) {
                continue;
            }
            /* a block of 100 ms: its level, the usual level, a sudden sound? */
            const double fs2 = 8388608.0 * 8388608.0;
            double mean = b_sum / b_n, ms = b_sum2 / b_n - mean * mean;
            double e = ms > 0 ? ms / fs2 : 0;
            int silent = b_zero == b_n;
            double bdb = db_of(e);
            if (!silent) {
                if (isnan(usual)) {
                    usual = (float)bdb;
                } else if (bdb < usual) {
                    usual -= (float)fmin(usual - bdb, TW_MIC_DOWN_DB);
                } else {
                    usual += (float)fmin(bdb - usual, TW_MIC_UP_DB);
                }
                if (bdb > usual + TW_MIC_EVENT_DB) {
                    events++;
                }
            }
            silent_blocks += silent;
            s_energy += e;
            double pk = (double)b_peak / 8388608.0;
            if (pk > s_peak) {
                s_peak = pk;
            }
            blocks++;
            b_sum = b_sum2 = 0;
            b_n = b_zero = 0;
            b_peak = 0;
            if (blocks >= 10) {         /* a second: hand it over */
                portENTER_CRITICAL(&s_lock);
                s_sec.sec = ++sec_no;
                s_sec.energy = s_energy / blocks;
                s_sec.peak = s_peak;
                s_sec.usual_db = isnan(usual) ? (float)TW_MIC_FLOOR_DB : usual;
                s_sec.events = events;
                s_sec.blocks = blocks;
                s_sec.silent = silent_blocks == blocks;
                s_sec.right = (uint8_t)open_right;
                portEXIT_CRITICAL(&s_lock);
                s_energy = s_peak = 0;
                events = blocks = silent_blocks = 0;
            }
        }
    }
}

static void mic_save(void)
{
    nvs_handle_t h;
    if (nvs_open("tw", NVS_READWRITE, &h) == ESP_OK) {
        nvs_set_u8(h, "mic_on", s_on);
        nvs_set_u8(h, "mic_sl", s_right);
        nvs_commit(h);
        nvs_close(h);
    }
}

static void mic_init(tw_node_t *n)
{
    (void)n;
    uint8_t on = 0, sl = 0;
    nvs_handle_t h;
    if (nvs_open("tw", NVS_READONLY, &h) == ESP_OK) {
        nvs_get_u8(h, "mic_on", &on);
        nvs_get_u8(h, "mic_sl", &sl);
        nvs_close(h);
    }
    s_on = on ? 1 : 0;
    s_right = sl ? 1 : 0;
    /* its own task, low priority: the radio's and the work task's time comes first */
    xTaskCreate(mic_task, "tw_mic", 4096, NULL, 2, NULL);
}

static void mic_keys_changed(tw_node_t *n, uint32_t ch)
{
    if (!(ch & (1u << TW_K_MODULE))) {
        return;
    }
    const uint8_t *v = n->set_val[TW_K_MODULE];
    if (n->set_len[TW_K_MODULE] < 4 || v[0] != TW_MIC_ID || v[1] != TW_MIC_KEY_STATE) {
        return;                         /* another module's */
    }
    s_on = v[2] ? 1 : 0;
    s_right = v[3] ? 1 : 0;
    mic_save();
    ESP_LOGW(TAG, "microphone %s (%s slot)", s_on ? "on" : "off", s_right ? "right" : "left");
}

/* "TWSET mic O S": on (0/1), slot (0 left, 1 right), for this board; with " board N gen G", given
   to board N (0: all) by record, as detect. The computer sends both, the board's whole state */
static int mic_command(tw_node_t *n, char *cmd, char *msg, int max, int *after)
{
    if (strncmp(cmd, "TWSET mic ", 10)) {
        return 0;
    }
    char *bd = strstr(cmd, " board ");
    int target = -1, gen = -1, on = -1, sl = -1, k;
    if (bd) {
        if (sscanf(bd, " board %d gen %d", &target, &gen) != 2 || target < 0 ||
            target > TW_MAX_NODES || gen < 1 || gen > 255) {
            target = -2;
        }
        *bd = 0;
    }
    if (sscanf(cmd, "TWSET mic %d %d", &on, &sl) != 2 || on < 0 || on > 1 || sl < 0 || sl > 1 || target == -2) {
        k = snprintf(msg, (size_t)max, "TWERR mic ON SLOT (on 0/1, slot 0 left / 1 right) [board N gen G]\n");
        return k > 0 && k < max ? k : 0;
    }
    uint8_t val[4] = {TW_MIC_ID, TW_MIC_KEY_STATE, (uint8_t)on, (uint8_t)sl};
    if (target == -1) {
        tw_setting_local(n, TW_K_MODULE, val, 4);
        k = snprintf(msg, (size_t)max, "TWOK mic %s, %s slot\n", on ? "on" : "off", sl ? "right" : "left");
    } else {
        tw_setting_give(n, (uint8_t)target, TW_K_MODULE, val, 4, (uint8_t)gen);
        char who[12];
        snprintf(who, sizeof(who), target ? "board %d" : "all boards", target);
        k = snprintf(msg, (size_t)max, "TWOK mic %s %s slot given to %s, generation %d\n", on ? "on" : "off",
                     sl ? "right" : "left", who, gen);
    }
    *after = 1;
    return k > 0 && k < max ? k : 0;
}

static const tw_rec_t *mic_tick(tw_node_t *n, uint32_t now)
{
    if (!s_on) {
        return NULL;
    }
    mic_sec_t c;
    portENTER_CRITICAL(&s_lock);
    c = s_sec;
    portEXIT_CRITICAL(&s_lock);
    if (c.sec == s_sent_sec) {
        return NULL;                    /* nothing new (starting, or the task fell behind) */
    }
    s_sent_sec = c.sec;
    double lvl = db_of(c.energy), pk = c.peak > 0 ? 20.0 * log10(c.peak) : TW_MIC_FLOOR_DB;
    uint8_t d[9];
    d[0] = (uint8_t)((c.right ? TW_MIC_F_RIGHT : 0) | (c.silent ? TW_MIC_F_SILENT : 0) |
                     (c.events ? TW_MIC_F_EVENT : 0) | (c.peak >= 0.999 ? TW_MIC_F_CLIP : 0));
    int16_t a = x10(lvl), b = x10(pk), u = x10(c.usual_db);
    d[1] = (uint8_t)a; d[2] = (uint8_t)((uint16_t)a >> 8);
    d[3] = (uint8_t)b; d[4] = (uint8_t)((uint16_t)b >> 8);
    d[5] = (uint8_t)u; d[6] = (uint8_t)((uint16_t)u >> 8);
    d[7] = c.events;
    d[8] = c.blocks;
    tw_rec_t *r = tw_queue_module(n, now, TW_MIC_ID, TW_MIC_SUB_LEVEL, d, sizeof(d));
    r->txseq = c.sec;
    return r;
}

static const char *mic_state(const tw_node_t *n)
{
    (void)n;
    return !s_on ? "off" : s_right ? "on:R" : "on:L";
}

const tw_module_t tw_mod_mic = {
    .id = TW_MIC_ID,
    .version = 1,
    .name = "mic",
    .senses_people = 1,
    .init = mic_init,
    .keys_changed = mic_keys_changed,
    .command = mic_command,
    .tick = mic_tick,
    .state = mic_state,
};
