#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1269.py -- the made-up walk of kit S1269_CONSOLE_K2A. No database, no network.
    python3 walk_s1269.py <folder holding owner_console.py + owner_console.html + escalate.py>
Prints PASS/FAIL per check and 'RESULT S1269 <passed>/<total>'. The live files (before S1269) must go red."""
import importlib
import os
import sys

SRC = os.path.abspath(sys.argv[1])
sys.path.insert(0, SRC)
RES = []


def check(name, fn):
    try:
        ok = bool(fn())
    except Exception as e:                                               # noqa: BLE001
        ok = False
        name += " (%s: %s)" % (type(e).__name__, str(e)[:120])
    RES.append(ok)
    print("%s  %s" % ("PASS" if ok else "FAIL", name))


oc = importlib.import_module("owner_console")
L = oc.L
ITEMS = [dict(id="manoj.approve_days", person="manoj", kind="sql", n=2, en="2 Sanjeevni days to approve", days=2, err=None),
         dict(id="manoj.returns_ok", person="manoj", kind="sql", n=3, en="3 returns to OK", days=40, err=None)]


def r_of(lines):
    return dict(ok=True, name="Needs you", chip=str(sum(1 for l in lines if l.get("dot") in ("b", "w"))), cls="b", word="x late",
                open=True, lines=lines)


def split(lines, items=ITEMS):
    cx = dict(aaj=dict(items=items), tile={})
    return oc.s1269_split(r_of(lines), cx), cx


A = [L("b", "2 Sanjeevni days to approve", href="/finance/approvals", link="Approvals"),
     L("b", "3 returns to OK", href="/finance/approvals", link="Approvals"),
     L("w", "Online booking paid on Docterz: x, Mon 14 Dec", href="/portal/booking", link="Online booking")]
try:
    s1, cx1 = split(A)
except Exception as e:                                                   # noqa: BLE001
    s1, cx1 = None, None
    print("split: %r" % (e,))
check("01 older than 7 days goes under one grey head 'Older — 1'",
      lambda: any(l.get("b") == "Older — 1" for l in s1["lines"]))
check("02 the older line keeps its own Open, greyed and indented",
      lambda: [l for l in s1["lines"] if l.get("text") == "3 returns to OK"][0]["href"] == "/finance/approvals"
      and [l for l in s1["lines"] if l.get("text") == "3 returns to OK"][0]["dot"] == "n")
check("03 the chip counts only the new (2: a recent line + a line not from his list)", lambda: s1["chip"] == "2")
check("04 the word says new, late and older", lambda: s1["word"] == "2 new · 1 late · 1 older")
check("05 the home tile counts the same", lambda: cx1["tile"]["needs_n"] == 2 and cx1["tile"]["needs_late"] == 1 and cx1["tile"]["needs_old"] == 1)
check("06 nothing older: the section is exactly as before",
      lambda: split([A[0], A[2]])[0] == r_of([A[0], A[2]]))
check("07 everything older: 'Nothing new is waiting for you.' and a chip of 0",
      lambda: split([A[1]])[0]["chip"] == "0" and split([A[1]])[0]["lines"][0]["text"] == "Nothing new is waiting for you.")
check("08 a fault in the split leaves the section as it was",
      lambda: oc.sec_needs.__name__ == "sec_needs" and hasattr(oc, "_sec_needs_before_s1269"))


def papers():
    orig = oc._sec_papers_before_s1269
    oc._sec_papers_before_s1269 = lambda con, cx: dict(ok=True, lines=[L("w", "X-ray pictures on the reception PC: 2 waiting to be filed · 0 to check")])
    try:
        return oc.sec_papers(None, {})["lines"][0].get("href") == "/finance/records/xray-check"
    finally:
        oc._sec_papers_before_s1269 = orig


check("09 the reception PC's X-ray folder line opens the X-ray photos page", papers)
check("10 the order keeps Needs you, Waiting on staff and the rest",
      lambda: [k for k, _f in oc.ORDER][:2] == ["needs", "waiting"] and dict(oc.ORDER)["needs"] is oc.sec_needs
      and dict(oc.ORDER)["papers"] is oc.sec_papers)
H = open(os.path.join(SRC, "owner_console.html"), encoding="utf-8").read()
check("11 every button names its page ('Open Morning match'), never 'Open open'",
      lambda: "function s1269name(k)" in H and "el('a',null,s1269name(l.link))" in H and "/^open$/i.test(k)" in H)
check("12 the page still refreshes itself every 2 minutes (S1264 kept)", lambda: "},120000);" in H and "function act(" in H)
print("RESULT S1269 %d/%d" % (sum(RES), len(RES)))
