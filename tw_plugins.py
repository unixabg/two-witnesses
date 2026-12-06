# SPDX-FileCopyrightText: 2026 Richard Nelson
# SPDX-License-Identifier: Apache-2.0
"""tw_plugins.py - the modules' plug-ins for the computer (docs/MODULES.md, stage 5).

A module that sends records of its own (kind 8, TWZ lines) brings a small file,
modules/<name>/host/decode.py, saying how to read them and what to show; the
tools (dash.py, replay.py, tw_setid.py) stay the same for every module. What a
tool shows comes from the boards (their TWZ lines, and the module lists in TWV),
not from how an image was built: the kit carries every plug-in.

A plug-in declares (see modules/mic/host/decode.py):

    ID, NAME, TITLE                 its module id, its name (as in TWV), a heading
    decode(subtype, data) -> dict   one record's values (None: not one it shows)
    COLUMNS  [dict(key, label, fmt)]    values shown as a table, per board
    SERIES   dict(key, label, unit, lo, hi)   the one drawn over time, per board
    EVENT    key: a true value is an event (yellow)
    ALERT    key: a true value is trouble (red), ALERT_TEXT says what
    summary(values, recent) -> str  a few words beside the board ("mic -60 dB SOUND")

A module without a plug-in still shows: "module 7: N records".
"""
import glob
import importlib.util
import os

KIT = os.path.dirname(os.path.abspath(__file__))
_cache = None


def load(kit=KIT):
    """{module id: plug-in}, from modules/*/host/decode.py (each loaded once)"""
    global _cache
    if _cache is not None and kit == KIT:
        return _cache
    found = {}
    for path in sorted(glob.glob(os.path.join(kit, "modules", "*", "host", "decode.py"))):
        name = os.path.basename(os.path.dirname(os.path.dirname(path)))
        try:
            spec = importlib.util.spec_from_file_location(f"tw_plugin_{name}", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            found[int(mod.ID)] = mod
        except Exception as e:          # a broken plug-in must not stop a tool
            print(f"plug-in {path}: {e}")
    if kit == KIT:
        _cache = found
    return found


def twz(f):
    """the fields of a TWZ line after its kind (board, boot, record, module, subtype, txseq, clock,
    hex) -> (board, boot, record, module, subtype, values or None); None if not one"""
    try:
        board, boot, rec, mid, sub = int(f[0]), int(f[1]), int(f[2]), int(f[3]), int(f[4])
        data = bytes.fromhex(f[7]) if len(f) >= 8 else b""
    except (ValueError, IndexError):
        return None
    p = load().get(mid)
    vals = None
    if p:
        try:
            vals = p.decode(sub, data)
        except Exception:
            vals = None
    return board, boot, rec, mid, sub, vals


def name_of(mid):
    p = load().get(mid)
    return p.NAME if p else f"module {mid}"
