// SPDX-FileCopyrightText: 2026 Richard Nelson
// SPDX-License-Identifier: Apache-2.0
/* mic_test - is the microphone wired and alive? Reads an I2S MEMS microphone (ICS-43434, INMP441)
 * at 16 kHz and prints once a second, for each of the two I2S slots (left, right):
 *
 *   mic  L  rms -52.1 dBFS (~68 dB SPL)  peak -31.0 dBFS  |#######        |   R  silent
 *
 * The microphone answers on one slot: left with its SEL/LR pin to GND, right with it to 3V3. No
 * sound is kept or sent anywhere: only these numbers, on the serial ports.
 *
 * Wiring (the kit's suggestion): BCLK/SCK GPIO 4, LRCL/WS GPIO 5, DOUT/SD GPIO 6, 3V/VDD 3V3,
 * GND GND, SEL/LR GND. Other pins: change the three below and rebuild. */
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "driver/gpio.h"
#include "driver/i2s_std.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define PIN_BCLK  4
#define PIN_WS    5
#define PIN_DIN   6
#define RATE      16000
/* ICS-43434: 94 dB SPL reads -26 dBFS (its data sheet), so dB SPL is about dBFS + 120.
   (INMP441: -26 dBFS too.) A rough figure: the room, the port and the board's place change it. */
#define SPL_OFFSET 120.0

typedef struct {
    double sum, sum2;
    int32_t peak;
    uint32_t n, zero, ones;
} acc_t;

static void add(acc_t *a, int32_t raw)
{
    int32_t s = raw >> 8;                   /* the microphone's 24 bits, at the top of the slot */
    a->n++;
    if (raw == 0) a->zero++;
    if (raw == -1 || (raw >> 8) == -1) a->ones++;
    a->sum += s;
    a->sum2 += (double)s * s;
    int32_t m = s < 0 ? -s : s;
    if (m > a->peak) a->peak = m;
}

static void show(const char *name, const acc_t *a)
{
    if (a->n == 0) { printf("  %s  no samples", name); return; }
    if (a->zero == a->n) { printf("  %s  silent", name); return; }
    if (a->ones == a->n) { printf("  %s  all ones (data pin floating or shorted high?)", name); return; }
    double mean = a->sum / a->n;
    double var = a->sum2 / a->n - mean * mean;
    double rms = sqrt(var > 0 ? var : 0);
    double fs = 8388608.0;                  /* 2^23 */
    double db = 20 * log10(rms / fs + 1e-12), pk = 20 * log10(a->peak / fs + 1e-12);
    int bar = (int)((db + 90) / 4);         /* -90..-30 dBFS across 15 marks */
    if (bar < 0) bar = 0;
    if (bar > 15) bar = 15;
    char b[17];
    memset(b, ' ', 16);
    memset(b, '#', bar);
    b[15] = 0;
    printf("  %s  rms %6.1f dBFS (~%3.0f dB SPL)  peak %6.1f dBFS  |%s|", name, db, db + SPL_OFFSET, pk, b);
}

void app_main(void)
{
    printf("\nmic_test: BCLK GPIO %d, WS GPIO %d, data GPIO %d, %d Hz. Clap or talk: the level jumps.\n",
           PIN_BCLK, PIN_WS, PIN_DIN, RATE);
    i2s_chan_handle_t rx;
    i2s_chan_config_t cc = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    ESP_ERROR_CHECK(i2s_new_channel(&cc, NULL, &rx));
    i2s_std_config_t sc = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(RATE),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_STEREO),
        .gpio_cfg = {.mclk = I2S_GPIO_UNUSED, .bclk = PIN_BCLK, .ws = PIN_WS, .dout = I2S_GPIO_UNUSED,
                     .din = PIN_DIN, .invert_flags = {0}},
    };
    ESP_ERROR_CHECK(i2s_channel_init_std_mode(rx, &sc));
    gpio_pulldown_en(PIN_DIN);              /* nothing on the data pin reads "silent", not noise */
    ESP_ERROR_CHECK(i2s_channel_enable(rx));

    static int32_t buf[512];                /* 256 left/right pairs */
    acc_t l = {0}, r = {0};
    TickType_t start = xTaskGetTickCount();
    int skip = 2;                           /* the first moments after start are not the room */
    for (;;) {
        size_t got = 0;
        if (i2s_channel_read(rx, buf, sizeof(buf), &got, pdMS_TO_TICKS(1000)) != ESP_OK) {
            printf("mic  no I2S data in a second (the clock? GPIO %d/%d)\n", PIN_BCLK, PIN_WS);
            continue;
        }
        for (size_t i = 0; i + 1 < got / 4; i += 2) {
            add(&l, buf[i]);
            add(&r, buf[i + 1]);
        }
        if (xTaskGetTickCount() - start >= pdMS_TO_TICKS(1000)) {
            if (skip > 0) {
                skip--;
            } else {
                printf("mic");
                show("L", &l);
                printf("   ");
                show("R", &r);
                printf("\n");
            }
            memset(&l, 0, sizeof(l));
            memset(&r, 0, sizeof(r));
            start = xTaskGetTickCount();
        }
    }
}
