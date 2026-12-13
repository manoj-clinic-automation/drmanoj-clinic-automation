#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1277.py -- the made-up walk of kit S1277_CONSOLE_K3_DUE. A made-up due door (a stub file written to a temp folder), no
database, no network, no real data.
    python3 walk_s1277.py <folder holding owner_console.py + owner_console.html + escalate.py>
Prints PASS/FAIL per check and 'RESULT S1277 <passed>/<total>'. The live files (before S1277) must go red."""
import importlib
import json
import os
import sys
import tempfile

SRC = os.path.abspath(sys.argv[1])
sys.path.insert(0, SRC)
RES = []
TMP = tempfile.mkdtemp(prefix="w1277_")


def check(name, fn):
    try:
        ok = bool(fn())
    except Exception as e:                                               # noqa: BLE001
        ok = False
        name += " (%s: %s)" % (type(e).__name__, str(e)[:140])
    RES.append(ok)
    print("%s  %s" % ("PASS" if ok else "FAIL", name))


oc = importlib.import_module("owner_console")
L = oc.L
STUB = os.path.join(TMP, "due_door.py")
ANS = os.path.join(TMP, "answer.json")
with open(STUB, "w", encoding="utf-8") as fh:
    fh.write("import json, os\nCALLS = []\ndef read(db_path=None, role='owner', on=None):\n"
             "    CALLS.append((db_path, role))\n    return json.load(open(os.path.join(os.path.dirname(__file__), 'answer.json')))\n")
SRCS4 = [dict(key=k, ok=True, n=1, note="", error="") for k in ("licences", "renewals", "rm", "staff_jobs")]
ITEMS = [dict(source="licences", ref="licence:47", kind="licence", what="Pharmacy drug licence", group="Clinic", due="2026-12-10", days=-3,
              state="red", who=["manoj"], staff=False, since="", url="/scanapp/licences/47", note=""),
         dict(source="renewals", ref="renewal:12", kind="renewal", what="Scooty insurance", group="Vehicle", due="2027-01-19", days=37,
              state="amber", who=["manoj"], staff=False, since="", url="/scanapp/rm/vehicles", note=""),
         dict(source="rm", ref="rm:30", kind="upkeep", what="Genset service", group="Power", due="2026-12-20", days=7,
              state="amber", who=["manoj", "shavez"], staff=False, since="", url="/scanapp/rm/30", note=""),
         dict(source="licences", ref="papers", kind="papers", what="Licence papers to upload: 3", group="", due="", days=None,
              state="todo", who=["manoj"], staff=False, since="", url="/scanapp/licences", note=""),
         dict(source="staff_jobs", ref="sj:count:2026-12", kind="staff_job", what="Monthly count", group="", due="2026-12-05", days=-8,
              state="red", who=["sukhveer"], staff=True, since="2026-12-05 09:00", url="/scanapp/staff-jobs", note="")]


def answer(items=ITEMS, srcs=SRCS4, ok=True):
    with open(ANS, "w", encoding="utf-8") as fh:
        json.dump(dict(ok=ok, door="S1270", sources=srcs, items=items, error="" if ok else "no database"), fh)
    oc.DUE_PY = STUB


def due(**k):
    answer(**k)
    cx = {}
    return oc.sec_due(None, cx), cx


check("01 Due soon: red first, then amber, then to-do; each with its kind, its date and days, opening its own page",
      lambda: (lambda r: [(l["dot"], l["b"], l["text"], l["link"]) for l in r[0]["lines"][:4]] == [
          ("b", "Licence · ", "Pharmacy drug licence", "Licences"), ("w", "Renewal · ", "Scooty insurance", "Vehicles"),
          ("w", "Upkeep · ", "Genset service", "Repair & maintenance"), ("n", "Papers · ", "Licence papers to upload: 3", "Licences")]
          and r[0]["lines"][0]["who"].startswith("10‑Dec · overdue 3 days"))(due()))
check("02 a job handed to staff is one grey count line here (its late one reaches Needs you already)",
      lambda: (lambda r: r[0]["lines"][4]["dot"] == "n" and r[0]["lines"][4]["text"].startswith("Handed to staff: 1 (Sukhveer)")
               and not any(l.get("text") == "Monthly count" for l in r[0]["lines"]))(due()))
check("03 the chip, colour and word: 3 due (red + coming up), red, '1 red · 2 coming up · 1 to do · sources 4 of 4', open on arrival",
      lambda: (lambda r: r[0]["chip"] == "3 due" and r[0]["cls"] == "b" and r[0]["word"] == "1 red · 2 coming up · 1 to do · sources 4 of 4"
               and r[0]["open"] is True and r[0]["name"].startswith("Due soon"))(due()))
check("04 one source down: said in a grey line; the others still shown; 3 of 4",
      lambda: (lambda r: r[1]["s1277_sources"][:2] == (3, 4) and r[0]["lines"][-1]["text"] == "Repair & maintenance could not be read just now."
               and r[0]["lines"][0]["text"] == "Pharmacy drug licence")(due(srcs=SRCS4[:2] + [dict(SRCS4[2], ok=False, error="x")] + SRCS4[3:])))
check("05 nothing due: 'Nothing due in its reminder time.', the chip clear and green",
      lambda: (lambda r: r[0]["lines"][0]["text"] == "Nothing due in its reminder time." and r[0]["chip"] == "clear" and r[0]["cls"] == "g")(due(items=[])))


def missing():
    oc.DUE_PY = os.path.join(TMP, "no_such.py")
    cx = {}
    return oc.sec_due(None, cx), cx


check("06 the door missing or failing: one grey section, never an exception; sources 0",
      lambda: (lambda r: r[0]["chip"] == "not read" and r[1]["s1277_sources"][0] == 0)(missing()) and due(ok=False)[0]["chip"] == "not read")


def cards():
    orig = oc._sec_cards_before_s1277
    oc._sec_cards_before_s1277 = lambda con, cx: dict(ok=True, cards=[], head=dict(chips=[dict(t="System: ok", c="g"), dict(t="3 need you", c="b")]),
                                                      layout=dict(left=["needs", "waiting"], right=["money", "glance", "sanj"], open=["needs"]))
    try:
        return oc.sec_cards(None, dict(s1277_sources=(4, 4, [])))
    finally:
        oc._sec_cards_before_s1277 = orig


check("07 the top bar: 'Sources: 4 of 6 connected' (amber -- GST and NK's lab lines not yet), second of three chips",
      lambda: [c["t"] for c in cards()["head"]["chips"]] == ["System: ok", "Sources: 4 of 6 connected", "3 need you"] and cards()["head"]["chips"][1]["c"] == "w")
check("08 the layout: Due soon right after Yesterday at a glance, open on arrival",
      lambda: cards()["layout"]["right"] == ["money", "glance", "due", "sanj"] and "due" in cards()["layout"]["open"])
check("11 every source failing (the door still ok): never green, never 'nothing due' -- amber, '0 of 4 read'",
      lambda: (lambda r: r[0]["cls"] == "w" and r[0]["chip"] == "0 of 4 read" and r[0]["lines"][0]["dot"] == "w"
               and not any(l.get("text") == "Nothing due in its reminder time." for l in r[0]["lines"]))(
          due(items=[], srcs=[dict(s, ok=False, error="x") for s in SRCS4])))
K = [k for k, _f in oc.ORDER]
check("09 the order: Due soon read before the cards (they count its sources); every earlier section kept",
      lambda: K.index("due") == K.index("cards") - 1 and K[:2] == ["needs", "waiting"] and dict(oc.ORDER)["cards"] is oc.sec_cards
      and all(k in K for k in ("month", "work", "money", "glance", "att", "sanj", "papers", "system")))


def clean():
    due()
    return "s1277_scanapp_due" not in sys.modules and not any(n.endswith(".pyc") for _r, _d, fs in os.walk(TMP) for n in fs)


check("10 the Scan App's door is read by path: never left in sys.modules, no .pyc written beside it", clean)
print("RESULT S1277 %d/%d" % (sum(RES), len(RES)))
