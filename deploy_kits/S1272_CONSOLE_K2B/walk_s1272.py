#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1272.py -- the made-up walk of kit S1272_CONSOLE_K2B. A made-up database in memory, no network, no real data.
    python3 walk_s1272.py <folder holding owner_console.py + owner_console.html + escalate.py>
Prints PASS/FAIL per check and 'RESULT S1272 <passed>/<total>'. The live files (before S1272) must go red."""
import datetime as dt
import importlib
import os
import sqlite3
import sys
import types

SRC = os.path.abspath(sys.argv[1])
sys.path.insert(0, SRC)
RES = []


def check(name, fn):
    try:
        ok = bool(fn())
    except Exception as e:                                               # noqa: BLE001
        ok = False
        name += " (%s: %s)" % (type(e).__name__, str(e)[:140])
    RES.append(ok)
    print("%s  %s" % ("PASS" if ok else "FAIL", name))


# ---- made-up readers (the real ones are proved by the whole reading the installer builds on a copy) --------------------------------------
STATE = {"mpr": "applied", "swap": True}
bs = types.ModuleType("bank_sms")
bs.sms_total_p = lambda con, unit, day: 985000 if unit == "clinic" else None
bm = types.ModuleType("bank_mpr_status")
bm.mpr_state = lambda con, day, unit=None: dict(state=STATE["mpr"], applied_at="2026-12-13T08:56:29")
cr = types.ModuleType("clinic_register")
cr.physio_row = lambda con, d: dict(cash_p=50000, upi_p=0, received_at="")
cm = types.ModuleType("clinic_money")
cm.match_day = lambda con, d: dict(explained=([dict(code="tender_swap", amount_p=60000, text="₹600 the counter put under Cash, Docterz billed as UPI.")]
                                              if STATE["swap"] else []), flags=[])
for m in (bs, bm, cr, cm):
    sys.modules[m.__name__] = m
oc = importlib.import_module("owner_console")
L = oc.L
DAY = "2026-12-12"


def db():
    c = sqlite3.connect(":memory:")
    c.executescript("""
CREATE TABLE clinic_day_revenue (business_date TEXT, cons_count INT, free_revisits INT, morning INT, evening INT, xray_count INT, proc_count INT);
INSERT INTO clinic_day_revenue VALUES ('2026-12-12', 15, 3, 15, 4, 9, 3);
CREATE TABLE patient_visit (visit_id TEXT, visit_date TEXT, clinic_id TEXT, patient_uid TEXT, mobile_fp TEXT, had_procedure TEXT);
INSERT INTO patient_visit VALUES ('a','2026-12-12','C1','U1','',''),('b','2026-12-12','C2','U2','',''),('c','2026-12-12','C3','','',''),
                                 ('d','2026-11-02','C1','U1','',''),('e','2026-10-02','C3','U9','','');
CREATE TABLE physio_session (id INT, course_id INT, day TEXT, amount_p INT, voided_at TEXT NOT NULL DEFAULT '');
INSERT INTO physio_session VALUES (1,1,'2026-12-12',50000,''),(2,1,'2026-12-12',50000,'2026-12-12 10:00');
CREATE TABLE bank_sms_settlement (unit TEXT, business_date TEXT, received_at TEXT, amount_p INT);
INSERT INTO bank_sms_settlement VALUES ('clinic','2026-12-12','2026-12-13 07:02:55',985000);
CREATE TABLE amir_step_log (id INTEGER PRIMARY KEY, day TEXT, step INT, note TEXT, done_at TEXT);
INSERT INTO amir_step_log (day, step, note, done_at) VALUES ('2026-12-13', 1, 'remote', '2026-12-13 11:05:00');
""")
    return c


NOW = dt.datetime(2026, 12, 13, 12, 30)


def att():
    P = lambda n, h, m, late=False: dict(name=n, uid=n, first=dt.datetime(2026, 12, 13, h, m), late=late)
    return dict(day=dict(present=[P("SHIVANI", 8, 10), P("Alisha", 8, 55, True)], absent=[dict(name="Amir", uid="amir"), dict(name="Sukhveer", uid="sk")],
                         present_count=2, total=4), usual={"sk": (600, "10:00")})


def cx0(**k):
    c = dict(now=NOW, today="2026-12-13", clinic_day=DAY, sanj_day=DAY, tile=dict(clinic="₹25,400", clinic_word="Clinic 12‑Dec · matched",
                                                                                   clinic_cls="g", sanj="₹18,200", sanj_word="Sanjeevni 12‑Dec · filed",
                                                                                   sanj_cls="w", needs_n=3, needs_late=1, wait_flagged=5,
                                                                                   sys_word="51 of 51 feeds fresh", sys_cls="g"))
    c.update(k)
    return c


# ---- Needs you ----------------------------------------------------------------------------------------------------------------------------
NEEDS = dict(ok=True, name="Needs you", chip="3", cls="b", word="3 new · 1 late · 2 older", open=True, lines=[
    L("b", "Sanjeevni Medicos: 2 days to approve (since 10‑Dec)", href="/finance/approvals", link="Sanjeevni Medicos"),
    L("b", "Purchase orders: Pharmacy alerts: 1", href="/finance/porders/flow", link="Purchase orders"),
    L("w", "31 slips not in Docterz", href="/finance/clinic/not-in-docterz", link="Slips not in Docterz"),
    L("n", "", b="Older — 2", who="waiting more than 7 days; each still opens its page"),
    dict(L("n", "Kal ka hisaab: Darpan's cash not marked received: 3 days", href="/finance/darpan/kal", link="Kal ka hisaab"), sub=True),
    dict(L("n", "Petty book entries to confirm: 9", href="/finance/petty", link="Petty book"), sub=True)])


def needs():
    c = cx0()
    return oc.s1272_needs(dict(NEEDS), c), c


check("01 Needs you: 'days to approve' then 'Darpan cash' come last, after the older lines",
      lambda: [l.get("text")[:20] for l in needs()[0]["lines"][-2:]] == ["Sanjeevni Medicos: 2", "Kal ka hisaab: Darpa"])
check("02 Needs you: the older lines fold under one grey line with its Show button",
      lambda: (lambda ls: [l for l in ls if l.get("grp") == "needs-old"][0]["gshow"] == "Show 1" and [l.get("text") for l in ls if l.get("ingrp") == "needs-old"] == ["Petty book entries to confirm: 9"])(needs()[0]["lines"]))
check("03 Needs you: an older 'Darpan cash' line is lifted out (amber, not indented)",
      lambda: (lambda l: l["dot"] == "w" and not l.get("sub") and not l.get("ingrp"))(needs()[0]["lines"][-1]))
check("04 Needs you: the chip, the word and the home tile count what is shown (4 to act, 2 late, 1 older)",
      lambda: (lambda r, c: r["chip"] == "4" and r["word"] == "4 to act · 2 late · 1 older" and c["tile"]["needs_n"] == 4 and c["tile"]["needs_old"] == 1)(*needs()))
check("05 Needs you: nothing older and nothing to move -- exactly as before",
      lambda: (lambda r: oc.s1272_needs(r, cx0()) == r)(dict(ok=True, lines=[L("w", "31 slips not in Docterz")], chip="1")))

# ---- Waiting on staff ---------------------------------------------------------------------------------------------------------------------
def waiting():
    orig = oc._sec_waiting_before_s1272
    oc._sec_waiting_before_s1272 = lambda con, cx: dict(ok=True, lines=[
        dict(L("b", "x", href="/finance/physio/book?day={since}", link="Physiotherapy"), act=dict(since="2026-10-25")),
        dict(L("b", "y", href="/finance/physio/book?day={since}", link="Physiotherapy"), act=dict(since=""))])
    try:
        return [l["href"] for l in oc.sec_waiting(None, {})["lines"]]
    finally:
        oc._sec_waiting_before_s1272 = orig


check("06 Waiting on staff: a door holding '{since}' opens on the line's own date (or the page itself)",
      lambda: waiting() == ["/finance/physio/book?day=2026-10-25", "/finance/physio/book"])

# ---- Today's work -> Clinic day -----------------------------------------------------------------------------------------------------------
WORK = [L("b", "Docterz Consultation report of Sat 12‑Dec has NOT reached the server"), L("n", "Any Docterz CSV — one door", href="/x", link="Docterz reports"),
        L("b", "Docterz daily collection of Sat 12‑Dec is NOT entered"), L("w", "Petty book: last entry")]


def work():
    orig = oc._sec_work_before_s1272
    oc._sec_work_before_s1272 = lambda con, cx: dict(ok=True, name="Today's work", chip="2 late", cls="b", lines=list(WORK))
    try:
        c = cx0()
        return oc.sec_work(None, c), c
    finally:
        oc._sec_work_before_s1272 = orig


check("07 Today's work: the Docterz report lines leave it (for Clinic day); its chip counts what stays",
      lambda: (lambda r, c: len(c["s1272_moved"]) == 2 and len(r["lines"]) == 2 and r["chip"] == "1 late" and r["open"] is False)(*work()))

MONEY = dict(ok=True, name="Money", chip="1 flag", cls="w", word="", lines=[
    L("g", " · Sat 12‑Dec · matched", b="Clinic ₹25,400", who="counter sheet by shivani 08:31"), dict(L("w", "a flag — with the staff"), sub=True),
    L("n", "Dec so far: clinic ₹1,52,100 (10 days) · Sanjeevni ₹2,11,480 (11 days) · physiotherapy ₹12,750")])
MONTH = dict(months=[dict(ym="2026-11", state="ended"), dict(ym="2026-12", state="running", revenue=dict(
    total=dict(total=37285700), heads=[dict(key="clinic", sub=dict(total=15210000)), dict(key="sanj", sub=dict(total=20800700)),
                                       dict(key="physio", sub=dict(total=1275000))]))])


def money(swap=True, month=MONTH):
    STATE["swap"] = swap
    c = cx0(s1272_moved=[L("g", "Docterz Consultation report of Sat 12‑Dec reached the server")], month=month)
    return oc.s1272_money(dict(MONEY), None, c)


check("08 Clinic day: named for its day; the Docterz line sits right after the clinic line and its own sub-lines",
      lambda: (lambda r: r["name"] == "Clinic day · Sat 12‑Dec" and r["lines"][2]["text"].startswith("Docterz Consultation report"))(money()))
check("09 Clinic day: cash keyed as UPI is 'same total, not a gap', and the chip is the day's word, not a flag count",
      lambda: (lambda r: "same total, not a gap" in r["lines"][0]["who"] and r["chip"] == "matched")(money()))
check("10 Clinic day: the month so far is the month view's own figures, the parts summing to ₹3,72,857 (F-2139)",
      lambda: (lambda l: l["fig"] == "₹3,72,857" and "₹2,08,007" in l["text"] and l["href"] == "/finance/console/month#2026-12" and l["dot"] == "n")(money()["lines"][-1]))
check("11 Clinic day: parts that do not sum to the total are said, in amber",
      lambda: (lambda l: l["dot"] == "w" and "the parts make" in l["text"])(money(month=dict(months=[dict(ym="2026-12", state="running", revenue=dict(
          total=dict(total=100), heads=[dict(key="clinic", sub=dict(total=50))]))]))["lines"][-1]))

# ---- Yesterday at a glance ----------------------------------------------------------------------------------------------------------------
def glance():
    con = db()
    return oc.sec_glance(con, cx0())


check("12 Yesterday at a glance: 3 seen · 1 new · 2 returning (by ID or clinic number), X-rays 9 · procedures 3 · physiotherapy 1 session",
      lambda: (lambda r: r["lines"][0]["text"] == "Patients: 3 seen · 1 new · 2 returning" and r["lines"][1]["text"].startswith("X")
               and "procedures 3 · physiotherapy 1 session" in r["lines"][1]["text"])(glance()))
check("13 Yesterday at a glance: calls & WhatsApp carry two buttons -- the tracked call list and the WhatsApp inbox",
      lambda: (lambda l: l["href"] == "/portal/console" and l["href2"] == "/portal/inbox" and l["link2"] == "WhatsApp inbox")(glance()["lines"][2]))
check("14 Yesterday at a glance: a fault gives a grey section, never an exception",
      lambda: oc.sec_glance(None, {})["chip"] == "not read")

# ---- Sanjeevni ----------------------------------------------------------------------------------------------------------------------------
SANJ = dict(ok=True, name="Sanjeevni", chip="5 open · 2 reports due", cls="b", word="", lines=[
    L("w", "Bill scan waiting: 3", href="/a", link="open"), L("b", "2 days to approve (10‑Dec to 11‑Dec)", href="/a", link="open"),
    L("b", "An order was never placed", href="/a", link="open"), L("w", "Janta this month: 51% above its 90-day pace", href="/a", link="open"),
    L("n", "36 items differ — nothing for you", href="/a", link="open"), L("w", "Marg watch · 29 changed bills", href="/b", link="Marg watch", fig=29)])


def sanj():
    c = cx0(s1272_topics={"approve"})
    return oc.s1272_sanj(dict(SANJ), c), c


check("15 Sanjeevni: a line Needs you carries is not repeated; to act first, red before amber",
      lambda: (lambda r: [l["text"][:10] for l in r["lines"][:2]] == ["An order w", "Bill scan "] and not any("to approve" in (l.get("text") or "") for l in r["lines"]))(sanj()[0]))
check("16 Sanjeevni: his pages and the for-your-information lines fold, each under its own Show",
      lambda: (lambda r: [l["gshow"] for l in r["lines"] if l.get("grp")] == ["Show 1", "Show 2"] and r["chip"] == "2 to act · 2 reports due"
               and "1 already in Needs you" in r["word"] and r["open"] is False)(sanj()[0]))

# ---- the cards ----------------------------------------------------------------------------------------------------------------------------
def cards(a=True, mpr="applied"):
    STATE["mpr"] = mpr
    return oc.sec_cards(db(), cx0(att=att() if a else None))


check("17 Cards: Clinic · Sanjeevni · Physio · Staff; the clinic's SMS with its time and the MPR email's time",
      lambda: (lambda r: [c["k"].split(" ·")[0] for c in r["cards"]] == ["Clinic", "Sanjeevni", "Physio", "Staff"]
               and [p["t"] for p in r["cards"][0]["pills"]] == ["SMS UPI ₹9,850 · 07:02", "MPR email 08:56"]
               and r["cards"][1]["pills"][0]["t"] == "bank SMS: not yet")(cards()))
check("18 Cards: an MPR not received is red; one still due is amber",
      lambda: cards(mpr="not_received")["cards"][0]["pills"][1]["c"] == "b" and cards(mpr="waiting")["cards"][0]["pills"][1]["c"] == "w")
check("19 Cards: Staff -- 2 of 4 in, who and when (late in amber), Sukhveer not yet, Amir remote 11:05, Bhati no biometric",
      lambda: (lambda c: c["k"] == "Staff · 2 of 4 in" and [p["t"] for p in c["pills"]] == ["Shivani 08:10", "Alisha 08:55", "Sukhveer — not yet",
                                                                                             "Amir — remote 11:05", "Bhati — no biometric"]
               and c["pills"][1]["c"] == "w" and c["st"] == "5 jobs late")(cards()["cards"][3]))
check("20 Cards: the top bar's chips and the layout (two columns, four open)",
      lambda: (lambda r: [h["t"] for h in r["head"]["chips"]] == ["System: 51 of 51 feeds fresh", "3 need you · 5 staff jobs late"]
               and r["layout"]["left"] == ["needs", "waiting"] and r["layout"]["open"] == ["needs", "waiting", "money", "glance"])(cards()))
check("21 Cards: no punches read -- said, never a fault; a fault gives a grey summary, never an exception",
      lambda: cards(a=False)["cards"][3]["pills"][0]["t"] == "today's punches not read" and oc.sec_cards(None, {})["chip"] == "not read")

# ---- the order ----------------------------------------------------------------------------------------------------------------------------
K = [k for k, _f in oc.ORDER]
check("22 The order: Needs you, Waiting on staff first; Today's work read before Clinic day; the glance after it; the cards last",
      lambda: K[:2] == ["needs", "waiting"] and K.index("work") < K.index("money") and K[K.index("money") + 1] == "glance" and K[-1] == "cards"
      and dict(oc.ORDER)["sanj"] is oc.sec_sanj and dict(oc.ORDER)["needs"] is oc.sec_needs and dict(oc.ORDER)["waiting"] is oc.sec_waiting)

# ---- the page -----------------------------------------------------------------------------------------------------------------------------
H = open(os.path.join(SRC, "owner_console.html"), encoding="utf-8").read()
check("23 The page: cards, the top bar's chips, two columns (one on the fold phone), sections by the layout",
      lambda: "function cardsRow(cs)" in H and "function head(hd)" in H and ".col{flex:1 1 560px" in H and "lay.left" in H and "lay.right" in H)
check("24 The page: folded lines stay hidden until their Show; a second button opens the WhatsApp inbox",
      lambda: ".line[hidden]{display:none}" in H and "openGroups[g]=!openGroups[g]" in H and "if(l.href2)" in H)
check("25 The page: no confirm() anywhere -- the lists' switch takes two taps",
      lambda: "confirm(" not in H and "Tap again: " in H)
check("26 The page: a figure is no page name ('Open Read 16' gone); 'Call list' is a page, 'Shavez's list' a list",
      lambda: "/\\d/.test(k)" in H and "/'s list$|^the list$/i.test(k)" in H)
check("27 The page still refreshes every 2 minutes, takes the five buttons, and opens a notification's line (S1264 kept)",
      lambda: "},120000);" in H and "function act(" in H and "/^w-[a-z_]+$/.test(h)" in H)
def money_fault():
    orig = oc._sec_money_before_s1272

    def boom(con, cx):
        raise RuntimeError("made-up fault")
    oc._sec_money_before_s1272 = boom
    try:
        return oc.sec_money(None, cx0(s1272_moved=[L("b", "Docterz Consultation report of Sat 12‑Dec has NOT reached the server")]))
    finally:
        oc._sec_money_before_s1272 = orig


check("28 Clinic day: if its own reading fails, the Docterz lines it took from Today's work are still shown, the bar red",
      lambda: (lambda r: r["lines"][-1]["text"].startswith("Docterz Consultation report") and r["cls"] == "b" and r["name"] == "Clinic day")(money_fault()))
check("29 Every button names its page: lower-case links ('corrections', 'review queue') become page names",
      lambda: [l["link"] for l in oc.s1272_named([L("n", "a", href="/x", link="corrections"), L("n", "b", href="/y", link="review queue"),
                                                  L("n", "c", href="/z", link="close it")])] == ["Corrections", "Review queue", "close it"])

print("RESULT S1272 %d/%d" % (sum(RES), len(RES)))
