#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1090.py -- kit S1090_ORDER_BOOK_SHADOW (Sanjeevni S612, 04-Dec-2026). The walk on a COPY of the live database and the spine,
with the finance folder laid out as it will be (NEW) and as it is (OLD). Nothing of the live estate is written; assets.db is read only.
  python walk_s1090.py NEW_FINANCE_DIR OLD_FINANCE_DIR COPY_DB SPINE SCRATCH [--control]
Prints 'ok  Wnn ...' / 'RED Wnn ...' lines, then 'S1090 walk g/n' (or 'CONTROL: red r of n')."""
import json
import os
import shutil
import sqlite3
import subprocess
import sys

A = [a for a in sys.argv[1:] if not a.startswith("--")]
CONTROL = "--control" in sys.argv
NEW, OLD, DB, SPINE, SCR = [os.path.abspath(x) for x in A[:5]]
os.makedirs(SCR, exist_ok=True)
RES = []


def say(ok, code, words):
    RES.append(ok)
    print("%s %s %s" % ("ok " if ok else "RED", code, words))


def py(fin, db, code, args=(), t=600):
    env = dict(os.environ, FINANCE_DB=db, SPINE_DB=SPINE, TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0")
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", "-c", "import sys; sys.path.insert(0, %r)\n" % fin + code] + list(args),
                       cwd=fin, env=env, capture_output=True, text=True, timeout=t)
    out = (p.stdout or "").strip().splitlines()
    try:
        return json.loads(out[-1]) if out else None, p.stderr[-600:]
    except ValueError:
        return None, (p.stdout[-300:] + p.stderr[-600:])


def fresh(name):
    p = os.path.join(SCR, name)
    shutil.copy(DB, p)
    return p


def sig(db, skip=("order_book_line", "order_book_event", "order_book_run", "doctor_run", "doctor_finding", "setting")):
    """{table: (rows, a hash of the rows)} of every table but the kit's own -- the 'nothing else written' test."""
    c = sqlite3.connect(db)
    out = {}
    for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
        if t in skip:
            continue
        h = 0
        n = 0
        for r in c.execute('SELECT * FROM "%s"' % t):
            h ^= hash(repr(r))
            n += 1
        out[t] = (n, h)
    c.close()
    return out


FIN = OLD if CONTROL else NEW
BUILD = r"""
import json, sqlite3, order_book as B
con = sqlite3.connect(sys.argv[1]); R = B.build(con, assets=(sys.argv[2] == '1'))
at = B.write(con, R, 0.1) if sys.argv[3] == '1' else ''
print(json.dumps(dict(counts=R['counts'], scans=R['scans'], lines={str(l['line_id']): [l['state'], l['reason'], l['drop_day'], l['sn'], l['day'], l['scan_id']] for l in R['lines']},
                      states=sorted(set(l['state'] for l in R['lines'])))))
"""
# ---- W01-W02 the book on the copy, written to its own tables only; twice -> the same
d1 = fresh("w1.db")
s0 = sig(d1)
b1, e1 = py(FIN, d1, BUILD, (d1, "1", "1"))
if not b1:
    print("the build did not run: %s" % (e1 or "")[-400:].replace("\n", " | "))
lines = (b1 or {}).get("lines") or {}
n = len(lines)
bad_state = [k for k, v in lines.items() if v[0] not in ("on_the_way", "still_to_come", "came", "dropped", "out_of_stock")]
no_reason = [k for k, v in lines.items() if not str(v[1]).strip()]
con = sqlite3.connect(d1)
n_orders = con.execute("SELECT COUNT(*) FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE substr(o.created_at,1,10)>="
                       "COALESCE((SELECT value FROM setting WHERE key='order.track_since'),'2026-10-12') AND o.status<>'draft'").fetchone()[0]
con.close()
say(bool(b1) and n == n_orders and n > 100 and not bad_state and not no_reason, "W01",
    "every order line since track_since in the book (%d of %d), each ONE of the five states with a reason in words (bad state %d, no reason %d)"
    % (n, n_orders, len(bad_state), len(no_reason)))
s1 = sig(d1)
c = sqlite3.connect(d1)
try:
    wrote = c.execute("SELECT COUNT(*) FROM order_book_line").fetchone()[0]
except sqlite3.Error:
    wrote = -1
c.close()
say(s0 == s1 and wrote == n and n > 0, "W02", "the build wrote its own tables only (order_book_line %d rows); every other table byte-for-byte as before (%d tables)"
    % (wrote, len(s1)))
b2, _ = py(FIN, d1, BUILD, (d1, "1", "1"))
say(bool(b2) and b2.get("lines") == lines, "W03", "a second build reads every line the same (one reading, no drift between builds)")

# ---- W04 the three mis-tied scans read as their OWN orders' arrivals (F-1972): 373 -> order 147, 382 -> 148, 399 -> 150
def has(lid, stamp):
    """the line came on that scan -- or, once Amir has entered the bill, on its Marg bill"""
    v = lines.get(str(lid))
    return bool(v) and (stamp in v[1] or "on bill" in v[1])
ok4 = has(363, "B-0373") and lines.get("363", [""])[0] == "came" and has(364, "B-0382") and lines.get("364", [""])[0] == "came" \
    and lines.get("365", [""])[0] == "came" and lines.get("366", [""])[0] == "came" and has(368, "B-0399") and lines.get("368", [""])[0] in ("came", "still_to_come")
say(ok4, "W04", "the mis-tied scans: POWERGESIC (o147) %s . KNEE SUPPORT M (o148) %s (its belts: %s) . DYNAPAR (o150) %s"
    % ((lines.get("363") or ["-", "-"])[1][:60], (lines.get("364") or ["-", "-"])[1][:60], (lines.get("365") or ["-", "-"])[1][:40],
       (lines.get("368") or ["-", "-"])[1][:70]))

# ---- W05 I-1: the order list's finished lines read finished; the two the data still argues printed
fin5 = {k: (lines.get(k) or ["-"])[0] for k in ("289", "298", "361")}
g5 = (lines.get("298") or ["-", "-"])
t5 = (lines.get("164") or ["-", "-"])
say(all(v not in ("on_the_way", "still_to_come") and v != "-" for v in fin5.values()) and g5[0] == "came" and t5[0] == "came", "W05",
    "I-1: MAGMAG o109 %s . GEN D3 NANO o114 %s . DYNAPAR o145 %s -- read finished; ROSIKA FORTE o134 '%s' . KNEE SUPPORT XL o144 '%s'"
    % (fin5["289"], fin5["298"], fin5["361"], (lines.get("334") or ["-", "-"])[1][:50], (lines.get("360") or ["-", "-"])[1][:60]))

# ---- W06 the window: the learned lead + 3, never more than 7; Yuvika 7; Kedar's 'Thursdays' note never read
import datetime as dt
c = sqlite3.connect(d1)
rule = {r[0]: (r[1], r[2]) for r in c.execute("SELECT supplier_norm, lead_days, lead_learned FROM order_supplier_rule")}
c.close()
wbad = []
for k, v in lines.items():
    sn, day, drop = v[3], v[4], v[2]
    ld, ll = rule.get(sn, (1, None))
    lead = int(ll) if ll not in (None, "") and int(ll) > 0 else int(ld or 1)
    want = 7 if sn == "YUVIKA SURGICALS" else min(7, lead + 3)
    if (dt.date.fromisoformat(drop) - dt.date.fromisoformat(day)).days != want:
        wbad.append(k)
kd = [v for v in lines.values() if v[3] == "KEDAR PHARMACEUTICAL"]
say(not wbad and kd and all((dt.date.fromisoformat(v[2]) - dt.date.fromisoformat(v[4])).days == 4 for v in kd), "W06",
    "the window on every line = the dealer's learned lead + 3, max 7 (Kedar 4 days on %d lines, Yuvika 7); %d off" % (len(kd), len(wbad)))

# ---- W07 rule 5 with READ lines (a made-up scan, injected): oldest first, a superseded line never credited, a medicine nobody ordered flags
INJ = r"""
import json, sqlite3, order_book as B
con = sqlite3.connect(sys.argv[1])
read = [dict(src='scan', sn='JANTA PHARMACEUTICALS', bill_no='W7', day='2026-12-01', at='2026-12-01T18:37:00', item='VOLITRA APS SPRAY', qty=10.0, scan_id=-7, stamp='B-W07'),
        dict(src='scan', sn='JANTA PHARMACEUTICALS', bill_no='W7', day='2026-12-01', at='2026-12-01T18:37:00', item='POWERGESIC 100 PATCH', qty=5.0, scan_id=-7, stamp='B-W07'),
        dict(src='scan', sn='JANTA PHARMACEUTICALS', bill_no='W7', day='2026-12-01', at='2026-12-01T18:37:00', item='ZZWALK MADEUP 9', qty=3.0, scan_id=-7, stamp='B-W07'),
        dict(src='scan', sn='BASS PHARMA DISTRIBUTORS PVT LTD', bill_no='W7b', day='2026-12-03', at='2026-12-03T18:47:00', item='DYNAPAR QPS PLUS', qty=11.0, scan_id=-8, stamp='B-W08'),
        dict(src='scan', sn='BASS PHARMA DISTRIBUTORS PVT LTD', bill_no='W7b', day='2026-12-03', at='2026-12-03T18:47:00', item='DYNAPAR QPS PLUS <Lot>', qty=3.0, scan_id=-8, stamp='B-W08'),
        dict(src='scan', sn='YUVIKA SURGICALS', bill_no='W7c', day='2026-12-02', at='2026-12-02T17:38:00', item='(Unison) Knee Supp Hinged M', qty=2.0, scan_id=-9, stamp='B-W09'),
        dict(src='scan', sn='YUVIKA SURGICALS', bill_no='W7c', day='2026-12-02', at='2026-12-02T17:38:00', item='(Unison) Knee Supp Hinged XL', qty=1.0, scan_id=-9, stamp='B-W09')]
R = B.build(con, assets=False, scans=(read, []))
L = {l['line_id']: l for l in R['lines']}
print(json.dumps(dict(v341=[L[341]['state'], L[341]['reason']], v363=[L[363]['state'], L[363]['reason']], v361=[L[361]['state'], L[361]['reason']],
                      v368=[L[368]['state'], L[368]['reason']], v364=[L[364]['state'], L[364]['reason']], v360=[L[360]['state'], L[360]['reason']],
                      flags=R['flags'], qf=B._qf(dict(qty='10', free='1')), near=[B.near('(Unison) Knee Supp Hinged XL', 'KNEE SUPPORT M HINGED'),
                      B.near('DYNAPAR QPS PLUS <Lot>', 'DYNAPAR QPS PLUS')])))
"""
b7, e7 = py(FIN, d1, INJ, (d1,))
b7 = b7 or {}
f7 = [f for f in b7.get("flags") or [] if f.get("item") == "ZZWALK MADEUP 9"]
ok7 = bool(b7) and b7["v341"][0] == "came" and "B-W07" in b7["v341"][1] and b7["v363"][0] == "came" and "B-W07" in b7["v363"][1] \
    and b7["v361"][0] == "dropped" and "ordered again" in b7["v361"][1] and b7["v368"][0] == "still_to_come" and "14 of 20" in b7["v368"][1] \
    and "B-W08" in b7["v368"][1] and b7["v364"][0] == "came" and "B-W09" in b7["v364"][1] and b7["v360"][0] == "came" and "B-W09" in b7["v360"][1] and len(f7) == 1 \
    and b7.get("qf") == 11.0 and b7.get("near") == [False, True]
if not ok7:
    print("   W07 detail: %s" % json.dumps(b7)[:600])
say(ok7, "W07", "read lines: VOLITRA o137 + POWERGESIC o147 from one Janta scan (%s / %s); Bass DYNAPAR's two batches + free to o150 (%s), never the "
    "superseded o145 (%s); a printed '(Unison) Knee Supp Hinged M / XL' to o148 / o144 only by size; a medicine nobody ordered flags once (%s)"
    % ((b7.get("v341") or ["-"])[0], (b7.get("v363") or ["-"])[0], (b7.get("v368") or ["-", "-"])[1][:14], (b7.get("v361") or ["-", "-"])[1][:30],
                                                 (f7[0]["why"][:50] if f7 else "no flag %s" % (e7 or "")[-120:])))

# ---- W08 the switches: book.on 0 and ALL_OFF -> nothing built (the tables as they were)
d8 = fresh("w8.db")
c = sqlite3.connect(d8)
try:
    c.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('book.on','0','walk')")
    c.commit()
finally:
    c.close()
env = dict(os.environ, FINANCE_DB=d8, SPINE_DB=SPINE, TZ="Asia/Kolkata")
p = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.join(FIN, "order_book.py"), "build", "--db", d8, "--spine", SPINE],
                   cwd=FIN, env=env, capture_output=True, text=True, timeout=300) if os.path.exists(os.path.join(FIN, "order_book.py")) else None
c = sqlite3.connect(d8)
none8 = not c.execute("SELECT 1 FROM sqlite_master WHERE name='order_book_line'").fetchone() or c.execute("SELECT COUNT(*) FROM order_book_line").fetchone()[0] == 0
c.close()
say(p is not None and "book.on 0" in (p.stdout or "") and none8, "W08", "book.on 0: '%s', nothing built" % ((p.stdout or "").strip()[:60] if p else "no order_book.py"))

# ---- W09 the readers K4b will use (the table only): open_units in the order list's shape, line(), counts()
RD = r"""
import json, sqlite3, order_book as B
con = sqlite3.connect(sys.argv[1]); u = B.open_units(con); l = B.line(con, 368); c = B.counts(con)
print(json.dumps(dict(u={k: v for k, v in u.items()}, l=l and [l['state'], l['reason']], c=c)))
"""
b9, e9 = py(FIN, d1, RD, (d1,))
b9 = b9 or {}
op = [v for v in lines.values() if v[0] in ("on_the_way", "still_to_come")]
say(bool(b9) and isinstance(b9.get("u"), dict) and b9.get("l") and b9.get("c", {}).get("no_reason") == 0
    and all(set(v) >= {"units", "order_id", "sent"} for v in b9["u"].values()) and len(b9["u"]) >= 1 and len(op) >= 1, "W09",
    "readers: open_units %d items (units/order_id/sent) for %d open lines; line(368) '%s'; counts %s"
    % (len(b9.get("u") or {}), len(op), (b9.get("l") or ["-"])[0], json.dumps({k: v for k, v in (b9.get("c") or {}).items() if k != "at"}, sort_keys=True)[:90]))

# ---- W10-W11 the nightly check v1.3: the three new counts; every older check unchanged (v1.2 vs v1.3 on the same copy)
DOC = r"""
import json, sqlite3, collections, data_doctor as D
con = sqlite3.connect(sys.argv[1]); con.row_factory = sqlite3.Row
r = D.run(con, sys.argv[2])
f = [tuple(x) for x in con.execute('SELECT code, sev, item, detail FROM doctor_finding WHERE run_id=?', (r['run_id'],))]
print(json.dumps(dict(version=D.VERSION, summary=r['summary'], f=f)))
"""
b10, e10 = py(FIN, d1, DOC, (d1, SPINE))
d11 = fresh("w11.db")
b11, e11 = py(OLD, d11, DOC, (d11, SPINE))
b10, b11 = b10 or {}, b11 or {}
codes = collections = None
f10 = b10.get("f") or []
oa = [x for x in f10 if x[0] == "ORDER_AGREE"]
ok10 = b10.get("version") == "1.3" and not [x for x in f10 if x[0] in ("NO_REASON", "BOOK_STALE")] \
    and not [x for x in f10 if x[0] == "CHECK_FAILED" and ("ORDER_AGREE" in str(x[2]) or str(x[2]) in ("B1", "O1"))]
say(ok10, "W10", "the nightly check v1.3: ORDER_AGREE %d (the order list's own I-1 lines among them) . NO_REASON 0 . BOOK_STALE 0 . FALSE_CARRY through the book %d"
    % (len(oa), len([x for x in f10 if x[0] == "FALSE_CARRY"])))
NEWC = ("ORDER_AGREE", "NO_REASON", "BOOK_STALE", "FALSE_CARRY")
old_rest = sorted(tuple(x) for x in (b11.get("f") or []) if x[0] not in NEWC)
new_rest = sorted(tuple(x) for x in f10 if x[0] not in NEWC)
say(bool(b11) and old_rest == new_rest, "W11", "every older check reads the same in v1.3 as in v1.2 (%d findings: %s)"
    % (len(new_rest), json.dumps({k: v for k, v in (b10.get("summary") or {}).items() if k not in NEWC}, sort_keys=True)[:90]))

# ---- W12 FALSE_CARRY through the book: an open carry whose line the book reads came is red; an out-of-stock or still-to-come one is not
fc = [x for x in f10 if x[0] == "FALSE_CARRY"]
c = sqlite3.connect(d1)
try:
    bk = {r[0]: r[1] for r in c.execute("SELECT line_id, state FROM order_book_line")}
except sqlite3.Error:
    bk = {}
oc = [(r[0], bk.get(r[1])) for r in c.execute("SELECT id, from_line_id FROM order_carry WHERE done_at IS NULL AND dropped_at IS NULL")]
c.close()
want = sorted(str(i) for i, s in oc if s and s not in ("on_the_way", "still_to_come", "out_of_stock"))
got = sorted(x[3].split(":")[0].replace("carry ", "") for x in fc)
say(bool(b10) and bool(bk) and want == got, "W12", "FALSE_CARRY through the book: %d of %d open carries (%s)" % (len(got), len(oc), ",".join(got)[:60]))

g = sum(1 for r in RES if r)
if CONTROL:
    print("CONTROL: red %d of %d" % (len(RES) - g, len(RES)))
else:
    print("S1090 walk %d/%d" % (g, len(RES)))
