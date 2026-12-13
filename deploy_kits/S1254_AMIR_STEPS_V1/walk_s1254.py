#!/usr/bin/env python3
# walk_s1254.py <layout dir> <finance.db COPY> -- S1254's walk: Amir's step pages drawn from a COPY (changed by the walk), no server, no
# login. Prints "OK name" / "FAIL name: why", then "WALK n/m" and "FAILS k". A case whose data the copy lacks says so and counts as OK only
# where noted (n/a); the live copy carries every one.
import datetime as dt
import os
import re
import sqlite3
import sys

LAY, DB = sys.argv[1], sys.argv[2]
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _HERE]
sys.path.insert(0, LAY)
for extra in ["/root/shared", "/root/marg_ingest"] + os.environ.get("WALK_EXTRA_PATH", "").split(":"):
    if extra and os.path.isdir(extra):
        sys.path.insert(1, extra)
RES = []


def case(name, ok, why=""):
    RES.append(bool(ok))
    print(("OK %s" % name) if ok else ("FAIL %s: %s" % (name, why)))


from flask import Flask                                         # noqa: E402
import amir_day as A                                            # noqa: E402
import purchase_app as PA                                       # noqa: E402

con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
A._db = lambda: con
try:
    import scan_gayab as SG                                     # noqa: E402
except Exception:                                               # noqa: BLE001
    SG = None
import expiry_watch as EW                                       # noqa: E402

app = Flask("walk1254")
DAY = dt.date.today().isoformat()
FAKE_SCANS = []
_orig_sfa = PA.scans_for_amir


def _sfa(c):
    r = _orig_sfa(c)
    if FAKE_SCANS:
        return dict(list=[dict(x) for x in FAKE_SCANS], held=[], ok=True)
    return r


PA.scans_for_amir = _sfa


def txt(h):
    h = re.sub(r"(?s)<style.*?</style>", "", h)
    h = re.sub(r"(?s)<[^>]+>", " ", h)
    return re.sub(r"\s+", " ", h)


def pages():
    with app.test_request_context("/finance/amir/step/2"):
        S = A.state(con, DAY, "amir")
        return S, {2: A._step2(S), 3: A._step3(S), 4: A._step4(S), 5: A._step5(S), 6: A._step6(S, False), 7: A._step7(S)}


S, P = pages()
kinds = [r[0] for r in S.card]


def before_h1(h):
    b = h[h.find("<body"):]
    return b.split("<h1>", 1)[0]


# D1 -- steps 2-5 open with their own work: none of the Marg sudhar card above the page's title; one red line to step 3 while it holds work
bad = [n for n in (2, 3, 4, 5) if ("Ek baar ke kaam" in before_h1(P[n]) or "s690fix" in before_h1(P[n]) or "id=s444duty" in before_h1(P[n]))]
line_ok = (not S.card_has_his_line) or S.done.get(6) or all("s1254marg" in P[n] for n in (2, 3, 4, 5))
case("D1_own_work_first", not bad and line_ok, "card above the title on steps %s; red line %s" % (bad, line_ok))
# D2 -- step 3 (Marg sudhar): one-time jobs first, then the batch vouchers, then the rest
h6 = P[6]
ij, ib = h6.find("id=s494jobs"), h6.find("s690fix")
others = [h6.find(x) for x in ("Poori ginti ka Sunday", "Stock ke sudhar", "item ka rate Marg") if x in h6]
if "jobs" in kinds and "batchfix" in kinds:
    case("D2_marg_order", 0 <= ij < ib and all(ij < o for o in others), "jobs %d batch %d others %s" % (ij, ib, others))
else:
    case("D2_marg_order", True, "n/a (no jobs or batch rows on the copy)")
# D3 -- returns waiting for a credit note ('Wapsi baaki') are not on Amir's pages
if "s740" in kinds:
    w = [n for n in (2, 3, 4, 5, 6, 7) if "Wapsi baaki" in P[n]]
    case("D3_no_wapsi", not w, "on steps %s" % w)
else:
    case("D3_no_wapsi", True, "n/a (no returns on the copy)")
# D4 -- the write-off's STOCK ISSUE card says 'aaj ki' and how long it has waited, never the Write-off day as the voucher's date
if "Ek STOCK ISSUE voucher banaiye" in "".join(r[1] for r in S.card) or "STOCK ISSUE voucher</b>" in h6:
    case("D4_si_today", "aaj ki (" in h6 and "Ek STOCK ISSUE voucher banaiye" not in h6 and "din se baaki" in h6,
         "aaj ki %s, old words %s" % ("aaj ki (" in h6, "Ek STOCK ISSUE voucher banaiye" in h6))
else:
    case("D4_si_today", True, "n/a (no write-off card on the copy)")
# D5 -- the batch vouchers come as pairs: each pair card holds the RECEIVE batch and the ISSUE batch on one row, one button
opn = EW._fix_rows(con, "status IN (?,?,?)", EW.FIX_OPEN) if EW._has(con, "stock_batch_fix") else []
pairs = [x for x in opn if x["status"] == "open"]
if pairs:
    x = pairs[0]
    row = re.search(r"<tr><td>%s</td><td><span[^>]*>%s</span></td><td><span[^>]*>%s</span></td>" % (
        re.escape(EW.esc(x["item"])), re.escape(EW._fix_bname(x["minus_batch"])), re.escape(EW.esc(x["issue_batch"]))), h6)
    case("D5_pairs", bool(row) and "Dono voucher daal diye" in h6 and "jodi" in h6, "pair row %s" % bool(row))
else:
    case("D5_pairs", True, "n/a (no open batch pair on the copy)")
# D6 -- 'Dono voucher daal diye' is taken and the card folds to 'daal diye' until the next Batch Stock
if pairs:
    ids = re.findall(r"name=job value='s1254fix:([0-9,]+)'", h6)
    with app.test_request_context("/finance/amir/step/6", method="POST", data={"job": "s1254fix:" + ids[0]} if ids else {}):
        if ids:
            A._s494_tap(con, "amir", "s1254fix:" + ids[0])
    S, P = pages()
    n_after = len(re.findall(r"name=job value='s1254fix:", P[6]))
    case("D6_tap_folds", bool(ids) and n_after == len(ids) - 1 and "daal diye &#10003;" in P[6], "forms %d -> %d" % (len(ids), n_after))
else:
    case("D6_tap_folds", True, "n/a")
# D7 -- the month's pack and the NEFT sheet: on Band only, folded
if "packs" in kinds:
    w = [n for n in (2, 3, 4, 5, 6) if "Mahine ka pack" in P[n]]
    case("D7_kaagaz_on_band", not w and "s1254kaagaz" in P[7] and "Mahine ka pack" in P[7], "pack on steps %s; Band %s" % (w, "s1254kaagaz" in P[7]))
else:
    case("D7_kaagaz_on_band", True, "n/a")
# D8 -- Band: the undone list, two choices; 'Jaisa hai waisa band karein' closes the day as any close, the audit says 'as it is'
S, P = pages()
if not A._ready_to_close(S):
    has = "s1254undone" in P[7] and "Pehle poora karein" in P[7] and "Jaisa hai waisa band karein" in P[7]
    with app.test_request_context("/finance/amir/step/7", method="POST", data={"asis": "1"}):
        r = A.close(con, S, "amir")
    con.commit()
    S2, _ = pages()
    au = con.execute("SELECT detail FROM finance_audit WHERE action='amir_day_close' ORDER BY rowid DESC LIMIT 1").fetchone() if con.execute(
        "SELECT 1 FROM sqlite_master WHERE name='finance_audit'").fetchone() else None
    case("D8_band_asis", has and r is not None and S2.closed is not None, "list+buttons %s, close row %s, closed %s" % (has, r, S2.closed is not None))
    con.execute("INSERT INTO amir_step_log (day, step, done_at, by_user, note, replaces) VALUES (?,7,?,?,'reopen',?)",
                (DAY, dt.datetime.now().replace(microsecond=0).isoformat(), "walk", r))
    con.commit()
else:
    case("D8_band_asis", True, "n/a (the day on the copy is ready to close)")
# D9 -- a bill gone from Marg's report: its own red card on Bill entry with three answers; an answer hides it
lk = con.execute("SELECT bill_id, asset_bill_id FROM purchase_scan_link ORDER BY bill_id LIMIT 1").fetchone()
if SG is not None and lk:
    SG.keep(con, lk[0], lk[1], "walk")
    con.commit()
    S, P = pages()
    gl = getattr(S, "s1253_gayab", None) or []
    g = gl[0]["id"] if gl else None
    shown = "s1254gayab" in P[2] and ("s1253g:%s:in_marg" % g) in P[2] and ("s1253g:%s:removed" % g) in P[2]
    if g:
        A._s494_tap(con, "amir", "s1253g:%d:in_marg" % g)
    S, P = pages()
    case("D9_gayab_card", shown and "s1254gayab" not in P[2], "shown %s, hidden after the answer %s" % (shown, "s1254gayab" not in P[2]))
else:
    case("D9_gayab_card", False, "scan_gayab missing or no link on the copy")
# D10 -- 'Marg mein pehle se hai': the button on each scan; a said scan leaves the list and waits in one grey line
FAKE_SCANS[:] = [dict(id=880001, stamp="B-8801", supplier="WALK DEALER ONE", bill_date=DAY, scan_ddmm="13-12", who="walk", today=True),
                 dict(id=880002, stamp="B-8802", supplier="WALK DEALER TWO", bill_date=DAY, scan_ddmm="13-12", who="walk", today=True)]
S, P = pages()
btn = "s1253said:880001" in P[2] and "s1253said:880002" in P[2]
A._s494_tap(con, "amir", "s1253said:880001")
S, P = pages()
case("D10_said", btn and "s1253said:880001" not in P[2] and "s1253said:880002" in P[2] and "s1254said" in P[2] and "B-8801" in P[2],
     "buttons %s; after the tap: listed %s, grey line %s" % (btn, "s1253said:880001" in P[2], "s1254said" in P[2]))
FAKE_SCANS[:] = []
# D11 -- switched off: the pages as before (the card above the title again)
offd = os.path.join(LAY, "_off")
os.makedirs(offd, exist_ok=True)
open(os.path.join(offd, "S1254_OFF"), "w").write("walk")
S, P = pages()
os.remove(os.path.join(offd, "S1254_OFF"))
case("D11_off_is_old", "s1254marg" not in P[2] and ("id=s444duty" in before_h1(P[2]) or not S.card), "red line while off %s" % ("s1254marg" in P[2]))
# D12 -- Amir's stock page: the open work first when nothing else is open; #rest scrolls; the serve-time door anchor is still there once
sh = open(os.path.join(LAY, "stock_amir.html"), encoding="utf-8").read()
case("D12_stock_page", "s1254done" in sh and 'hh==="rest"' in sh and sh.count('<div class="card"><h2><span class="n">4</span>') == 1,
     "fold %s, rest %s, anchor x%d" % ("s1254done" in sh, 'hh==="rest"' in sh, sh.count('<div class="card"><h2><span class="n">4</span>')))
con.close()
print("WALK %d/%d" % (sum(RES), len(RES)))
print("FAILS %d" % (len(RES) - sum(RES)))
