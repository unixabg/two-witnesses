# SPDX-FileCopyrightText: 2026 Richard Nelson
# SPDX-License-Identifier: Apache-2.0
"""the microphone module's plug-in (module 2): its record (subtype 1, once a second), and what
the tools show of it (tw_plugins.py says what each name means)"""
ID = 2
NAME = "mic"
TITLE = "sound"


def _i16(b, i):
    return int.from_bytes(b[i:i + 2], "little", signed=True) / 10


def decode(subtype, d):
    """flags, level, peak, usual (dBFS x10), sudden blocks, blocks; version 2 (tw_node 5.1): the
    trim (dB x10) and the calibration_baseline (dBFS x10) (modules/mic/README.md)"""
    if subtype != 1 or len(d) < 9:
        return None
    v = dict(level=_i16(d, 1), peak=_i16(d, 3), usual=_i16(d, 5), sudden=d[7], blocks=d[8],
             right=bool(d[0] & 0x01), silent=bool(d[0] & 0x02), clip=bool(d[0] & 0x08),
             trim=None, baseline=None, above=None, measuring=bool(d[0] & 0x20))
    if len(d) >= 13:
        v["trim"] = _i16(d, 9)
        if d[0] & 0x10:                 # a calibration_baseline is set
            v["baseline"] = _i16(d, 11)
            v["above"] = v["level"] - v["baseline"]
    return v


COLUMNS = [dict(key="level", label="level", fmt="{:.0f} dB"),
           dict(key="usual", label="usual", fmt="{:.0f} dB"),
           dict(key="peak", label="peak", fmt="{:.0f} dB"),
           dict(key="above", label="above", fmt="{:+.0f} dB")]     # above the calibration_baseline
SERIES = dict(key="level", label="sound", unit="dB", lo=-90.0, hi=-20.0)
EVENT = "sudden"                # a sudden sound: 15 dB over the usual, in a 100 ms block
EVENT_NAME = "sudden"
ALERT = "silent"
ALERT_TEXT = "SILENT: no signal from the microphone (wiring, power?)"


def summary(v, recent=False):
    if v.get("silent"):
        return "mic SILENT"
    s = f"mic {v['level']:.0f} dB"
    if v.get("above") is not None:
        s += f" ({v['above']:+.0f} over baseline)"
    elif v.get("measuring"):
        s += " (measuring its baseline)"
    return s + (" SOUND" if recent else "")
