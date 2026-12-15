#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1389.py -- the made-up walk of kit S1389_CONSOLE_LAB_LINE (on S1278's stubs). Made-up packs, lab_due and due-door (stub files in a temp
folder); no database, no network, no real data.
    python3 walk_s1389.py <folder holding owner_console.py + owner_console.html + escalate.py>
Prints PASS/FAIL per check and 'RESULT S1389 <passed>/<total>'. The live file (before S1389) must go red."""
import importlib
import json
import os
import sys
import tempfile
import types

SRC = os.path.abspath(sys.argv[1])
sys.path.insert(0, SRC)
RES = []
TMP = tempfile.mkdtemp(prefix="w1389_")


def check(name, fn):
    try:
        ok = bool(fn())
    except Exception as e:                                               # noqa: BLE001
        ok = False
        name += " (%s: %s)" % (type(e).__name__, str(e)[:140])
    RES.append(ok)
    print("%s  %s" % ("PASS" if ok else "FAIL", name))


ST = {"rows": [], "num": "9" * 10, "boom": False}
pk = types.ModuleType("packs")


def _view(con, today):
    if ST["boom"]:
        raise RuntimeError("made-up packs fault")
    return ST["rows"]


pk._s1103_view = _view
pk._s1103_ensure = lambda con: None
pk._setting = lambda con, k: ST["num"] if k == "gst.hemant_wa" else ""
sys.modules["packs"] = pk
oc = importlib.import_module("owner_console")
STUB = os.path.join(TMP, "due_door.py")
with open(STUB, "w", encoding="utf-8") as fh:
    fh.write("import json, os\ndef read(db_path=None, role='owner', on=None):\n"
             "    return json.load(open(os.path.join(os.path.dirname(__file__), 'answer.json')))\n")
SRCS4 = [dict(key=k, ok=True, n=0, note="", error="") for k in ("licences", "renewals", "rm", "staff_jobs")]
DOORITEM = dict(source="renewals", ref="renewal:12", kind="renewal", what="Scooty insurance", group="Vehicle", due="2027-01-19", days=37,
                state="amber", who=["manoj"], staff=False, since="", url="/scanapp/rm/vehicles", note="")


def door(ok=True, items=(DOORITEM,)):
    with open(os.path.join(TMP, "answer.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(ok=ok, sources=SRCS4, items=list(items), error="" if ok else "no database"), fh)
    oc.DUE_PY = STUB


def R(key, title, due, status, state="open", hw="From 07-Jan-2027, daily at 10:00"):
    return dict(key=key, title=title, due=due, status=status, state=state, hemant_words=hw)


CMP = R("cmp08:2026-10", "GST CMP-08 — Oct–Dec 2026", "2027-01-18", "notdue")
G4 = R("gstr4:2026", "GSTR-4 annual return — FY 2026-27", "2027-06-30", "notdue")
OLD = R("cmp08:2026-07", "GST CMP-08 — Jul–Sep 2026", "2026-10-18", "over", hw="Daily at 10:00 · last: sent")
DONE = R("cmp08:2026-04", "GST CMP-08 — Apr–Jun 2026", "2026-07-18", "done", state="done")


LB = {"ans": None, "boom": False, "asked": 0}
lab = types.ModuleType("lab_due")


def _read():
    LB["asked"] += 1
    if LB["boom"]:
        raise RuntimeError("made-up lab fault")
    return LB["ans"]


lab.read = _read
sys.modules["lab_due"] = lab
LINE = dict(source="lab", ref="activity", kind="lab", what="Labmate changes to check today — 2", group="NK Pathology", due="", days=None,
            state="amber", who=["manoj"], staff=False, since="", url="/finance/lab/activity", note="")


def L_(n=1, ok=True, err=None):
    return dict(ok=ok, sources=[dict(key="lab", ok=ok, n=n, note="", error=err)], items=[LINE] * n)


def due(rows=(), **k):
    ST.update(rows=list(rows), boom=k.get("gst_boom", False), num="9" * 10)
    LB.update(ans=k.get("lab", L_()), boom=k.get("lab_boom", False))
    door(ok=k.get("door_ok", True), items=k.get("items", (DOORITEM,)))
    cx = dict(today="2026-12-15")
    return oc.sec_due(None, cx), cx


def texts(r):
    return [(l.get("b") or "") + l.get("text", "") for l in r["lines"]]


LT = "Lab · Labmate changes to check today — 2"
check("01 today's Labmate changes: ONE amber line, opening the lab's activity page by its name",
      lambda: (lambda r: texts(r).count(LT) == 1 and (lambda l: l["dot"] == "w" and l["href"] == "/finance/lab/activity" and l["link"] == "Lab activity" and l["who"] == "NK Pathology")(
          [l for l in r["lines"] if l["text"] == LINE["what"]][0]))(due()[0]))
check("02 none today: no lab line, the source still read", lambda: (lambda t: not any("Lab" in x for x in texts(t[0])) and t[1]["s1277_sources"] == (6, 6, []))(due(lab=L_(0))))
check("03 all six read: 'sources 6 of 6', nothing named as still to come", lambda: "sources 6 of 6" in due()[0]["word"] and due()[1]["s1277_sources"][:2] == (6, 6) and oc.S1277_LATER == ())


def chip(cx):
    was = oc._sec_cards_before_s1277
    oc._sec_cards_before_s1277 = lambda con, c: dict(head=dict(chips=[dict(t="System"), dict(t="need you")]), layout=dict(right=["glance"], open=[]))
    try:
        return oc.sec_cards(None, cx)["head"]["chips"][1]
    finally:
        oc._sec_cards_before_s1277 = was


check("04 the top bar: 'Sources: 6 of 6 connected', green", lambda: (lambda c: c["t"] == "Sources: 6 of 6 connected" and c["c"] == "g" and not c.get("why"))(chip(due()[1])))
check("05 the lab's list faulty (a raise, ok false, or an empty answer): one amber line, the others still shown, the bar 5 of 6 amber",
      lambda: all((lambda t: sum(1 for x in texts(t[0]) if x == "The lab's list could not be read just now.") == 1 and "Renewal · Scooty insurance" in texts(t[0])
                   and "GST · GST CMP-08 — Oct–Dec 2026" in texts(t[0]) and chip(t[1])["t"] == "Sources: 5 of 6 connected" and chip(t[1])["c"] == "w")(due([CMP], **k))
                  for k in (dict(lab_boom=True), dict(lab=L_(0, ok=False, err="no lab.db")), dict(lab=None), dict(lab={}))))
check("06 the Scan App's door failing: the lab's and GST's lines still shown", lambda: (lambda r: LT in texts(r) and "GST · GST CMP-08 — Oct–Dec 2026" in texts(r))(due([CMP], door_ok=False)[0]))
check("07 the order: an overdue red line first, the dated amber lines, then the lab's", lambda: (lambda t: t[0].endswith("Jul–Sep 2026") and t.index("Renewal · Scooty insurance") < t.index(LT))(texts(due([CMP, OLD])[0])))
check("08 nothing due anywhere: said once, green", lambda: (lambda r: texts(r) == ["Nothing due in its reminder time."] and r["cls"] == "g" and r["chip"] == "clear")(due(items=(), lab=L_(0))[0]))
check("09 a fault anywhere gives a grey section, never an exception", lambda: oc.sec_due(None, None)["chip"] == "not read")
check("10 read once a build; every earlier section and its order kept", lambda: (LB.update(asked=0), due(), LB["asked"])[2] == 1 and [k for k, _f in oc.ORDER][-2:] == ["due", "cards"] and len(oc.ORDER) == len(dict(oc.ORDER)))
print("RESULT S1389 %d/%d" % (sum(RES), len(RES)))
