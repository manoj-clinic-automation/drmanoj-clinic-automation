#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1093.py -- kit S1093_ASK_DEALER_WA (Sanjeevni S612, 04-Dec-2026). Row 7's ASK THE DEALER, read by the OLD and the NEW scan_register on a
COPY of the live database, with made-up summaries in the shape of the real ones (Mannat's November paper: 3 bills printed Rs 3,520, ours Rs 3,528).
The phone book's number is a made-up one in the copy only. Nothing of the live estate is written; nothing is sent (the copy has no phone).
  python walk_s1093.py NEW_FINANCE_DIR OLD_FINANCE_DIR COPY_DB SCRATCH [--control]"""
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
import json, sqlite3, sys, datetime as dt
import scan_register as S
import purchase_app as P
con = sqlite3.connect(sys.argv[1]); con.row_factory = sqlite3.Row
FAKE = '9' + '0' * 9
def sc(sid, stamp, vendor, bd, lines):
    ls = [dict(kind='bill', no=n, date=d, amount_p=a) for n, d, a in lines]
    f = sum(x['amount_p'] for x in ls)
    return dict(id=sid, stamp_no=stamp, vendor=vendor, bill_date=bd, bill_month='2026-11', day='2026-12-03', month='2026-11', read=True,
                reading=dict(dealer=vendor, period_to=bd), read_error='', lines=ls, bills_p=f, credits_p=0, total_bills_p=f, closing_p=None,
                opening_p=None, figure_p=f, status='captured', kind='Summary')
scans = {388: sc(388, 'B-0388', 'MANNAT PHARMA', '2026-11-30', [('A000471', '2026-11-01', 758500), ('A000474', '2026-11-03', 352000), ('A000492', '2026-11-13', 171400), ('A000493', '2026-11-13', 352000),
                                                                   ('502', '2026-11-20', 332600), ('A000508', '2026-11-23', 352000), ('A000516', '2026-11-28', 249500)]),
         393: sc(393, 'B-0393', 'YUVIKA SURGICALS', '2026-11-30', [('YS/0800/2026-27', '2026-11-05', 332400), ('YS/0803/2026-27', '2026-11-06', 141000),
                                                                  ('YS/0842/2026-27', '2026-11-20', 501900), ('YS/0851/2026-27', '2026-11-23', 103000)])}
S.s750_summary_scans = lambda con=None: scans
_bn = P.book_number
P.book_number = lambda con, v, k='pay': (FAKE if 'MANNAT' in str(v).upper() else _bn(con, v, k))
mode = sys.argv[2]
out = dict(has=hasattr(S, 's1093_tick'))
def rows(kind='summary_diff'):
    return [dict(r) for r in con.execute("SELECT id, vendor_norm, kind, ref, status, to_number, body, last_error, queued_at FROM supplier_msg WHERE kind=? ORDER BY id", (kind,))] \
        if con.execute("SELECT 1 FROM sqlite_master WHERE name='supplier_msg'").fetchone() else []
def setv(k, v):
    con.execute("CREATE TABLE IF NOT EXISTS setting (key TEXT PRIMARY KEY, value TEXT)")
    con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES (?,?)", (k, v)); con.commit()
ds = S.s750_dealers(con, '2026-11', scans=scans)
mn = [d for d in ds if d['key'] == 'MANNAT PHARMA'][0]
out['mn'] = dict(state=mn['state'], explained=mn.get('explained'), issues=[i['kind'] for i in mn['issues']])
out['dealers'] = {d['key']: [d['state'], S._s756_cat(d), d.get('diff_p')] for d in ds}
if mode == 'tap':
    setv('summary_wa.hhmm', '00:00'); setv('summary_wa.until', '23:59')
    ok, msg = S.s750_answer_put(con, 'walk', 'MANNAT PHARMA', '2026-11', 'ask')
    out['tap'] = [ok, msg]
    out['r1'] = rows()
    ok2, msg2 = S.s750_answer_put(con, 'walk', 'MANNAT PHARMA', '2026-11', 'ask')
    out['r2'] = rows(); out['tap2'] = msg2
    q = S.s756_queue(con, dt.datetime.now())
    out['q_same_day'] = rows(); out['q'] = {k: v for k, v in q.items() if k != 'held'}
    con.execute("UPDATE supplier_msg SET status='sent', sent_at=?, queued_at=? WHERE kind='summary_diff'", ('2026-12-02T11:00:00', '2026-12-02T10:30:00')); con.commit()
    out['line'] = S._s750_line(con, [d for d in S.s750_dealers(con, '2026-11', scans=scans) if d['key'] == 'MANNAT PHARMA'][0], '2026-11', '/finance/purchase')
    try:
        out['snap'] = S.s756_snapshot(con, '2026-11', '/finance/purchase') or ''
    except Exception as e:
        out['snap'] = 'SNAP FAILED %r' % (e,)
    con.execute("UPDATE supplier_msg SET ref=20261202 WHERE kind='summary_diff'"); con.commit()
    S.s756_queue(con, dt.datetime.now())
    out['r3'] = rows()
    S.s756_queue(con, dt.datetime.now())
    con.execute("UPDATE supplier_msg SET queued_at='2026-11-20T10:00:00', status='sent' WHERE kind='summary_diff'"); con.commit()
    S.s756_queue(con, dt.datetime.now() + dt.timedelta(days=5))
    out['r4'] = rows()
    con.execute("UPDATE supplier_msg SET status='sent' WHERE kind='summary_diff'"); con.commit()
    S.s756_queue(con, dt.datetime.now() + dt.timedelta(days=9))
    out['r5'] = rows()
    try:
        out['page'] = S.check_body(con, '2026-11', '/finance/purchase', ['2026-11'])[:300000]
    except Exception as e:
        out['page'] = 'PAGE FAILED %r' % (e,)
elif mode == 'night':
    setv('summary_wa.hhmm', '23:58'); setv('summary_wa.until', '23:59')
    ok, msg = S.s750_answer_put(con, 'walk', 'MANNAT PHARMA', '2026-11', 'ask')
    out['tap'] = [ok, msg]
    out['r_tap'] = rows()
    setv('summary_wa.hhmm', '10:30'); setv('summary_wa.until', '20:00')
    if hasattr(S, 's1093_tick'):
        S.s1093_tick(con, dt.datetime(2026, 12, 4, 22, 15))
        out['r_night'] = rows()
        S.s1093_tick(con, dt.datetime(2026, 12, 5, 10, 31))
        out['r_morning'] = rows()
        aid = con.execute("SELECT id FROM s750_answer WHERE kind='ask' ORDER BY id DESC").fetchone()[0]
        out['undo'] = list(S.s750_undo(con, 'walk', aid))
        out['r_undo'] = rows()
        S.s1093_tick(con, dt.datetime(2026, 12, 9, 10, 31))
        out['r_after_undo'] = rows()
elif mode == 'yuvika':
    setv('summary_wa.hhmm', '00:00'); setv('summary_wa.until', '23:59')
    out['tap'] = list(S.s750_answer_put(con, 'walk', 'YUVIKA SURGICALS', '2026-11', 'ask'))
    con.execute("INSERT INTO s750_answer (dealer, month, kind, amount_p, note, by, at) VALUES ('YUVIKA SURGICALS','2026-11','ask',NULL,'','walk','2026-12-04T11:00:00')")
    con.commit()
    if hasattr(S, 's1093_tick'):
        S.s1093_tick(con, dt.datetime.now())
    out['r'] = rows()
elif mode == 'expl':
    setv('summary_wa.hhmm', '00:00'); setv('summary_wa.until', '23:59')
    S.s750_answer_put(con, 'walk', 'MANNAT PHARMA', '2026-11', 'ask')
    con.execute("UPDATE supplier_msg SET status='sent', queued_at='2026-11-20T10:00:00', ref=20261120 WHERE kind='summary_diff'"); con.commit()
    _sd = S.s750_dealers
    def _ex(con, month, *a, **k):
        ds = _sd(con, month, *a, **k)
        for d in ds:
            if d.get('key') == 'MANNAT PHARMA':
                d['explained'] = True
        return ds
    S.s750_dealers = _ex
    S.s756_queue(con, dt.datetime.now())
    out['r'] = rows()
out['summary_rows'] = len(rows('summary'))
print(json.dumps(out, ensure_ascii=False, default=str))
"""


def run(fin, mode):
    db = os.path.join(SCR, "w_%s_%s.db" % (os.path.basename(os.path.dirname(fin)) or "x", mode))
    shutil.copy(DB, db)
    env = dict(os.environ, FINANCE_DB=db, TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", "-c", "import sys; sys.path.insert(0, %r)\n" % fin + CODE, db, mode],
                       cwd=fin, env=env, capture_output=True, text=True, timeout=600)
    try:
        return json.loads((p.stdout or "").strip().splitlines()[-1])
    except (ValueError, IndexError):
        print("   run failed: %s" % ((p.stderr or "")[-600:].replace("\n", " | ")))
        return {}


FIN = OLD if CONTROL else NEW
t = run(FIN, "tap")
to = run(OLD, "tap")
nt = run(FIN, "night")
yv = run(FIN, "yuvika")
ex = run(FIN, "expl")
FAKE = "9" + "0" * 9
WANT = ("Mannat Pharma, aapke November summary mein 3 bill hamare paper bill se alag hain:\n"
        "A000474 · 03-11 · bill ₹3,528 · summary ₹3,520\nA000493 · 13-11 · bill ₹3,528 · summary ₹3,520\nA000508 · 23-11 · bill ₹3,528 · summary ₹3,520\n"
        "Kul antar (difference) ₹24. Kripya apne ledger mein theek karke sahi summary bhejein. — Sanjeevni Medicos")
r1 = t.get("r1") or []
say(t.get("mn", {}).get("state") == "differs" and len(r1) == 1 and r1[0].get("body") == WANT and r1[0].get("status") == "queued", "W01",
    "his tap queues ONE WhatsApp in his approved words, the firm's name, 'Kul antar (difference)' (%s)" % ((r1[0].get("body") or "")[:60].replace("\n", " / ") if r1 else "no row"))
say(len(r1) == 1 and str(r1[0].get("to_number") or "").endswith(FAKE) and FAKE not in (r1[0].get("body") or "") and FAKE not in json.dumps(t.get("tap")) and FAKE not in (t.get("line") or ""),
    "W02", "it goes to the dealer's payment-message number; no number in the words, the reply or the page")
say(len(t.get("r2") or []) == 1 and len(t.get("q_same_day") or []) == 1, "W03", "a second tap and the tick the same day add nothing (rows: %s, %s)" % (len(t.get("r2") or []), len(t.get("q_same_day") or [])))
ln = t.get("line") or ""
say("WhatsApp sent 02-Dec" in ln or ("WhatsApp sent" in ln and "corrected summary" in ln), "W04",
    "row 7 says what the WhatsApp did: '%s'" % (ln[ln.find("Asked the dealer"):ln.find("Asked the dealer") + 90] if "Asked the dealer" in ln else ln[:60]))
r3, r4 = t.get("r3") or [], t.get("r4") or []
say(len(r3) == 1 and len(r4) == 2 and len(t.get("r5") or []) == 2 and r4[1]["body"].startswith("Yaad dilaana: Mannat Pharma") and r4[1]["status"] == "queued", "W05",
    "no reminder inside 3 days (%d row); ONE reminder after 3 days, starting 'Yaad dilaana', never a second (%d, %d rows)" % (len(r3), len(r4), len(t.get("r5") or [])))
say(nt.get("r_tap") == [] and nt.get("r_night") == [] and len(nt.get("r_morning") or []) == 1 and "23:58" in (nt.get("tap") or ["", ""])[1], "W06",
    "a tap at night sends nothing then; the WhatsApp goes at the summary hour (%s)" % ((nt.get("tap") or ["", ""])[1][:90]))
ru = nt.get("r_undo") or []
say(len(ru) == 1 and ru[0]["status"] == "skipped" and ru[0]["last_error"] == "his ask undone" and len(nt.get("r_after_undo") or []) == 1, "W07",
    "an undone ask withdraws the unsent WhatsApp and no reminder follows")
say(yv.get("r") == [] and len(ex.get("r") or []) == 1 and (yv.get("dealers") or {}).get("YUVIKA SURGICALS", [None, None])[1] == "explained", "W08",
    "a dealer whose difference is with Amir gets no WhatsApp, nor a reminder once Amir has it (%s)" % (yv.get("dealers") or {}).get("YUVIKA SURGICALS"))
same = t.get("dealers") == to.get("dealers") and bool(t.get("dealers"))
pg = t.get("page") or ""
say(same and "PAGE FAILED" not in pg and t.get("summary_rows") == to.get("summary_rows") and "SNAP FAILED" not in (t.get("snap") or ""), "W09",
    "every dealer of November reads the same, old and new (%d); the page and the snapshot draw; the summary reminders untouched" % len(t.get("dealers") or {}))
g = sum(RES)
print(("CONTROL: red %d of %d" % (len(RES) - g, len(RES))) if CONTROL else ("S1093 walk %d/%d" % (g, len(RES))))
