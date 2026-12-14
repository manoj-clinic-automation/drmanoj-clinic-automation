#!/usr/bin/env python3
"""S1316_SALE_ATTRIBUTION_SETTLE walk. python walk_s1316.py <finance dir under test> <finance.db copy> [old finance dir]
Every case on its own copy of the database, in a fresh process. A made-up day's export (patients ZZ1316*, last-4 values no patient holds)
exercises the five rules at ingest; the data step runs on the live copy's own parked lines. With [old finance dir], S2/S3 also compare the
made-up ingest with the old file's (what must not change: the money the day panel reads, the label bills, the non-cash rows, the
identity questions)."""
import json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FIN, DB = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
OLD = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else None

PROBE = r'''
import json, os, sqlite3, sys, datetime as dt
FIN, DB, act = sys.argv[1:4]
sys.path.insert(0, FIN); os.chdir(FIN)
import finance_ingest as F
con = sqlite3.connect(DB)
out = {}
def snap():
    con.row_factory = sqlite3.Row
    import day_resync as DR
    s = {}
    s["money"] = {r["business_date"]: [r["day_total_p"], r["attributed_p"] + r["in_review_p"]] for r in con.execute("SELECT * FROM v_day_attribution WHERE unit='medical'")}
    s["day_line"] = list(con.execute("SELECT COUNT(*), SUM(amount_p) FROM day_line").fetchone())
    s["status"] = [list(r) for r in con.execute("SELECT business_date, status FROM day_entry WHERE unit='medical' ORDER BY 1")]
    s["exc_other"] = [list(r) for r in con.execute("SELECT business_date, kind, status FROM recon_exception WHERE kind<>'line_sum_vs_day_total' ORDER BY 1,2")]
    s["line_open"] = con.execute("SELECT COUNT(*) FROM recon_exception WHERE kind='line_sum_vs_day_total' AND status='open'").fetchone()[0]
    s["day_in_review"] = con.execute("SELECT in_review_p FROM v_day_attribution WHERE unit='medical' AND business_date="
                                     "(SELECT MAX(business_date) FROM day_entry WHERE unit='medical' AND status='submitted')").fetchone()[0]
    s["disp"] = [list(r) for r in con.execute("SELECT business_date, bill_no, clinic_id, status FROM identity_dispute ORDER BY 1,2,3")]
    s["review_open"] = con.execute("SELECT COUNT(*) FROM sale_item_review WHERE status='open'").fetchone()[0]
    hw, pw = DR.words(con, "noncash.home_words", DR.HOME_DEFAULT), DR.words(con, "noncash.proc_words", DR.PROC_DEFAULT)
    s["label"] = {e["business_date"]: sorted(map(list, DR.label_bills(con, e, hw, pw))) for e in
                  con.execute("SELECT id, business_date, status FROM day_entry WHERE unit='medical' AND business_date>='2026-09-01'").fetchall()}
    s["noncash"] = [list(r) for r in con.execute("SELECT id, day_entry_id, unit, bill_date, head, head_text, bill_no, amount_p, patient_ref_id, "
                                                 "status, settled_ref, note, entered_by, noncash_uid FROM day_noncash_bill ORDER BY 1")]   # not its clock
    con.row_factory = None
    return s
if act == "datastep":
    out["before"] = snap()
    if hasattr(F, "s1316_settle_open"):
        r1, d1 = F.s1316_settle_open(con); con.commit()
        r2, d2 = F.s1316_settle_open(con); con.commit()
        out["rules"], out["days"], out["again"] = r1, len(d1), r2
    out["after"] = snap()
    if hasattr(F, "s1316_undo"):
        out["undone"] = F.s1316_undo(con); con.commit()
        out["undo"] = snap()
elif act.startswith("ingest"):
    off = act.endswith(":off")
    if off:
        con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('ingest.s1316_settle', '0')")
    day = con.execute("SELECT MAX(business_date) FROM day_entry WHERE unit='medical' AND status='submitted'").fetchone()[0]
    d0 = dt.date.fromisoformat(day)
    used = {r[0] for r in con.execute("SELECT phone_last4 FROM patient_ref WHERE phone_last4 IS NOT NULL")}
    L = [("%04d" % i) for i in range(1, 10000) if ("%04d" % i) not in used][:5]
    P = [("ZZ1316A", "Ramesh Kumar", L[0], "fpZZ1"), ("ZZ1316B", "Anil Guptaa", L[1], "fpZZ2"), ("ZZ1316C", "Sita Guptaa", L[1], "fpZZ2"),
         ("ZZ1316D", "Harbans Lal", L[2], "fpZZ3"), ("ZZ1316E", "Gurmeet Kaur", L[2], "fpZZ4"),
         ("ZZ1316F", "Balwinder Singh", L[3], "fpZZ5"), ("ZZ1316G", "Paramjit Kaur", L[3], "fpZZ6")]
    for cid, nm, l4, fp in P:
        con.execute("INSERT INTO patient_ref (clinic_id, name, phone_last4, mobile_fp, first_seen) VALUES (?,?,?,?,?)", (cid, nm, l4, fp, day))
    vcols = [r[1] for r in con.execute("PRAGMA table_info(patient_visit)")]
    def visit(cid, d, n):
        row = {"visit_id": "ZZV1316%d" % n, "visit_date": d.isoformat(), "clinic_id": cid}
        cols = [c for c in row if c in vcols]
        con.execute("INSERT INTO patient_visit (%s) VALUES (%s)" % (",".join(cols), ",".join("?" * len(cols))), [row[c] for c in cols])
    visit("ZZ1316D", d0 - dt.timedelta(days=3), 1)          # family 3 visited 3 days before the bill
    visit("ZZ1316F", d0 - dt.timedelta(days=30), 2)         # family 5 visited a month before: outside the window
    con.commit()
    hdr = "bill_no,bill_date,clinic_id,patient_name,phone_last4,description,amount,mode,gross,disc"
    rows = [("ZZB1", "", "Zorawar Testwala", "", "123.00"),                 # counter sale
            ("ZZB2", "", "Rameshh", L[0], "234.00"),                         # last-4 + first name (the ladder's own rung misses)
            ("ZZB3", "", "Zorawar Guptaa Two", L[1], "345.00"),             # one family -> family member
            ("ZZB4", "", "Zorawar Three", L[2], "456.00"),                   # two families, family 3 visited 3 days ago
            ("ZZB5", "", "Zorawar Four", L[3], "567.00"),                    # two families, no visit inside 7 days -> unsure
            ("ZZB6", "ZZ9999X", "Zorawar Five", "", "678.00"),               # a clinic ID the list does not hold: S1232's road, untouched
            ("ZZB7", "", "HOME MEDICINE", "", "789.00"),                     # a label bill (home medicine): a counter sale, its deduction as before
            ("ZZB8", "", "Zorawar Return", "", "-90.00")]                    # a counter-sale return
    csv = hdr + "\n" + "\n".join("%s,%s,%s,%s,%s,,%s,cash,%s,0" % (b, day, cid, nm, l4, amt, amt.lstrip("-")) for b, cid, nm, l4, amt in rows) + "\n"
    out["before"] = snap()
    res = F.ingest_day(con, "medical", day, "marg_export", csv, run_by="walk", source_ref="walk_s1316.csv")
    out["res"] = {k: res.get(k) for k in ("ok", "accepted", "review", "settled")}
    con.row_factory = sqlite3.Row
    out["lines"] = {}
    for r in con.execute("SELECT r.raw_text, r.status, r.resolved_by, r.amount_p FROM sale_item_review r JOIN day_entry d ON d.id=r.day_entry_id "
                         "WHERE d.business_date=? AND r.ingest_batch_id=?", (day, res.get("batch_id"))):
        b = json.loads(r["raw_text"]).get("bill_no")
        si = con.execute("SELECT p.clinic_id, s.service, s.amount_p, s.confidence FROM sale_item s JOIN patient_ref p ON p.id=s.patient_ref_id "
                         "WHERE s.ingest_batch_id=? AND s.source_ref=?", (res.get("batch_id"), b)).fetchall()
        out["lines"][b] = dict(status=r["status"], by=r["resolved_by"], booked=[list(x) for x in si])
    for b in ("ZZB6",):
        si = con.execute("SELECT p.clinic_id FROM sale_item s JOIN patient_ref p ON p.id=s.patient_ref_id WHERE s.ingest_batch_id=? AND s.source_ref=?",
                         (res.get("batch_id"), b)).fetchall()
        out["lines"].setdefault(b, {})["accepted_as"] = [x[0] for x in si]
    con.row_factory = None
    out["after"] = snap()
    out["day"] = day
    out["L"] = L
elif act == "guards":
    if hasattr(F, "s1316_settle_line"):
        ln = dict(patient_name="Zorawar", phone_last4="", amount_p=100, bill_no="ZZG1", clinic_id="")
        out["ocr"] = F.s1316_settle_line(con, "medical", "2026-12-12", 0, 0, 0, ln, "sale", "sarvam_ocr", "now")
        out["lab"] = F.s1316_settle_line(con, "lab", "2026-12-12", 0, 0, 0, ln, "sale", "marg_export", "now")
        ln2 = dict(ln, clinic_id="1234")
        out["cid"] = F.s1316_settle_line(con, "medical", "2026-12-12", 0, 0, 0, ln2, "sale", "marg_export", "now")
        con.execute("ALTER TABLE patient_visit RENAME TO patient_visit_gone_s1316")   # a fault inside the rules
        n0 = con.execute("SELECT COUNT(*) FROM sale_item").fetchone()[0]
        r = con.execute("SELECT r.id, r.day_entry_id, r.ingest_batch_id, d.business_date FROM sale_item_review r JOIN day_entry d ON d.id=r.day_entry_id "
                        "WHERE r.status='open' LIMIT 1").fetchone()
        l4 = con.execute("SELECT phone_last4 FROM patient_ref WHERE phone_last4 IS NOT NULL GROUP BY phone_last4 HAVING COUNT(DISTINCT mobile_fp) > 1 LIMIT 1").fetchone()[0]
        ln3 = dict(patient_name="Zorawar Nobody", phone_last4=l4, amount_p=100, bill_no="ZZG3", clinic_id="", bill_date=r[3])
        out["fault"] = F.s1316_settle_line(con, "medical", r[3], r[1], r[2], r[0], ln3, "sale", "marg_export", "now")
        out["fault_rows"] = con.execute("SELECT COUNT(*) FROM sale_item").fetchone()[0] - n0
        out["fault_open"] = con.execute("SELECT status FROM sale_item_review WHERE id=?", (r[0],)).fetchone()[0]
print("JSON:" + json.dumps(out, default=str))
'''


def probe(act, fin=None):
    d = tempfile.mkdtemp(prefix="w1316_")
    db = os.path.join(d, "finance.db"); shutil.copy(DB, db)
    env = dict(os.environ, ORDER_PUSH_STUB=os.path.join(d, "stub.jsonl"))
    p = subprocess.run([sys.executable, "-B", "-c", PROBE, fin or FIN, db, act], capture_output=True, text=True, timeout=600, env=env)
    shutil.rmtree(d, ignore_errors=True)
    for ln in p.stdout.splitlines():
        if ln.startswith("JSON:"):
            return json.loads(ln[5:])
    return {"error": (p.stderr or p.stdout)[-400:]}


R = []
def check(name, ok, detail=""):
    R.append(bool(ok)); print("%-4s %s %s" % ("OK" if ok else "RED", name, str(detail)[:260]))


KEEP = ("money", "day_line", "status", "exc_other", "disp", "label", "noncash")
# S1 the data step on the live copy
s = probe("datastep")
b, a = s.get("before") or {}, s.get("after") or {}
rules = s.get("rules") or {}
check("S1a the parked lines settled by the five rules, every one", s.get("rules") is not None and a.get("review_open", 1) == 0
      and sum(v[0] for v in rules.values()) == b.get("review_open"), {k: v[0] for k, v in rules.items()})
check("S1b nothing the money reads moved (day totals, Marg total = named + in review, statuses, other exceptions, label bills, non-cash, questions)",
      b and all(b.get(k) == a.get(k) for k in KEEP), [k for k in KEEP if b.get(k) != a.get(k)])
check("S1c every line_sum_vs_day_total closed; a second pass settles nothing", a.get("line_open") == 0 and s.get("again") == {},
      "open %s -> %s, again %s" % (b.get("line_open"), a.get("line_open"), s.get("again")))
u = s.get("undo") or {}
check("S1d the undo puts every settled line back in review exactly as parked (money, labels, questions, open lines, line_sum as before)",
      s.get("undone") == b.get("review_open") and all(u.get(k) == b.get(k) for k in KEEP + ("review_open", "line_open")),
      (s.get("undone"), [k for k in KEEP + ("review_open", "line_open") if u.get(k) != b.get(k)]))
# S2 a made-up day through ingest_day
g = probe("ingest")
ln = g.get("lines") or {}
EXP = {"ZZB1": ("counter sale", "WALK-IN"), "ZZB2": ("last-4 + first name", "ZZ1316A"), "ZZB3": ("family member (last-4)", None),
       "ZZB4": ("family member (visit in 7 days)", "ZZ1316D"), "ZZB5": ("counter sale (unsure)", "WALK-IN"), "ZZB7": ("counter sale", "WALK-IN"),
       "ZZB8": ("counter sale", "WALK-IN")}
for bill, (rule, who) in sorted(EXP.items()):
    x = ln.get(bill) or {}
    bk = x.get("booked") or []
    ok = x.get("status") == "resolved" and x.get("by") == "S1316: " + rule and len(bk) == 1 and (who is None and bk[0][0] in ("ZZ1316B", "ZZ1316C") or bk[0][0] == who)
    check("S2 %s -> %s" % (bill, rule), ok, x)
check("S2 ZZB8 (a return) booked as pharmacy_return of 90.00", (ln.get("ZZB8") or {}).get("booked") and ln["ZZB8"]["booked"][0][1] == "pharmacy_return"
      and ln["ZZB8"]["booked"][0][2] == 9000, (ln.get("ZZB8") or {}).get("booked"))
check("S2 ZZB6 (a clinic ID the list does not hold) left to S1232: accepted on WALK-IN, never through S1316",
      (ln.get("ZZB6") or {}).get("accepted_as") == ["WALK-IN"] and "status" not in (ln.get("ZZB6") or {}), ln.get("ZZB6"))
ga = g.get("after") or {}
check("S2 the made-up day: its seven parked lines all settled, the result says so, nothing of the day left in review",
      (g.get("res") or {}).get("settled") == 7 and (g.get("res") or {}).get("review") == 7
      and all((ln.get(b) or {}).get("status") == "resolved" for b in EXP) and ga.get("day_in_review") == 0, (g.get("res"), ga.get("day_in_review")))
if OLD:
    go = probe("ingest", OLD)
    oa = go.get("after") or {}
    same = [k for k in ("money", "day_line", "status", "label", "noncash", "disp") if oa.get(k) != ga.get(k)]
    check("S2 vs the old file on the same made-up day: money, label bills, non-cash rows and identity questions identical", oa and not same, same)
    # S3 the switch: parked exactly as the old file parks
    f = probe("ingest:off")
    fa = f.get("after") or {}
    check("S3 setting ingest.s1316_settle = 0 -> parked as before (open lines, money, labels, questions = the old file's)",
          (f.get("res") or {}).get("settled") == 0 and all((fa.get(k) == oa.get(k)) for k in ("review_open", "money", "label", "noncash", "disp", "line_open")),
          [k for k in ("review_open", "money", "label", "noncash", "disp", "line_open") if fa.get(k) != oa.get(k)])
# S4 the guards and a fault
q = probe("guards")
check("S4 OCR, the lab and a line with a clinic ID are never settled; a fault inside the rules leaves the line open and books nothing",
      q.get("ocr") is None and q.get("lab") is None and q.get("cid") is None and q.get("fault") is None and q.get("fault_rows") == 0
      and q.get("fault_open") == "open" and "error" not in q, q)
print("WALK %d/%d %s" % (sum(R), len(R), "GREEN" if all(R) else "RED"))
sys.exit(0 if all(R) else 1)
