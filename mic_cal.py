#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Richard Nelson
# SPDX-License-Identifier: Apache-2.0
"""mic_cal.py - the microphones' side-by-side calibration, from a recorded run (tw_node 5.1).

    ~/scratch-esp/bin/python ~/tw-kit/mic_cal.py RUN_FOLDER --noise HH:MM-HH:MM
            [--quiet HH:MM-HH:MM] [--spl DB]

Put every board with a microphone side by side (a few cm apart, the sound holes the same
way), its microphone on, a run recording. Then:

  --quiet   a minute of the room quiet (no talking, nothing switching on or off): each
            microphone's floor; one well above the others is noisier (a damaged one?)
  --noise   a minute of one steady sound well above the room (a fan, or pink noise from a
            phone or speaker a metre or two away): the boards should read the same; each
            one's difference from the middle of them is its trim
  --spl DB  a sound level meter's reading during --noise (dB SPL, A or Z as it gives): the
            trims then make the boards read real dB SPL (dBFS + 120); without it they only
            read alike

Prints each board's reading and the tw_setid.py commands to give the trims. The readings
are taken back to the microphone's own (without the trim it had) first, so it can be run
again after trimming, to check. Nothing here changes the boards.

The calibration_baseline is not set here: it is the place's, measured where each board
sits once deployed, with the place empty (tw_setid.py PORT mic baseline now board all).
"""
import argparse
import datetime as dt
import glob
import math
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_csi as A  # noqa: E402  (read_lines)
import tw_plugins  # noqa: E402

MIC = 2                 # the microphone module's id


def clock(s):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})(?::(\d{2}))?", s.strip())
    if not m:
        raise ValueError(s)
    return int(m[1]), int(m[2]), int(m[3] or 0)


def at(start, hms):
    """the next time this clock time comes round at or after start (local time)"""
    d = dt.datetime.fromtimestamp(start).replace(hour=hms[0], minute=hms[1], second=hms[2], microsecond=0)
    if d.timestamp() < start:
        d += dt.timedelta(days=1)
    return int(d.timestamp())


def span(start, s):
    a, b = s.split("-")
    t0 = at(start, clock(a))
    return t0, at(t0, clock(b))


def energy_db(levels):
    """the level of their mean energy, dB"""
    return 10 * math.log10(sum(10 ** (x / 10) for x in levels) / len(levels))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--noise", required=True, help="HH:MM[:SS]-HH:MM[:SS]: the steady sound")
    ap.add_argument("--quiet", help="HH:MM[:SS]-HH:MM[:SS]: the quiet room")
    ap.add_argument("--spl", type=float, help="a sound level meter's dB SPL during --noise")
    a = ap.parse_args()
    folder = os.path.abspath(os.path.expanduser(a.folder))
    files = sorted(glob.glob(os.path.join(folder, "csi-*.csv.gz")) + glob.glob(os.path.join(folder, "csi-*.csv")))
    if not files:
        sys.exit(f"no recording (csi-*.csv.gz) in {folder}")
    first = None
    for line in A.read_lines(files[0]):
        m = re.match(r"(\d{19}),TW", line)
        if m:
            first = int(m[1]) // 1_000_000_000
            break
    if first is None:
        sys.exit(f"no tw_node records in {folder}")
    try:
        noise = span(first, a.noise)
        quiet = span(first, a.quiet) if a.quiet else None
    except ValueError:
        sys.exit("--noise / --quiet: HH:MM-HH:MM (clock times, as the run's)")
    raw = {}                    # (window, board) -> its own levels (without its trim), one a second
    seen = set()
    for path in files:
        for line in A.read_lines(path):
            if ",TWZ," not in line:
                continue
            p = line.rstrip("\n").split(",")
            z = tw_plugins.twz(p[2:])
            if not z or z[3] != MIC or z[5] is None or (z[0], z[1], z[2]) in seen:
                continue
            seen.add((z[0], z[1], z[2]))
            v, t = z[5], int(p[0]) // 1_000_000_000
            if v["silent"]:
                continue
            for name, w in (("noise", noise), ("quiet", quiet)):
                if w and w[0] <= t < w[1]:
                    raw.setdefault((name, z[0]), []).append(v["level"] - (v.get("trim") or 0))
    boards = sorted({b for _, b in raw})
    if not boards:
        sys.exit("no microphone readings in those times (is each board's microphone on? tw_node 5.0+)")
    hhmm = lambda t: dt.datetime.fromtimestamp(t).strftime("%H:%M:%S")
    print(f"noise {hhmm(noise[0])}-{hhmm(noise[1])}" + (f", quiet {hhmm(quiet[0])}-{hhmm(quiet[1])}" if quiet else ""))

    if quiet:
        floor = {b: statistics.median(raw[("quiet", b)]) for b in boards if raw.get(("quiet", b))}
        if floor:
            mid = statistics.median(floor.values())
            print("\nthe quiet room (each microphone's own, without trim): median level")
            for b, f in sorted(floor.items()):
                n = len(raw[("quiet", b)])
                flag = "   NOISIER than the others: a damaged or noisy microphone?" if f > mid + 3 else ""
                print(f"  board {b}: {f:6.1f} dBFS ({n} s){flag}")

    lv, bad = {}, []
    print("\nthe steady sound (each microphone's own, without trim): level, spread")
    for b in boards:
        xs = raw.get(("noise", b), [])
        if len(xs) < 20:
            bad.append(b)
            print(f"  board {b}: {len(xs)} s only: not used (it needs 20 s or more of the steady sound)")
            continue
        lv[b] = energy_db(xs)
        sd = statistics.pstdev(xs)
        warn = "   UNSTEADY: something else made noise? do it again" if sd > 2 else ""
        print(f"  board {b}: {lv[b]:6.1f} dBFS ({len(xs)} s, spread {sd:.1f} dB){warn}")
    if not lv:
        sys.exit("no board had enough of the steady sound")
    if a.spl is not None:
        target = a.spl - 120.0
        print(f"\ntarget: the meter's {a.spl:.1f} dB SPL, {target:.1f} dBFS (dBFS + 120 = dB SPL)")
    else:
        target = statistics.median(lv.values())
        print(f"\ntarget: the middle of them, {target:.1f} dBFS (they will read alike; --spl for real dB SPL)")
    if quiet and floor and quiet[0] and lv:
        gap = min(lv.values()) - max(floor.values())
        if gap < 15:
            print(f"note: the steady sound was only {gap:.0f} dB over the quiet room: louder (20 dB or more) is surer")
    print("\nthe trims (each microphone's correction), to give:")
    for b, x in sorted(lv.items()):
        t = round(target - x, 1)
        if abs(t) > 20:
            print(f"  board {b}: {t:+.1f} dB is past the +-20 dB a trim can be: check that microphone")
            continue
        print(f"  ~/scratch-esp/bin/python ~/tw-kit/tw_setid.py /dev/ttyACM0 mic trim {t:+.1f} board {b}")
    print("\n(one at a time; then, deployed, each board's calibration_baseline where it sits, the place "
          "empty: tw_setid.py PORT mic baseline now board all)")


if __name__ == "__main__":
    main()
