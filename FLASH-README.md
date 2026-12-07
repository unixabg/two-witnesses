# Flashing tw_node: one firmware for every board

All boards are equal and run the same image, `tw_node-s3-ch11.bin`. Every board
both sends and listens; each frame it sends is the sounding packet the others
measure, and it carries the board's own measurements of the others. The board
cabled to a computer prints everything (its own measurements and those relayed
to it), so the other boards need only a power bank.

```
8b4b8f9d18f87c411339a78dc7e15f7ab2489b6899da42b696ae5f190086c10c  tw_node-s3-ch11.bin
```
Firmware tw_node 5.1: the microphones calibrated, over the air from 4.x/5.0.
Each board keeps its microphone's trim (from a side-by-side calibration:
mic_cal.py) and the place's calibration_baseline (tw_setid.py PORT mic
baseline now board all, the place empty); the tools show how far above the
baseline each reading is. Nothing else changes.
5.0: modules on the air, over the air from 4.x. The
microphone module is built in and off on every board until turned on for a
board with a microphone wired (tw_setid.py PORT mic on board N; it sends a
few numbers a second, never sound: modules/mic/README.md); module records
(TWZ) and settings (key 9); each board says its modules (TWV, TWH). A board's
last frame passed on again later is no longer taken for the board (unplugged
boards seemed heard). The timekeeper can be named (tw_setid.py PORT
timekeeper N; every board must run 5.0 first). 4.x boards in the group relay
5.0's new records and ignore its new settings.
4.7: the detection hold, over the air from 4.x. While a
link is detecting, its quiet level does not rise for up to 30 minutes
(tw_setid.py PORT detect hold MIN|off [board N|all]): someone sitting and
working by a link stays detected. Nothing else changes.
4.6: a board's own transmit power, over the air from 4.x.
tw_setid.py PORT power 14 board 2 gives board 2 its own power, before the
group's (power DBM); power group board 2 takes it back. Nothing else changes.
4.5: CSI sensing as a module (docs/MODULES.md), over the
air from 4.x. The same board as 4.4: the measurements, scores, detections and
LED colors moved, unchanged, into modules/csi/; the core keeps the mesh and
measures CSI for the links' health. A TWSET line the board does not know now
gets a TWERR answer instead of nothing.
4.4: a sanity check for US regulation, over the air from
4.x. The radio's regulatory country is set to US, rather than left to
ESP-IDF's default, so the chip applies the US channel and power tables
itself; the kit's own limits (channels 1-11, at most 20 dBm) stay as before.
Nothing else changes.
4.3: a second review's fixes, over the air from 4.x. The
busy-start check has its own level (0.5x) and is always on, whatever the low
threshold; a steadier hold lasts at most as long as the link was quiet before
it, then the link learns its quiet level again (a busy start of minutes, as
when switching boards on in an occupied room, no longer blinds a link for 20+
minutes).
4.2: fixes from a review, over the air from 4.x (`tw_setid.py
PORT update board all`; its first 128 KB are 4.0's). A busy start (someone about
in a board's first minute) no longer leaves a link marked steadier and blind:
it learns its quiet level again; a board gone quiet ends its link's mark; a
second without a score no longer splits a detection; a relearn starts clean.
4.1: from 4.0 over the air (`tw_setid.py PORT update board
all`; its first 128 KB are 4.0's). The board on the cable keeps an upload
until it is checked (4.0 could drop it a second after its manifest; the kit
works around that), and the update's check names the version.
4.0: updates over the air (`tw_setid.py PORT update board
all`; docs/TW_NODE-4.0.md). **One last flash by cable for each board**:
`flash_board.sh`, answer **p** ("all but its settings": it keeps its number
and settings) and give it your update key; the first board makes the key
(`private/update-key.pem`: **keep a copy somewhere safe**). 4.0's first 128
KB differ from 3.x's (two program slots, rollback): the program part alone is
not enough this once. 4.0 works with 3.x boards for measuring; only 4.0 boards
take updates.
3.5: steadier than quiet. A link at or below its board's low
threshold (0.5x its quiet level unless set) for 10 s: something that is usually
moving has stopped; the LED shows green while it lasts (`tw_setid.py PORT
detect low X|off [board N|all]`, 0.1-0.9). Works with 3.0-3.4 boards; program
part only, one at a time, as below.
3.4: each board detects (a link at its threshold, 3x its
quiet level unless set, for 2 s; its LED flashes white) and holds its own
threshold (`tw_setid.py PORT detect X [board N|all]`, 1.5-10); `relearn
[board N|all]` learns the quiet level again (and a board does after a channel
change). The quiet level now starts from the median of the first 60 s. 3.4
works with 3.0-3.3 boards; only 3.4 boards detect (`tw_setid.py` names the
others). Program part only, one at a time, as below.
3.3: groups (`tw_setid.py PORT group N`, over each board's own
cable; 0 = the default, and every board so far). Arrays of boards near each
other keep to themselves, each with its own board numbers; give each group its
own channel. **Every board within reach on 3.3 before using a group other
than 0**: an older board ignores the group and would mix with any. Group 0
works with 3.0-3.2 boards as before.
3.2: the channel (`tw_setid.py PORT channel N`, 1-11): every
board moves together; one that missed it (off, out of reach, or new) looks for
the others after 30 s alone. **Update every board to 3.2 before changing the
channel** (an older board cannot follow; `tw_setid.py` refuses until all say
3.2). A board with nothing in its flash starts on 11. 3.1, 3.2 and 3.0 boards
work together otherwise; program part only, one at a time, as below.
3.1: the channel survey (`tw_setid.py PORT survey`: who else
is on the air, per channel and board). 3.0 and 3.1 boards work together (the
same protocol), but only 3.1 boards survey: update them all, program part
only, one at a time, as below.
3.0: protocol 3 (docs/PROTOCOL-3.md): a leaner frame header,
and the network settings (power, relay, second frame, ...) travel only as
settings by record, which every board says every 5 s. **3.0 boards do not hear
2.x boards: flash every board to 3.0 together** (below; back to 2.7 the same
way). 2.7: each board's second-frame end travels in its own record
too (`net_check.py RUN` compares). 2.6: the network settings (power, relay,
second frame, ...) travel both ways, in the header as before and on protocol 3's transport, and
the boards count any disagreement (`net_check.py RUN`). 2.5.1: settings and
commands by record (protocol 3's transport, docs/PROTOCOL-3.md), so a board's LED can be set, tested or tried
over the air, for one board or all (below; 2.5: settings by record). 2.4: a board's RGB LED can show its own movement score in the
replay's colors (off unless set: below; 2.4.1: its blues pale to deep, as the
replay's light theme; 2.4.2: led try; 2.4.3: movement only, no orange). tw_node 2.3: frames go out on time (built ahead), the second frame
goes from the send-done itself, and the followers' clocks are set from the
radio's own receive time, so they no longer run 1.1-1.5 ms behind the
timekeeper's (below; docs/TW_NODE-2.3.md); every board reports its firmware,
timing, load and memory, PSRAM is on, each board makes a movement score
(2.2); the second frame and the radio's error flag (2.1), relaying (2.0) and
the transmit power setting (1.1). 2.0 to 2.7 boards hear each other (the
frame format is the same), but **run every board on the same firmware**. 1.x boards do not
hear 2.x boards, and 2.x boards do not hear 3.x boards. Built from Espressif's esp-csi examples (csi_send / csi_recv at commit
8633d67, the same as the earlier images) with ESP-IDF v5.5.6: same channel
(11, 40 MHz, secondary below), same ESP-NOW rate (HT40 MCS0), same CSI
settings and gain compensation as the v2 receiver, so its measurements stay
comparable with the recordings so far. Source: `firmware/tw_node/`.

## What it does

| | |
|---|---|
| board number | 1-16, set once per board with `tw_setid.py` (kept in the board's flash); until then a board says it is board 16 |
| address on the air | `1a:00:00:00:00:NN` (NN = board number), so every measurement says who sent the frame |
| time slots | board N sends in its own 3 ms slot, (N-1) x 3 ms into each period; the period is 20 ms (50 frames/s per board) up to board 6, then 3 ms per board (48 ms with 16) |
| timekeeper | the lowest-numbered board heard in the last 2 s; if it goes quiet, the next takes over within about 2 s. 5.0: a board can be named instead (`tw_setid.py PORT timekeeper 4`, say the one on the cable): it keeps time while it is heard, the lowest when it is not, and it takes over again when back; `timekeeper lowest` is the default. Every board must run 5.0 first (tw_setid.py refuses otherwise): a 4.x board would follow the lowest, another clock. The dashboard's "timekeeper changes" climbing fast means the timekeeper comes and goes (restarting, flashing, or at the edge of reach): name a steady one |
| transmit power | full (20 dBm) until set; `tw_setid.py PORT power 11` sets every board at once (2-20 dBm) through the board on the cable; each board keeps it in flash, and one that was off picks it up when it comes back |
| relaying | on by default: when the cabled board hears a board badly (a car between them), the boards that hear both carry its records too, in room left in their own frames; `tw_setid.py PORT relay off` / `relay on` for every board |
| second frame (2.1) | on by default: when a board's frame is full and records still wait (second copies, relayed records), it sends a second frame right after, in its own slot, ending before the next board's slot; same frame number, records only: nothing is measured from it, so each link is still measured once per period. The cabled board sends none. With 3 boards everything fits, so it hardly ever goes. `tw_setid.py PORT second off` / `second on`; tests: `second force`, `measure-second on`, `cap N` (docs/SECOND-FRAME.md) |
| radio's error flag (2.1) | a measurement of a frame the radio says it received with an error (`rx_state`) is kept and marked; `split_links.py` counts them per link |
| firmware report (2.2) | every 5 s each board sends its firmware and build (TWV); `tw_setid.py PORT` shows it for every board |
| load, memory, PSRAM (2.2) | the cabled board's TWF line says how busy each core was (`core0=`, `core1=` %), the lowest free memory (`heap_min=`) and free PSRAM (`psram_free=`); its hello says the PSRAM found (8 MB on the N16R8) |
| second frame timing (2.2) | the cabled board times its own frames (`tx_at`, `tx_radio`, `x_wake`, `x_radio` in TWF); `second_check.py` explains them (run with `second force`) |
| network settings both ways (2.6) | nothing to do: `power`, `relay`, `second`, `measure-second`, `cap` work as before and also travel on the transport, where every board says them every 5 s. `tw_setid.py PORT` says per board "transport agrees"; `net_check.py RUN` compares them over a run; TWF counts seconds they disagreed (`net_diff`) |
| settings by record (2.5, 2.5.1) | `tw_setid.py PORT led on [GPIO] board N` (or `board all`; also `led off`, `led bright N`, and 2.5.1 `led test`, `led try R G B`): the board on the cable gives it, every board passes it on for 60 s, the named board(s) take it and report it (2.5.1: within a second or two; through relays a few more); tw_setid waits for that and names any board that did not (off, out of reach). `tw_setid.py PORT` shows every board's LED. The run's TWX lines are these records |
| RGB LED (2.4) | per board, kept in its flash; over the cable: `tw_setid.py PORT led on` (GPIO 48; `led on N` for another pin), `led off` (the default), `led bright 1-255` (32), `led test` (7 s: red, green, blue, three blues, off), `led try R G B` (that color for 10 s, to choose by eye). Shows the board's own movement score on the loudest link it measures: off when quiet, faint pale blue to full deep blue as the change grows (the replay's light theme). 3.4: a short white blink (0.15 s) for a detection, once when it begins and once each second while it lasts; 3.5: steady green while a link is steadier than quiet and nothing moves. White over blue over green (README, "What a board's LED shows"). The replay's orange (a link's shape standing apart from its usual) is not made on the board On boards like this setup's, an "RGB" solder pad by the LED may need bridging: `led test` shows it |
| frame timing (2.3) | a board builds its frame 800 us ahead and hands it over at its slot time; its second frame is built while the first is on the air and sent from the send-done (dropped, records kept, if it would end late); followers time the timekeeper's frames by the radio's receive time. TWF adds `build`, `rxcb`, `rx_k`, `x_cb`, `x_task`, `x_refused`, `extra_late`, `ovh`; `second_check.py` and `lag_check.py` explain them |
| movement score (2.2) | once a second each board scores how much each link it measures moved, as the computer's "change" (TWM); `score_check.py` compares the two. 3.4: its quiet level is learned from the median of its first 60 s (not the mean of 30 s, which someone walking by then raised for hours) |
| detections (3.4) | a link at or above its board's threshold (3.0x its quiet level unless set) for 2 s in a row is a detection: in the TWM record (a bit per link), counted in TWS, and the LED flashes white for a moment. `tw_setid.py PORT detect X [board N\|all]` (1.5-10) sets it, kept in each board's flash; `relearn [board N\|all]` learns the quiet level again (60 s: step away), and a board does that by itself when it changes channel. `replay.py` shows them |
| steadier than quiet (3.5) | a link at or below its board's low threshold (0.5x its quiet level unless set) for 10 s in a row: something that is usually moving (a fan, the furnace, a radio nearby, someone sitting still) has stopped. Marked in TWM (a second set of bits), counted in TWS, and the LED shows green while it lasts (blue movement and the white flash come first). While it lasts the link's quiet level is held, for up to 30 minutes (4.3: at most as long as the link was quiet before it); then the link learns its quiet level again from the stillness (60 s without scores; counted too) and the green goes off. `tw_setid.py PORT detect low X [board N\|all]` (0.1-0.9) or `detect low off`; `relearn` clears it. 4.2: only once the link has been near quiet for 2 minutes since its quiet level started: a link low before that had a busy start (someone about in its first minute) and learns its quiet level again instead; and a board not heard for 5 s ends its mark. `replay.py` shows them, with its own `--below X` |
| updates over the air (4.0) | `tw_setid.py PORT update board all`: the board on the cable sends the kit's program, signed with your key (`update-key`, kept in `private/`; each board learns its public half once over its cable), to every board of its group in short bursts (the others keep quiet meanwhile; about a minute, 10-30 s of it over USB); each board checks it (fingerprint, your signature, a tw_node for this chip), writes it to its other program slot and restarts into it, the board on the cable last. A new program is kept once it has run a minute and hears its group; otherwise the board goes back to the one before by itself within 10 minutes. Two program slots: one last cable flash moves a board to them (`flash_board.sh`, keeping its number and settings). docs/TW_NODE-4.0.md |
| boards | up to 16; up to 6 every measurement keeps all 192 amplitudes and goes out twice |
| exit | any board with a computer reading its native USB port; plug a second board into a second computer for a hot standby |
| records | each measurement goes out in two frames (redundancy) while there are 6 boards or fewer; above that, one copy, and records shrink to the 52 L-LTF subcarriers (as esp-radar uses) to keep the air under ~25% |
| de-duplication | records carry (measuring board, boot number, record number) and a hop count (0 today; ready for multi-hop outdoors) |

Desk-tested in a simulator running the same protocol code (`firmware/sim/`):
3 boards 99.5-100% of measurements reach the computer at 5% random loss;
the timekeeper dying for 20 s and coming back 99.6%; 8 boards 94%; 16 boards
93.5% at 25% airtime; 30% loss 89%; a 25-minute run across the 71-minute clock
wrap 99.8%; boards switched on late are heard and given slots within about a
second; with a second listener on another board the two computers together had
100%. 2.1, the same simulator: 6 boards 97.6% -> 99.9%, two boards stranded at
once 83% / 53% -> 98.6% each, airtime 26% -> 40%, every second frame within its
slot; 3 boards unchanged (docs/SECOND-FRAME.md); 2.1 has run on the real boards
since 2026-11-06, its second frames heard and measured as well as the first
but ending about 450 us late. 2.2, the same simulator: the followers' clocks
within 6 us of the timekeeper's (were 360-740 us behind), every published
case as before, the movement score about 10 during a walk across a link and
1.0 elsewhere; 2.2 has run on the real boards since 2026-11-07. 2.3, the same
simulator with the delays the 2.2 boards measured: followers within 50-65 us
of the timekeeper (2.2: 1.1-1.5 ms on the boards), second frames past their limit 3% of the
time with `second force` (2.2: 92%), 8 boards 1 collision in 120 s (2.2: 150).
2.3 has run on all three boards since 2026-11-07 (followers 14-76 us from the
timekeeper). 2.4's LED ran on board 1 on 2026-11-08 (on, test and detection
worked; 2.4.1 turns its blue ramp the replay's usual way round).

## Flash (each board, once)

**The guided way:** `~/tw-kit/flash_board.sh` with the board on the cable
walks through all of this, asking before each step: the flashing below (a new
board gets the whole image, a tw_node board all but its settings), its group
and number, its settings, its LED, its update key (4.0), and a health check.
The steps by hand follow. After 4.0, updates go over the air:
`tw_setid.py PORT update board all`.

One image for every board. (For the record: the earlier two-board firmware (one sender, one receiver) is kept in release
v5.3: download it from the v5.3 tag, or in a clone
`git checkout v5.3 -- csi_send-s3-ch11.bin csi_recv-s3-ch11-v2.bin`; its guide:
`git show v5.3:FLASH-README.md`.)

```
cd ~/tw-kit
sha256sum -c --ignore-missing SHA256SUMS          # tw_node-s3-ch11.bin: OK
```
Board on the native USB port, in download mode (hold BOOT, tap RST, release BOOT):
```
~/scratch-esp/bin/esptool --chip esp32s3 --port /dev/ttyACM0 erase-flash
~/scratch-esp/bin/esptool --chip esp32s3 --port /dev/ttyACM0 write-flash 0x0 tw_node-s3-ch11.bin
```
Tap RST. Then check who it is (it says hello every 10 s):
```
~/scratch-esp/bin/python tw_setid.py /dev/ttyACM0
# -> board 16, factory address 30:30:f9:xx:xx:xx, firmware tw_node 5.1, PSRAM 8 MB, LED off, group 0, program slot ota_0, no update key
```
A new board says it is board 16 and needs a number:
`~/scratch-esp/bin/python tw_setid.py /dev/ttyACM0 board 1` (then 2, 3, ... for the
others, one at a time on the cable). Every board needs its own.

Flashing as above (erase-flash, or writing the whole image) clears what the
board kept in flash: its number and its settings. Set the number again after
every reflash; the settings come back by themselves from the other boards if they
still have them (or set them again).

**Upgrading a board that already runs tw_node 2.0 or later, keeping its number
and settings:** write all of the image but the settings area (0xb000-0x11000):
the bootloader and partition table, the program-slot record, the program.
From 3.x to 4.0 this moves the board to the two program slots; on a 4.0 board
it also puts it back on slot 0 with this program:
```
dd if=tw_node-s3-ch11.bin of=/tmp/tw-boot.bin bs=4096 count=11
dd if=tw_node-s3-ch11.bin of=/tmp/tw-slots.bin bs=4096 skip=17 count=15
dd if=tw_node-s3-ch11.bin of=/tmp/tw_node-app.bin bs=4096 skip=32
~/scratch-esp/bin/esptool --chip esp32s3 --port /dev/ttyACM0 write-flash 0x0 /tmp/tw-boot.bin 0x11000 /tmp/tw-slots.bin 0x20000 /tmp/tw_node-app.bin
```
(no erase-flash; flash_board.sh does the same). Back to 3.5 the same way,
with 3.5's image (in a clone: ``git show $(git log -1 --format=%h --grep='tw_node 3.5: version and
image'):tw_node-s3-ch11.bin > tw_node-3.5.bin``). Tap RST; `tw_setid.py /dev/ttyACM0` should say
`firmware tw_node 5.1` with the board's old number (and, once all are done,
every board's firmware). Then give it your update key:
`tw_setid.py /dev/ttyACM0 update-key`. If it says board 16, write
the whole image as above and set the number again. `tw_setid.py` tries up to three times and
says "done" only when the board reports the new number.

**2.x to 3.0: every board, one after the other, before a run.** A 3.0 board
and a 2.x board ignore each other's frames, so until the last one is done the
boards are two groups (each with its own timekeeper; the cabled board hears
only its own group). Each keeps its number, power, relay and second-frame
setting and LED through the program-only upgrade. When all are on 3.0,
`tw_setid.py /dev/ttyACM0` should list every board with the same setting.
Boards 4-6, new, with an empty flash: the whole image, a number, and they take
the network's settings from the others within a few seconds (a new board
never undoes them). **Back to 2.7** the same way, program part only, every
board, with 2.7's image (`git show 2afee59:tw_node-s3-ch11.bin > tw_node-2.7.bin`
in the kit's folder, then the `dd` above on that file); 2.7 reads the
settings 3.0 kept.

## Transmit power and relaying

With every board running 1.1 and the cabled one on the computer (stop
`live.sh` or a run first: only one program can use the port):
```
~/scratch-esp/bin/python tw_setid.py /dev/ttyACM0 power 11        # 11 dBm, every board
~/scratch-esp/bin/python tw_setid.py /dev/ttyACM0 power default   # back to 20 dBm
~/scratch-esp/bin/python tw_setid.py /dev/ttyACM0 relay off       # relaying off, every board
~/scratch-esp/bin/python tw_setid.py /dev/ttyACM0 relay on        # back on (the default)
~/scratch-esp/bin/python tw_setid.py /dev/ttyACM0                 # who is it; every board's settings
```
The setting travels by record (3.0; before, in every frame); each board takes
it within a second or two and keeps it across restarts, and a board that was
off takes it within a few seconds of coming back. If two computers set
different powers at the same moment, the higher power wins on every board (2.x:
the lower-numbered board's setting). The dashboard shows each
board's power (`tx 11 dBm`), `relay OFF` when relaying is off, and `heard 25%`
when the cabled board hears a board badly; each run's `links/summary.txt`
records the settings, and how many records came home through a relay. Change
them between runs, not during one.

## First test, on the bench (10 minutes)

1. Board 1 on the computer's native USB port. Boards 2 and 3 on
   power banks (or chargers), a metre or two away.
2. `~/tw-kit/survey.sh` - the dashboard should show, within a few seconds:
   `exit board 1   timekeeper board 1   period 20 ms`, boards 2 and 3 `ok`,
   and six links (`1→2 1→3 2→1 2→3 3→1 3→2`) at about 45-50 packets/s each.
3. The health line at the bottom shows the board's `frames=` count. It must
   grow. If `csi=` grows but `frames=` stays 0, measurements are made but the
   relayed ones do not arrive (only links ending at board 1 would show): tell
   me, the fix is known.
4. Unplug board 2's power bank: its four links say NO DATA within 5 s; plug it
   back: they return. Unplug board 1 from the computer and plug board 3 in
   instead: board 3 becomes the exit and prints everything.

Things I could not check here and you will see at once: whether the power
banks switch themselves off (an ESP32-S3 draws about 100 mA; some banks cut
out below that), and the real loss and RSSI between the boards.

## Then

- Place the boards (walk them with `survey.sh` and the `m` key), then a quiet
  run and a watch day as before. `watch.py` judges every link and names the
  one that moved; `view.py` and `radar_replay.py` work per link after
  `split_links.py RUN_FOLDER --view`.
- To go back to two boards (one sender, one receiver): the earlier two-board firmware (one sender, one receiver) is kept in release
  v5.3: download it from the v5.3 tag, or in a clone
  `git checkout v5.3 -- csi_send-s3-ch11.bin csi_recv-s3-ch11-v2.bin`; its guide:
  `git show v5.3:FLASH-README.md`.
