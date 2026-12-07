# mic: the microphone module (module 2, tw_node 5.0)

An I2S MEMS microphone (ICS-43434, INMP441) on a board: each second, its sound
level, its peak, the room's usual level (learned), and how often a sudden
sound rose well above it. A few numbers a second in a module record (`TWZ`):
**never sound itself**. Nothing anyone says leaves the board: it has no way
to, by design.

## Wiring

| microphone | board (the menu's defaults) |
|---|---|
| 3V / VDD | 3V3 (not 5 V) |
| GND | GND |
| BCLK / SCK | GPIO 4 |
| LRCL / WS | GPIO 5 |
| DOUT / SD | GPIO 6 |
| SEL / LR | GND: the left slot (to 3V3: the right) |

Keep the wires short (10 cm or less). Check a microphone first on the bench:
`firmware/mic_test` prints its level once a second over USB.

## Turning it on

It is built into the kit's image and **off on every board** until turned on
for one with a microphone wired:

    ~/scratch-esp/bin/python ~/tw-kit/tw_setid.py /dev/ttyACM0 mic on board 4
    ~/scratch-esp/bin/python ~/tw-kit/tw_setid.py /dev/ttyACM0 mic on right board 4   (SEL to 3V3)
    ~/scratch-esp/bin/python ~/tw-kit/tw_setid.py /dev/ttyACM0 mic off board 4

A board keeps it in flash. `tw_setid.py PORT` shows each board's modules
(`+mic/1:on:L`) and its last second (`mic -62 dBFS`, `mic SILENT`: no signal,
the wiring or its power). The dashboard shows it with each board (`mic -62 dB`,
`SOUND` for 3 s after a sudden sound), and a **sound** panel under the links,
one line per board with its microphone on: the level now, the room's usual
level, the second's peak, how many seconds of the last minute had a sudden
sound, and the level over the same span as the links' motion (`+` and `-` change it:
1, 5, 30 min), from -90 dB (bottom) to -20 dB (top). Yellow columns: a sudden
sound; red: no signal. A replay of the run (`replay.py`) has a "4 sound" row
under the links (the level as bars, yellow at sudden sounds, red with no
signal), and "This second" gives the level, the usual level and the peak.
What the tools show comes from `host/decode.py`, this module's plug-in
(tw_plugins.py).

## Calibrating: trim (the microphone) and calibration_baseline (the place)

Two corrections, kept apart (tw_node 5.1):

| | measured | describes | redo when |
|---|---|---|---|
| **trim** | once, on the bench, every microphone board side by side | the microphone: how sensitive this one is (the data sheet allows about 1 dB either way) | you change the microphone |
| **calibration_baseline** | on site, each board where it sits, the place empty and as usual (fans, HVAC running if they usually do) | the place: how loud it is when nothing is happening | you move a board, or the place changes |

Both are kept on the board (flash): restarts and updates keep them; a whole
reflash clears them, as any setting.

**The trim, side by side** (a few cm apart, sound holes the same way, a run
recording, the microphones on):
1. a quiet minute (no talking, nothing switching on or off); note the times
2. a minute of one steady sound, well above the room (20 dB or more): a fan,
   or pink noise from a phone or speaker a metre or two away; note the times
   (a sound level meter beside them, if you want real dB SPL: note its reading)
3. `~/scratch-esp/bin/python ~/tw-kit/mic_cal.py ~/tw-data/runs/<run> --quiet 19:01-19:02 --noise 19:03-19:04 [--spl 76]`
   says each microphone's floor (one well above the others: a noisy or damaged
   microphone), its level in the steady sound, and the `mic trim` commands to
   give, one at a time. Without `--spl` they then read alike; with it, dBFS + 120
   is the meter's dB SPL.
4. Run it again on a new pair of minutes to check: the trims should be near 0.

**The calibration_baseline, deployed:** with the place empty and as usual,

    ~/scratch-esp/bin/python ~/tw-kit/tw_setid.py /dev/ttyACM0 mic baseline now board all

Each board measures its own level for the next 60 s and keeps it (`mic
baseline -60 board 4`: a value by hand; `mic baseline off`). From then on
every reading also says how far **above the baseline** it is: the dashboard's
"above" column and `mic -40 dB (+20 over baseline)`, replay's "This second".
An empty arena's hum at -60 dBFS, full and cheering at -20: +40 dB, whatever
the usual level has learned meanwhile (sudden sounds still go by the usual
level, which follows the room; the baseline does not move).

## What it sends (module 2, subtype 1, once a second while on)

13 bytes (module version 2, tw_node 5.1; 9 in version 1, without the last two
fields; docs/PROTOCOL-3.md, "Module records"): flags (right slot, silent, a
sudden sound, at full scale, a baseline set, measuring it); the second's
level, its peak and the usual level (dBFS x10, with the trim); how many of its
ten 100 ms blocks were 15 dB over the usual level, and how many blocks; the
trim (dB x10); the calibration_baseline (dBFS x10). dBFS + 120 is roughly dB SPL for these microphones (-26 dBFS at 94 dB
SPL); a quiet room is about -75 dBFS (45 dB SPL), talking -40 to -20.

## Another pin set

`make menuconfig`, "two-witnesses module: microphone": its three GPIOs. Not
the LED's (48), flash or PSRAM (26-37), USB (19, 20) or the boot straps (0, 3,
45, 46). Change `pins:` in module.yml to match, so the build's pin check
sees them.
