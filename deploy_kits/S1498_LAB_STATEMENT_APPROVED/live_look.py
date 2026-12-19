#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_look.py <folder with the new lab_*.py> <the live finance folder> <the live lab folder> <scratch folder>
S1408's live-shape gate: a COPY of the live lab.db (and of the DTH laptop's) is made in the scratch folder, and every lab
page is opened on that copy, as each login, with the new files. The live databases are only read (mode=ro); no phone is
rung (the pushes go to a file in the scratch folder). Prints counts and seconds only -- never a name or a number."""
import json
import os
import re
import shutil
import sqlite3
import sys
import time

NEW, FIN, LAB, TMP = (os.path.abspath(x) for x in sys.argv[1:5])
os.makedirs(os.path.join(TMP, "dth"), exist_ok=True)
for p in ("lab.db", "dth/lab.db"):
    if os.path.isfile(os.path.join(LAB, p)):
        a = sqlite3.connect("file:%s?mode=ro" % os.path.join(LAB, p), uri=True, timeout=30)
        b = sqlite3.connect(os.path.join(TMP, p))
        a.backup(b)
        a.close()
        b.close()
for p in ("lab_heartbeat.json", "lab_heartbeat_dth.json"):
    if os.path.isfile(os.path.join(LAB, p)):
        shutil.copy(os.path.join(LAB, p), TMP)
FDB = os.environ.get("FIN_DB", os.path.join(FIN, "finance.db"))
STUB = os.path.join(TMP, "pushes.jsonl")
os.environ.update(LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"), LAB_DTH_DB=os.path.join(TMP, "dth", "lab.db"), FIN_DB=FDB,
                  LAB_BEAT=os.path.join(TMP, "lab_heartbeat.json"), LAB_BEAT_DTH=os.path.join(TMP, "lab_heartbeat_dth.json"),
                  LAB_MASTERS_SRC=os.environ.get("LAB_MASTERS_SRC", os.path.join(LAB, "masters", "masters_sources.json")), LAB_PUSH_STUB=STUB)
sys.path.insert(0, FIN)
sys.path.insert(0, NEW)
f = sqlite3.connect("file:%s?mode=ro" % FDB, uri=True, timeout=10, check_same_thread=False)
WHO = {"user": ""}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_alerts as AL                                                   # noqa: E402
import lab_critical as CR                                                 # noqa: E402

os.environ.setdefault("HOME_FRAME", "/root/portal/home_frame.py")
app = Flask("live_look")
lab_door.init(app, lambda: f)
import bhawna_home as BH                                                  # noqa: E402 -- S1443

BH.init(app, lambda: f, None, lambda: {"user": WHO["user"]} if WHO["user"] else {})
cl = app.test_client()
import lab_master as LM                                                   # noqa: E402 -- S1445: the data step and the three pages, on the copy
import lab_masters_page as MP0                                            # noqa: E402
bad, slow, seen = [], [], {}
_c = MP0.con_ro()
MS_ = LM.master(_c)
_c.close()
fsh_ = [x["id"] for x in MS_["tests"] if any("FOLLICLE STIM" in n.upper() for _k, n in x["lm"]) or x["name"] == "FSH"]
if len(MS_["packs"]) < 53:
    bad.append("packages %d" % len(MS_["packs"]))
if len(fsh_) > 1:
    bad.append("FSH twice: %s" % fsh_)
lost_ = [p["name"] for p in MS_["packs"] if any(i.startswith("n:") for i in p["tests"])]
if lost_:
    bad.append("a package holds a test nobody knows: %s" % lost_[:5])
for u_, p_, w_ in (("manoj", "", 200), ("bhawna", "?t=uric%20acid", 200), ("manoj", "/costs", 200), ("manoj", "/expenses", 200), ("ranjit", "", 403)):
    WHO["user"] = u_
    t = time.time()
    r = cl.get("/finance/lab/tests" + p_)
    slow.append((time.time() - t, "tests" + p_))
    if r.status_code != w_:
        bad.append("tests%s as %s: %s" % (p_, u_, r.status_code))
bad += ["%s not mounted" % k for k in vars(lab_door) if k.endswith("_FAILED") and vars(lab_door)[k]]
c = J.con()
had = c.execute("SELECT COUNT(*) FROM lab_alert WHERE seen_at IS NULL").fetchone()[0] if J.has(c, "lab_alert") else 0
c.close()
c = J.con()
was = c.execute("SELECT id, code FROM lab_critical WHERE approved_at IS NULL AND closed_at IS NULL").fetchall() if J.has(c, "lab_critical") else []
left = CR.open_list(c, force=True)
nm = J.test_master(c)[0]
ids = set(x["row"] for x in left)


def tally(xs):
    d = {}
    for x in xs:
        d[x] = d.get(x, 0) + 1
    return ", ".join("%s %d" % z for z in sorted(d.items())) or "none"


crit_said = "critical open %d -> %d; withdrawn: %s; left: %s" % (len(was), len(left), tally(
    nm.get(k) or k for i, k in was if i not in ids), tally(x["test"] for x in left))
blank = c.execute("SELECT COUNT(*) FROM lm_results WHERE unit IS NULL").fetchone()[0]
c.close()
import datetime as _dt                                                     # noqa: E402
YDAY = (_dt.date.fromisoformat(J.today()) - _dt.timedelta(days=1)).isoformat()
c = J.con()                                                                # S1433: the bills of 70 days with no test line, as they read now
named, bare = [], 0
for k in range(0, 71):
    for b in [b for bl in J.day_bills(c, (_dt.date.fromisoformat(J.today()) - _dt.timedelta(days=k)).isoformat()).values() for b in bl]:
        src, ref = b["key"].split("|", 1)
        if c.execute("SELECT 1 FROM bill_tests WHERE source=? AND refno=? AND code NOT LIKE 'G99%' LIMIT 1", (src, ref)).fetchone():
            continue
        x = [t[1] for t in J.tests_of(c, src, ref)]
        named += [" + ".join(x)] if x else []
        bare += 0 if x else 1
c.close()
c = J.con()                                                                # S1466: urine's three parts are one test on every bill of 70 days
whole_, left_ = {}, {}
for k in range(0, 71):
    for b in [b for bl in J.day_bills(c, (_dt.date.fromisoformat(J.today()) - _dt.timedelta(days=k)).isoformat()).values() for b in bl]:
        src, ref = b["key"].split("|", 1)
        for t in J.tests_of(c, src, ref):
            if re.match(r"(?i)\s*(physical|chemical|microscopic) exam", t[1] or ""):
                left_[t[0][:6]] = left_.get(t[0][:6], 0) + 1
            elif re.search(r"(?i)glycos", t[1] or "") or (t[0] in ("G02S01T14", "G02S01T15") and t[1] != "Bil" and len([1 for y in J.tests_of(c, src, ref) if y[0].startswith("G02S01T1") and "ilirubin" in y[1]]) > 1):
                left_["G03 " + t[1]] = left_.get("G03 " + t[1], 0) + 1     # S1469: HbA1c and Bil on every bill too
            elif re.search(r"R/M$|^Urine |^Semen analysis|^Bil$|^HbA1c$", t[1] or ""):
                whole_[t[1]] = whole_.get(t[1], 0) + 1
c.close()
if [x for x in left_ if x[:3] in ("G03", "G04", "G27")]:
    bad.append("a part of an examination still stands by itself: %s" % left_)
rm_ = dict((t["name"], t["rate"]) for t in MS_["tests"] if t["name"] in ("Urine R/M", "Stool R/M") or "PHYSICAL EXAM" in t["name"].upper())
if sorted(rm_) != ["Stool R/M", "Urine R/M"]:
    bad.append("the list: %s" % rm_)
import lab_one_exam as X71                                                # S1471: which names on the cards of 70 days are still Labmate's own
long_ = {}
c = J.con()
for k in range(0, 71):
    for b in [b for bl in J.day_bills(c, (_dt.date.fromisoformat(J.today()) - _dt.timedelta(days=k)).isoformat()).values() for b in bl]:
        for t in J.tests_of(c, *b["key"].split("|", 1)):
            if len(t[1] or "") > 14 and t[1] not in X71.CARD.values():
                long_[t[1]] = long_.get(t[1], 0) + 1
c.close()
if any(re.search(r"HAEMOGRAM|STIMULATING|LUTEINIZING|ESTRADIOL", x) for x in long_):
    bad.append("a long name still stands on the cards: %s" % long_)
part_said = "LONG NAMES LEFT ON THE CARDS: %s; " % (", ".join("%s %d" % z for z in sorted(long_.items(), key=lambda z: -z[1])[:12]) or "none") + "URINE AND STOOL 70 days: %s; rates %s; of others by itself: %s; " % (whole_, rm_, left_ or "none")
log_said = part_said + "BILLS WITH NO TEST LINE, 70 days: named %d (%s), still without a name %d; " % (len(named), tally(named), bare)
T0 = time.time()
said = J.tick()
tick_s = time.time() - T0
for u, p in (("sukhveer", "subah"), ("ranjit", "subah"), ("sukhveer", "subah?batch=ipd"), ("sukhveer", "subah?batch=receipt"),
             ("ranjit", "pending"), ("ranjit", "pending?tab=rep"), ("ranjit", "subah/discharge"), ("bhawna", "desk"),
             ("bhawna", "desk/ps"), ("bhawna", "alerts"), ("manoj", "alerts"), ("bhawna", "balances"), ("bhawna", "payments"),
             ("bhawna", "api/bhawna_home"), ("ranjit", "api/staff_home"), ("shivani", "r"), ("shivani", "r?k=dth"),
             ("shivani", "r/reports"), ("shivani", "r?din=kal"), ("shivani", "statement"), ("bhawna", "statement?d=" + YDAY), ("shivani", "api/reception_card"), ("vikky", "c?t=h"), ("ranjit", "c?t=h"), ("shivani", "r/books"), ("shivani", "r/balance"), ("shivani", "r/estimate"),
             ("manoj", "backlog"), ("manoj", "check"), ("manoj", "activity"), ("manoj", "activity/table"), ("manoj", "masters"),
             ("manoj", "fix"), ("shivani", "test?b=r"), ("vikky", "test?b=c"), ("ranjit", "test?b=l"), ("manoj", "masters?tab=rates&show=differs"), ("manoj", "rates"), ("manoj", "packages"), ("manoj", "packages?v=more")):
    WHO["user"] = u
    t = time.time()
    r = cl.get("/finance/lab/" + p)
    t = time.time() - t
    h = r.get_data(as_text=True)
    seen[(u, p)] = h
    slow.append((t, p))
    if r.status_code != 200 or "Traceback" in h:
        bad.append("%s as %s: %s" % (p, u, r.status_code))
text = lambda h: re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", h))      # noqa: E731
m = [x for x in re.findall(r"Lab No\. (\d+)", text(seen[("sukhveer", "subah")] + seen[("sukhveer", "subah?batch=ipd")])) if int(x) >= 7000]
if m:
    bad.append("%d sugar patients still on the morning list" % len(m))
if "चालू नहीं" in seen[("ranjit", "pending")]:
    bad.append("pending closed to ranjit")
home = json.loads(seen[("bhawna", "api/bhawna_home")])
staff = json.loads(seen[("ranjit", "api/staff_home")])
if len(home.get("critical") or []) != len(staff.get("critical") or []) or any("strip_line" not in r for r in home["pending_all"]):
    bad.append("the two homes do not carry the same critical values, or a row has no strip line")
c = J.con()
now = c.execute("SELECT COUNT(*) FROM lab_alert WHERE seen_at IS NULL").fetchone()[0]
c.close()
WHO["user"] = ""
AL.tick()
rang = sum(1 for _x in open(STUB, encoding="utf-8")) if os.path.isfile(STUB) else 0
slow.sort(reverse=True)


def stmt(h):
    g = dict(re.findall(r"id='(cash|upi|all)'>([\d,.]+)<", h))
    if "CHECK" not in h and len(g) < 3:
        bad.append("the statement has no totals")
    return "cash %s UPI %s to check %d not in Labmate %d" % (g.get("cash"), g.get("upi"), h.count(">CHECK<"), h.count("NOT IN LABMATE YET<"))


card = json.loads(seen[("shivani", "api/reception_card")])
shown = len(re.findall(r"class='kr'", (seen[("shivani", "r")].split("id='pichhle'", 1) + [""])[1].split("<section><h2>")[0]))
if shown != card["earlier_open"]:
    bad.append("earlier reports: the page shows %d, the card says %s" % (shown, card["earlier_open"]))
new_said = "EARLIER REPORTS with us %d (ready %d today included); STATEMENT today %s; yesterday %s" % (
    card["earlier_open"], card["reports_waiting"], stmt(seen[("shivani", "statement")]), stmt(seen[("bhawna", "statement?d=" + YDAY)]))
s = home.get("sugar") or {}
if slow[0][0] > 20:
    bad.append("slow: %s %.0f s" % (slow[0][1], slow[0][0]))
import lab_finder as FI                                                    # noqa: E402 -- S1427
import lab_masters_page as MP                                              # noqa: E402
met = {}
import html as _H                                                         # noqa: E402 -- S1443: Dr Bhawna's pages, for him first, then turned on
import lab_bhawna_pages as BP                                             # noqa: E402


def bget(u, p, want=200):
    WHO["user"] = u
    t = time.time()
    r = cl.get(p)
    slow.append((time.time() - t, p.split("?")[0]))
    h = r.get_data().decode("utf-8", "replace")
    if r.status_code != want or "Traceback" in h:
        bad.append("%s as %s: %s" % (re.sub(r"\d{4,}", "#", p), u, r.status_code))
    return h


WHO["user"] = "bhawna"
if "Samples and reports" in bget("bhawna", "/finance/mine") or "Samples and reports" not in bget("manoj", "/finance/mine"):
    bad.append("before the switch: his new home or her old one")
WHO["user"] = "manoj"
if cl.post("/finance/lab/b/api", json={"a": "on"}).status_code != 200 or "Samples and reports" not in bget("bhawna", "/finance/mine"):
    bad.append("the switch does not turn her home")
for p in ("", "/you", "/pending", "/reception", "/ps", "/saran", "/money?d=" + YDAY):
    bget("bhawna", "/finance/lab/b" + p)
fig = json.loads(bget("bhawna", "/finance/lab/b/api/home"))
stm = dict(re.findall(r"id='(cash|upi)'>([\d,.]+)<", seen[("shivani", "statement")]))
if stm and any(abs(float(stm[k].replace(",", "")) - fig[k]) > 1 for k in stm):
    bad.append("her home's money is not the statement's: %s %s" % (stm, (fig["cash"], fig["upi"])))
h = bget("bhawna", "/finance/lab/b/money")                                 # S1444: the same sum on the page, and the register against the home
n3 = lambda h: [float(x.replace("₹", "").replace(",", "")) for x in re.findall(r"<div><b[^>]*>(.*?)</b><span>", h.split("class='n3'", 1)[1])]      # noqa: E731
m3 = n3(h)
if abs(m3[0] - fig["cash"]) > 1 or abs(m3[1] - fig["upi"]) > 1:
    bad.append("the money page %s is not her home's %s" % (m3, (fig["cash"], fig["upi"])))
h = bget("bhawna", "/finance/lab/b/balances")
b3 = re.search(r"Patients owe · (\d+)</span><b[^>]*>₹([\d,]+)</b></div><div[^>]*><span>Discount pending · (\d+)</span><b[^>]*>₹([\d,]+)", h)
if not b3 or abs(float(b3.group(2).replace(",", "")) - fig["due_all"]) > 1 or int(b3.group(3)) != fig["disc"]:
    bad.append("the register %s is not her home's %s, %s" % (b3 and b3.groups(), fig["due_all"], fig["disc"]))
m4_said = "HER MONEY: cash %g UPI %g; patients owe %s, %s; discount pending %s, %s; " % ((m3[0], m3[1]) + (b3.groups() if b3 else ("?",) * 4))
import lab_disc as D91                                                    # noqa: E402 -- S1491: the one sum on every bill of 19 days, against the parts; never a name
c = J.con()
t91 = time.time()
w91 = D91.waiting(c)
t91 = time.time() - t91
tot91, seen91, odd91, nod91 = 0, 0, [], 0
for k in range(0, 19):
    for b in [b for bl in J.day_bills(c, (_dt.date.fromisoformat(J.today()) - _dt.timedelta(days=k)).isoformat()).values() for b in bl]:
        S91 = D91.state(c, b["key"])
        if not S91:
            continue
        tot91, seen91 = tot91 + 1, seen91 + (1 if S91["new"] and S91["seen"] else 0)
        x91 = S91["gross"] + S91["fee"] + S91["over"] - S91["paid"] - S91["off"] - S91["disc"] - S91["pend"] - S91["bal"]
        if abs(x91) > 1:
            odd91.append("%s No. %s: %g" % (b["bill_date"][:10], J.norm_num(b["srlno"]), x91))
for x in w91:
    q91 = c.execute("SELECT IFNULL(disc,0) FROM bills WHERE source=? AND refno=?", x["bkey"].split("|", 1)).fetchone()[0]
    nod91 += 1 if q91 < 0.5 else 0
e91 = D91.early(c)
l91 = J.ledger(c)
os.environ["LAB_DISC_SINCE"] = "off"
o91 = J.ledger(c)
os.environ.pop("LAB_DISC_SINCE")
c.close()
if odd91 or t91 > 5 or len(w91) != int(b3.group(3) if b3 else -1):
    bad.append("the one sum: %s; %.1f s" % ("; ".join(odd91[:5]), t91))
m4_said = "DISCOUNT AND BALANCE: %d bills of 19 days add up, %d of them entered by reception since the start; pending %d (%s), %d of them with no discount in Labmate, %.1f s; earlier discounts %d, %g; the balances %d, %g (before this rule %d, %g); " % (
    tot91, seen91, len(w91), ", ".join("%s No. %s %g%s" % (J.dm(x["row"]["day"]), x["row"]["lab_no"], x["st"]["pend"], " + balance %g" % x["st"]["bal"] if x["st"]["bal"] else "") for x in w91[:12]), nod91, t91, len(e91), sum(x[5] for x in e91), l91["n"], l91["total"], o91["n"], o91["total"]) + m4_said
import lab_bhawna_more as MO                                              # noqa: E402 -- S1446: changes, the day check, prices, DTH
rows_ = lambda: J.con().execute("SELECT (SELECT COUNT(*) FROM lab_answer) || '/' || (SELECT COUNT(*) FROM lab_discharge)").fetchone()[0]      # noqa: E731
r0_ = rows_()
hc, hd, hp = bget("bhawna", "/finance/lab/b/changes"), bget("bhawna", "/finance/lab/b/dth"), bget("bhawna", "/finance/lab/b/prices")
for p in ("/slips", "/dth?old=receipt", "/dth?old=ipd", "/corrections", "/discharge", "/discharge.xlsx", "/discharge?m=2026-11", "/discharge?m=2026-10"):
    bget("bhawna", "/finance/lab/b" + p)
for p in ("/changes", "/dth", "/prices", "/discharge"):
    bget("ranjit", "/finance/lab/b" + p, 403)
kc = int((re.findall(r"Changes (\d+)", hc) or ["-1"])[0])
kd = int((re.findall(r"To complete (\d+)", hd) or ["-1"])[0])
if kc != fig["changes"] or kd != fig["dth"]["fill"] + fig["dth"]["discharge"]:
    bad.append("her home's counts are not the pages': changes %s/%s, DTH %s/%s" % (fig["changes"], kc, fig["dth"], kd))
heads_ = [re.sub(r"<[^>]+>", "", x) for x in re.findall(r"<h2[^>]*>(.*?)</h2>", hd)]
pd_ = json.loads(re.search(r"\nvar PD=(\{.*?\});\n", hp, re.S).group(1))
ck_ = []
for k in range(0, 8):
    d_ = (_dt.date.fromisoformat(J.today()) - _dt.timedelta(days=k)).isoformat()
    bget("bhawna", "/finance/lab/b/check?d=" + d_)
    h = bget("bhawna", "/finance/lab/b/changes?d=" + d_)
    c = J.con()
    o_ = MO.check_day(c, d_)
    c.close()
    ck_.append("%s %d/%d match %d look %d+%d straight %d wait %d" % (d_[8:], o_["entered"], o_["lab"], o_["matched"], len(o_["look"]), len(o_["seq"]), len(o_["straight"]), len(o_["wait"])))
adm_ = 0
for m_ in ("", "?m=2026-11"):
    for u_ in re.findall(r"href='(/finance/lab/b/dth/patient[^']+)'", bget("bhawna", "/finance/lab/b/discharge" + m_))[:40]:
        bget("bhawna", _H.unescape(u_))
        adm_ += 1
if rows_() != r0_:
    bad.append("opening the pages wrote an answer")
m6_said = "CHANGES %d, log altered %s; DAY CHECK %s; DTH to complete %d (%s); PRICES %d tests (%d with a rate) %d packages; %d admissions open; " % (
    kc, (re.findall(r"own log altered · (\d+)", hc) or ["0"])[0], "; ".join(ck_), kd, ", ".join(heads_), len(pd_["tests"]), sum(x["r"] is not None for x in pd_["tests"]), len(pd_["packs"]), adm_)
pats, stages, nc, waits = 0, [], [], 0
for k in range(0, 4):
    d_ = (_dt.date.fromisoformat(J.today()) - _dt.timedelta(days=k)).isoformat()
    h = bget("bhawna", "/finance/lab/b" + ("?d=" + d_ if k else ""))
    stages += re.findall(r"data-s='(\w+)' href", h) if not k else []
    for u_ in re.findall(r"data-s='\w+' href='([^']+)'", h):
        bget("bhawna", _H.unescape(u_))
        pats += 1
c = J.con()
short_no = {}
for k in range(0, 14):
    for b in [b for bl in J.day_bills(c, (_dt.date.fromisoformat(J.today()) - _dt.timedelta(days=k)).isoformat()).values() for b in bl]:
        src, ref = b["key"].split("|", 1)
        R = BP.readings(c, {"bill": {"source": src, "refno": ref}})
        nc += [x[0] for x in R["nc"]]
        waits += len(R["paper"])
c.close()
bh_said = m6_said + m4_said + "HER PAGES: %d samples and reports of 4 days open; today %s; her home: cash %g UPI %g due %g, all %g; pending %d, reception %d, for her %d; not compared in 14 days: %s; " % (
    pats, tally(stages), fig["cash"], fig["upi"], fig["due_today"], fig["due_all"], fig["pending"], fig["reception"], fig["you"], tally(nc)[:700])
c = J.con()
for k, n in c.execute("SELECT code, COUNT(*) FROM bill_tests WHERE asof IS NOT NULL GROUP BY code"):
    r_ = FI.row_of(nm.get(k)) if k in nm and (not k.startswith("G00") or "CULTURE" in (nm.get(k) or "").upper()) else None
    if r_:
        met.setdefault(r_["w"], []).append("%s %d" % (nm[k], n))
m5 = MP.model5(c)
WHO["user"] = "shivani"                                                    # S1464: the older page on its own address, the new list in its place
i64 = json.loads(re.search(r"var IT=(\[.*?\]),EST=", seen[("shivani", "test?b=r")], re.S).group(1))
t64 = [x for x in i64 if x["k"] == "t"]
w64 = lambda x: " " + re.sub(r"[^a-z0-9]+", " ", (x["n"] + " " + x["w"]).lower()) + " "                  # noqa: E731
for q_ in ("cbc", "vitamin d", "crp", "urine", "thyroid", "torch", "amh", "ferritin", "ana"):
    if not [x for x in t64 if all(" " + z in w64(x) for z in q_.split())]:
        bad.append("the search does not know " + q_)
if len(t64) < 110 or re.search("Agilus|MDC|Charak", seen[("shivani", "test?b=r")]) or "Agilus" not in seen[("ranjit", "test?b=l")]:
    bad.append("the search: %d tests, or a lab's name" % len(t64))
if cl.get("/finance/lab/test?old=1").get_data(as_text=True).count("class='fr'") != len(FI.ROWS) or "/finance/lab/test?b=r" not in seen[("shivani", "r")] or \
        "/finance/lab/test?b=l" not in seen[("ranjit", "pending")] or "/finance/lab/test?b=c" not in seen[("vikky", "c?t=h")]:
    bad.append("the search page or the line to it")
find_said = "THE LIST MEETS IN LABMATE: %s; RATES left %d, differ %d (card %s; list %s), to verify %d; Dr Bhawna's pending %d, Agilus %s, labs on the form %s; " % (
    "; ".join("%s: %s" % (w, ", ".join(sorted(x))) for w, x in sorted(met.items())), m5["tiles"]["left"], m5["tiles"]["differ"],
    ", ".join("%s %g/%g" % (r["lm_name"], r["lm"] or 0, r["card"]) for r in m5["rows"] + m5["profs"] if r["state"] == "waiting" and r["code5"] in FI.CARD and r.get("card")),
    ", ".join("%s %g/%g" % (r["lm_name"], r["lm"] or 0, r["card"]) for r in m5["rows"] + m5["profs"] if r["state"] == "waiting" and r.get("card_from")),
    len(m5["b3"]), home["counts"]["pending"], (home.get("agilus") or {}).get("n"), "/".join(J.out_labs()))
import lab_tools as LT                                                     # noqa: E402 -- S1452: the staff's price tools
bget("manoj", "/finance/lab/tools"); bget("bhawna", "/finance/lab/tools/home"); bget("bhawna", "/finance/lab/tools/ask"); bget("bhawna", "/finance/lab/tools", 403); bget("ranjit", "/finance/lab/tools/rates", 200 if LT.may("ranjit", "rates") else 403)
for u_ in ("shivani", "alisha", "shavez"):
    for p in ("tools/rates", "tools/rates?for=patient", "tools/why", "r/estimate"):
        h = bget(u_, "/finance/lab/" + p)
    if [x["id"] for x in json.loads(bget(u_, "/finance/lab/api/tools"))["tools"]] != [k[0] for k in LT.TOOLS if u_ in LT.logins(k[0])] or "/finance/lab/api/tools.js" not in bget(u_, "/finance/mine"):
        bad.append("the buttons of " + u_)
if 'onclick="when(' in h or "<option>Civil Lines</option>" not in h:
    bad.append("the Estimate without the new parts")
c = J.con()
M_ = LM.master(c)
a_, b_, m_ = LT.rate_rows(M_, True)
printed = [x for s_ in (a_, b_, m_) for _h, xs in s_ for x in xs]
o_, n_ = LT._est_model(c)[0], LT.est_model(c)[0]
c.close()
NEW_ = {"G03": "Urine R/M", "G03S01": "Urine R/M", "G04": "Stool R/M", "G04S01": "Stool R/M", "G01S03T18": "HbA1c"}      # S1466: these names change, no rate does
dif_ = [(x["c"], x["n"], x["r"], y["c"], y["n"], y["r"]) for x, y in zip(o_, n_) if (x["c"], x["r"], NEW_.get(x["c"], x["n"])) != (y["c"], y["r"], y["n"])]
if len(o_) != len(n_) or dif_:
    bad.append("the Estimate is not as before: %d items, now %d; %s" % (len(o_), len(n_), dif_[:3]))
by_ = dict((x["name"], x) for x in M_["tests"])
lay_ = [t for _h, its in LT.L1 + LT.L2 for it in its for t in it[1][:1]]
if [t for t in lay_ if not t.startswith("PKG:") and t not in by_] or len(printed) < 80:
    bad.append("the rate list: %d lines" % len(printed))
tool_said = "RATE LIST %d lines (page two %d: %s), no rate yet so not printed: %s; TSH %s, Hb %s; ESTIMATE: %d items, fasting put right on %d (%s), report time on %d (%s), not confirmed %d; " % (
    len(printed), sum(len(xs) for _h, xs in m_), ", ".join(x[0] for _h, xs in m_ for x in xs)[:700], ", ".join(t for t in lay_ if t in by_ and not LT.shown(by_[t])) or "none", by_["TSH"]["rate"], by_["Haemoglobin"]["rate"], len(n_),
    sum(bool(x["f"]) != bool(y["f"]) for x, y in zip(o_, n_)), ", ".join("%s %s" % (y["n"], "yes" if y["f"] else "no") for x, y in zip(o_, n_) if bool(x["f"]) != bool(y["f"]))[:400],
    sum(abs(x["h"] - y["h"]) > 0.01 for x, y in zip(o_, n_)), ", ".join("%s %g/%g" % (y["n"], x["h"], y["h"]) for x, y in zip(o_, n_) if abs(x["h"] - y["h"]) > 0.01)[:600], sum(1 for y in n_ if y.get("u")))
import lab_owner as OW                                                     # noqa: E402 -- S1458: his page and every link of it, the enquiry on the live master
h = bget("manoj", OW.ME); bget("bhawna", OW.ME, 403); bget("shivani", OW.ME, 403)
for p in sorted(set(re.findall(r'href="(/finance/lab/[^"]+)"', h))):
    bget("manoj", p)
import lab_enquiry as EN                                                   # noqa: E402
h = bget("manoj", EN.ENQ); bget("bhawna", EN.ENQ)
if f.execute("SELECT 1 FROM setting WHERE key='lab.tool.enquiry.logins'").fetchone() is None:
    bget("shivani", EN.ENQ, 403)
c = J.con()
its_, _r = EN.items(c)
t_ = time.time()
seen_ = [0, 0, 0]
for q_ in ("KUMAR", "DEVI", "SINGH", "1", "2", "ZZQQ"):
    xs_, no_ = EN.look(c, q_)
    seen_[0] += len(xs_)
    seen_[1] += sum(1 for x in xs_ if x["due"])
    seen_[2] += sum(1 for x in xs_ if x["st"] == "रिपोर्ट तैयार है")
    if not xs_ and not no_:
        bad.append("the enquiry says nothing")
t_ = time.time() - t_
c.close()
if len([x for x in its_ if x["k"] == "p"]) < 35 or len([x for x in its_ if x["k"] == "t"]) < 80:
    bad.append("the enquiry: %d items" % len(its_))
tool_said = "ENQUIRY %d items; six searches %d patients, %d with money due, %d ready, %.1f s; " % (len(its_), seen_[0], seen_[1], seen_[2], t_) + tool_said
import lab_send as SN                                                      # noqa: E402 -- S1456: the messages, made from the live master; nothing is kept but on the copy
bget("vikky", SN.SEND, 200 if LT.may("vikky", "send") else 403); bget("bhawna", SN.SENT); bget("shivani", SN.SENT, 403)
for u_ in ("shivani", "alisha", "shavez", "manoj"):
    h = bget(u_, SN.SEND)
h = bget("shivani", "/finance/lab/r/estimate")
if "id='wag'" not in h or "var WA=" not in h:
    bad.append("the Estimate without the WhatsApp line")
c = J.con()
ps_ = SN.packs(M_)
tx_ = [SN.make(c, dict(kind="pkg", c=p["key"]))[2] for p in ps_] + [SN.make(c, dict(kind="rates", t=[t["id"]]))[2] for t in M_["tests"] if LT.shown(t)] + [SN.make(c, x)[2] for x in (dict(kind="all"), dict(kind="loc"), dict(kind="prep", p="fast"), dict(kind="prep", p="thin"), dict(kind="prep", p="mantoux", d=J.today()))]
c.close()
if len(ps_) < 35 or any(len(t) > 1500 or "NABL" in t or "None" in t or "\u00a0" in t for t in tx_) or not SN.phone() or SN.phone() not in tx_[0]:
    bad.append("a message: %d packages, the longest %d, the lab phone %s" % (len(ps_), max(len(t) for t in tx_), "there" if SN.phone() else "not set"))
e64 = json.loads(re.search(r"var IT=(\[.*?\]);", bget("shivani", "/finance/lab/r/estimate"), re.S).group(1))
tool_said = "SEARCH %d tests, outside %d; with a price here but none on his page %d (%s); without any %d (%s); ESTIMATE search keeps out %d twice-held; " % (
    len(t64), sum(1 for x in t64 if x.get("at")), sum(1 for x in t64 if not x["e"] and x["r"]), ", ".join(x["n"] for x in t64 if not x["e"] and x["r"])[:420], sum(1 for x in t64 if not x["r"]), ", ".join(x["n"] for x in t64 if not x["r"])[:500], sum(1 for x in e64 if x.get("h2"))) + tool_said
tool_said = "MESSAGES %d made (%d packages), the longest %d letters; " % (len(tx_), len(ps_), max(len(t) for t in tx_)) + tool_said
import lab_labmate as LB5                                                  # noqa: E402 -- S1470: the list for Labmate's support
bget("manoj", LB5.PAGE); bget("bhawna", LB5.PAGE); bget("shivani", LB5.PAGE, 200 if LT.may("shivani", "labmate") else 403); bget("manoj", "/finance/lab/tests")
WHO["user"] = "manoj"
x5 = cl.get(LB5.FILE)
c = J.con()
d5 = LB5.read(c)
c.close()
if x5.status_code != 200 or x5.get_data()[:2] != b"PK" or len(d5["rates"]) > 150 or any(r[2] == r[3] for r in d5["rates"]) or re.search(r"G02S01T1[45]", json.dumps(d5["rates"])):
    bad.append("the list for Labmate: %d rates, the file %s" % (len(d5["rates"]), x5.status_code))
if len(d5["packs"]) > 40 or any(not LB5._lines(p) for p in d5["packs"]):          # S1473
    bad.append("the packages for Labmate: %d" % len(d5["packs"]))
tool_said = "PACKAGES FOR LABMATE %d (%s); " % (len(d5["packs"]), ", ".join("%s %s -%d +%d" % (p["code"], p["name"], len(p["out"]), len(p["in"])) for p in d5["packs"])) + tool_said
tool_said = "FOR LABMATE %d rates (%d packages), new tests %s, %d others not in Labmate; " % (
    len(d5["rates"]), sum(1 for r in d5["rates"] if r[4] == "package"), ", ".join(e["name"] for e in d5["add"]) or "none", len(d5["more"])) + tool_said
import lab_payfix as PF80                                                 # noqa: E402 -- S1480: Correct a payment, one card a bill
h80 = bget("manoj", PF80.PAGE); bget("bhawna", PF80.PAGE); bget("shivani", PF80.PAGE, 403)
c = J.con()
e80 = PF80.bills(c)
c.close()
if h80.count("<div class='cd px'>") != len(e80) or re.search(r"(?i)\blet go\b", text(bget("manoj", "/finance/lab/b/balances"))):
    bad.append("Correct a payment: %d cards for %d bills, or the old word" % (h80.count("<div class='cd px'>"), len(e80)))
tool_said = "CORRECT A PAYMENT %d bills, entered twice %d, written off %d; " % (len(e80), sum(1 for e in e80 if e["twin"]), sum(1 for e in e80 if e["off"])) + tool_said
import base64 as _b64                                                     # noqa: E402 -- S1482: the slip, on the copy (its folder too): a made-up picture, on and off
import lab_slip as SL                                                     # noqa: E402
PIC_ = "data:image/jpeg;base64," + _b64.b64encode(b"\xff\xd8\xff\xe0" + b"x" * 5000 + b"\xff\xd9").decode()
n82 = []
import lab_journey_web as W82                                             # noqa: E402
for p_, d_, k_ in (("", J.today(), False), ("?din=kal", YDAY, False), ("?k=dth", J.today(), True)):
    h = bget("shivani", "/finance/lab/r" + p_)
    c = J.con()
    L82 = W82._rec_list(c, d_, k_)
    want_ = sum(1 for x in L82 if not SL.of(c, x))                         # S1498: a patient whose slip is there shows 'Slip ✓' in its place
    c.close()
    n82.append(want_)
    if h.count(">Add slip<") - 1 < want_:                                  # one of them stands in the entry form
        bad.append("Add slip is on %d of %d cards without a slip, of reception%s" % (h.count(">Add slip<") - 1, want_, p_))
c = J.con()
m82 = SL.live(c)
s82 = [x["id"] for x in J.samples(c, since=YDAY) if not m82.get(x["id"])][-1:]
kept82 = lambda: int((re.search(r"Kept now · (\d+)", text(bget("manoj", SL.PAGE))) or [0, -1])[1])      # noqa: E731
had82 = kept82()
c.close()
WHO["user"] = "shivani"
if s82:
    r = cl.post(SL.DO, json={"a": "add", "sid": s82[0], "img": PIC_})
    i82 = (r.get_json(silent=True) or {}).get("id")
    if r.status_code != 200 or cl.get(SL.IMG + "?id=%s" % i82).status_code != 200 or not SL.DIR.startswith(TMP):
        bad.append("the slip: %s" % r.status_code)
    if kept82() != had82 + 1 or "cr slc" not in bget("bhawna", "/finance/lab/b/patient?s=%d" % s82[0]):
        bad.append("the slip is not on his page or on the patient's card")
    bget("ranjit", SL.IMG + "?id=%s" % i82, 403)
bget("bhawna", SL.PAGE); bget("shivani", SL.PAGE, 403)
tool_said = "SLIPS: cards at reception today %d, yesterday %d, DTH %d, one added and opened on the copy %s; " % (n82[0], n82[1], n82[2], "yes" if s82 else "no entry to try") + tool_said
import lab_card as CD                                                     # noqa: E402 -- S1483: the card on the live shape: counts only
import lab_call as CL                                                     # noqa: E402
c = J.con()
rt_ = CD.rates(c)
k83, pr83, open83, dlc83, out83, plain83, part83, odd83 = 0, 0, 0, 0, {}, {}, 0, []
for k in range(0, 8):
    d_ = (_dt.date.fromisoformat(J.today()) - _dt.timedelta(days=k)).isoformat()
    for d in BP.day_items(c, d_):
        k83 += 1
        ls_ = CD.lines(c, d)
        w_ = CD.waits(c, d, ls_)
        R = CD.readings(c, d)
        M = CD.money(c, d)
        pr83 += 1 if d["printed"] else 0
        open83 += 1 if d["printed"] and w_ else 0
        part83 += 1 if not d["printed"] and w_ and len(w_) < len(d["tests"]) else 0
        dlc83 += 1 if any(n == "DLC" for n, _v in R["nc"]) else 0
        for n, v, _r, way, _c in R["out"]:
            if not way:
                out83[n] = out83.get(n, 0) + 1
        for n, _v in R["nc"]:
            plain83[n] = plain83.get(n, 0) + 1
        if not M["tag"] and M["bill"] and abs(M["amount"] - M["disc"] - M["paid"] - M["bal"] - M["off"] - M.get("pend", 0)) > 0.5:
            odd83.append(d_[8:])
        if any(x["v"] and x["code"] not in CD.GROUP for x in ls_) and not (R["out"] or R["in"] or R["nc"] or R["paper"]):
            bad.append("a card with values shows none")
c.close()
never83 = sorted((nm.get(k) or k for k, (n, f_) in rt_.items() if n >= 5 and f_ * 2 < n), key=str)
if pr83 > 30 and not rt_:
    bad.append("no printed report to learn the lines from")
if len(never83) > 90:
    bad.append("lines never filled: %d" % len(never83))
bget("manoj", CL.PAGE); bget("bhawna", CL.PAGE, 403)
tool_said = "CARDS of 8 days %d, printed %d, with a test still to come after the print %d, part ready in the lab %d, DLC not complete %d; money that does not add up %d (days %s); red by words: %s; plain lines: %s; codes learned %d, never filled %d (%s); " % (
    k83, pr83, open83, part83, dlc83, len(odd83), ",".join(odd83[:8]) or "none", ", ".join("%s %d" % z for z in sorted(out83.items(), key=lambda z: -z[1])[:14]) or "none", ", ".join("%s %d" % z for z in sorted(plain83.items(), key=lambda z: -z[1])[:14]) or "none",
    len(rt_), len(never83), ", ".join(never83)[:420]) + tool_said
# S1491, on the copy only: one discount marked and undone through the page's own door; the day's money does not move
c = J.con()
w9a, l9a, d9a = D91.waiting(c), J.ledger(c)["total"], W82.statement_data(c, J.today())["cash"]
c.close()
said9 = "none to try"
if w9a:
    WHO["user"] = "bhawna"
    k9, st9 = w9a[0]["bkey"], w9a[0]["st"]
    c = J.con()
    move9 = any(x["bkey"] == k9 and x["why"].endswith("(counted)") for x in W82.day_money(c, J.today())["rows"])      # S1498: reception's payment differs from Labmate's: approved, the day counts reception's
    c.close()
    r9 = cl.post(D91.DO, json=dict(a="mark", bk=k9, amt=st9["pend"], open=st9["pend"] + st9["bal"]))
    c = J.con()
    n9, l9, d9 = len(D91.waiting(c)), J.ledger(c)["total"], W82.statement_data(c, J.today())["cash"]
    c.close()
    u9 = cl.post(D91.DO, json=dict(a="unmark", bk=k9))
    c = J.con()
    n9b = len(D91.waiting(c))
    c.close()
    said9 = "one marked and undone on the copy"
    if r9.status_code != 200 or u9.status_code != 200 or n9 != len(w9a) - 1 or n9b != len(w9a) or abs(l9 - l9a) > 0.5 or (abs(d9 - d9a) > 0.5 and not move9):
        bad.append("marking a discount: %s %s, waiting %d %d %d, dues %g %g, the day %g %g" % (r9.status_code, u9.status_code, len(w9a), n9, n9b, l9a, l9, d9a, d9))
tool_said = "DISCOUNTS: %s; " % said9 + tool_said
os.environ["LAB_DISC_SINCE"] = "off"                                       # the next part is S1484's own, as it was
import lab_pay as P84                                                     # noqa: E402 -- S1484: on the copy only: one payment on a bill Labmate has free, counted once, taken back; one discount authorised and undone
t_ = time.time()
c = J.con()
w84 = P84.waiting(c)
t_ = time.time() - t_
cash84 = lambda: W82.statement_data(c, J.today())["cash"]                  # noqa: E731
m0_ = cash84()
free84 = [x for x in w84 if x["b"]["net"] < 0.5][:1]
mk84 = lambda d: ((J.bal_of(c, d["bkey"]) or {}).get("bk") or {}).get("kind")      # noqa: E731 -- 'bk_paid': the old balances' page says it was received
paid84 = [k for k in range(0, 8) for d in BP.day_items(c, (_dt.date.fromisoformat(J.today()) - _dt.timedelta(days=k)).isoformat()) if d["bkey"] and "Paid" in W82.pay_chip(c, d) and P84.had(c, d) < 0.5 and (P84.info(c, d["bkey"]) or {}).get("receipt", 1) < 0.5 and not W82.is_dth(d) and mk84(d) != "bk_paid"]
c.close()


def p84(u, **j):
    WHO["user"] = u
    r = cl.post(P84.DO, json=j)
    return r.status_code, r.get_json(silent=True) or {}


if free84:
    k_, g_ = free84[0]["bkey"], free84[0]["b"]["gross"]
    q_ = p84("shivani", a="pay", bk=k_, cash=g_)
    r_ = p84("shivani", a="pay", bk=k_, cash=g_, sure=1)
    c = J.con()
    m1_, n1_ = cash84(), len(P84.waiting(c))
    c.close()
    x_ = p84("shivani", a="change", id=r_[1].get("id"))
    ok_ = p84("bhawna", a="ok", bk=k_)
    c = J.con()
    m2_, n2_ = cash84(), len(P84.waiting(c))
    c.close()
    un_ = p84("bhawna", a="ok_x", bk=k_)
    if "ask" not in q_[1] or not r_[1].get("id") or abs(m1_ - m0_ - g_) > 0.5 or abs(m2_ - m0_) > 0.5 or n1_ != len(w84) - 1 or n2_ != len(w84) - 1 or x_[0] != 200 or ok_[0] != 200 or un_[0] != 200:
        bad.append("a payment on a free bill: asked %s, saved %s, the day %+g then %+g, waiting %d, %d, %d" % ("ask" in q_[1], bool(r_[1].get("id")), m1_ - m0_, m2_ - m0_, len(w84), n1_, n2_))
h84 = bget("shivani", P84.PAGE); bget("ranjit", P84.PAGE, 403)
for x in w84[:6]:
    bget("shivani", P84.PAGE + "?k=" + x["bkey"])
y84 = bget("bhawna", "/finance/lab/b/you")
if w84 and "Discount to authorise · %d" % len(w84) not in y84 or P84.PAGE not in bget("shivani", "/finance/lab/r/balance"):
    bad.append("the discounts are not on her page, or no way to Receive payment")
tool_said = "'Paid' with no payment known, 8 days: %s; " % (", ".join("%d days ago" % k for k in paid84) or "none") + "DISCOUNTS to authorise %d (full %d; days %s), read in %.1f s; a payment on a free bill: %s; " % (
    len(w84), sum(1 for x in w84 if x["b"]["net"] < 0.5), ", ".join(x["d"]["day"][5:] for x in w84)[:200] or "none", t_, "the day +%g, taken back, authorised and undone, on the copy" % free84[0]["b"]["gross"] if free84 else "none to try") + tool_said
os.environ.pop("LAB_DISC_SINCE")
import subprocess as _sp87                                                # noqa: E402 -- S1487: the typed letters of the newest copy, read into the scratch copy; counts per test only
import lab_typed as T87                                                    # noqa: E402
t_ = time.time()
r87 = _sp87.run([os.environ.get("RPY", os.path.join(LAB, "rvenv", "bin", "python3")), "-W", "ignore", "-B", os.path.join(NEW if os.path.isfile(os.path.join(NEW, "lab_reader.py")) else LAB, "lab_reader.py"), "letters"], capture_output=True, text=True, timeout=300,
                env=dict(os.environ, LAB_HOME=LAB, LAB_DB=os.path.join(TMP, "lab.db"), LAB_WORK=os.path.join(TMP, "w87")))
t_ = time.time() - t_
m87 = re.search(r"LETTERS (\d+)", r87.stdout)
c = J.con()
ta87 = T87.tally(c) if m87 else {}
if not ta87:
    bad.append("no typed letter was read (%s)" % ((r87.stderr or r87.stdout).strip()[-160:]))
shown87, paper87, val87, none88 = 0, 0, 0, {}
tt_ = time.time()
for k in range(0, 8):
    for d in BP.day_items(c, (_dt.date.fromisoformat(J.today()) - _dt.timedelta(days=k)).isoformat()):
        ls88 = CD.lines(c, d)
        for n_ in CD.no_value(c, d, ls88, CD.waits(c, d, ls88)):              # S1488
            none88[n_] = none88.get(n_, 0) + 1
        for x in CD.lines(c, d):
            if CD.PAPER.match(x["v"]):
                v87 = T87.values(c, d["bill"]["source"], d["bill"]["refno"], x["code"], "F")
                val87 += len(v87)
                shown87, paper87 = shown87 + (1 if v87 else 0), paper87 + (0 if v87 else 1)
tt_ = time.time() - tt_
said87 = ", ".join("%s %d/%d%s" % (nm.get(k) or k, a_, a_ + x_, "" if T87.good(c, k) else " (stays on paper)") for k, (a_, _b, x_) in sorted(ta87.items(), key=lambda z: -z[1][0]))
c.close()
tool_said = "PRINTED WITH NO VALUE, 8 days: %s; " % (", ".join("%s %d" % z for z in sorted(none88.items())) or "none") + "TYPED LETTERS %s read in %.1f s: %s; the cards of 8 days: %d typed reports with their %d values, %d stay on paper, %.1f s; " % (m87.group(1) if m87 else "none", t_, said87 or "none", shown87, val87, paper87, tt_) + tool_said
import lab_correct as LC85                                                # noqa: E402 -- S1485: what differs, counts by kind and day; on the copy one payment is put right and its line goes
c = J.con()
t_ = time.time()
LC85.keep(c)
t85 = time.time() - t_
x85 = LC85.rows(c)
if t85 > 8:
    bad.append("the differences took %.1f s" % t85)
p85 = [x for x in x85 if x["kind"] == "slip"][:1]
gone85 = "none to try"
if p85:
    ref85 = p85[0]["bkey"].split("|")
    was85 = c.execute("SELECT req_no FROM bills WHERE source=? AND refno=?", ref85).fetchone()[0]
    c.execute("UPDATE bills SET req_no=? WHERE source=? AND refno=?", [p85[0]["ours"]] + ref85)
    c.commit()
    LC85.keep(c)
    gone85 = "gone when corrected" if p85[0]["key"] not in [x["key"] for x in LC85.rows(c)] else "stays"
    if gone85 == "stays":
        bad.append("a slip put right in Labmate stays on the list")
    c.execute("UPDATE bills SET req_no=? WHERE source=? AND refno=?", [was85] + ref85)
    c.commit()
    LC85.keep(c)
c.close()
h85 = bget("ranjit", "/finance/lab/pending")
c = J.con()
l85 = LC85.for_lab(c)                                                      # without those the lab has sent to reception ('Labmate is right')
c.close()
if h85.count("<div class='fxc'") != len(l85) or LC85.ERR["last"] or (l85 and "Correct in Labmate" not in bget("sukhveer", "/finance/lab/subah")):
    bad.append("the lab's page has %d of %d lines (%s)" % (h85.count("<div class='fxc'"), len(l85), LC85.ERR["last"]))
bget("shivani", "/finance/lab/r"); bget("bhawna", "/finance/lab/b/you"); bget("bhawna", "/finance/lab/b/check?d=" + YDAY); bget("bhawna", "/finance/lab/desk")
tool_said = "SENT TO RECEPTION AS RIGHT %d; " % (len(x85) - len(l85)) + "TO CORRECT IN LABMATE %d (%s; days %s), worked out in %.1f s, a slip put right on the copy: %s; " % (len(x85), tally(LC85.WHAT[x["kind"]] for x in x85), ", ".join(sorted(set(x["day"][5:] for x in x85))) or "none", t85, gone85) + tool_said
import datetime as dt98                                                   # noqa: E402 -- S1498: the approved discounts on the statements from 19-Dec on
import lab_journey_web as W98                                              # noqa: E402
import lab_disc as D98                                                    # noqa: E402
c = J.con()
n98, named98, days98, d98 = 0, 0, 0, dt98.date(2026, 12, 19)
while d98.isoformat() <= J.today():
    x98 = W98.statement_data(c, d98.isoformat()); days98 += 1
    for r98 in x98["rows"]:
        ok98 = D98.on_day(c, r98["bkey"], d98.isoformat()) if r98["bkey"] and not r98["tag"] else None
        if ok98:
            n98, named98 = n98 + 1, named98 + (1 if "Labmate still shows" in r98["note"] else 0)
            if r98["b"]["disc"] > ok98 + 0.5 or abs(float(r98["b"]["p_charge"] or 0) - r98["b"]["disc"] - r98["b"]["net"]) > 0.5 and float(r98["b"]["p_charge"] or 0) > 0:
                bad.append("a statement's line of %s does not add up" % d98.isoformat())
    d98 += dt98.timedelta(days=1)
c.close()
tool_said = "APPROVED DISCOUNTS on %d statements from 19-Dec: %d, Labmate different on %d; " % (days98, n98, named98) + tool_said
import lab_names as NM                                                    # noqa: E402 -- S1472: the names on the cards
t_ = time.time()
h72 = bget("manoj", NM.PAGE)
t_ = time.time() - t_
bget("bhawna", NM.PAGE); bget("shivani", NM.PAGE, 403)
r72 = json.loads(re.search(r"var R=(\[.*?\]);function", h72, re.S).group(1)) if "var R=" in h72 else []
new72 = [r["full"] for r in r72 if r["g"] == "Not on our list"]
if len(r72) < 190 or len(new72) > 60 or [r["id"] for r in r72 if len(r["n"]) > 40]:
    bad.append("the page of names: %d tests, %d not on our list" % (len(r72), len(new72)))
tool_said = "CARD NAMES %d tests, not on our list %d (%s), the page %.1f s; " % (len(r72), len(new72), ", ".join(new72)[:300], t_) + tool_said
slow.sort(reverse=True)
print("LOOK %s; " % ("ok" if not bad else "BAD " + " | ".join(bad)[:300]) + tool_said + bh_said + log_said + find_said + new_said + "; %d pages open, the slowest %s %.1f s, the tick %.1f s; alerts open %d -> %d; %s; phones that "
      "would ring now %d; result lines with no unit %d; sugar today %s" % (len(slow), slow[0][1], slow[0][0],
                                              tick_s, had, now, crit_said, rang, blank, json.dumps(s.get("today"))))
