# SPDX-FileCopyrightText: 2026 Richard Nelson
# SPDX-License-Identifier: Apache-2.0
"""tw_presence.py - which boards are still sending, and which restarted.

Every board numbers its records (TWR, TWM, TWV, TWX, TWZ) one after another, and
tags them with its start (boot) tag, which changes each time it starts. So:

  - a board is SILENT when no new record of it has come for SILENT_S seconds
    (records from every board arrive several times a second; TWM alone comes every
    second), whether it lost power, crashed, or went out of reach;
  - it is BACK when a new record of it arrives again;
  - it RESTARTED when its start tag changes. Back with the same start tag means it
    kept running: out of reach for a while, or its reports were not getting through.

Old records passed on again later (a relaying board can hold a board's last frame
for hours) carry a record number already seen, or one frame's worth of records of
a start the board has left behind: they are ignored. A new start tag counts once
its records have kept coming for CAND_S (the tag is one byte, so a restart can
draw the same one: numbers starting again also count as a restart).

A hole in the whole stream (the computer's listener stopped, the cable came out)
is not any board's silence: if no line at all came for HOLE_S, the clock of every
board is moved on by the hole.

Used by listen.py and watch.py (a line in their logs), replay.py (the timeline and
"About this recording") and dash.py (restarts on a board's line).

    p = Presence()
    p.line(t)                                   # for every line (seconds)
    p.feed(board, boot, record, t)              # for every record, see record_key()
    for e in p.check(t): print(p.say(e))        # now and then
"""
import datetime as dt

SILENT_S = 20       # no new record for this long: silent
HOLE_S = 10         # no line at all for this long: a hole in the recording, not a silence
CAND_S = 1.5        # a new start tag counts once its records have gone on for this long
CAND_DROP = 50      # the same tag, numbers this far back: started again (a one-byte tag can repeat)

RECORD_KINDS = ("TWR", "TWM", "TWV", "TWX", "TWZ")


def record_key(kind, f):
    """(board, boot, record number) of a record line, f = its fields after the kind; None if not one"""
    try:
        if kind == "TWR":                       # rx,tx,txseq,hop,recseq,boot,...
            return int(f[0]), int(f[5]), int(f[4])
        if kind in ("TWM", "TWV", "TWX", "TWZ"):  # board,boot,record,...
            return int(f[0]), int(f[1]), int(f[2])
    except (IndexError, ValueError):
        pass
    return None


def line_key(line):
    """record_key of a raw line (with or without the host's time in front), or None"""
    p = line.split(",", 8)
    if p and p[0] not in RECORD_KINDS:
        p = p[1:]                               # host_ns,KIND,...
    if not p or p[0] not in RECORD_KINDS:
        return None
    return record_key(p[0], p[1:])


def clock(t):
    return f"{dt.datetime.fromtimestamp(t):%H:%M:%S}"


def span(s):
    s = int(round(s))
    if s < 120:
        return f"{s} s"
    if s < 7200:
        return f"{s // 60} min"
    return f"{s // 3600} h {s % 3600 // 60:02d} min"


class _Board:
    __slots__ = ("boot", "rec", "last", "silent", "since", "cand", "restarts", "restart_t")

    def __init__(self, boot, rec, t):
        self.boot, self.rec, self.last = boot, rec, t
        self.silent, self.since = False, None
        self.cand = None                        # a new start not yet sure: [boot, newest record, first t]
        self.restarts, self.restart_t = 0, None


class Presence:
    def __init__(self, silent_s=SILENT_S, hole_s=HOLE_S, events=True):
        self.silent_s, self.hole_s, self.events = silent_s, hole_s, events
        self.b = {}
        self.t_line = None
        self.holes = []                         # (start, end) of holes in the whole stream
        self.out = []

    def line(self, t):
        """any line at all arrived at t"""
        if self.t_line is not None and t - self.t_line > self.hole_s:
            gap = t - self.t_line
            self.holes.append((self.t_line, t))
            for s in self.b.values():
                if not s.silent:
                    s.last += gap               # the hole is nobody's silence
        if self.t_line is None or t > self.t_line:
            self.t_line = t

    def feed(self, board, boot, rec, t):
        s = self.b.get(board)
        if s is None:
            self.b[board] = _Board(boot, rec, t)
            self._say(dict(kind="first", board=board, t=t))
            return
        restarted = False
        if boot == s.boot and rec > s.rec:
            s.rec, s.cand = rec, None           # its next record
        elif boot == s.boot and rec > s.rec - CAND_DROP:
            return                              # a second copy, or its last frame passed on again
        else:
            # another start tag (or its numbers started again: the tag is one byte, a new start
            # can draw the old one). Sure only once its numbers go on rising for CAND_S: an old
            # frame passed on again is one frame, and never gets there
            c = s.cand
            if c is None or c[0] != boot or rec < c[1] - CAND_DROP:
                s.cand = [boot, rec, t]
                return
            if rec <= c[1]:
                return
            c[1] = rec
            if t - c[2] < CAND_S:
                return
            s.boot, s.rec, s.cand = boot, rec, None
            restarted = True
            s.restarts += 1
            s.restart_t = t = c[2]              # it started when its first record came
        if s.silent:
            self._say(dict(kind="back", board=board, t=t, since=s.since, restarted=restarted))
        elif restarted:
            self._say(dict(kind="restart", board=board, t=t, gap=max(0.0, t - s.last)))
        s.silent, s.last = False, max(s.last, t)

    def _say(self, e):
        if self.events:                         # dash.py only counts restarts: keeps no list
            self.out.append(e)

    def check(self, t):
        """-> the events since the last check (first heard, silent, back, restarted)"""
        for board, s in sorted(self.b.items()):
            if not s.silent and t - s.last > self.silent_s:
                s.silent, s.since = True, s.last
                self._say(dict(kind="silent", board=board, t=s.last))
        out, self.out = self.out, []
        return out

    def silent_now(self):
        """{board: since} of the boards silent now"""
        return {b: s.since for b, s in self.b.items() if s.silent}

    def restarts(self, board):
        """(how many restarts seen, when the last was) of a board"""
        s = self.b.get(board)
        return (s.restarts, s.restart_t) if s else (0, None)

    @staticmethod
    def say(e):
        b = e["board"]
        if e["kind"] == "first":
            return f"board {b} heard"
        if e["kind"] == "silent":
            return f"board {b} silent since {clock(e['t'])} (no new record for {SILENT_S} s)"
        if e["kind"] == "back":
            how = ("restarted: it lost power or reset" if e["restarted"] else
                   "same start: it kept running, out of reach or its reports not getting through")
            return f"board {b} back after {span(e['t'] - e['since'])} ({how})"
        if e["kind"] == "restart":
            return f"board {b} restarted (silent {span(e['gap'])})"
        return f"board {b} {e['kind']}"
