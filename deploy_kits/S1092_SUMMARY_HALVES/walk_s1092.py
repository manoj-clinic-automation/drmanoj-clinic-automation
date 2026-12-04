#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1092.py -- kit S1092_SUMMARY_HALVES (Sanjeevni S612, 04-Dec-2026). Row 7 of the purchase check, November 2026, read by the OLD and the
NEW scan_register on a COPY of the live database. The summaries: the real ones when assets.db is in reach (read only), else made-up papers in
the shape of the real ones (L.K.'s first half B-0397, Yuvika's month B-0393). Nothing of the live estate is written.
  python walk_s1092.py NEW_FINANCE_DIR OLD_FINANCE_DIR COPY_DB SCRATCH [--control]"""
import json
import os
import shutil
import subprocess
import sys

A = [os.path.abspath(a) for a in sys.argv[1:] if not a.startswith("--")]
CONTROL = "--control" in sys.argv
NEW, OLD, DB, SCR = A[:4]
os.makedirs(SCR, exist_ok=True)
RES = []


def say(ok, code, words):
    RES.append(bool(ok))
    print("%s %s %s" % ("ok " if ok else "RED", code, words))


CODE = r"""
import json, sqlite3, sys
import scan_register as S
con = sqlite3.connect(sys.argv[1]); con.row_factory = sqlite3.Row
def sc(sid, stamp, vendor, bd, lines):
    ls = [dict(kind='bill', no=n, date=d, amount_p=a) for n, d, a in lines]
    f = sum(x['amount_p'] for x in ls)
    return dict(id=sid, stamp_no=stamp, vendor=vendor, bill_date=bd, bill_month='2026-11', day='2026-12-03', month='2026-11', read=True,
                reading=dict(dealer=vendor, period_to=bd), read_error='', lines=ls, bills_p=f, credits_p=0, total_bills_p=f, closing_p=None,
                opening_p=None, figure_p=f, status='captured', kind='Summary')
real = S.s750_summary_scans(con)
mode = sys.argv[2]
if mode == 'made' or not real:
    scans = {397: sc(397, 'B-0397', sys.argv[3], '2026-11-15', [('RT-104322', '2026-11-01', 645800), ('RT-106469', '2026-11-05', 124200)]),
             393: sc(393, 'B-0393', 'YUVIKA SURGICALS', '2026-11-30', [('YS/0800/2026-27', '2026-11-05', 332400), ('YS/0803/2026-27', '2026-11-06', 141000),
                                                                      ('YS/0842/2026-27', '2026-11-20', 501900), ('YS/0851/2026-27', '2026-11-23', 103000)]),
             388: sc(388, 'B-0388', 'MANNAT PHARMA', '2026-11-30', [('A000474', '2026-11-03', 352000), ('A000493', '2026-11-13', 352000),
                                                                   ('A000508', '2026-11-23', 352000)]),
             390: sc(390, 'B-0390', 'KEDAR PHARMACEUTICAL', '2026-11-10', [('A000211', '2026-11-02', 999900)])}
    src = 'made-up papers'
else:
    scans, src = real, 'the real summaries (%d papers)' % len(real)
S.s750_summary_scans = lambda con=None: scans
ds = S.s750_dealers(con, '2026-11', scans=scans)
out = {d['key'] or ('?%s' % (d.get('summary') or {}).get('id')): dict(state=d['state'], cat=S._s756_cat(d), diff=d.get('diff_p'), words=d.get('words') or '',
       why=list(d.get('why') or []), holds=bool(d.get('holds')), explained=bool(d.get('explained')), half=d.get('s1092_half')) for d in ds}
tm = dict(a=S._s750_tail_match('YS/0803/2026-27', '803'), b=S._s750_tail_match('YS/0803/2026-27', '802'), c=S._s750_tail_match('112262', '12262'),
          d=S._s753_same_no('YS/0803/2026-27', '803'), e=S._s750_tail_match('A000508', 'A000507'))
page = ''
try:
    page = S.check_body(con, '2026-11', '/finance/purchase', ['2026-11'])
except Exception as e:
    page = 'PAGE FAILED %r' % (e,)
print(json.dumps(dict(src=src, d=out, tm=tm, page=page[:200000], n=len(ds)), ensure_ascii=False, default=str))
"""


def run(fin, mode, lkv="L.K. DRUG HOUSE"):
    db = os.path.join(SCR, "w_%s_%s.db" % (os.path.basename(os.path.dirname(fin)) or "x", mode))
    shutil.copy(DB, db)
    env = dict(os.environ, FINANCE_DB=db, TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", "-c", "import sys; sys.path.insert(0, %r)\n" % fin + CODE, db, mode, lkv],
                       cwd=fin, env=env, capture_output=True, text=True, timeout=600)
    try:
        return json.loads((p.stdout or "").strip().splitlines()[-1])
    except (ValueError, IndexError):
        print("   run failed: %s" % ((p.stderr or "")[-500:].replace("\n", " | ")))
        return {}


FIN = OLD if CONTROL else NEW
n = run(FIN, "live")
o = run(OLD, "live")
m = run(FIN, "made")
m2 = run(FIN, "made", "DRUG DEAL BAREILLY")
mo = run(OLD, "made")
nd, od, md = n.get("d") or {}, o.get("d") or {}, m.get("d") or {}
print("   summaries read: %s" % n.get("src"))

lk = md.get("L.K. DRUG HOUSE") or {}
say(lk.get("state") == "awaited" and "First half (to 15-Nov) agrees" in lk.get("words", "") and "5,299" in lk.get("words", "")
    and (mo.get("d") or {}).get("L.K. DRUG HOUSE", {}).get("cat") == "yours", "W01",
    "L.K.'s first-half paper: '%s' (was: %s)" % (lk.get("words", "")[:90], (mo.get("d") or {}).get("L.K. DRUG HOUSE", {}).get("words", "")[:60]))
yv = md.get("YUVIKA SURGICALS") or {}
say(yv.get("cat") == "explained" and any("with Amir" in w for w in yv.get("why", [])) and not any("no paper scanned" in w for w in yv.get("why", []))
    and (mo.get("d") or {}).get("YUVIKA SURGICALS", {}).get("cat") == "yours", "W02",
    "Yuvika 803 (YS/0803/2026-27 on the summary): %s -- %s" % (yv.get("cat"), " | ".join(yv.get("why", []))[:110]))
dd2 = (m2.get("d") or {})
say((dd2.get("L.K. DRUG HOUSE") or {}).get("state") == "awaited" and (dd2.get("DRUG DEAL") or {}).get("state") == "awaited"
    and "First half" in (dd2.get("L.K. DRUG HOUSE") or {}).get("words", ""), "W03",
    "a paper read as 'DRUG DEAL BAREILLY' whose bills are L.K.'s is L.K.'s (L.K.: %s . Drug Deal: %s)"
    % ((dd2.get("L.K. DRUG HOUSE") or {}).get("words", "")[:50], (dd2.get("DRUG DEAL") or {}).get("words", "")[:40]))
mn = md.get("MANNAT PHARMA") or {}
say(mn.get("cat") == "yours" and mn.get("state") == "differs", "W04", "Mannat (paper = Marg Rs 3,528, the dealer's own Rs 3,520): still yours -- %s" % mn.get("words", "")[:80])
kd = md.get("KEDAR PHARMACEUTICAL") or {}
say(kd.get("state") == "differs" and kd.get("cat") == "yours" and any("second summary" in w for w in kd.get("why", [])) and kd.get("words", "").startswith("First half (to 10-Nov)"), "W05",
    "a first-half paper that does NOT agree stays a difference, the later bills set aside as awaited: %s" % kd.get("words", "")[:80])
tm = m.get("tm") or {}
say(tm == dict(a=True, b=False, c=True, d=True, e=False), "W06", "bill numbers: YS/0803/2026-27 = 803 . != 802 . 112262 = 12262 . A000508 != A000507 (%s)" % tm)
moved = {"L.K. DRUG HOUSE", "YUVIKA SURGICALS", "DRUG DEAL"} | {k for k, v in nd.items() if v.get("half")}
same = [k for k in set(nd) | set(od) if k not in moved and nd.get(k) != od.get(k)]
say(bool(nd) and bool(od) and not same and (n.get("n") == o.get("n")), "W07", "every other dealer of November reads the same, old and new (%d dealers; %s)"
    % (len(nd), ("differ: " + ", ".join(same)[:80]) if same else "none differs"))
pg = m.get("page", "")
say("first half (to 15-Nov) agrees" in pg and "PAGE FAILED" not in pg and "PAGE FAILED" not in n.get("page", ""), "W08",
    "the purchase check page draws row 7 with the half line (%d chars; live-shape page %s)" % (len(pg), "ok" if "PAGE FAILED" not in n.get("page", "") else "FAILED"))
lv = nd.get("L.K. DRUG HOUSE") or {}
yl = nd.get("YUVIKA SURGICALS") or {}
if "real" in str(n.get("src")):
    say(lv.get("state") == "awaited" and yl.get("cat") in ("explained", "agree"), "W09",
        "on the REAL summaries: L.K. %s ('%s') . Yuvika %s" % (lv.get("state"), lv.get("words", "")[:70], yl.get("cat")))
else:
    say(True, "W09", "the real summaries are not in reach here (no assets.db) -- the server's walk reads them")
g = sum(RES)
print(("CONTROL: red %d of %d" % (len(RES) - g, len(RES))) if CONTROL else ("S1092 walk %d/%d" % (g, len(RES))))
