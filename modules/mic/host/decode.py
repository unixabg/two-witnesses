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
    """flags, level, peak, usual (dBFS x10), sudden blocks, blocks (modules/mic/README.md)"""
    if subtype != 1 or len(d) < 9:
        return None
    return dict(level=_i16(d, 1), peak=_i16(d, 3), usual=_i16(d, 5), sudden=d[7], blocks=d[8],
                right=bool(d[0] & 0x01), silent=bool(d[0] & 0x02), clip=bool(d[0] & 0x08))


COLUMNS = [dict(key="level", label="level", fmt="{:.0f} dB"),
           dict(key="usual", label="usual", fmt="{:.0f} dB"),
           dict(key="peak", label="peak", fmt="{:.0f} dB")]
SERIES = dict(key="level", label="sound", unit="dB", lo=-90.0, hi=-20.0)
EVENT = "sudden"                # a sudden sound: 15 dB over the usual, in a 100 ms block
EVENT_NAME = "sudden"
ALERT = "silent"
ALERT_TEXT = "SILENT: no signal from the microphone (wiring, power?)"


def summary(v, recent=False):
    if v.get("silent"):
        return "mic SILENT"
    return f"mic {v['level']:.0f} dB" + (" SOUND" if recent else "")
