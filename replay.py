#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Richard Nelson
# SPDX-License-Identifier: Apache-2.0
"""replay.py - a page that replays a many-board run on the board layout: every
link, both directions, second by second, with a timeline, the events and the
lasting changes.

    ~/scratch-esp/bin/python ~/tw-kit/replay.py RUN_FOLDER [--title TITLE]
            [--from HH:MM] [--to HH:MM] [--note "HH:MM[:SS] text"]... [--view waves|lines]
            [--settle MIN] [--out FILE]
    e.g. ~/scratch-esp/bin/python ~/tw-kit/replay.py ~/tw-data/runs/2026-11-03_0000 \\
            --title "Garage replay" --from 05:00 --note "07:15 door opened"

Writes RUN_FOLDER/replay.html (or --out): one file, no outside links, opens in
any browser, offline. Without --title it asks at a keyboard (Enter keeps
"Link replay") and uses that name when nobody is there (cron). --from/--to
keep part of the run (clock times, as listen.py --until: the next time that
clock time comes round after the run started). --note puts your own marks on
the timeline (any number of them). A survey folder's own marks (the m key:
placement.csv) and boards moved (moves.csv) are shown as notes by themselves;
the boards are drawn where they were when it started.

Two ways to draw the links (a switch on the page flips between them; --view
says which the page opens with):
  waves   (the default) each board is a beacon with one fan of arcs per path,
          pointing to the other board, for its own signal reaching it; up to
          3 arcs lit for how much that direction changed, and echoes running
          out along the path while it plays. Both ends of a path lit:
          something real; one end only: a board's own quirk.
  lines   two lines per link, one per direction, the arrow from the sender to
          the board that measures.

The layout is the run folder's boards.csv: the one the run started with
(run.sh and survey.sh keep it there), boards and landmarks alike; edit that
copy to add a landmark to an old run. A folder without one is drawn with the
layout you keep up to date (tw_layout.py), and the page and the terminal say
so. Format: tw_map.py. The page holds the layout and the times of the run:
keep it as private as the run itself.

Per second and per direction of every link (from the records' amplitudes, in
bands of 4 subcarriers, after taking out each record's overall level):
  change  how much the link's shape fluctuated within the second, in times its
          quiet level (each band's median over the scene); 1 = quiet. The scene
          is the whole run until the link has a lasting change (below): a parked
          car can leave a link steadier or more restless for good. Then its
          quiet level is learned again from the new scene, at the same time
          the shape mark clears (--settle, +1 minute); until then the change
          shows. "About this recording" lists when it happened.
  loss    share of the sender's frames that left no record that second
  shape   how far the link's average shape that second is from its usual
          lately (the median of the 30 minutes before, ending a minute
          earlier), dB. Something parked, moved or opened shows for about 15
          minutes, then counts as the usual and the mark clears (--settle MIN
          sets the minutes); the lasting changes listed below stay.
Events: seconds where a direction passes its threshold (the 99.9th percentile
of its quietest hour, but no more than its median + 20 x its usual spread,
and at least 1.3), merged across gaps of up to 15 s, kept
when 2 s or longer or one second at 1.5x the threshold.
--detect X: one fixed threshold for every direction instead (X times its
quiet level), to compare nights or try a board's own threshold.
The boards' own detections (tw_node 3.4+: a link at its board's detect
threshold, 3x quiet unless set, for 2 s in a row; its LED flashes white) are
drawn on the timeline as a red line along the top of the direction's row,
tagged "boards" on the events they fall in, said in "This second", and
counted in "About this recording" with each board's threshold. They are the
boards' measure (from their own quiet level, learned in their first minute),
not this page's: the two mostly agree, but not to the second.
Steadier than quiet: a link that goes stiller than its quiet level (something
that is usually moving, a fan, a furnace, a radio nearby, someone sitting
still, has stopped). The boards' own marks (tw_node 3.5+: at or below their
low threshold, 0.5x unless set, for 10 s; their LED shows green) are a green
line along the bottom of the row; this page's own (--below X, default 0.5:
under X times quiet for 10 s or more, by this page's quiet level, which
does not follow the stillness) are a green outline on the row and listed
with the lasting changes. Both are said in "This second"; --below 0 turns
the page's own off.
Watch runs (watch.sh): the watch's events (detect/events.csv, radio or camera,
with the label and note you give them) are marked on the timeline as "watch:"
and listed with the lasting changes, events the camera kept frames for are tagged "camera", and a camera
panel shows the frame of the second under the cursor (the camera keeps one a
second, around its events). The frames are linked, not copied: the page shows
them while it sits in its watch folder. To look at it from another computer
or a phone at home: --serve (below).
--serve-only: serve the page already made (after a Ctrl-C, say), without
making it again; a new link each time.
--serve [--port 8000] [--hours 2]: after writing the page, serve it (and the
camera's frames, nothing else of the folder) to the computers at home, at an
address with a random part, so only someone given the link opens it; until
Ctrl-C, or for --hours; each request is shown as it comes. On a Chromebook, let ChromeOS forward the port once
(Settings, Linux development environment, Port forwarding: 8000) and open the
address it prints with the Chromebook's own address (its network settings).
The page shows the layout and when things happened: give the link only to
whom you would show the page.
Stretches: an event of 2 minutes or more (a link that stays restless, as after
a car has left) is listed as a stretch, with the peaks inside it as events of
their own (E48a, E48b, ...): moments when at least two directions rise to 1.8x
their level of the 5 minutes before, or the loss jumps by 20 points; a peak
with only one direction's loss behind it is marked weak. A long stretch no
longer hides what happens within it.
About this recording: the instrument as the boards reported it during the run
(firmware, each board's transmit power and relaying, any change of power, which
is also put on the timeline, bandwidth, layout, thresholds, settle time, kit
version); the title line says the power ("all boards at 11 dBm"). Runs at
different powers compare only by shape and RSSI steps, not by event sizes.
Lasting changes: a link whose shape steps by 1 dB or more in both directions
and stays (the 5 minutes before against the 5 minutes after); listed with the
change in RSSI. Something parked, moved or opened, not someone moving.

Two marks for where something is (a direction counts as lit past its event
threshold, held for 3 seconds; each mark lasts 3 seconds or more):
  near a board   everything lit touches one board, on at least two of its
                 paths, at least one of them lit both ways, and the path away
                 from it is quiet: something near that board, on any side
                 (behind it too). Drawn as rings around it; events mostly near
                 one board are tagged "near N".
  one-sided      a direction lit while the other way of the same path is
                 clearly quiet: more likely a board's own quirk than the room.
                 Drawn hollow; "one-sided" in the table.

What it cannot show exactly where a person is. A lit link means something moved in
or near its path, or (with no shape change) somewhere its signal reflects
through. Three boards give three lines; more boards give more crossings.

Time and memory: about a minute per recorded hour on a laptop for 3 boards
(longer on a Chromebook), and a few MB of memory per hour and link direction.
"""
import argparse
import datetime as dt
import glob
import html
import json
import os
import re
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_csi as A  # noqa: E402  (read_lines: reads gzip cut short by a power cut)
import tw_map  # noqa: E402  (find_boards, load_boards)
import tw_plugins  # noqa: E402  (5.0: the modules' plug-ins, modules/*/host/decode.py)
import tw_presence  # noqa: E402  (boards silent, back, restarted)

BAND = 4                # subcarriers per band
MIN_REC = 30            # records in a second to use it (at 50 frames/s)
BATCH = 200000


def parse_clock(s):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})(?::(\d{2}))?", s.strip())
    if not m:
        raise ValueError(s)
    return int(m[1]), int(m[2]), int(m[3] or 0)


def next_at(start, hms):
    """epoch of the next time this clock time comes round at or after start (local time)"""
    d = dt.datetime.fromtimestamp(start).replace(hour=hms[0], minute=hms[1], second=hms[2], microsecond=0)
    if d.timestamp() < start:
        d += dt.timedelta(days=1)
    return int(d.timestamp())


class Acc:
    """per direction: running sums of the band shape for each second of each hour"""
    def __init__(self):
        self.valid = {}             # dir -> bool mask over bins (fixed at its first batch)
        self.nbins = {}             # dir -> record length it uses
        self.hours = {}             # (dir, hour epoch) -> dict of arrays
        self.done = {}              # (dir, hour epoch) -> finished float16 arrays

    def bands(self, d):
        idx = np.flatnonzero(self.valid[d])
        n = len(idx) // BAND
        return idx[: n * BAND].reshape(n, BAND)

    def add(self, d, secs, step, q, rssi):
        a = q.astype(np.float32) * (step[:, None] / 4.0)
        if d not in self.valid:
            self.valid[d] = (q > 0).mean(axis=0) > 0.5
        bd = self.bands(d)
        if len(bd) == 0:
            return
        db = 20 * np.log10(a + 0.5)
        shp = db[:, bd].mean(axis=2)                  # records x bands
        shp -= shp.mean(axis=1, keepdims=True)        # the record's own level out
        hours = secs - secs % 3600
        for h in np.unique(hours):
            k = (d, int(h))
            if k in self.done:          # a stray second for an hour already finished
                continue
            if k not in self.hours:
                nb = shp.shape[1]
                self.hours[k] = dict(s1=np.zeros((3600, nb)), s2=np.zeros((3600, nb)),
                                     n=np.zeros(3600), r=np.zeros(3600))
            H = self.hours[k]
            m = hours == h
            i = (secs[m] - h).astype(int)
            np.add.at(H["s1"], i, shp[m]); np.add.at(H["s2"], i, shp[m] ** 2)
            np.add.at(H["n"], i, 1); np.add.at(H["r"], i, rssi[m])

    def finish(self, before=None):
        for k in [k for k in self.hours if before is None or k[1] < before]:
            H = self.hours.pop(k)
            n = np.maximum(H["n"], 1)[:, None]
            mean = H["s1"] / n
            std = np.sqrt(np.maximum(H["s2"] / n - mean * mean, 0))
            self.done[k] = dict(mean=mean.astype(np.float16), std=std.astype(np.float16),
                                n=H["n"].astype(np.int32), r=(H["r"] / n[:, 0]).astype(np.float32))


def instrument(inst, p, t_from, t_to):
    """the boards' own reports: transmit power and relaying (TWN: each board heard, once a
    second; TWS: the cabled board), firmware (TWH: hello; its board address is not kept)"""
    try:
        sec = int(p[0]) // 1_000_000_000
        if (t_from and sec < t_from) or (t_to and sec >= t_to):
            return
        f = p[2:]
        if p[1] == "TWN" and len(f) >= 10:
            inst["power"].append((sec, int(f[0]), int(f[9])))
            if len(f) >= 11:
                inst["relay"].append((sec, int(f[0]), int(f[10])))
        elif p[1] == "TWS" and len(f) >= 19:
            inst["power"].append((sec, int(f[0]), int(f[18]) or int(f[17])))
            if len(f) >= 20:
                inst["relay"].append((sec, int(f[0]), int(f[19])))
        elif p[1] == "TWH" and len(f) >= 4:
            inst["fw"].add(f"{f[2]} (built {f[3]})")
        elif p[1] == "TWV" and len(f) >= 5:        # 2.2+: each board's own (board,boot,number,fw,build)
            inst["fwb"][int(f[0])] = f"{f[3]} (built {f[4]})"
        elif p[1] == "TWX":                         # 3.4: each board's detect threshold (its report, key 6)
            for e in f[3:]:
                q = e.strip().split(":")
                if len(q) == 6 and q[1] == "6" and q[2].isdigit() and int(q[2]) & 1 and q[5]:
                    inst["detect"].setdefault(int(q[0]), set()).add(int(q[5][:2], 16) / 10)
                if len(q) == 6 and q[1] == "8" and q[2].isdigit() and int(q[2]) & 1 and q[5]:   # 3.5: low
                    inst["low"].setdefault(int(q[0]), set()).add(int(q[5][:2], 16) / 10)
        if p[1] == "TWS" and len(f) >= 35 and int(f[33]):   # 3.4: the cabled board's own word for it
            inst["detect"].setdefault(int(f[0]), set()).add(int(f[33]) / 10)
        if p[1] == "TWS" and len(f) >= 38:                   # 3.5: and its low threshold (0: off)
            inst["low"].setdefault(int(f[0]), set()).add(int(f[35]) / 10)
    except ValueError:
        pass


def fw_version_of(text):
    """'tw_node 3.4 (built ...)' -> (3, 4), or None"""
    m = re.search(r"tw_node (\d+)\.(\d+)", text or "")
    return (int(m[1]), int(m[2])) if m else None


def fw_text(inst):
    """the firmware: every board's own word (2.2+), else the cabled board's hello"""
    fwb = inst.get("fwb") or {}
    if fwb:
        same = set(fwb.values())
        if len(same) == 1:
            return f"{same.pop()} on boards {', '.join(str(b) for b in sorted(fwb))}"
        return "; ".join(f"board {b} {v}" for b, v in sorted(fwb.items()))
    return ", ".join(sorted(inst["fw"])) or "not reported in this part"


def describe(inst, epoch, settle, thr, names, layout, own, relearned=(), fixed=None, det=None, low=None,
             below=0.0, still=()):
    """-> (one line for the title, rows for "About this recording", notes for power changes)"""
    dbm = lambda q: q / 4 if q else 20.0           # 0 = never set: full power
    per, changes = {}, []
    last = {}
    for sec, b, q in sorted(inst["power"]):
        per.setdefault(b, {}).setdefault(q, 0)
        per[b][q] += 1
        if b in last and last[b] != q:
            changes.append((sec, b, dbm(last[b]), dbm(q)))
        last[b] = q
    common = {b: dbm(max(c, key=c.get)) for b, c in sorted(per.items())}
    if not common:
        power = "transmit power not reported"
    elif len(set(common.values())) == 1:
        power = f"all boards at {next(iter(common.values())):g} dBm"
    else:
        power = "boards at " + ", ".join(f"{b}: {v:g}" for b, v in common.items()) + " dBm (not all the same)"
    if changes:
        power += f" for most of the run (changed {len(changes)} time{'s' * (len(changes) != 1)}: see About)"
    rel = {}
    for sec, b, v in inst["relay"]:
        rel[b] = v
    phy = max(inst["phy"], key=inst["phy"].get) if inst["phy"] else None
    bw = ""
    if phy is not None:
        ph = int(phy)
        bw = {0: "20 MHz", 1: "40 MHz"}.get(ph & 3, f"bandwidth code {ph & 3}")
        bw += {1: ", secondary channel above", 2: ", secondary channel below"}.get((ph >> 5) & 3, "")
    kit = "?"
    try:
        kit = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "VERSION")).read().strip()
    except OSError:
        pass
    rows = [
        ("firmware", fw_text(inst)),
        ("transmit power", ", ".join(f"board {b} {v:g} dBm" for b, v in common.items()) or "not reported"),
        ("power changes", "; ".join(f"{dt.datetime.fromtimestamp(s):%H:%M:%S} board {b} {a:g} -> {c:g} dBm"
                                    for s, b, a, c in changes) or "none"),
        ("relaying", ", ".join(f"board {b} {'on' if v else 'off'}" for b, v in sorted(rel.items())) or "not reported"),
        ("channel", bw or "not reported"),
        ("layout", os.path.basename(layout) + (" kept in the run folder" if own else " as it is now (none in the run folder)")),
        ("thresholds", f"fixed: {fixed:g}x quiet for every direction (--detect)" if fixed else
         ", ".join(f"{n} {x:.2f}" for n, x in zip(names, thr))),
        ("boards' detect thresholds", ", ".join(f"board {b} " + "/".join(f"{v:g}x" for v in sorted(vs))
                                                for b, vs in sorted(inst.get("detect", {}).items()))
         or "not reported (tw_node 3.4+)"),
        ("boards' detections", ", ".join(f"{n} {c}" for n, c in det.items() if c) or "none"
         if det is not None else "not in this recording (tw_node 3.4+)"),
        ("boards' low thresholds", ", ".join(f"board {b} " + "/".join(f"{v:g}x" if v else "off" for v in sorted(vs))
                                             for b, vs in sorted(inst.get("low", {}).items()))
         or "not reported (tw_node 3.5+)"),
        ("boards' steadier than quiet", ", ".join(f"{n} {c}" for n, c in low.items() if c) or "none"
         if low is not None else "not in this recording (tw_node 3.5+)"),
        ("steadier than quiet (this page)", (f"under {below:g}x quiet for 10 s or more: " +
                                             (", ".join(f"{s['dir']} at {dt.datetime.fromtimestamp(int(epoch[s['i']])):%H:%M:%S}"
                                                        f" for {s['n']} s" for s in still) or "none"))
         if below else "off (--below 0)"),
        ("shape and quiet settle after", f"{settle:g} min"),
        ("quiet relearned", ", ".join(f"link {link} at {dt.datetime.fromtimestamp(int(epoch[i])):%H:%M:%S}"
                                      for i, link in relearned) or "none (after a lasting change, once it has settled)"),
        ("made by", f"replay.py, kit {kit}, {dt.datetime.now():%Y-%m-%d %H:%M}"),
    ]
    notes = [(s, f"board {b} power {a:g} -> {c:g} dBm") for s, b, a, c in changes]
    return power, rows, notes


def read_run(folder, t_from, t_to):
    files = sorted(glob.glob(os.path.join(folder, "csi-*.csv.gz")) + glob.glob(os.path.join(folder, "csi-*.csv")))
    if not files:
        sys.exit(f"no recording (csi-*.csv.gz) in {folder}")
    acc = Acc()
    acc.inst = dict(power=[], relay=[], fw=set(), fwb={}, phy={}, detect={}, low={})   # the instrument, as the boards report it
    acc.det = {}                # 3.4: (tx, rx) -> seconds its board marked a detection on it (TWM)
    acc.low = {}                # 3.5: (tx, rx) -> seconds its board marked it steadier than quiet
    acc.mods = {}               # 5.0: module id -> board -> {second: its plug-in's values}; None: no plug-in
    recent = {}                 # (rx, boot) -> set of record numbers seen lately (records come twice)
    pres = tw_presence.Presence()   # boards silent, back, restarted (over the whole run, cut to the page later)
    acc.presence = []
    pres_next = 0
    total = dup = 0
    t_first = None
    for path in files:
        t0 = time.time()
        buf = {}
        nrec = 0

        def flush():
            for d, (ss, st, qq, rr) in buf.items():
                acc.add(d, np.array(ss, np.int64), np.array(st, np.float32),
                        np.frombuffer(b"".join(qq), np.uint8).reshape(len(qq), -1), np.array(rr, np.float32))
            buf.clear()
        for line in A.read_lines(path):
            if line.startswith("#"):
                continue
            p = line.rstrip("\n").split(",")
            if len(p) > 3 and p[1] in tw_presence.RECORD_KINDS:
                try:
                    t_ = int(p[0]) / 1e9
                except ValueError:
                    t_ = None
                if t_ is not None:
                    pres.line(t_)
                    k = tw_presence.record_key(p[1], p[2:])
                    if k:
                        pres.feed(*k, t_)
                    if t_ >= pres_next:
                        pres_next = t_ + 1
                        acc.presence += pres.check(t_)
            if len(p) > 3 and p[1] in ("TWN", "TWS", "TWH", "TWV", "TWX"):
                instrument(acc.inst, p, t_from, t_to)
                continue
            if len(p) >= 25 and p[1] == "TWM":     # 3.4: the board's detections that second (bit tx-1)
                try:
                    sec, rx, bits = int(p[0]) // 1_000_000_000, int(p[2]), int(p[24], 16)
                except ValueError:
                    continue
                try:
                    lbits = int(p[25], 16) if len(p) >= 26 else 0      # 3.5: steadier than quiet
                except ValueError:
                    lbits = 0
                if (bits or lbits) and not ((t_from and sec < t_from) or (t_to and sec >= t_to)):
                    for tx in range(1, 17):
                        if bits >> (tx - 1) & 1:
                            acc.det.setdefault((tx, rx), set()).add(sec)
                        if lbits >> (tx - 1) & 1:
                            acc.low.setdefault((tx, rx), set()).add(sec)
                continue
            if p[1] == "TWZ":           # 5.0: a module's record, read by its plug-in
                z = tw_plugins.twz(p[2:])
                if not z:
                    continue
                try:
                    sec = int(p[0]) // 1_000_000_000
                except ValueError:
                    continue
                if (t_from and sec < t_from) or (t_to and sec >= t_to):
                    continue
                seen = recent.setdefault((z[0], z[1]), set())
                if z[2] in seen:
                    continue
                seen.add(z[2])
                byb = acc.mods.setdefault(z[3], {}).setdefault(z[0], {})
                byb[sec] = z[5]         # a plug-in's values, or None (counted)
                continue
            if len(p) != 19 or p[1] != "TWR":
                continue
            try:
                sec = int(p[0]) // 1_000_000_000
                rx, tx, recseq, boot, n, step = int(p[2]), int(p[3]), int(p[6]), int(p[7]), int(p[16]), int(p[17])
                rssi = int(p[10])
            except ValueError:
                continue
            if t_first is None:
                t_first = sec
            if (t_from and sec < t_from) or (t_to and sec >= t_to):
                continue
            seen = recent.setdefault((rx, boot), set())
            if recseq in seen:
                dup += 1
                continue
            seen.add(recseq)
            if len(seen) > 20000:
                recent[(rx, boot)] = {x for x in seen if x > recseq - 10000}
            d = (tx, rx)
            if acc.nbins.setdefault(d, n) != n or len(p[18]) != 2 * n:
                continue
            acc.inst["phy"][p[14]] = acc.inst["phy"].get(p[14], 0) + 1
            b = buf.setdefault(d, ([], [], [], []))
            b[0].append(sec); b[1].append(step); b[2].append(bytes.fromhex(p[18])); b[3].append(rssi)
            nrec += 1
            if nrec % BATCH == 0:
                flush()
        flush()
        total += nrec
        if acc.hours:       # hours wholly before this file's last hour are complete
            last = max(h for _, h in acc.hours)
            acc.finish(before=last)
        print(f"  {os.path.basename(path)}: {nrec:,} records ({time.time() - t0:.0f} s)", file=sys.stderr)
    acc.finish()
    if pres.t_line is not None:
        acc.presence += pres.check(pres.t_line)
    acc.presence_holes = pres.holes
    if not acc.done:
        sys.exit("no tw_node records (TWR lines) in that part of the run")
    return acc, total, dup, t_first


def presence_text(events, t0, t1, most=40):
    """the boards' silences and restarts (tw_presence.py) within [t0, t1): -> (About rows, timeline notes)"""
    clk = tw_presence.clock
    ev = sorted(events, key=lambda e: e["t"])
    start = min((e["t"] for e in ev if e["kind"] == "first"), default=None)
    said, notes, open_ = {}, [], {}
    for e in ev:
        b, t = e["board"], e["t"]
        if e["kind"] == "first":
            if start is not None and t - start > 60 and t0 <= t < t1:
                said.setdefault(b, []).append(f"first heard {clk(t)}")
                notes.append((t, f"board {b} first heard"))
        elif e["kind"] == "silent":
            open_[b] = t
        elif e["kind"] == "back":
            s0 = open_.pop(b, e["since"])
            if t >= t0 and s0 < t1:
                said.setdefault(b, []).append(
                    f"silent {clk(s0)} to {clk(t)} ({tw_presence.span(t - s0)}, "
                    + ("restarted)" if e["restarted"] else "kept running: out of reach?)"))
                if s0 >= t0:
                    notes.append((s0, f"board {b} silent"))
                if t < t1:
                    notes.append((t, f"board {b} back" + (" (restarted)" if e["restarted"] else "")))
        elif e["kind"] == "restart" and t0 <= t < t1:
            said.setdefault(b, []).append(f"restarted {clk(t)} (silent {tw_presence.span(e['gap'])})")
            notes.append((t, f"board {b} restarted"))
    for b, s0 in open_.items():
        if s0 < t1:
            said.setdefault(b, []).append(f"silent from {clk(s0)} to the end of the recording")
            if s0 >= t0:
                notes.append((s0, f"board {b} silent"))
    if not ev:
        return [], []
    notes.sort()
    text = "; ".join(f"board {b}: " + ", ".join(v) for b, v in sorted(said.items())) or \
        f"none: every board sent throughout (silent = no new record for {tw_presence.SILENT_S} s)"
    if len(notes) > most:
        text += f" (the first {most} of {len(notes)} marked on the timeline)"
    return [("boards silent or restarted", text)], notes[:most]


def assemble(acc):
    """-> seconds index (epoch per index), segments, and per direction arrays over it"""
    dirs = sorted({d for d, _ in acc.done})
    hours = sorted({h for _, h in acc.done})
    n_all = np.zeros((len(hours), 3600))
    for (d, h), D in acc.done.items():
        n_all[hours.index(h)] += D["n"]
    # keep from the first to the last second with records, hour by hour
    keep = []
    for hi, h in enumerate(hours):
        have = np.flatnonzero(n_all[hi] > 0)
        keep.append((h, int(have[0]), int(have[-1]) + 1) if len(have) else None)
    keep = [k for k in keep if k]
    epoch = np.concatenate([np.arange(h + a, h + b) for h, a, b in keep])
    nb = {d: acc.done[next(k for k in acc.done if k[0] == d)]["std"].shape[1] for d in dirs}
    out = {}
    for d in dirs:
        parts = {f: [] for f in ("mean", "std", "n", "r")}
        for h, a, b in keep:
            D = acc.done.get((d, h))
            for f in parts:
                if D is None:
                    shape = (b - a, nb[d]) if f in ("mean", "std") else (b - a,)
                    parts[f].append(np.zeros(shape, np.float32))
                else:
                    parts[f].append(D[f][a:b].astype(np.float32))
        out[d] = {f: np.concatenate(v) for f, v in parts.items()}
    # segments: runs of consecutive seconds
    br = np.flatnonzero(np.diff(epoch) != 1) + 1
    starts = np.concatenate([[0], br]); ends = np.concatenate([br, [len(epoch)]])
    segs = [(int(a), int(b)) for a, b in zip(starts, ends)]
    return dirs, epoch, segs, out


def recent_usual(mean, ok, epoch, settle):
    """per second, the link's usual shape lately: the median of the 2 x `settle` seconds
    before it, ending a minute earlier (so a change does not count against itself). A
    median turns once the new state fills half its window, so a change counts as usual
    `settle` (+1 minute) after it happened. Worked out every 30 s; where there is too
    little before (the start of the run, after a gap), the median of what comes after
    stands in."""
    base = np.full(mean.shape, np.nan, np.float32)
    lag, every = 60, 30
    for g in range(0, len(epoch), every):
        t = epoch[g]
        a, b = np.searchsorted(epoch, t - lag - 2 * settle), np.searchsorted(epoch, t - lag)
        w = np.flatnonzero(ok[a:b]) + a
        if len(w) < 60:
            a, b = g, np.searchsorted(epoch, t + settle)
            w = np.flatnonzero(ok[a:b]) + a
        if len(w) >= 10:
            base[g:g + every] = np.median(mean[w], axis=0)
    return base


def usable(o):
    """the seconds of a direction with enough records to use"""
    ok = o["n"] >= MIN_REC
    if ok.sum() < 60:
        ok = o["n"] >= max(5, np.percentile(o["n"], 50) * 0.6)
    return ok


def measures(dirs, out, epoch, settle):
    loss, shape, rssi = {}, {}, {}
    for d in dirs:
        o = out[d]
        ok = usable(o)
        base = recent_usual(o["mean"], ok, epoch, settle)
        sh = np.sqrt(((o["mean"] - base) ** 2).mean(axis=1))
        expect = max(np.percentile(o["n"], 95), 1)
        shape[d] = np.where(ok, sh, np.nan)
        loss[d] = np.clip(1 - o["n"] / expect, 0, 1) * 100
        rssi[d] = np.where(o["n"] > 0, o["r"], np.nan)
    return loss, shape, rssi


def loudness(dirs, out, epoch, settle, steps):
    """per second and direction, how much the shape fluctuated within the second, in times
    its quiet level: each band's median over the scene. The run is split into scenes at
    the link's lasting changes (find_steps); the seconds after a change keep the scene
    before's quiet level until the change counts as usual (`settle` + 1 minute after it,
    as the shape mark), then the new scene's own median takes over. A scene too short to
    learn from (under a minute of usable seconds after that) keeps the one before.
    -> (size, [(index, link) where a link's quiet level was relearned])"""
    lag = 60
    size, relearned = {}, set()
    for d in dirs:
        o = out[d]
        ok, std = usable(o), o["std"]
        flat = np.ones(std.shape[1], np.float32)
        whole = np.median(std[ok], axis=0) if ok.any() else flat
        link = f"{min(d)}-{max(d)}"
        cuts = sorted({s["i"] for s in steps if s["link"] == link})
        bounds = [0] + cuts + [len(epoch)]
        ref = np.empty_like(std)
        prev = None
        for k in range(len(bounds) - 1):
            a, b = bounds[k], bounds[k + 1]
            learn = a if k == 0 else min(b, int(np.searchsorted(epoch, epoch[a] + lag + settle)))
            w = np.flatnonzero(ok[learn:b]) + learn
            r = np.median(std[w], axis=0) if len(w) >= 60 else (prev if prev is not None else whole)
            ref[a:learn] = prev if prev is not None else whole
            ref[learn:b] = r
            if k > 0 and len(w) >= 60:
                relearned.add((learn, link))
            prev = r
        s = (std / np.maximum(ref, 1e-3)).mean(axis=1)
        size[d] = np.where(ok, s, np.nan)
    return size, sorted(relearned)


def find_events(dirs, epoch, size, fixed=None):
    S = np.array([np.nan_to_num(size[d], nan=1.0) for d in dirs])
    hours = epoch - epoch % 3600
    thr = []
    for k, d in enumerate(dirs):
        best = None
        for h in np.unique(hours):
            x = S[k][(hours == h) & ~np.isnan(size[d])]
            if len(x) < 1200:
                continue
            p90 = np.percentile(x, 90)
            if best is None or p90 < best[0]:
                med = np.median(x)
                mad = 1.4826 * np.median(np.abs(x - med))
                # the rare top of a quiet hour, but never above its usual spread x20:
                # a long event in a short run must not raise its own threshold
                best = (p90, min(np.percentile(x, 99.9), med + 20 * mad))
        thr.append(max(best[1] if best else 1.5, 1.3))
    thr = np.full(len(dirs), float(fixed)) if fixed else np.array(thr)
    R = S / thr[:, None]
    hit = (R > 1).any(axis=0)
    ev = []
    for i in np.flatnonzero(hit):
        if ev and epoch[i] - epoch[ev[-1][1]] <= 15:
            ev[-1][1] = i
        else:
            ev.append([i, i])
    keep = []
    for a, b in ev:
        if hit[a:b + 1].sum() >= 2 or R[:, a:b + 1].max() >= 1.5:
            pk = np.nanmax(S[:, a:b + 1], axis=1)
            keep.append(dict(i=int(a), j=int(b), pk=[round(float(x), 1) for x in pk],
                             lit=[bool(x > t) for x, t in zip(pk, thr)]))
    return keep, thr


def find_still(dirs, epoch, size, below, hold=10):
    """3.5: stretches where a direction is steadier than quiet: under `below` times its quiet
    level for `hold` seconds or more (seconds without data neither count nor break one) ->
    [dict(d, dir, i, j, n seconds, lo: its median)]"""
    out = []
    if not below:
        return out
    for k, d in enumerate(dirs):
        x = size[d]
        i, n = 0, len(x)
        while i < n:
            if np.isnan(x[i]) or x[i] >= below:
                i += 1
                continue
            j = last = i
            while j < n and (np.isnan(x[j]) or x[j] < below):
                if not np.isnan(x[j]):
                    last = j
                j += 1
            secs = int(epoch[last] - epoch[i]) + 1
            if secs >= hold:
                v = x[i:last + 1]
                out.append(dict(d=k, dir=f"{d[0]}-{d[1]}", i=int(i), j=int(last), n=secs,
                                lo=round(float(np.nanmedian(v)), 2)))
            i = j
    return sorted(out, key=lambda s: s["i"])


def board_marks(dirs, size, thr):
    """per second: the board everything lit is near (0: none), and the directions lit one
    way only. Lit = past the direction's event threshold within the last 3 seconds.
    Near board X: everything lit touches X, on at least two of its paths, at least one of
    them lit both ways, and a path away from X is seen and quiet. One-sided: a direction
    lit while the other way of the same path is seen and clearly quiet (under a third of
    the way from quiet to its own threshold: thresholds differ, and a real change that
    just misses the other way's is not one-sided). Both hold for 3 seconds or more."""
    S = np.array([np.nan_to_num(size[d], nan=0.0) for d in dirs])
    seen = np.array([~np.isnan(size[d]) for d in dirs])
    thr = np.asarray(thr)[:, None]
    lit = S > thr
    lit3 = lit.copy()
    lit3[:, 1:] |= lit[:, :-1]
    lit3[:, 2:] |= lit[:, :-2]
    part = (S - 1) / np.maximum(thr - 1, 0.05)        # 0 quiet .. 1 at the threshold
    part3 = part.copy()
    part3[:, 1:] = np.maximum(part3[:, 1:], part[:, :-1])
    part3[:, 2:] = np.maximum(part3[:, 2:], part[:, :-2])

    def lasting(m, n=3):                # keep only runs of n seconds or more
        out = np.zeros_like(m)
        i = 0
        while i < len(m):
            if m[i]:
                j = i
                while j < len(m) and m[j] == m[i]:
                    j += 1
                if j - i >= n:
                    out[i:j] = m[i:j]
                i = j
            else:
                i += 1
        return out
    k = {d: i for i, d in enumerate(dirs)}
    one = np.zeros_like(lit3)
    for d, i in k.items():
        j = k.get((d[1], d[0]))
        if j is not None:
            one[i] = lasting(lit3[i] & (part3[j] < 1 / 3) & seen[j])
    near = np.zeros(S.shape[1], int)
    for x in sorted({b for d in dirs for b in d}):
        away = [k[d] for d in dirs if x not in d]
        partners = sorted({b for d in dirs for b in d if x in d and b != x})
        if not away or len(partners) < 2:
            continue
        quiet_away = ~lit3[away].any(axis=0) & seen[away].any(axis=0)
        n_lit = sum((lit3[k[(x, p)]] if (x, p) in k else 0) | (lit3[k[(p, x)]] if (p, x) in k else 0)
                    for p in partners)
        both = np.zeros(S.shape[1], bool)
        for p in partners:
            if (x, p) in k and (p, x) in k:
                both |= lit3[k[(x, p)]] & lit3[k[(p, x)]]
        near[quiet_away & (n_lit >= 2) & both] = x
    return lasting(near), one


def find_peaks(dirs, epoch, size, loss, events, near):
    """inside an event of 2 minutes or more (a stretch: a link that stays restless), the
    moments that rise well above the stretch's own recent level: at least two directions
    at 1.8 x their level of the 5 minutes before (ending 30 s earlier), or a jump in loss
    of 20 points. A peak with only one direction's loss behind it is marked weak."""
    S = np.array([size[d] for d in dirs])
    L = np.array([loss[d] for d in dirs])
    for e in events:
        i0, j0 = e["i"], e["j"]
        if epoch[j0] - epoch[i0] < 120:
            continue
        e["stretch"] = True
        med = np.nanmedian(S[:, i0:j0 + 1], axis=1)
        k = int(np.nanargmax(med))
        e["level"] = [k, round(float(med[k]), 1)]
        hits = []
        for i in range(i0, j0 + 1):
            a = int(np.searchsorted(epoch, epoch[i] - 300)); b = int(np.searchsorted(epoch, epoch[i] - 30))
            if b <= a:
                continue
            with np.errstate(all="ignore"):
                lev = np.nanmedian(S[:, a:b], axis=1)
                levl = np.nanmedian(L[:, a:b], axis=1)
            up = {d for d in range(len(dirs)) if S[d, i] > 1.3 and S[d, i] >= 1.8 * lev[d]}
            lj = {d for d in range(len(dirs)) if L[d, i] - levl[d] >= 20}
            if len(up) >= 2 or lj:
                hits.append((i, up, lj))
        subs = []
        for i, up, lj in hits:
            if subs and epoch[i] - epoch[subs[-1]["j"]] <= 15:
                s = subs[-1]; s["j"] = i; s["up"] |= up; s["lj"] |= lj
            else:
                subs.append(dict(i=i, j=i, up=set(up), lj=set(lj)))
        e["subs"] = []
        for s in subs:
            if epoch[s["j"]] - epoch[s["i"]] < 2:
                continue
            seg = near[s["i"]:s["j"] + 1]
            vals, cnt = np.unique(seg[seg > 0], return_counts=True)
            e["subs"].append(dict(i=s["i"], j=s["j"], up=sorted(s["up"]), lj=sorted(s["lj"]),
                                  pk=[round(float(np.nanmax(S[d, s["i"]:s["j"] + 1])), 1) for d in range(len(dirs))],
                                  weak=not s["up"] and len(s["lj"]) == 1,
                                  near=int(vals[cnt.argmax()]) if len(vals) and cnt.max() >= 2 else 0))


def read_camera(folder, epoch):
    """a watch run's camera (watch.sh): its events (detect/events.csv, with your label and
    note) and the frames kept around them (detect/events/<event>/*.jpg, one a second, named
    by the time); the frames are linked from the page, not copied into it"""
    import csv
    det = os.path.join(folder, "detect")
    events, frames = [], []
    try:
        rows = list(csv.DictReader(open(os.path.join(det, "events.csv"))))
    except OSError:
        return events, frames

    def index(t):
        i = int(np.searchsorted(epoch, t))
        for k in (i, i - 1):
            if 0 <= k < len(epoch) and abs(int(epoch[k]) - t) <= 1:
                return k
        return None
    for r in rows:
        eid = (r.get("event") or "").strip()
        try:
            t0 = int(dt.datetime.strptime(eid, "%Y%m%d-%H%M%S").timestamp())
            h, m, s = (int(x) for x in r.get("end", "").split(":"))
            end = dt.datetime.fromtimestamp(t0).replace(hour=h, minute=m, second=s)
            t1 = int(end.timestamp()) + (86400 if end.timestamp() < t0 else 0)
        except ValueError:
            continue
        i = int(np.searchsorted(epoch, t0)); j = int(np.searchsorted(epoch, t1))
        if i >= len(epoch) or j <= 0:
            continue
        events.append(dict(i=i, j=max(i, min(j, len(epoch) - 1)), event=eid, kind=r.get("kind", ""),
                           label=r.get("label", "").strip(), note=r.get("note", "").strip()))
        for f in sorted(glob.glob(os.path.join(det, "events", eid, "*.jpg"))):
            try:
                tf = int(dt.datetime.strptime(os.path.basename(f)[:15], "%Y%m%d-%H%M%S").timestamp())
            except ValueError:
                continue
            k = index(tf)
            if k is not None:
                frames.append((k, os.path.relpath(f, folder)))
    frames = sorted(set(frames))
    return events, [dict(i=k, src=src) for k, src in frames]


def find_steps(dirs, epoch, out, rssi):
    """links whose average shape steps by >= 1 dB, or whose RSSI steps by >= 3 dB, in both
    directions, and stays"""
    steps = []
    pairs = sorted({tuple(sorted(d)) for d in dirs})
    W, G, C = 300, 30, 10           # window, guard, grid (s)
    for a, b in pairs:
        ds = [d for d in ((a, b), (b, a)) if d in out]
        mean = {d: out[d]["mean"] for d in ds}
        ok = {d: out[d]["n"] >= MIN_REC for d in ds}
        grid = np.arange(W + G, len(epoch) - W - G, C)
        score = np.zeros(len(grid)); rscore = np.zeros(len(grid))
        for gi, i in enumerate(grid):
            if epoch[i + W + G] - epoch[i - W - G] != 2 * (W + G):
                continue                        # a gap in the recording: no step across it
            sc, rs = [], []
            for d in ds:
                pre = ok[d][i - W - G:i - G]; post = ok[d][i + G:i + W + G]
                if pre.sum() < 60 or post.sum() < 60:
                    sc = []
                    break
                m0 = np.median(mean[d][i - W - G:i - G][pre], axis=0)
                m1 = np.median(mean[d][i + G:i + W + G][post], axis=0)
                sc.append(float(np.sqrt(((m1 - m0) ** 2).mean())))
                rs.append(float(np.median(rssi[d][i + G:i + W + G][post]) - np.median(rssi[d][i - W - G:i - G][pre])))
            if sc:
                score[gi] = min(sc)
                rscore[gi] = min(abs(x) for x in rs) if all(x > 0 for x in rs) or all(x < 0 for x in rs) else 0
        both = np.maximum(score / 1.0, rscore / 3.0)      # >= 1: a lasting change
        for gi in np.flatnonzero(both >= 1.0):
            lo, hi = max(0, gi - W // C), min(len(both), gi + W // C + 1)
            if both[gi] < both[lo:hi].max():
                continue
            i = int(grid[gi])
            # the second it happened: where the distance from "before" first passes halfway
            d0 = ds[0]
            pre = ok[d0][i - W - G:i - G]
            if score[gi] >= 1.0:
                m0 = np.median(mean[d0][i - W - G:i - G][pre], axis=0)
                dist = np.sqrt(((mean[d0][i - G:i + G + W // 2] - m0) ** 2).mean(axis=1))
                half = score[gi] / 2
            else:
                dist = np.abs(rssi[d0][i - G:i + G + W // 2] - np.median(rssi[d0][i - W - G:i - G][pre]))
                half = rscore[gi] / 2
            dist[~ok[d0][i - G:i + G + W // 2]] = np.nan
            past = np.nan_to_num(dist) >= half
            cross = np.flatnonzero(past[:-2] & past[1:-1] & past[2:])
            at = i - G + int(cross[0]) if len(cross) else i
            dr = [np.nanmean(rssi[d][i + G:i + W + G]) - np.nanmean(rssi[d][i - W - G:i - G]) for d in ds]
            steps.append(dict(i=at, link=f"{a}-{b}", db=round(score[gi], 1), rssi=round(float(np.nanmean(dr)), 1)))
    steps.sort(key=lambda s: s["i"])
    merged = []                     # one step per link within the window (a plateau ties)
    for s in steps:
        m = next((m for m in merged if m["link"] == s["link"] and s["i"] - m["i"] <= W), None)
        if m is None:
            merged.append(s)
        elif (s["db"], abs(s["rssi"])) > (m["db"], abs(m["rssi"])):
            m.update(db=s["db"], rssi=s["rssi"])
    return merged


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--title")
    ap.add_argument("--from", dest="t_from", help="HH:MM: start here")
    ap.add_argument("--to", dest="t_to", help="HH:MM: stop here")
    ap.add_argument("--note", action="append", default=[], help='"HH:MM[:SS] text": a mark of your own')
    ap.add_argument("--out", help="the page to write (default RUN_FOLDER/replay.html)")
    ap.add_argument("--settle", type=float, default=15, metavar="MIN",
                    help="minutes after which a new state counts as usual (the orange mark clears); default 15")
    ap.add_argument("--view", choices=("waves", "lines"), default="waves",
                    help="how the page opens: waves (each board a beacon, a fan per path) or lines (one line per direction)")
    ap.add_argument("--detect", type=float, metavar="X",
                    help="one fixed event threshold for every direction, X times its quiet level (1.1-20)")
    ap.add_argument("--below", type=float, default=0.5, metavar="X",
                    help="steadier than quiet: under X times quiet for 10 s or more (default 0.5; 0: off)")
    ap.add_argument("--serve", action="store_true",
                    help="serve the page (and its camera frames) to the computers at home, at a link with a random part")
    ap.add_argument("--port", type=int, default=8000, help="the port for --serve (default 8000)")
    ap.add_argument("--hours", type=float, default=2, help="--serve stops after this long (default 2)")
    ap.add_argument("--serve-only", action="store_true",
                    help="serve the page already written (RUN_FOLDER/replay.html, or --out), without making it again")
    a = ap.parse_args()
    folder = os.path.abspath(os.path.expanduser(a.folder))
    if a.detect is not None and not 1.1 <= a.detect <= 20:
        sys.exit("--detect X: 1.1 to 20 (times the quiet level)")
    if a.below and not 0.05 <= a.below <= 0.95:
        sys.exit("--below X: 0.05 to 0.95 (times the quiet level), or 0 (off)")
    if a.serve_only:                    # the page as it was last written: no reading of the run
        dest = os.path.abspath(os.path.expanduser(a.out)) if a.out else os.path.join(folder, "replay.html")
        if not os.path.isfile(dest):
            sys.exit(f"no page to serve: {dest} (make it first: replay.py {a.folder} --serve)")
        made = dt.datetime.fromtimestamp(os.path.getmtime(dest))
        print(f"{dest}  (made {made:%Y-%m-%d %H:%M})")
        serve(dest, folder, a.port, a.hours)
        return
    title = a.title
    if title is None:
        if sys.stdin.isatty():
            try:
                title = input("Title for the page [Link replay]: ").strip()
            except EOFError:
                title = ""
        title = title or "Link replay"

    layout = tw_map.find_boards(folder)
    boards, marks = tw_map.load_boards(layout)
    if not boards:
        sys.exit("no boards.csv (in the run folder, or the one you keep: tw_layout.py path); see tw_map.py for the format")
    own = os.path.dirname(os.path.abspath(layout)) == folder
    if not own:
        print(f"note: no layout kept in the run folder; drawn with {layout} as it is now", file=sys.stderr)

    # the run's first second, to place --from/--to/--note
    first = None
    files = sorted(glob.glob(os.path.join(folder, "csi-*.csv*")))
    for line in A.read_lines(files[0]) if files else []:
        m = re.match(r"(\d{19}),TW", line)
        if m:
            first = int(m[1]) // 1_000_000_000
            break
    if first is None:
        sys.exit(f"no tw_node records in {folder}")
    t_from = next_at(first, parse_clock(a.t_from)) if a.t_from else None
    t_to = next_at(t_from or first, parse_clock(a.t_to)) if a.t_to else None

    print(f"reading {folder}" + (f" from {a.t_from}" if a.t_from else "") + (f" to {a.t_to}" if a.t_to else ""), file=sys.stderr)
    acc, total, dup, _ = read_run(folder, t_from, t_to)
    dirs, epoch, segs, out = assemble(acc)
    loss, shape, rssi = measures(dirs, out, epoch, a.settle * 60)
    steps = find_steps(dirs, epoch, out, rssi)
    size, relearned = loudness(dirs, out, epoch, a.settle * 60, steps)
    events, thr = find_events(dirs, epoch, size, a.detect)
    # 3.4: the boards' own detections, as runs [first, last] of seconds per direction
    pos = {int(t): i for i, t in enumerate(epoch)}

    def runs_of(marks):                 # seconds per direction -> runs [first, last] (index), and counts
        all_runs, count = [], {}
        for d in dirs:
            idx = sorted(pos[t] for t in marks.get(d, ()) if t in pos)
            runs = []
            for i in idx:
                if runs and i - runs[-1][1] <= 1:
                    runs[-1][1] = i
                else:
                    runs.append([i, i])
            all_runs.append(runs)
            count[f"{d[0]}-{d[1]}"] = len(runs)
        return all_runs, count
    fws = [fw_version_of(v) or (0, 0) for v in acc.inst["fwb"].values()]
    det_runs, det_count = runs_of(acc.det)
    has_det = any(len(p) for p in acc.det.values()) or any(v >= (3, 4) for v in fws)
    low_runs, low_count = runs_of(acc.low)     # 3.5: the boards' steadier-than-quiet marks
    has_low = any(len(p) for p in acc.low.values()) or any(v >= (3, 5) for v in fws)
    still = find_still(dirs, epoch, size, a.below)
    for e in events:                    # an event the boards detected in too
        e["boards"] = any(a_ <= e["j"] and b_ >= e["i"] for runs in det_runs for a_, b_ in runs)
    near, one = board_marks(dirs, size, thr)
    for e in events:                    # an event mostly near one board says so
        seg = near[e["i"]:e["j"] + 1]
        vals, cnt = np.unique(seg[seg > 0], return_counts=True)
        if len(vals) and cnt.max() >= max(2, 0.25 * len(seg)):
            e["near"] = int(vals[cnt.argmax()])
    find_peaks(dirs, epoch, size, loss, events, near)
    cam_events, cam_frames = read_camera(folder, epoch)
    names = [f"{tx}-{rx}" for tx, rx in dirs]
    power, about, power_notes = describe(acc.inst, epoch, a.settle, thr, names, layout, own, relearned,
                                         a.detect, det_count if has_det else None, low_count if has_low else None,
                                         a.below, still)

    notes = []
    for s in a.note:
        m = re.match(r"\s*(\d{1,2}:\d{2}(?::\d{2})?)\s*(.*)", s)
        if not m:
            print(f"note skipped (start it with HH:MM): {s}", file=sys.stderr)
            continue
        t = next_at(int(epoch[0]) - 3600, parse_clock(m[1]))
        i = int(np.searchsorted(epoch, t))
        if i < len(epoch) and abs(int(epoch[i]) - t) <= 60:
            notes.append(dict(i=i, label=m[2] or m[1]))
        else:
            print(f"note outside the recorded part, skipped: {s}", file=sys.stderr)
    # a survey's own marks (m: placement.csv, one row per link) and boards moved (moves.csv)
    import csv
    for name, text in (("placement.csv", lambda r: r.get("label", "")),
                       ("moves.csv", lambda r: f"board {r['board']} moved to {r['x_ft']},{r['y_ft']}")):
        seen = set()
        try:
            for r in csv.DictReader(open(os.path.join(folder, name))):
                try:
                    t = int(float(r["time"]))
                    label = text(r)
                except (KeyError, ValueError):
                    continue
                if (t, label) in seen or not label:
                    continue
                seen.add((t, label))
                i = int(np.searchsorted(epoch, t))
                if i < len(epoch) and abs(int(epoch[i]) - t) <= 60:
                    notes.append(dict(i=i, label=label))
        except OSError:
            pass
    for t_, label in power_notes:       # the instrument changed during the run
        i = int(np.searchsorted(epoch, t_))
        if i < len(epoch):
            notes.append(dict(i=i, label=label))
    pres_about, pres_notes = presence_text(acc.presence, int(epoch[0]), int(epoch[-1]) + 1)
    for t_, label in pres_notes:        # a board went silent, came back, restarted
        i = int(np.searchsorted(epoch, t_))
        if i < len(epoch):
            notes.append(dict(i=i, label=label))
    notes.sort(key=lambda n: n["i"])

    scene = ""
    sp = os.path.join(folder, "scene.txt")
    if os.path.exists(sp):
        lines = open(sp, errors="replace").read().strip().splitlines()
        scene = lines[0][:160] if lines else ""

    def module_data(mods, epoch):
        """5.0: per module and board, its plug-in's SERIES (0-100 of its range, -1: none), its
        COLUMNS (whole numbers), and its event and alert seconds, on the page's seconds"""
        pos_ = {int(t): i for i, t in enumerate(epoch)}
        out_, about_ = [], []
        for mid in sorted(mods):
            pl = tw_plugins.load().get(mid)
            per = mods[mid]
            if pl is None or not getattr(pl, "SERIES", None):    # nothing to draw over time: counted
                about_.append((f"{pl.TITLE} ({pl.NAME}, module {mid})" if pl else f"module {mid}",
                               ("" if pl else "no plug-in: ") + ", ".join(
                                   f"board {b} {len(v)} records" for b, v in sorted(per.items()))))
                continue
            ser, cols = pl.SERIES, getattr(pl, "COLUMNS", [])
            ev_k, al_k = getattr(pl, "EVENT", None), getattr(pl, "ALERT", None)
            bl = []
            for b in sorted(per):
                sv, cv = [-1] * len(epoch), [[None] * len(epoch) for _ in cols]
                ev, al = ["0"] * len(epoch), ["0"] * len(epoch)
                for t, v in per[b].items():
                    i = pos_.get(t)
                    if i is None or v is None:
                        continue
                    x = v.get(ser["key"])
                    if x is not None:
                        sv[i] = int(round(min(max((x - ser["lo"]) / (ser["hi"] - ser["lo"]), 0), 1) * 100))
                    for k, c in enumerate(cols):
                        y = v.get(c["key"])
                        cv[k][i] = None if y is None else round(y)
                    if ev_k and v.get(ev_k):
                        ev[i] = "1"
                    if al_k and v.get(al_k):
                        al[i] = "1"
                bl.append(dict(id=str(b), s=sv, c=cv, ev="".join(ev), al="".join(al),
                               n_ev=ev.count("1"), n=len(per[b])))
            out_.append(dict(id=mid, name=pl.NAME, title=pl.TITLE, label=ser["label"], unit=ser["unit"],
                             lo=ser["lo"], hi=ser["hi"], ev=getattr(pl, "EVENT_NAME", ev_k) if ev_k else None,
                             alert=getattr(pl, "ALERT_TEXT", al_k) if al_k else None,
                             cols=[dict(label=c["label"], unit=re.sub(r"\{[^}]*\}", "", c["fmt"]).strip(),
                                        sign="+" in c["fmt"]) for c in cols], boards=bl))
            about_.append((f"{pl.TITLE} ({pl.NAME}, module {mid})", ", ".join(
                f"board {x['id']}: {x['n']} s, {x['n_ev']} with a {getattr(pl, 'EVENT_NAME', 'event')}"
                for x in bl)))
        return out_, about_
    modules, mod_about = module_data(acc.mods, epoch)
    about = list(about) + mod_about + pres_about

    def q(x, k, mx):
        return np.where(np.isnan(x), -1, np.clip(np.round(x * k), 0, mx)).astype(int).tolist()
    loc = lambda t: dt.datetime.fromtimestamp(int(t))
    span = f"{loc(epoch[0]):%Y-%m-%d %H:%M} to {loc(epoch[-1]):%H:%M}"
    data = dict(
        title=title, view=a.view,
        about=about, camera=dict(events=cam_events, frames=cam_frames),
        sub=" · ".join(x for x in [os.path.basename(folder), span, f"{len(boards)} boards", power, scene,
                                    "" if own else "layout as it is now (none kept in the run folder)"] if x),
        segs=[dict(a=a_, n=b_ - a_, t=int(epoch[a_]),
                   off=int(loc(epoch[a_]).astimezone().utcoffset().total_seconds())) for a_, b_ in segs],
        dirs=names,
        size=[q(size[d], 20, 400) for d in dirs],
        loss=[q(loss[d], 1, 100) for d in dirs],
        shape=[q(shape[d], 10, 300) for d in dirs],
        events=[dict(n=k + 1, **e) for k, e in enumerate(events)],
        near=near.tolist(), one=["".join("1" if x else "0" for x in row) for row in one],
        det=det_runs if has_det else None,
        low=low_runs if has_low else None, still=still, below=a.below,
        steps=steps, notes=notes, modules=modules,
        boards=[dict(id=str(k), x=v[0], y=v[1], label=v[3]) for k, v in sorted(boards.items())],
        marks=[dict(x=m[1], y=m[2], label=m[3]) for m in marks],
    )
    page = PAGE.replace("__TITLE__", html.escape(title)).replace("__SETTLE__", f"{a.settle:g}").replace(
        "__DATA__", json.dumps(data, separators=(",", ":")).replace("</", "<\\/"))
    dest = a.out or os.path.join(folder, "replay.html")
    with open(dest, "w") as f:
        f.write(page)

    print(f"\n{dest}  ({os.path.getsize(dest) // 1024} KB)  layout: {layout}")
    print(f"{total:,} records ({dup:,} second copies skipped); {len(names)} directions; "
          f"{len(epoch) // 3600} h {len(epoch) % 3600 // 60} min in {len(segs)} part(s)")
    print(f"thresholds: fixed {a.detect:g}x quiet (--detect)" if a.detect else
          "thresholds: " + "  ".join(f"{n} {t:.2f}" for n, t in zip(names, thr)))
    if has_det:
        both = sum(1 for e in events if e["boards"])
        print("the boards' detections: " + ("  ".join(f"{n} {c}" for n, c in det_count.items() if c) or "none")
              + f"; {both} of {len(events)} events have one")
    if has_low:
        print("the boards' steadier than quiet: " + ("  ".join(f"{n} {c}" for n, c in low_count.items() if c) or "none"))
    if a.below:
        print(f"steadier than quiet (this page, under {a.below:g}x for 10 s+): " + (", ".join(
            f"{s['dir']} {loc(epoch[s['i']]):%H:%M:%S} {s['n']} s ({s['lo']:g}x)" for s in still) or "none"))
    nb = {x: int((near == x).sum()) for x in np.unique(near[near > 0])}
    print(power)
    if cam_events:
        print(f"camera: {len(cam_events)} watch events, {len(cam_frames)} frames linked "
              f"(the page shows them while it sits in this folder)")
    for e in events:
        if e.get("stretch"):
            print(f"stretch {loc(epoch[e['i']]):%H:%M:%S}, {int(epoch[e['j']] - epoch[e['i']]) + 1} s: "
                  f"{names[e['level'][0]]} restless ({e['level'][1]}x quiet); peaks inside: "
                  + (", ".join(f"{loc(epoch[s['i']]):%H:%M:%S}" + (" (weak)" if s["weak"] else "") for s in e["subs"]) or "none"))
    print(f"{len(events)} events" + "".join(f"; near board {x}: {n} s" for x, n in nb.items())
          + "; lasting changes:" + ("" if steps else " none"))
    for s in steps:
        print(f"  {loc(epoch[s['i']]):%H:%M:%S}  link {s['link']}: shape {s['db']} dB, RSSI {s['rssi']:+.1f} dB")
    for i, link in relearned:
        print(f"  {loc(epoch[i]):%H:%M:%S}  link {link}: quiet level relearned from the new scene")
    if a.serve:
        serve(dest, folder, a.port, a.hours)


def serve(page, folder, port, hours):
    """serve the page and the camera's frames (detect/events/<event>/<frame>.jpg, beside it in
    the run folder), nothing else, under /<random part>/, to the computers at home"""
    import http.server
    import secrets
    import socket
    import threading
    if os.path.dirname(os.path.abspath(page)) != folder:
        print("note: the page is not in the run folder (--out): served without the camera's frames", file=sys.stderr)
    key = secrets.token_urlsafe(6)
    name = os.path.basename(page)
    frames = os.path.realpath(os.path.join(folder, "detect", "events"))

    class Page(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            path = self.path.split("?")[0]
            pre = f"/{key}/"
            if not path.startswith(pre):
                return self.send_error(404)
            rel = path[len(pre):] or name
            if rel == name:
                f, kind = page, "text/html; charset=utf-8"
            else:
                f = os.path.realpath(os.path.join(folder, rel))
                if not (rel.startswith("detect/events/") and f.startswith(frames + os.sep) and f.endswith(".jpg")
                        and os.path.isfile(f)):
                    return self.send_error(404)
                kind = "image/jpeg"
            try:
                body = open(f, "rb").read()
            except OSError:
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def handle(self):
            # a browser that tries an encrypted connection first (https; Chrome's "Always use secure
            # connections") sends a TLS hello, which this plain server cannot answer: say so, once
            try:
                first = self.connection.recv(1, socket.MSG_PEEK)
            except OSError:
                return
            if first == b"\x16":
                print(f"  {time.strftime('%H:%M:%S')}  from {self.client_address[0]}  an ENCRYPTED (https) attempt: "
                      "this server speaks plain http. Open the link as http://..., or turn off the browser's "
                      "\"Always use secure connections\"", flush=True)
                return
            super().handle()

        def log_error(self, *args):          # log_request says it (one line a request)
            pass

        def log_request(self, code="-", size="-"):
            """one line a request: when, from where (through a Chromebook's forwarding: its own inner
            address, not the device's), what (the link's random part shown as <link>), the answer"""
            what = (self.requestline or "").replace(key, "<link>")
            print(f"  {time.strftime('%H:%M:%S')}  from {self.client_address[0]}  {what}  -> {code}", flush=True)

    class Server(http.server.ThreadingHTTPServer):
        def handle_error(self, request, client_address):     # a dropped connection: one line, not a trace
            print(f"  {time.strftime('%H:%M:%S')}  from {client_address[0]}  the connection was dropped", flush=True)

    try:
        srv = Server(("0.0.0.0", port), Page)
    except OSError as e:
        sys.exit(f"cannot serve on port {port} ({e.strerror}): another server there? try --port 8001")
    try:                                    # the address this Linux goes out from (no packet is sent)
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        u.connect(("10.255.255.255", 1))
        here = u.getsockname()[0]
        u.close()
    except OSError:
        here = "unknown"
    print(f"\nserving the page (and its camera frames, nothing else) for {hours:g} h, until Ctrl-C:")
    print(f"  on this computer:        http://localhost:{port}/{key}/{name}")
    print(f"  from other devices:      http://<this computer's address>:{port}/{key}/{name}")
    print(f"  (this Linux sees itself as {here}; on a Chromebook use the Chromebook's own address, from its")
    print(f"   network settings, after letting it forward port {port}: Settings, Linux development environment,")
    print("   Port forwarding)")
    print("Give the link only to whom you would show the page (it shows the layout and when things happened).")
    print("Each request is shown below as it comes (the link's random part as <link>):")
    timer = threading.Timer(hours * 3600, srv.shutdown)
    timer.daemon = True
    timer.start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    print("stopped serving")


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
:root {
  --page: #f9f9f7; --surface: #fcfcfb; --ink: #0b0b0b; --ink2: #52514e; --muted: #898781;
  --grid: #e1e0d9; --axis: #c3c2b7; --quiet: #d6d5ce;
  --s1: #cde2fb; --s2: #86b6ef; --s3: #3987e5; --s4: #1c5cab; --s5: #0d366b;
  --shape: #eb6834; --note: #0b0b0b; --sel: #fde7c2; --cam: #6250d6; --det: #c4314b; --low: #16855a; --mod: #3987e5; --mev: #d99a06;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --page: #0d0d0d; --surface: #1a1a19; --ink: #f0efec; --ink2: #c3c2b7; --muted: #898781;
    --grid: #2c2c2a; --axis: #383835; --quiet: #3a3a37;
    --s1: #184f95; --s2: #2a78d6; --s3: #5598e7; --s4: #9ec5f4; --s5: #e3eefc;
    --shape: #d95926; --note: #f0efec; --sel: #4a3410; --cam: #9085e9; --det: #f0798f; --low: #4cc38a; --mod: #5598e7; --mev: #f2c14e;
  }
}
:root[data-theme="dark"] {
  --page: #0d0d0d; --surface: #1a1a19; --ink: #f0efec; --ink2: #c3c2b7; --muted: #898781;
  --grid: #2c2c2a; --axis: #383835; --quiet: #3a3a37;
  --s1: #184f95; --s2: #2a78d6; --s3: #5598e7; --s4: #9ec5f4; --s5: #e3eefc;
  --shape: #d95926; --note: #f0efec; --sel: #4a3410; --cam: #9085e9; --det: #f0798f; --low: #4cc38a; --mod: #5598e7; --mev: #f2c14e;
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--page); color: var(--ink);
  font: 14px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; }
header { padding: 10px 16px 4px; }
h1 { font-size: 17px; margin: 0 0 1px; font-weight: 650; }
.sub { color: var(--ink2); font-size: 12px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
/* the time, the controls and the timeline stay at the top */
.top { position: sticky; top: 0; z-index: 5; background: var(--page); border-bottom: 1px solid var(--grid); padding-bottom: 4px; }
/* the map, the camera and this second side by side; the lists below */
.stage { display: grid; gap: 12px; padding: 10px 16px 8px; grid-template-columns: minmax(0, 1.15fr) minmax(280px, 1fr);
  grid-template-areas: "map detail"; align-items: start; }
.stage.hascam { grid-template-areas: "map cam" "map detail"; grid-template-rows: auto 1fr; }
#mapcard { grid-area: map; } #camcard { grid-area: cam; } #detailcard { grid-area: detail; }
.lists { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; padding: 0 16px 8px; }
@media (max-width: 820px) {
  .stage { grid-template-columns: minmax(0, 1fr); grid-template-areas: "map" "detail"; gap: 10px; }
  .stage.hascam { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); grid-template-areas: "map cam" "detail detail"; }
  .stage.hascam.cambig { grid-template-columns: minmax(0, 1fr); grid-template-areas: "cam" "map" "detail"; }
  .lists { grid-template-columns: 1fr; }
  .card { padding: 8px 9px; }
  #clock { font-size: 18px; min-width: 0; }
  .controls { gap: 6px; } .controls button, .controls select { padding: 4px 8px; }
  .controls .w { display: none; }          /* "event" beside the arrows: the arrows say it */
  #nowev { display: none; }                /* "This second" says it */
}
#camimg[hidden] { display: none; }        /* (the rule above would show a missing frame's broken image) */
@media (min-width: 821px) { #map { max-height: calc(100vh - 300px); } #camimg { max-height: 40vh; } }
.controls button { white-space: nowrap; }
@media (max-width: 380px) { .controls .w2 { display: none; } #clock { font-size: 16px; } }
#camimg { cursor: zoom-in; } .cambig #camimg { cursor: zoom-out; }
.dline { margin: 2px 0; } .dline .m { color: var(--muted); }
.dquiet { color: var(--muted); }
.links { display: grid; grid-template-columns: auto auto 1fr; gap: 2px 10px; margin: 8px 0 4px; font-variant-numeric: tabular-nums; font-size: 13px; align-items: center; }
.links .lk { font-weight: 600; } .links .v { color: var(--ink2); }
.links .both { font-weight: 600; } .links .st { color: var(--low); font-weight: 600; } .links .one { color: var(--shape); font-weight: 600; } .links .q, .links .nd { color: var(--muted); }
details.fold { margin-top: 6px; } details.fold summary { cursor: pointer; color: var(--ink2); font-size: 13px; }
.card { background: var(--surface); border: 1px solid var(--grid); border-radius: 10px; padding: 10px 12px; min-width: 0; }
.card h2 { font-size: 13px; font-weight: 600; margin: 0 0 6px; color: var(--ink2); text-transform: uppercase; letter-spacing: .04em; }
svg text { fill: var(--ink); }
#map { width: 100%; height: auto; display: block; }
.controls { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 4px 16px 0; }
.controls button, .controls select { font: inherit; color: var(--ink); background: var(--surface);
  border: 1px solid var(--axis); border-radius: 7px; padding: 5px 10px; cursor: pointer; }
.controls button:hover { border-color: var(--ink2); }
#clock { font: 600 22px/1 ui-monospace, SFMono-Regular, Menlo, monospace; min-width: 112px; }
#nowev { color: var(--ink2); font-size: 13px; }
.tlwrap { padding: 8px 16px 4px; }
#tl { width: 100%; display: block; background: var(--surface); border: 1px solid var(--grid);
  border-radius: 10px; cursor: crosshair; touch-action: none; }
table { border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums; }
th, td { text-align: right; padding: 3px 6px; border-bottom: 1px solid var(--grid); }
th:first-child, td:first-child { text-align: left; }
th { color: var(--muted); font-weight: 500; font-size: 12px; }
.sw { display: inline-block; width: 14px; height: 6px; border-radius: 3px; vertical-align: middle; margin-right: 6px; }
#evlist, #marklist { max-height: 300px; overflow: auto; margin-top: 4px; }
.ev { display: grid; grid-template-columns: 46px 66px 50px 1fr; gap: 6px; padding: 3px 4px; border-radius: 6px;
  cursor: pointer; font-variant-numeric: tabular-nums; font-size: 13px; }
.ev:hover { background: var(--grid); }
.ev.on { background: var(--sel); }
.ev.st span:last-child { color: var(--ink2); }
.ev.sub { padding-left: 18px; grid-template-columns: 46px 66px 50px 1fr; }
details.about { margin-top: 8px; }
details.about summary { cursor: pointer; color: var(--ink); }
details.about table { width: auto; margin-top: 6px; font-size: 12px; }
details.about th { text-align: left; color: var(--muted); font-weight: 500; padding-right: 14px; }
details.about td { text-align: left; }
.ev .m { color: var(--muted); }
.legend { display: flex; flex-wrap: wrap; gap: 14px; color: var(--ink2); font-size: 12px; margin-top: 6px; align-items: center; }
.ramp { display: inline-block; width: 110px; height: 8px; border-radius: 4px; vertical-align: middle;
  background: linear-gradient(90deg, var(--quiet), var(--s1), var(--s2), var(--s3), var(--s4), var(--s5)); }
#tip { position: fixed; pointer-events: none; background: var(--surface); color: var(--ink); border: 1px solid var(--axis);
  border-radius: 8px; padding: 6px 9px; font-size: 12px; box-shadow: 0 4px 14px rgba(0,0,0,.15); display: none; z-index: 9;
  font-variant-numeric: tabular-nums; max-width: 280px; }
.notes { color: var(--ink2); font-size: 13px; padding: 2px 16px 16px; }
.notes p { margin: 4px 0; }
#camcard img { width: 100%; display: block; border-radius: 8px; background: var(--grid); aspect-ratio: 4 / 3; object-fit: contain; }
#camnote { color: var(--ink2); font-size: 12px; margin: 4px 0 10px; }
#camnote button { font: inherit; font-size: 12px; color: var(--ink); background: var(--surface); border: 1px solid var(--axis); border-radius: 6px; padding: 1px 8px; cursor: pointer; margin-left: 6px; }
.cam { color: var(--cam); font-weight: 600; font-size: 11px; margin-left: 4px; }
.bd { color: var(--det); font-weight: 600; font-size: 11px; margin-left: 4px; }
.os { color: var(--muted); font-size: 11px; margin-left: 6px; }
.nr { font-weight: 600; color: var(--ink); }
.maphead { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 4px 8px; margin-bottom: 6px; }
.maphead h2 { margin: 0; }
.seg { display: inline-flex; border: 1px solid var(--axis); border-radius: 7px; overflow: hidden; }
.seg button { font: inherit; font-size: 12px; color: var(--ink2); background: var(--surface); border: 0; padding: 3px 10px; cursor: pointer; }
.seg button.on { background: var(--ink); color: var(--surface); }
body.v-waves .lg-lines, body.v-lines .lg-waves { display: none; }
@media (max-width: 820px) { .controls { flex-wrap: nowrap; } }   /* (after .controls: one row on a phone) */
kbd { font: 11px ui-monospace, monospace; border: 1px solid var(--axis); border-radius: 4px; padding: 0 4px; }
</style>
</head>
<body>
<div class="top">
<header>
  <h1 id="title"></h1>
  <div class="sub" id="sub"></div>
</header>
<div class="controls">
  <button id="play" aria-label="Play">&#9654;<span class="w2"> Play</span></button>
  <select id="speed" aria-label="Speed">
    <option value="1">1&times;</option><option value="10">10&times;</option>
    <option value="60" selected>60&times;</option><option value="300">300&times;</option>
  </select>
  <button id="prev" title="Previous event (p)" aria-label="Previous event">&#8592;<span class="w"> event</span></button>
  <button id="next" title="Next event (n)" aria-label="Next event"><span class="w">event </span>&#8594;</button>
  <span id="clock">00:00:00</span>
  <span id="nowev"></span>
</div>
<div class="tlwrap"><canvas id="tl" aria-label="Timeline: change per link direction across the run"></canvas></div>
</div>
<div class="stage" id="stage">
  <div class="card" id="mapcard">
    <div class="maphead"><h2>Map</h2>
      <div class="seg" role="group" aria-label="Map view"><button id="vWaves" type="button">Waves</button><button id="vLines" type="button">Lines</button></div></div>
    <svg id="map" role="img" aria-label="The boards and their links, to scale"></svg>
    <details class="fold"><summary>How to read the map</summary>
    <div class="legend">
      <span><span class="ramp"></span>&nbsp; change: quiet &rarr; 6&times; its quiet level or more (learned again __SETTLE__ min after a link&rsquo;s lasting change)</span>
      <span><svg width="26" height="8"><line x1="1" y1="4" x2="25" y2="4" stroke="var(--shape)" stroke-width="3" stroke-dasharray="4 3"/></svg> shape moved &ge;1.5 dB from its recent usual (something standing or parked differently; clears once it has stayed __SETTLE__ min)</span>
      <span><svg width="26" height="8"><line x1="1" y1="4" x2="25" y2="4" stroke="var(--muted)" stroke-width="3" stroke-dasharray="1 3" stroke-linecap="round"/></svg> no data that second (frames lost)</span>
      <span><svg width="26" height="14"><circle cx="13" cy="7" r="5.5" fill="none" stroke="var(--s3)" stroke-width="2"/><circle cx="13" cy="7" r="2" fill="var(--ink)"/></svg> rings around a board: everything lit touches that board and the path away from it is quiet: something near it, on any side (behind it too)</span>
      <span><svg width="26" height="8"><line x1="2" y1="4" x2="24" y2="4" stroke="var(--s3)" stroke-width="5" stroke-linecap="round"/><line x1="2" y1="4" x2="24" y2="4" stroke="var(--surface)" stroke-width="2" stroke-linecap="round"/></svg> hollow: lit one way only, the other way quiet</span>
      <span class="lg-lines">two lines per link: one per direction, arrow from the sender to the board that measures</span>
      <span class="lg-waves">each board is a beacon: one fan per path, toward the other board, for its own signal reaching it; up to 3 arcs lit = how much it changed; echoes along the path while playing</span>
    </div></details>
  </div>
  <div class="card" id="camcard" hidden><h2>Camera</h2><img id="camimg" alt="the camera's frame at this second (tap to enlarge)"><div id="camnote"></div></div>
  <div class="card" id="detailcard">
    <h2>This second</h2>
    <div id="dsum"></div>
    <div class="links" id="dlinks"></div>
    <details class="fold" id="dmore"><summary>Each direction: change, loss, shape</summary>
    <table id="now"><thead><tr><th>direction</th><th>change &times;</th><th>loss %</th><th>shape dB</th></tr></thead><tbody></tbody></table>
    </details>
  </div>
</div>
<div class="lists">
  <div class="card"><h2>Events</h2><div id="evlist"></div></div>
  <div class="card"><h2>Lasting changes and notes</h2><div id="marklist"></div></div>
</div>
<div class="notes">
  <p><b>What this shows:</b> which links were disturbed, when, and how much. It cannot place a person: a lit link means something moved in or near that path, or (with no shape change) somewhere its signal reflects through. Orange marks on the timeline are lasting changes (a link&rsquo;s shape stepped and stayed: something parked, moved or opened); black marks are your notes; violet marks are the watch&rsquo;s events (watch runs, with or without the camera), with your label; red lines along the top of a row are the boards&rsquo; own detections (tw_node 3.4+: a link at its board&rsquo;s threshold for 2 s; tagged &ldquo;boards&rdquo; in the events); green is steadier than quiet (something usually moving has stopped): a line along the bottom of a row is the boards&rsquo; own mark (tw_node 3.5+, their LED green), an outline is this page&rsquo;s (listed with the lasting changes). Under the links, a row per board for each module that sends readings (tw_node 5.0, e.g. the microphone: &ldquo;4 sound&rdquo;): its level as bars, yellow where it had an event (a sudden sound), red where it had no signal; &ldquo;This second&rdquo; gives its values. Notes also mark a board going silent (no new record for 20 s: power, a crash, or out of reach), coming back, and restarting; &ldquo;About this recording&rdquo; lists them.</p>
  <details class="about"><summary><b>About this recording</b>: the instrument as the boards reported it</summary><table id="abouttbl"></table></details>
  <p><kbd>space</kbd> play/pause &middot; <kbd>&larr;</kbd><kbd>&rarr;</kbd> &plusmn;1 s (shift &plusmn;1 min) &middot; <kbd>n</kbd><kbd>p</kbd> next/previous event &middot; click or drag the timeline to jump.</p>
</div>
<div id="tip"></div>
<script>
const D = __DATA__;
document.getElementById("title").textContent = D.title;
document.getElementById("sub").textContent = D.sub;
document.getElementById("sub").title = D.sub;
const NAMES = D.dirs, ND = NAMES.length;
/* 5.0: the modules' rows (tw_plugins.py): one per module and board, under the links */
const MODS = D.modules || [], MROWS = [];
MODS.forEach(m => m.boards.forEach(b => MROWS.push({ m, b })));
const NM = MROWS.length;
const N = D.size[0].length;
const pad = n => String(n).padStart(2, "0");
const segOf = i => { let k = 0; while (k + 1 < D.segs.length && i >= D.segs[k + 1].a) k++; return D.segs[k]; };
const tOf = i => { const s = segOf(i); return s.t + (i - s.a); };
function clk(i) { const s = segOf(i); const d = new Date((s.t + (i - s.a) + s.off) * 1000);
  return pad(d.getUTCHours()) + ":" + pad(d.getUTCMinutes()) + ":" + pad(d.getUTCSeconds()); }
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
function hex(c) { const v = parseInt(c.slice(1), 16); return [v >> 16, (v >> 8) & 255, v & 255]; }
let RAMP;
function readRamp() { RAMP = ["--quiet", "--s1", "--s2", "--s3", "--s4", "--s5"].map(n => hex(css(n))); }
function colorFor(v) {
  if (v < 0) return null;
  let f = v < 1.15 ? 0 : Math.log(v) / Math.log(6);
  f = Math.min(Math.max(f, 0), 1) * (RAMP.length - 1);
  const a = Math.floor(f), b = Math.min(a + 1, RAMP.length - 1), w = f - a;
  const c = RAMP[a].map((x, k) => Math.round(x + (RAMP[b][k] - x) * w));
  return `rgb(${c[0]},${c[1]},${c[2]})`;
}
const raw = (arr, d, i) => arr[d][i];
const sizeAt = (d, i) => { const x = D.size[d][i]; return x < 0 ? -1 : x / 20; };

/* ---------- map ---------- */
const svg = document.getElementById("map"), NS = "http://www.w3.org/2000/svg";
function el(tag, attrs, parent) { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); (parent || svg).appendChild(e); return e; }
const B = {}; D.boards.forEach(b => B[b.id] = b);
const pts = D.boards.concat(D.marks);
const xs = pts.map(p => p.x), ys = pts.map(p => p.y);
const span = Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys), 1);
const P = span * 0.16 + 2, FS = span / 26;
const x0 = Math.min(...xs) - P - span * 0.12, x1 = Math.max(...xs) + P + span * 0.12, y0 = Math.min(...ys) - P, y1 = Math.max(...ys) + P;
svg.setAttribute("viewBox", `${x0} ${-y1} ${x1 - x0} ${y1 - y0}`);
const step = span <= 60 ? 5 : span <= 150 ? 10 : 50;
const g0 = el("g", {});
for (let x = Math.ceil(x0 / step) * step; x <= x1; x += step) el("line", { x1: x, y1: -y1, x2: x, y2: -y0, stroke: "var(--grid)", "stroke-width": span / 500 }, g0);
for (let y = Math.ceil(y0 / step) * step; y <= y1; y += step) el("line", { x1: x0, y1: -y, x2: x1, y2: -y, stroke: "var(--grid)", "stroke-width": span / 500 }, g0);
el("text", { x: x1 - FS * .4, y: -y1 + FS * 1.3, "font-size": FS * .85, "text-anchor": "end", fill: "var(--muted)" }, g0).textContent = `N ↑  grid ${step}`;
const defs = el("defs", {});
const mk = el("marker", { id: "arr", viewBox: "0 0 10 10", refX: 5, refY: 5, markerWidth: FS * 1.2, markerHeight: FS * 1.2, markerUnits: "userSpaceOnUse", orient: "auto" }, defs);
el("path", { d: "M0,1 L9,5 L0,9 z", fill: "context-stroke" }, mk);
const OFF = span / 55, W0 = span / 85;
const gLines = el("g", {}), gWaves = el("g", {});
/* waves: each board a beacon, one fan of 3 arcs per path, toward the other board */
const FAN = { r: [1.55, 2.3, 3.05].map(k => k * FS), half: 32 * Math.PI / 180, w: FS * .28 };
function arcPath(cxp, cyp, R, th, half) {
  const a = th - half, b = th + half;
  return `M${cxp + R * Math.cos(a)},${cyp + R * Math.sin(a)} A${R},${R} 0 0 1 ${cxp + R * Math.cos(b)},${cyp + R * Math.sin(b)}`;
}
[...new Set(NAMES.map(nm => nm.split("-").sort().join("-")))].forEach(pr => {     // a faint path under each pair
  const [s, r] = pr.split("-"); if (!B[s] || !B[r]) return;
  el("line", { x1: B[s].x, y1: -B[s].y, x2: B[r].x, y2: -B[r].y, stroke: "var(--axis)", "stroke-width": W0 * .45, "stroke-dasharray": `${W0} ${W0 * 1.2}` }, gWaves);
});
const angTo = (a, b) => Math.atan2(-(b.y - a.y), b.x - a.x);
const fanEls = NAMES.map((nm, d) => {
  const [s, r] = nm.split("-"); const a = B[s], b = B[r];
  if (!a || !b) return null;
  const ax = a.x, ay = -a.y, L = Math.hypot(b.x - a.x, b.y - a.y) || 1;
  const th = angTo(a, b);
  // narrow the fan to fit beside this board's other fans
  let gap = Math.PI;
  NAMES.forEach(o => { const [s2, r2] = o.split("-"); if (s2 !== s || r2 === r || !B[r2]) return;
    let dA = Math.abs(angTo(a, B[r2]) - th); if (dA > Math.PI) dA = 2 * Math.PI - dA; gap = Math.min(gap, dA); });
  const half = Math.max(Math.min(FAN.half, gap * 0.42), 8 * Math.PI / 180);
  const g = el("g", {}, gWaves);
  const shape = el("path", { d: arcPath(ax, ay, FAN.r[2] + FS * .7, th, half), fill: "none", stroke: "var(--shape)", "stroke-width": FAN.w * 1.1, "stroke-dasharray": `${FAN.w * 1.6} ${FAN.w}`, opacity: 0 }, g);
  const arcs = FAN.r.map(R => el("path", { d: arcPath(ax, ay, R, th, half), fill: "none", stroke: "var(--quiet)", "stroke-width": FAN.w, "stroke-linecap": "round" }, g));
  const hollow = FAN.r.map(R => el("path", { d: arcPath(ax, ay, R, th, half), fill: "none", stroke: "var(--surface)", "stroke-width": FAN.w * .42, "stroke-linecap": "round", opacity: 0 }, g));
  const echo = el("path", { d: "", fill: "none", stroke: "var(--quiet)", "stroke-width": FAN.w, "stroke-linecap": "round", opacity: 0 }, g);
  const R = FAN.r[2] + FS * .9;          // hover: the wedge the fan sits in
  const hit = el("path", { d: `M${ax},${ay} L${ax + R * Math.cos(th - half)},${ay + R * Math.sin(th - half)} A${R},${R} 0 0 1 ${ax + R * Math.cos(th + half)},${ay + R * Math.sin(th + half)} Z`, fill: "transparent" }, g);
  hit.addEventListener("mousemove", e => showTip(e, dirTip(d, cur)));
  hit.addEventListener("mouseleave", hideTip);
  return { g, arcs, hollow, echo, shape, ax, ay, th, half, end: Math.max(L / 2 - FS * .3, FAN.r[2] + FS), ph: Math.random(), lvl: 0, f: 0, c: "" };
});
const linkEls = NAMES.map((nm, d) => {
  const [s, r] = nm.split("-"); const a = B[s], b = B[r];
  if (!a || !b) return null;                         // a board missing from boards.csv
  const dx = b.x - a.x, dy = b.y - a.y, L = Math.hypot(dx, dy) || 1;
  const ox = dy / L * OFF, oy = -dx / L * OFF;
  const p = (x, y) => `${x + ox},${-(y + oy)}`;
  const pl = `${p(a.x, a.y)} ${p((a.x + b.x) / 2, (a.y + b.y) / 2)} ${p(b.x, b.y)}`;
  const halo = el("polyline", { points: pl, fill: "none", stroke: "var(--shape)", "stroke-width": W0 * 2.2, "stroke-dasharray": `${W0 * 2} ${W0 * 1.4}`, opacity: 0 }, gLines);
  const line = el("polyline", { points: pl, fill: "none", stroke: "var(--quiet)", "stroke-width": W0, "stroke-linecap": "round", "marker-mid": "url(#arr)" }, gLines);
  const hollow = el("polyline", { points: pl, fill: "none", stroke: "var(--surface)", "stroke-width": W0 * .45, "stroke-linecap": "round", opacity: 0 }, gLines);
  const hit = el("polyline", { points: pl, fill: "none", stroke: "transparent", "stroke-width": W0 * 4 }, gLines);
  hit.addEventListener("mousemove", e => showTip(e, dirTip(d, cur)));
  hit.addEventListener("mouseleave", hideTip);
  return { line, halo, hollow };
});
/* rings: everything lit is near one board (on any side of it, behind it too) */
const gRings = el("g", {});
const ringEls = {};
D.boards.forEach(b => {
  const g = el("g", { style: "display:none" }, gRings);
  const rings = FAN.r.map(R => el("circle", { cx: b.x, cy: -b.y, r: R, fill: "none", stroke: "var(--quiet)", "stroke-width": FAN.w }, g));
  const echo = el("circle", { cx: b.x, cy: -b.y, r: FAN.r[2], fill: "none", stroke: "var(--quiet)", "stroke-width": FAN.w, opacity: 0 }, g);
  el("text", { x: b.x, y: -b.y - FAN.r[2] - FS * .55, "font-size": FS * .8, "text-anchor": "middle", fill: "var(--ink2)", "font-weight": 600 }, g).textContent = `near ${b.id}`;
  ringEls[b.id] = { g, rings, echo, ph: 0, c: "", f: 0, lvl: 0 };
});
const isOne = (d, i) => D.one[d][i] === "1";
const cxm = (Math.min(...xs) + Math.max(...xs)) / 2;
D.marks.forEach(m => {
  const g = el("g", {});
  el("title", {}, g).textContent = m.label;
  el("rect", { x: m.x - FS * .4, y: -m.y - FS * .4, width: FS * .8, height: FS * .8, rx: FS * .15, fill: "var(--muted)" }, g);
  const short = m.label.length > 18 ? m.label.slice(0, 17).replace(/[\s+(,]+$/, "") + "…" : m.label;
  el("text", { x: m.x + FS * .75, y: -m.y + FS * .35, "font-size": FS * .85, fill: "var(--ink2)" }, g).textContent = short;
});
D.boards.forEach(b => {
  el("circle", { cx: b.x, cy: -b.y, r: FS, fill: "var(--surface)", stroke: "var(--ink)", "stroke-width": FS * .17 });
  el("text", { x: b.x, y: -b.y + FS * .36, "font-size": FS, "text-anchor": "middle", "font-weight": 700 }).textContent = b.id;
  const right = b.x >= cxm;
  if (b.label) el("text", { x: b.x + (right ? 1.45 : -1.45) * FS, y: -b.y + FS * .32, "font-size": FS * .85, fill: "var(--ink2)", "text-anchor": right ? "start" : "end" }).textContent = b.label;
});

/* ---------- tooltip ---------- */
const tip = document.getElementById("tip");
function showTip(e, h) { tip.innerHTML = h; tip.style.display = "block";
  tip.style.left = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8) + "px";
  tip.style.top = Math.min(e.clientY + 14, innerHeight - tip.offsetHeight - 8) + "px"; }
function hideTip() { tip.style.display = "none"; }
function dirTip(d, i) {
  const [s, r] = NAMES[d].split("-"); const v = sizeAt(d, i);
  return `<b>${s} → ${r}</b> &nbsp;<span style="color:var(--muted)">board ${r} hearing board ${s}</span><br>` +
    (v < 0 ? "no data this second" : `change ${v.toFixed(2)}× quiet<br>loss ${raw(D.loss, d, i)}%<br>shape moved ${(raw(D.shape, d, i) / 10).toFixed(1)} dB` +
      (isOne(d, i) ? `<br><b>one-sided:</b> ${r} \u2192 ${s} is quiet` : ""));
}

/* ---------- now table and events ---------- */
const tbody = document.querySelector("#now tbody");
const rows = NAMES.map(nm => { const tr = document.createElement("tr"); tr.innerHTML = `<td><span class="sw"></span>${nm.replace("-", " → ")}<span class="os"></span></td><td></td><td></td><td></td>`; tbody.appendChild(tr); return tr; });
const evlist = document.getElementById("evlist");
const ITEMS = [];                       // events, and inside a stretch its peaks, in time order
function evRow(name, i, j, text, cls) {
  const div = document.createElement("div"); div.className = "ev" + (cls ? " " + cls : "");
  div.innerHTML = `<span class="m">${name}</span><span>${clk(i)}</span><span class="m">${tOf(j) - tOf(i) + 1} s</span><span></span>`;
  div.lastChild.innerHTML = text;
  div.addEventListener("click", () => seek(Math.max(0, i - 5)));
  evlist.appendChild(div);
  ITEMS.push({ i, j, name, el: div });
}
const arrow = d => NAMES[d].replace("-", "→");
D.events.forEach(e => {
  const top = e.pk.indexOf(Math.max(...e.pk)), nr = e.near ? ` <b class="nr">near ${e.near}</b>` : "";
  if (e.stretch) {
    evRow(`E${e.n}`, e.i, e.j, `stretch: ${arrow(e.level[0])} restless (${e.level[1]}× quiet), peak ${Math.max(...e.pk).toFixed(1)}${nr}`, "st");
    e.subs.forEach((s, k) => {
      const big = s.pk.indexOf(Math.max(...s.pk));
      const what = s.up.length ? `peak ${s.pk[big].toFixed(1)} on ${arrow(big)}` : `loss jump on ${s.lj.map(arrow).join(", ")}`;
      evRow(`E${e.n}${String.fromCharCode(97 + (k % 26))}`, s.i, s.j,
            what + (s.up.length && s.lj.length ? ", loss jump" : "") + (s.weak ? ` <span class="m">(weak)</span>` : "")
            + (s.near ? ` <b class="nr">near ${s.near}</b>` : ""), "sub");
    });
  } else {
    evRow(`E${e.n}`, e.i, e.j, `peak ${Math.max(...e.pk).toFixed(1)} on ${arrow(top)}${nr}`);
  }
});
if (!D.events.length) evlist.textContent = "none";
const abt = document.getElementById("abouttbl");
(D.about || []).forEach(([k, v]) => { const tr = document.createElement("tr"); tr.innerHTML = "<th></th><td></td>";
  tr.children[0].textContent = k; tr.children[1].textContent = v; abt.appendChild(tr); });
function stepText(s, short) {
  const sh = s.db >= 1 ? `shape ${s.db} dB` : "", rs = Math.abs(s.rssi) >= (short ? 3 : 1) ? `RSSI ${s.rssi > 0 ? "+" : ""}${s.rssi} dB` : "";
  return `${s.link} ` + [sh, rs].filter(Boolean).join(", ");
}
const CAM = D.camera || { events: [], frames: [] };
const DET = D.det || [];                 // 3.4: the boards' own detections, runs per direction
const detAt = (d, i) => (DET[d] || []).some(([a, b]) => a <= i && i <= b);
const LOW = D.low || [], STILL = D.still || [];   // 3.5: steadier than quiet: the boards' runs, the page's own
const lowAt = (d, i) => (LOW[d] || []).some(([a, b]) => a <= i && i <= b);
D.events.forEach((e, k) => { if (e.boards) { const r = ITEMS.find(x => x.name === `E${e.n}`);
  if (r) r.el.lastChild.insertAdjacentHTML("beforeend", ` <span class="bd">boards</span>`); } });
ITEMS.forEach(e => {                     // events the camera kept frames for
  if (CAM.frames.some(f => f.i >= e.i - 2 && f.i <= e.j + 2)) e.el.lastChild.insertAdjacentHTML("beforeend", ` <span class="cam">camera</span>`);
});
const marklist = document.getElementById("marklist");
const mk2 = D.steps.map(s => ({ i: s.i, kind: "change", text: "link " + stepText(s, false) }))
  .concat(D.notes.map(n => ({ i: n.i, kind: "note", text: n.label })))
  .concat(CAM.events.map(c => ({ i: c.i, kind: "cam", text: "watch: " + (c.label || c.kind) + (c.note ? " (" + c.note + ")" : "") })))
  .concat(STILL.map(s => ({ i: s.i, kind: "still", text: `${arrow(s.d)} steadier than quiet: ${s.lo}× for ${s.n} s` })))
  .sort((a, b) => a.i - b.i);
mk2.forEach(m => {
  const div = document.createElement("div"); div.className = "ev";
  div.innerHTML = `<span class="m" style="color:var(${m.kind === "change" ? "--shape" : m.kind === "cam" ? "--cam" : m.kind === "still" ? "--low" : "--note"})">${m.kind === "change" ? "▮" : m.kind === "cam" ? "◉" : m.kind === "still" ? "▭" : "▸"}</span><span>${clk(m.i)}</span><span></span><span></span>`;
  div.lastChild.textContent = m.text;
  div.addEventListener("click", () => seek(Math.max(0, m.i - 20)));
  marklist.appendChild(div);
});
if (!mk2.length) marklist.textContent = "none";

/* ---------- timeline ---------- */
const cv = document.getElementById("tl"), cx = cv.getContext("2d");
const ROWH = Math.max(5, Math.min(innerWidth <= 820 ? 9 : 15, Math.floor((innerWidth <= 820 ? 70 : 110) / ND)));
const TL = { left: 54, right: 10, top: 34, gap: 22 };
const MRH = Math.max(ROWH, 14);           // a module row: a little taller, for its bars
const TLH = ND * ROWH + (NM ? 8 + NM * MRH : 0);
const mY = r => TL.top + ND * ROWH + 8 + r * MRH;
cv.style.height = (TL.top + TLH + 22) + "px";
let tlW = 0;
function plotW() { return tlW - TL.left - TL.right - TL.gap * (D.segs.length - 1); }
function xOfI(i) { const s = D.segs.indexOf(segOf(i)); return TL.left + i * plotW() / N + s * TL.gap; }
function iOfX(x) {
  const w = plotW();
  for (let k = D.segs.length - 1; k >= 0; k--) {
    const sx = TL.left + D.segs[k].a * w / N + k * TL.gap;
    if (x >= sx || k === 0) { const i = D.segs[k].a + Math.round((x - sx) * N / w); return Math.max(D.segs[k].a, Math.min(D.segs[k].a + D.segs[k].n - 1, i)); }
  }
  return 0;
}
let strips = null;
function layoutTL() {
  const r = cv.getBoundingClientRect(), dpr = devicePixelRatio || 1;
  cv.width = Math.round(r.width * dpr); cv.height = Math.round(r.height * dpr);
  cx.setTransform(dpr, 0, 0, dpr, 0, 0); tlW = r.width;
  // the strips change only with the size or the theme: draw them once, off screen
  strips = document.createElement("canvas"); strips.width = cv.width; strips.height = cv.height;
  const sx = strips.getContext("2d"); sx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const w = plotW();
  NAMES.forEach((nm, d) => {
    const y = TL.top + d * ROWH;
    D.segs.forEach((s, k) => {
      const px0 = TL.left + s.a * w / N + k * TL.gap, pxN = s.n * w / N;
      for (let px = 0; px < pxN; px++) {
        const a = s.a + Math.floor(px * N / w), b = Math.min(s.a + s.n, Math.max(a + 1, s.a + Math.floor((px + 1) * N / w)));
        let m = -1; for (let i = a; i < b; i++) { const v = D.size[d][i]; if (v > m) m = v; }
        const c = colorFor(m < 0 ? -1 : m / 20); if (!c) continue;
        sx.fillStyle = c; sx.fillRect(px0 + px, y + 1, 1.05, ROWH - 2);
      }
    });
  });
  MROWS.forEach(({ m, b }, r) => {          // 5.0: a module's series as bars; its events and alerts
    const y = mY(r);
    D.segs.forEach((s, k) => {
      const px0 = TL.left + s.a * w / N + k * TL.gap, pxN = s.n * w / N;
      for (let px = 0; px < pxN; px++) {
        const a = s.a + Math.floor(px * N / w), e = Math.min(s.a + s.n, Math.max(a + 1, s.a + Math.floor((px + 1) * N / w)));
        let v = -1, ev = false, al = false;
        for (let i = a; i < e; i++) { if (b.s[i] > v) v = b.s[i]; if (b.ev[i] === "1") ev = true; if (b.al[i] === "1") al = true; }
        if (al) { sx.fillStyle = css("--det"); sx.fillRect(px0 + px, y + MRH - 3, 1.05, 2); continue; }
        if (v < 0) continue;
        const hgt = Math.max(1, v / 100 * (MRH - 3));
        sx.fillStyle = css(ev ? "--mev" : "--mod"); sx.fillRect(px0 + px, y + MRH - 1 - hgt, 1.05, hgt);
      }
    });
  });
  drawTL();
}
function drawTL() {
  const H = cv.getBoundingClientRect().height, w = plotW();
  cx.clearRect(0, 0, tlW, H);
  cx.save(); cx.setTransform(1, 0, 0, 1, 0, 0); cx.drawImage(strips, 0, 0); cx.restore();
  cx.font = "11px system-ui, sans-serif"; cx.textBaseline = "middle";
  const bottom = TL.top + TLH;
  NAMES.forEach((nm, d) => {
    cx.fillStyle = css("--ink2"); cx.textAlign = "right";
    if (ROWH >= 9) cx.fillText(nm.replace("-", "→"), TL.left - 8, TL.top + d * ROWH + ROWH / 2);
  });
  MROWS.forEach(({ m, b }, r) => {          // 5.0: "4 sound"
    cx.fillStyle = css("--ink2"); cx.textAlign = "right";
    cx.fillText(`${b.id} ${m.title}`, TL.left - 8, mY(r) + MRH / 2);
  });
  // gaps between parts of the recording
  cx.fillStyle = css("--muted"); cx.textAlign = "center";
  for (let k = 1; k < D.segs.length; k++) {
    const gx = TL.left + D.segs[k].a * w / N + (k - 1) * TL.gap;
    cx.save(); cx.translate(gx + TL.gap / 2, TL.top + ND * ROWH / 2); cx.rotate(-Math.PI / 2);
    cx.fillText("not recorded", 0, 0); cx.restore();
  }
  // time ticks: about every 80 px, on round minutes
  const perPx = N / w, choices = [60, 300, 600, 1800, 3600, 7200, 10800];
  const stepS = choices.find(c => c / perPx >= 80) || 21600;
  cx.textAlign = "center";
  D.segs.forEach(s => { for (let i = s.a; i < s.a + s.n; i++) { if ((tOf(i) + s.off) % stepS === 0) { const x = xOfI(i);
    cx.fillRect(x, bottom + 2, 1, 4); cx.fillText(clk(i).slice(0, 5), x, bottom + 13); } } });
  // lasting changes (orange, labels above) and notes (ink, labels below them)
  const taken = { 9: [], 22: [] };
  function label(x, y, text) {               // skip a label that would run into another
    const w = cx.measureText(text).width, right = x > tlW * .7;
    const a = right ? x - 5 - w : x + 5, b = a + w;
    if (taken[y].some(([p, q]) => a < q + 6 && b > p - 6)) return;
    taken[y].push([a, b]); cx.textAlign = "left"; cx.fillText(text, a, y);
  }
  D.steps.forEach(s => { const x = xOfI(s.i); cx.fillStyle = css("--shape"); cx.fillRect(x - .5, TL.top - 4, 2, TLH + 4); label(x, 9, stepText(s, true)); });
  CAM.events.forEach(c => { const x = xOfI(c.i); cx.fillStyle = css("--cam"); cx.fillRect(x - .5, TL.top - 4, 2, TLH + 4); label(x, 22, c.label || c.kind); });
  D.notes.forEach(n => { const x = xOfI(n.i); cx.fillStyle = css("--note"); cx.fillRect(x - .5, TL.top - 4, 2, TLH + 4); label(x, 22, n.label); });
  const band = Math.max(2, ROWH / 4);
  cx.fillStyle = css("--det");              // the boards' detections: a line along the top of the row
  DET.forEach((runs, d) => runs.forEach(([a, b]) =>
    cx.fillRect(xOfI(a), TL.top + d * ROWH, Math.max(2, xOfI(b + 1) - xOfI(a)), band)));
  cx.fillStyle = css("--low");              // 3.5: the boards' steadier than quiet: along the bottom
  LOW.forEach((runs, d) => runs.forEach(([a, b]) =>
    cx.fillRect(xOfI(a), TL.top + (d + 1) * ROWH - band, Math.max(2, xOfI(b + 1) - xOfI(a)), band)));
  cx.strokeStyle = css("--low"); cx.lineWidth = 1.5;   // the page's own: an outline on the row
  STILL.forEach(s => cx.strokeRect(xOfI(s.i), TL.top + s.d * ROWH + .75, Math.max(3, xOfI(s.j + 1) - xOfI(s.i)), ROWH - 1.5));
  cx.fillStyle = css("--ink2");
  D.events.forEach(e => {
    cx.fillRect(xOfI(e.i), TL.top - 6, 1, 3);
    if (e.stretch) {                    // a stretch: a bar along its length, its peaks ticked
      cx.globalAlpha = .45; cx.fillRect(xOfI(e.i), TL.top - 9, Math.max(1, xOfI(e.j) - xOfI(e.i)), 2); cx.globalAlpha = 1;
      e.subs.forEach(s => cx.fillRect(xOfI(s.i), TL.top - 8, 1, 5));
    }
  });
  cx.fillStyle = css("--ink"); cx.fillRect(xOfI(cur) - 1, TL.top - 8, 2, TLH + 10);
}

/* ---------- playback ---------- */
let cur = 0, playing = false, last = 0, acc = 0;
const speedSel = document.getElementById("speed");
function windowMax(d, i) {
  const k = Math.max(1, Math.round(Number(speedSel.value) / 12));
  let m = -1; for (let j = Math.max(0, i - k + 1); j <= i; j++) { const v = D.size[d][j]; if (v > m) m = v; }
  return m < 0 ? -1 : m / 20;
}
function render() {
  document.getElementById("clock").textContent = clk(cur);
  NAMES.forEach((nm, d) => {
    const v = playing ? windowMax(d, cur) : sizeAt(d, cur);
    const c = colorFor(v) || css("--muted");
    const f = v < 1.15 ? 0 : Math.min(Math.log(v) / Math.log(6), 1);
    const L = linkEls[d];
    if (L) {
      L.line.setAttribute("stroke", c);
      L.line.setAttribute("stroke-width", (W0 * (1 + f * 1.6)).toFixed(3));
      L.line.setAttribute("stroke-dasharray", v < 0 ? `${W0 * .5} ${W0 * 1.3}` : "none");
      const sh = raw(D.shape, d, cur) / 10;
      L.halo.setAttribute("opacity", sh >= 1.5 ? Math.min(0.4 + (sh - 1.5) / 4, 0.9).toFixed(2) : 0);
      L.hollow.setAttribute("opacity", v >= 1.15 && isOne(d, cur) ? 1 : 0);
      L.hollow.setAttribute("stroke-width", (W0 * (1 + f * 1.6) * .45).toFixed(3));
    }
    const F = fanEls[d];
    if (F) {
      F.lvl = v < 1.15 ? 0 : f < 0.34 ? 1 : f < 0.67 ? 2 : 3; F.f = f; F.c = c;
      const quiet = css("--quiet");
      F.arcs.forEach((a, k) => {
        a.setAttribute("stroke", v < 0 ? css("--muted") : k < F.lvl ? c : quiet);
        a.setAttribute("stroke-dasharray", v < 0 ? `${FAN.w * .3} ${FAN.w * 1.2}` : "none");
        F.hollow[k].setAttribute("opacity", v >= 0 && k < F.lvl && isOne(d, cur) ? 1 : 0);
      });
      const sh = raw(D.shape, d, cur) / 10;
      F.shape.setAttribute("opacity", sh >= 1.5 ? Math.min(0.45 + (sh - 1.5) / 4, 0.95).toFixed(2) : 0);
      if (!playing || v < 0 || F.lvl === 0) F.echo.setAttribute("opacity", 0);
    }
    const tds = rows[d].children, sz = sizeAt(d, cur);
    tds[0].firstChild.style.background = c;
    tds[0].lastChild.textContent = sz >= 1.15 && isOne(d, cur) ? "one-sided" : "";
    tds[1].textContent = sz < 0 ? "–" : sz.toFixed(2);
    tds[2].textContent = raw(D.loss, d, cur) < 0 ? "–" : raw(D.loss, d, cur);
    tds[3].textContent = raw(D.shape, d, cur) < 0 ? "–" : (raw(D.shape, d, cur) / 10).toFixed(1);
  });
  showFrame();
  const X = String(D.near[cur] || "");
  for (const id in ringEls) {
    const R = ringEls[id], show = id === X;
    R.g.style.display = show ? "" : "none";
    if (!show) continue;
    let best = -1;                     // the strongest lit direction of that board
    NAMES.forEach((nm, d) => { if (nm.split("-").includes(id)) { const v = playing ? windowMax(d, cur) : sizeAt(d, cur); if (v > best) best = v; } });
    R.c = colorFor(best) || css("--muted"); R.f = best < 1.15 ? 0 : Math.min(Math.log(best) / Math.log(6), 1);
    R.lvl = R.f < 0.34 ? 1 : R.f < 0.67 ? 2 : 3;
    R.rings.forEach((r, k) => r.setAttribute("stroke", k < R.lvl ? R.c : css("--quiet")));
    if (!playing) R.echo.setAttribute("opacity", 0);
  }
  fanEls.forEach((F, d) => { if (F) F.g.style.display = X && NAMES[d].split("-")[0] === X ? "none" : ""; });   // the rings stand in for its fans
  let on = -1;
  ITEMS.forEach((e, k) => { const a = e.i <= cur && cur <= e.j; e.el.classList.toggle("on", a); if (a) on = k; });
  document.getElementById("nowev").textContent = on >= 0 ? `in ${ITEMS[on].name}` : "";
  const nearK = on >= 0 ? on : ITEMS.findIndex(e => e.i > cur);
  if (nearK >= 0) { const r = ITEMS[nearK].el, top = r.offsetTop - evlist.offsetTop;
    if (top < evlist.scrollTop || top > evlist.scrollTop + evlist.clientHeight - r.offsetHeight) evlist.scrollTop = top - evlist.clientHeight / 3; }
  details(on);
  drawTL();
}
/* ---------- this second: what is happening, and each link's two directions ---------- */
const dsum = document.getElementById("dsum"), dlinks = document.getElementById("dlinks");
document.getElementById("dmore").open = innerWidth > 820;
const PAIRS = [];                          // each link once: its two directions (a->b, b->a)
NAMES.forEach((nm, d) => { const [a, b] = nm.split("-"), r = NAMES.indexOf(`${b}-${a}`);
  if (r < 0 || d < r) PAIRS.push({ name: `${a}–${b}`, ab: d, ba: r, a, b }); });
const PAIREL = PAIRS.map(P => { const e = [0, 1, 2].map(() => { const x = document.createElement("span"); dlinks.appendChild(x); return x; });
  e[0].className = "lk"; e[0].textContent = P.name; return e; });
function details(on) {
  const lines = [];
  if (on >= 0) {
    const E = ITEMS[on];
    lines.push(`<b>${E.name}</b> <span class="m">${clk(E.i)}, ${tOf(E.j) - tOf(E.i) + 1} s:</span> ${E.el.lastChild.innerHTML}`);
  }
  const dn = NAMES.map((nm, d) => detAt(d, cur) ? nm.replace("-", "→") : null).filter(Boolean);
  if (dn.length) lines.push(`<span style="color:var(--det)">&#9644;</span> the boards detected: ${dn.join(", ")}`);
  const ln = NAMES.map((nm, d) => lowAt(d, cur) ? nm.replace("-", "→") : null).filter(Boolean);
  if (ln.length) lines.push(`<span style="color:var(--low)">&#9644;</span> the boards: steadier than quiet on ${ln.join(", ")}`);
  const sn = STILL.filter(s => s.i <= cur && cur <= s.j);
  if (sn.length) lines.push(`<span style="color:var(--low)">&#9645;</span> steadier than quiet: ` +
    sn.map(s => `${arrow(s.d)} ${s.lo}× (${s.n} s from ${clk(s.i)})`).join(", "));
  MROWS.forEach(({ m, b }) => {            // 5.0: each module, each board, at this second
    if (b.al[cur] === "1") { lines.push(`<span style="color:var(--det)">&#9632;</span> board ${b.id} ${m.title}: ${m.alert}`); return; }
    if (b.s[cur] < 0) return;
    const vals = m.cols.map((c, k) => b.c[k][cur] === null ? null
      : `${c.label} ${c.sign && b.c[k][cur] > 0 ? "+" : ""}${b.c[k][cur]}${c.unit ? " " + c.unit : ""}`).filter(Boolean);
    const ev = b.ev[cur] === "1";
    lines.push(`<span style="color:var(${ev ? "--mev" : "--mod"})">&#9646;</span> board ${b.id} ${m.title}: ${vals.join(", ")}`
               + (ev ? ` <b style="color:var(--mev)">${m.ev}</b>` : ""));
  });
  const ce = CAM.events.find(c => c.i - 6 <= cur && cur <= c.j + 11);
  if (ce) lines.push(`<span style="color:var(--cam)">&#9673;</span> watch event ${ce.event}: ${ce.label || ce.kind}${ce.note ? " (" + ce.note + ")" : ""}`);
  mk2.filter(m => m.kind !== "cam" && m.kind !== "still" && Math.abs(m.i - cur) <= 30).forEach(m =>
    lines.push(`<span style="color:var(${m.kind === "change" ? "--shape" : "--note"})">${m.kind === "change" ? "&#9646;" : "&#9656;"}</span> `
               + `${clk(m.i)} ${m.text.replace(/</g, "&lt;")}`));
  dsum.innerHTML = lines.length ? lines.map(l => `<div class="dline">${l}</div>`).join("")
                                : `<div class="dline dquiet">no event at this second</div>`;
  // each link's two witnesses: what each direction did (an observation, not a verdict)
  PAIRS.forEach((P, k) => {
    const va = sizeAt(P.ab, cur), vb = P.ba >= 0 ? sizeAt(P.ba, cur) : -2, e = PAIREL[k];
    const la = va >= 1.15, lb = vb >= 1.15, f = v => v < 0 ? "–" : v.toFixed(1) + "×";
    e[1].className = "v";
    e[1].textContent = P.ba >= 0 ? `${P.a}→${P.b} ${f(va)} · ${P.b}→${P.a} ${f(vb)}` : `${P.a}→${P.b} ${f(va)}`;
    if (va < 0 || (P.ba >= 0 && vb < 0)) { e[2].className = "nd"; e[2].textContent = "no data (frames lost)"; }
    else if (la && lb) { e[2].className = "both"; e[2].textContent = "changed both ways"; }
    else if (la || lb) { e[2].className = "one"; e[2].textContent = `changed one way only: ${la ? P.a + "→" + P.b : P.b + "→" + P.a}`; }
    else if (D.below && va >= 0 && va < D.below && (P.ba < 0 || vb < D.below)) { e[2].className = "st"; e[2].textContent = "steadier than quiet"; }
    else { e[2].className = "q"; e[2].textContent = "quiet"; }
  });
}
function seek(i) { cur = Math.max(0, Math.min(N - 1, i)); render(); }
const camcard = document.getElementById("camcard"), camimg = document.getElementById("camimg"), camnote = document.getElementById("camnote");
const stage = document.getElementById("stage");
if (CAM.frames.length) { camcard.hidden = false; stage.classList.add("hascam"); }
camimg.addEventListener("click", () => { stage.classList.toggle("cambig"); layoutTL(); });   // tap: bigger, again: back
camimg.addEventListener("error", () => { camimg.hidden = true; camnote.dataset.k = "";
  camnote.textContent = "frame not found: open this page in its watch folder, or through a web server started there (see replay.py)"; });
/* the camera: the latest frame of the last few seconds (it keeps about one a second, with gaps:
   a second without its own frame shows the one before, so playing does not flash) */
const FI = CAM.frames.map(f => f.i), HOLD = 6, PRE = new Set();
function frameBefore(i) { let lo = 0, hi = FI.length - 1, k = -1;
  while (lo <= hi) { const m = (lo + hi) >> 1; if (FI[m] <= i) { k = m; lo = m + 1; } else hi = m - 1; } return k; }
function showFrame() {
  if (!CAM.frames.length) return;
  const k = frameBefore(cur), f = k >= 0 && cur - FI[k] <= HOLD ? CAM.frames[k] : null;
  const ev = CAM.events.find(c => c.i - 6 <= cur && cur <= c.j + 11);
  if (f) {
    camimg.hidden = false;
    if (camimg.getAttribute("src") !== f.src) camimg.setAttribute("src", f.src);
    const age = cur - f.i;
    const note = (ev ? `watch event ${ev.event}: ${ev.label || ev.kind}${ev.note ? " (" + ev.note + ")" : ""}` : "")
               + (age > 1 ? `${ev ? " · " : ""}frame from ${clk(f.i)}` : "");
    if (camnote.dataset.k !== note) { camnote.textContent = note; camnote.dataset.k = note; }
    if (playing) for (let j = k + 1; j <= k + 6 && j < CAM.frames.length; j++) {   // load the next ones ahead
      const s = CAM.frames[j].src; if (!PRE.has(s)) { PRE.add(s); new Image().src = s; } }
  } else {
    camimg.hidden = true;
    const nx = CAM.frames.find(g => g.i > cur) || CAM.frames[0], key = "none " + nx.i;
    if (camnote.dataset.k !== key) {        // (built once, not every tick)
      camnote.dataset.k = key;
      camnote.innerHTML = "no frame kept for this moment (the camera keeps frames around the watch's events)";
      const b = document.createElement("button"); b.textContent = `${clk(nx.i)} →`;
      b.addEventListener("click", () => seek(nx.i)); camnote.appendChild(b);
    }
  }
}
const still = matchMedia("(prefers-reduced-motion: reduce)");
function echoes(dt) {                    // waves: rings travel out along each active path
  if (mode !== "waves" || still.matches) return;
  fanEls.forEach(F => {
    if (!F) return;
    if (F.lvl === 0) { F.echo.setAttribute("opacity", 0); return; }
    F.ph = (F.ph + dt * (0.5 + 1.3 * F.f)) % 1;
    const R = FAN.r[2] + F.ph * (F.end - FAN.r[2]);
    F.echo.setAttribute("d", arcPath(F.ax, F.ay, R, F.th, F.half));
    F.echo.setAttribute("stroke", F.c);
    F.echo.setAttribute("opacity", ((1 - F.ph) * (0.35 + 0.2 * F.lvl)).toFixed(2));
  });
  const R = ringEls[String(D.near[cur] || "")];
  if (R) {
    R.ph = (R.ph + dt * (0.5 + 1.3 * R.f)) % 1;
    R.echo.setAttribute("r", FAN.r[2] + R.ph * FS * 7);
    R.echo.setAttribute("stroke", R.c);
    R.echo.setAttribute("opacity", ((1 - R.ph) * 0.75).toFixed(2));
  }
}
function tick(ts) {
  if (!playing) return;
  if (last) { const dt = (ts - last) / 1000; acc += dt * Number(speedSel.value); const s = Math.floor(acc);
    if (s) { acc -= s; cur += s; if (cur >= N - 1) { cur = N - 1; setPlay(false); } render(); }
    if (playing) echoes(Math.min(dt, 0.1)); }
  last = ts; requestAnimationFrame(tick);
}
let mode = "";
function setMode(m) {
  mode = m === "lines" ? "lines" : "waves";
  gLines.style.display = mode === "lines" ? "" : "none";
  gWaves.style.display = mode === "waves" ? "" : "none";
  document.body.classList.toggle("v-lines", mode === "lines"); document.body.classList.toggle("v-waves", mode === "waves");
  document.getElementById("vWaves").classList.toggle("on", mode === "waves");
  document.getElementById("vLines").classList.toggle("on", mode === "lines");
  render();
}
document.getElementById("vWaves").addEventListener("click", () => setMode("waves"));
document.getElementById("vLines").addEventListener("click", () => setMode("lines"));
const playBtn = document.getElementById("play");
function setPlay(p) { playing = p; last = 0; acc = 0; playBtn.innerHTML = p ? "&#10073;&#10073;<span class='w2'> Pause</span>" : "&#9654;<span class='w2'> Play</span>";
  playBtn.setAttribute("aria-label", p ? "Pause" : "Play"); if (p) requestAnimationFrame(tick); render(); }
playBtn.addEventListener("click", () => setPlay(!playing));
speedSel.addEventListener("change", render);
function jumpEv(dir) {
  const E = ITEMS; const e = dir > 0 ? E.find(e => e.i > cur + 5) : [...E].reverse().find(e => e.i < cur - 5);
  if (e) seek(Math.max(0, e.i - 5));
}
document.getElementById("next").addEventListener("click", () => jumpEv(1));
document.getElementById("prev").addEventListener("click", () => jumpEv(-1));
document.addEventListener("keydown", e => {
  if (e.target.tagName === "SELECT") return;
  if (e.key === " ") { e.preventDefault(); setPlay(!playing); }
  else if (e.key === "ArrowRight") seek(cur + (e.shiftKey ? 60 : 1));
  else if (e.key === "ArrowLeft") seek(cur - (e.shiftKey ? 60 : 1));
  else if (e.key === "n") jumpEv(1); else if (e.key === "p") jumpEv(-1);
});
let drag = false;
cv.addEventListener("pointerdown", e => { drag = true; cv.setPointerCapture(e.pointerId); seek(iOfX(e.offsetX)); });
cv.addEventListener("pointermove", e => { const i = iOfX(e.offsetX); if (drag) seek(i);
  showTip(e, `<b>${clk(i)}</b><br>` + NAMES.map((nm, d) => `${nm.replace("-", "→")} ${sizeAt(d, i) < 0 ? "–" : sizeAt(d, i).toFixed(2)}`).join("<br>")); });
cv.addEventListener("pointerup", () => drag = false);
cv.addEventListener("pointerleave", hideTip);
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { readRamp(); layoutTL(); render(); });
addEventListener("resize", layoutTL);
readRamp(); layoutTL(); cur = 0; setMode(D.view);
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
