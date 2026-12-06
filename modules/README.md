# modules/ - what a board does with the mesh

Each module is one folder here: `modules/<name>/` with its `module.yml`, its
ESP-IDF component `tw_mod_<name>/` (with a `Kconfig`: it appears in
`make menuconfig`), and, if it sends readings of its own, its plug-in for the
computer, `host/decode.py`. The design, the ids, and what a module may and may
not do: ../docs/MODULES.md.

    make modules          the modules found, and which this configuration has
    make check-modules    refuse clashes (ids, names, kinds, keys, pins, airtime)

| id | module | |
|---|---|---|
| 1 | csi | CSI sensing: measurement records, movement scores, detections |
| 2 | mic | an I2S microphone: sound level and sudden sounds once a second, never audio (mic/README.md) |

## What the computer shows of a module: host/decode.py

A module that sends records of its own (kind 8, `TWZ` lines) brings one small
Python file, `host/decode.py`. `tw_plugins.py` loads every one it finds, and
the tools draw from it with no code of their own for the module:

| tool | what it shows |
|---|---|
| `live.sh`, `dash.sh` (dash.py) | `summary()` on the board's line; a panel under the links, a line per board: `COLUMNS` now, events in the last 60 s, `SERIES` as a sparkline (yellow: `EVENT`, red: `ALERT`) |
| `replay.py` | a timeline row per board under the links (`SERIES` as bars, yellow `EVENT`, red `ALERT`); `COLUMNS` in "This second"; counts in "About this recording" |
| `tw_setid.py PORT` | `summary()` on the board's line |

What shows comes from the records the boards send, whatever an image was built
with: a group where one board has the module shows it for that board only. A
module with no `decode.py` still shows, counted (`module 7 (no plug-in): board
3 120 records`); its lines are kept in the run all the same.

The microphone's (`mic/host/decode.py`) is the example to copy:

```python
ID, NAME, TITLE = 2, "mic", "sound"     # module id (module.yml), name (as in TWV), a heading

def decode(subtype, data):              # one record: its subtype and its bytes -> values, or None
    if subtype != 1 or len(data) < 9:
        return None
    return dict(level=..., usual=..., peak=..., sudden=data[7], silent=bool(data[0] & 2))

COLUMNS = [dict(key="level", label="level", fmt="{:.0f} dB"), ...]   # values shown as numbers
SERIES = dict(key="level", label="sound", unit="dB", lo=-90.0, hi=-20.0)  # drawn over time
EVENT, EVENT_NAME = "sudden", "sudden"  # a true value: an event (yellow)
ALERT, ALERT_TEXT = "silent", "SILENT: no signal from the microphone (wiring, power?)"   # red

def summary(values, recent=False):      # a few words beside the board; recent: an event in 3 s
    return "mic SILENT" if values["silent"] else f"mic {values['level']:.0f} dB" + (" SOUND" if recent else "")
```

Only `ID`, `NAME`, `TITLE`, `decode` and `summary` are needed; the rest is
drawn when given. To check one without a board: the simulator sends made-up
microphone records (`make sim`, then `firmware/sim/sim --nodes 3 --seconds 90
--mic 2,3 --out FILE`); add the same for a new module in `firmware/sim/sim.c`
next to `--mic`.
