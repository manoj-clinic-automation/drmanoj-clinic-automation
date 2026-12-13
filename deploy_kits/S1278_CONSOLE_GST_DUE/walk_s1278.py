#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1278.py -- the made-up walk of kit S1278_CONSOLE_GST_DUE. A made-up packs module and a made-up due door (stub files in a temp
folder); no database, no network, no real data.
    python3 walk_s1278.py <folder holding owner_console.py + owner_console.html + escalate.py>
Prints PASS/FAIL per check and 'RESULT S1278 <passed>/<total>'. The live file (before S1278) must go red."""
import importlib
import json
import os
import sys
import tempfile
import types

SRC = os.path.abspath(sys.argv[1])
sys.path.insert(0, SRC)
RES = []
TMP = tempfile.mkdtemp(prefix="w1278_")


def check(name, fn):
    try:
        ok = bool(fn())
    except Exception as e:                                               # noqa: BLE001
        ok = False
        name += " (%s: %s)" % (type(e).__name__, str(e)[:140])
    RES.append(ok)
    print("%s  %s" % ("PASS" if ok else "FAIL", name))


ST = {"rows": [], "num": "9999999999", "boom": False}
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


def due(rows, **k):
    ST.update(rows=rows, boom=k.get("boom", False), num=k.get("num", "9999999999"))
    door(ok=k.get("door_ok", True))
    cx = dict(today="2026-12-13")
    return oc.sec_due(None, cx), cx


def texts(r):
    return [(l.get("b") or "") + l.get("text", "") for l in r["lines"]]


check("01 CMP-08 Oct–Dec (due 18-Jan, 36 days): an amber GST line opening the packs page's GST box; GSTR-4 (June) not yet shown",
      lambda: (lambda r: "GST · GST CMP-08 — Oct–Dec 2026" in texts(r) and not any("GSTR-4" in t for t in texts(r))
               and [l for l in r["lines"] if l.get("text") == "GST CMP-08 — Oct–Dec 2026"][0]["href"] == "/finance/packs#d_gst"
               and [l for l in r["lines"] if l.get("text") == "GST CMP-08 — Oct–Dec 2026"][0]["link"] == "GST")(due([CMP, G4])[0]))
check("02 a line marked done is never shown",
      lambda: not any("Apr–Jun" in t for t in texts(due([DONE, CMP])[0])))
check("03 an overdue CMP-08 is red and comes first, before the Scan App's amber lines",
      lambda: (lambda r: r["lines"][0]["dot"] == "b" and r["lines"][0]["text"] == "GST CMP-08 — Jul–Sep 2026" and r["cls"] == "b")(due([CMP, OLD])[0]))
check("04 Hemant's number not set on the packs page: the line says he is not being reminded",
      lambda: "not set on the packs page" in [l for l in due([CMP], num="")[0]["lines"] if l.get("text", "").startswith("GST CMP-08")][0]["who"])
check("05 all five sources read: 'sources 5 of 5'; the top bar counts 5 of 6 (NK's lab lines to come)",
      lambda: "sources 5 of 5" in due([CMP])[0]["word"] and due([CMP])[1]["s1277_sources"][:2] == (5, 5)
      and oc.S1277_LATER == ("NK lab lines",))
check("06 the packs GST reading failing: one amber 'GST could not be read', the Scan App's lines still shown",
      lambda: (lambda r: "GST could not be read just now." in texts(r) and "Renewal · Scooty insurance" in texts(r))(due([CMP], boom=True)[0]))
check("07 the Scan App's door failing: the GST line still shown, its four sources said amber",
      lambda: (lambda r: "GST · GST CMP-08 — Oct–Dec 2026" in texts(r) and sum(1 for t in texts(r) if t.endswith("could not be read just now.")) == 4)(
          due([CMP], door_ok=False)[0]))
check("08 the section is named for tax too: 'Due soon — renewals, licences, tax, machines'",
      lambda: due([CMP])[0]["name"] == "Due soon — renewals, licences, tax, machines")
check("09 a fault anywhere gives a grey section, never an exception; no day known: GST said unread, the rest shown",
      lambda: oc.sec_due(None, None)["chip"] == "not read" and "GST could not be read just now." in texts(oc.sec_due(None, {})))
check("10 the order: 'due' is this kit's, still just before the cards; every earlier section kept",
      lambda: dict(oc.ORDER)["due"] is oc.sec_due and [k for k, _f in oc.ORDER][-2:] == ["due", "cards"])
print("RESULT S1278 %d/%d" % (sum(RES), len(RES)))
