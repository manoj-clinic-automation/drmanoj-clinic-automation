#!/usr/bin/env python3
"""walk_s1682.py -- S1682_PUSH_WORDS_AND_SHELF's walk (the parent, S799, 26-Dec-2026; D12 §3 B, §3 H). Writes nothing outside its temp folder.

    python3 walk_s1682.py <portal folder with callback_clock.py> <finance folder with evening_check.py, register_push.py, day_check.py>
                          <tile_grants.json> [<the files before the kit: callback_clock.py evening_check.py register_push.py tile_grants.json>]

callback_clock.send() answers a Sent: the same three numbers (unpacked, indexed, tuple(), compared, JSON) and .bare, the logins nothing
reached; words() says them; the evening check's and the register push's outcome lines carry them and the day check still reads those
lines; tile_grants.json v61 masks 'Meri attendance' for arjundev and nothing else moved. The files before the kit go red."""
import importlib.util
import json
import os
import sys
import tempfile

PD, FD, TG = sys.argv[1], sys.argv[2], sys.argv[3]
OLD = sys.argv[4:8]
OK, ALL = [0], [0]


def ck(name, cond, info=""):
    ALL[0] += 1
    if cond:
        OK[0] += 1
    print("%s %s%s" % ("PASS" if cond else "FAIL", name, (" -- " + str(info)[:240]) if not cond and info != "" else ""))


def load(name, path, extra=None):
    sys.dont_write_bytecode = True
    for p in extra or ():
        if p not in sys.path:
            sys.path.insert(0, p)
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sys.modules[name] = m
    sp.loader.exec_module(m)
    return m


TMP = tempfile.mkdtemp(prefix="walk_s1682_")
os.environ["S1631_OFF"] = os.path.join(TMP, "s1631_off")          # the reception people are not added in the walk
open(os.environ["S1631_OFF"], "w").close()
CB = load("callback_clock", os.path.join(PD, "callback_clock.py"), [PD])
devices = {"shavez": 2, "alisha": 0, "shivani": 0, "reception": 1}
CB.SUBS_OF = lambda u: [{"endpoint": "x%d" % i} for i in range(devices.get(u, 0))]
pusher = lambda w, payload: (devices.get(w, 0), 0)
posted = []
CB.NTFY_POST = lambda url, title, body, click: posted.append(body) or True
cfgv = {}
CB.cfg = lambda name, default="": cfgv.get(name, default)
has = hasattr(CB, "Sent") and hasattr(CB, "words")
res = CB.send(pusher, ["shavez", "alisha", "shivani"], "t", "b", "/x", "tag")
ck("K01 send() answers the same three numbers: sent 2, failed 0, ntfy 0", tuple(res) == (2, 0, 0) and res == (2, 0, 0) and list(res) == [2, 0, 0], res)
s_, f_, n_ = res
ck("K02 it unpacks, indexes and goes to JSON as before", (s_, f_, n_) == (2, 0, 0) and res[0] == 2 and json.dumps(res) == "[2, 0, 0]")
ck("K03 .bare names the logins no device reached (alisha, shivani), never shavez", has and getattr(res, "bare", None) == ("alisha", "shivani"), getattr(res, "bare", None))
ck("K04 words() says them; a plain tuple and a full reach say nothing", has and CB.words(res) == " · no device: alisha, shivani" and CB.words((1, 0, 0)) == ""
   and CB.words(CB.send(pusher, ["shavez"], "t", "b", "/x", "tag")) == "")
cfgv["PORTAL_STAFF_NTFY_URL"] = "https://ntfy.example/topic"
res2 = CB.send(pusher, ["shavez", "alisha"], "t", "b 1234567890", "/x", "tag")
ck("K05 with a staff ntfy topic the bare logins are carried there: ntfy 1, no 'no device' words, the number masked", tuple(res2) == (2, 0, 1)
   and (not has or CB.words(res2) == "") and posted and "1234567890" not in posted[-1], (res2, posted[-1:]))
cfgv.clear()
res3 = CB.send(None, ["alisha"], "t", "b", "/x", "tag")
ck("K06 no pusher at all: (0, 0, 0) and the login said as unreached", tuple(res3) == (0, 0, 0) and (not has or CB.words(res3) == " · no device: alisha"), res3)
CB.SUBS_OF = lambda u: (_ for _ in ()).throw(OSError("unreadable"))
res4 = CB.send(pusher, ["shavez"], "t", "b", "/x", "tag")
ck("K07 the devices list unreadable: the push goes as before and no words are guessed", tuple(res4) == (2, 0, 0) and (not has or CB.words(res4) == ""), res4)

EV = load("evening_check", os.path.join(FD, "evening_check.py"), [FD])
EV.CC_MOD = CB
sent = ("sent %d, failed %d, ntfy %d" % tuple(res)) + (EV._nodev(res) if hasattr(EV, "_nodev") else "")
ck("K08 the evening check's words: 'sent 2, failed 0, ntfy 0 · no device: alisha, shivani'", sent == "sent 2, failed 0, ntfy 0 · no device: alisha, shivani", sent)
src_ev = open(os.path.join(FD, "evening_check.py"), encoding="utf-8").read()
src_rp = open(os.path.join(FD, "register_push.py"), encoding="utf-8").read()
ck("K09 its three outcome lines carry the words; the register push's one", src_ev.count("_nodev(res)) if res") == 2 and src_ev.count("_nodev(sent_once[0])") == 1
   and src_rp.count('getattr(_ev(), "_nodev", lambda r: "")(res)) if res') == 1)
EV.CC_MOD = type("Stub", (), {})()                                   # an old call-back clock without words(): nothing breaks
ck("K10 an old call-back clock (no words()) gives '' and never breaks the line", (EV._nodev(res) if hasattr(EV, "_nodev") else None) == "")
DC = load("day_check", os.path.join(FD, "day_check.py"), [FD])
ck("K11 the day check still reads the lines: reached with 2 sent, not reached with none (the words after)",
   DC._s977_reached("sent 2, failed 0, ntfy 0 · no device: alisha") is True and DC._s977_reached("sent 0, failed 0, ntfy 0 · no device: alisha") is False)
RP = load("register_push", os.path.join(FD, "register_push.py"), [FD])
RP.CC_MOD = CB
ck("K12 register_push loads with the evening check beside it and finds _nodev", getattr(RP._ev(), "_nodev", None) is not None)

g = json.load(open(TG, encoding="utf-8"))
ck("K13 tile_grants.json v61: arjundev masks 'Meri attendance' only", g.get("version") == 61 and g["users"].get("arjundev") == {"mask": ["Meri attendance"]}
   and "S1682 v61" in g.get("_note", ""))
if len(OLD) == 4:
    o = json.load(open(OLD[3], encoding="utf-8"))
    g2 = json.loads(json.dumps(g))
    g2["version"], g2["_note"] = o["version"], o["_note"]
    g2["users"].pop("arjundev", None)
    ck("K14 nothing else in tile_grants.json moved", g2 == o)
    import difflib
    for i, (new, name) in enumerate(((os.path.join(PD, "callback_clock.py"), "callback_clock.py"), (os.path.join(FD, "evening_check.py"), "evening_check.py"),
                                      (os.path.join(FD, "register_push.py"), "register_push.py"))):
        a = open(OLD[i], encoding="utf-8").read().splitlines()
        b = open(new, encoding="utf-8").read().splitlines()
        ch = [l for l in difflib.unified_diff(a, b, lineterm="", n=0) if l[:1] in "+-" and not l.startswith(("+++", "---"))]
        lim = {"callback_clock.py": 60, "evening_check.py": 16, "register_push.py": 2}[name]
        ck("K%02d %s: only the S1682 lines changed (%d lines)" % (15 + i, name, len(ch)), 0 < len(ch) <= lim, len(ch))
else:
    ck("K14 the files before the kit to compare with", False, "not given")
print("RESULT walk_s1682 %d/%d" % (OK[0], ALL[0]))
