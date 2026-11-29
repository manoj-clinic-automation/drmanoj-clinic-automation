"""walk_s999 -- kit S999_REGISTER_REFUND. Made-up slips and Docterz lines on future days of a COPY of the nightly database,
IDs made at run time; prints pass / fail and counts only (no patient data). Usage: walk_s999.py <codedir> <db> <from|to> [scratch dir]"""
import json, os, random, shutil, sqlite3, sys
code, dbsrc, side = sys.argv[1], sys.argv[2], sys.argv[3]
import tempfile
tmpd = sys.argv[4] if len(sys.argv) > 4 else tempfile.mkdtemp()
os.environ.update(REGPUSH_SPAWN="0", TZ="Asia/Kolkata")
sys.path.insert(0, code)
os.chdir(code)
work = os.path.join(tmpd, "walk_%s.db" % side)
_src = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(dbsrc), uri=True)
con = sqlite3.connect(work)
_src.backup(con)
_src.close()
con.row_factory = sqlite3.Row
for col in ("refund_cash_p", "refund_line"):
    try:
        con.execute("ALTER TABLE clinic_register_day ADD COLUMN %s INTEGER NOT NULL DEFAULT 0" % col)
    except Exception:
        pass
con.commit()
import day_check as DC, clinic_register as CR, clinic_money as CM, evening_check as EV, slip_log as SL
res = []


def ok(name, cond):
    res.append((name, bool(cond)))
    print("%s  %s" % ("PASS" if cond else "FAIL", name))


base = random.randint(900000, 989000)
seq = [0]


def nid():
    seq[0] += 1
    return str(base + seq[0])


slipno = [9000]


def slip(day, series, cid, paid="cash", state="ok", items=()):
    slipno[0] += 1
    cur = con.execute("INSERT INTO slip (series, slip_no, day, clinic_id, no_id_name, is_new, name_seen, state, note, paid_mode, logged_by, "
                      "logged_at, updated_by, updated_at) VALUES (?,?,?,?,'',0,?,?,'',?,'walk',?, 'walk', ?)",
                      (series, slipno[0], day, cid, "Walk %s" % cid[-2:], state, paid, day + " 10:00:00", day + " 10:00:00"))
    sid = cur.lastrowid
    its = []
    for k, (kind, price, disc) in enumerate(items):
        c2 = con.execute("INSERT INTO slip_item (slip_id, kind, service_id, name, side, price_p, sort, discount_p) VALUES (?,?,0,?,?,?,?,?)",
                         (sid, kind, "Walk view %d" % k, "R", price, k, disc))
        its.append(c2.lastrowid)
    return sid, its


def adj(sid, iid, kind, amt, day, made, how=None, cid=None, refund=None, state="approved", note="desk"):
    con.execute("INSERT INTO slip_adjust (slip_id, item_id, kind, amount_p, reason, note, cancel_how, clinic_id, day, made_by, made_at, state, "
                "checked_by, checked_at, check_note, refund_t) VALUES (?,?,?,?,'other',?,?,?,?,'shavez',?,?,'shavez',?,'own limit',?)",
                (sid, iid, kind, amt, note, how or "", cid or "", day, made + " 12:00:00", state, made + " 12:00:00", refund or ""))


sn = [0]


def dline(day, sec, cid, amt, mode="Cash"):
    sn[0] += 1
    con.execute("INSERT INTO clinic_day_line (business_date, section, sn, patient, clinic_id, amount_p, mode) VALUES (?,?,?,?,?,?,?)",
                (day, sec, sn[0], "Walk %s" % cid[-2:], cid, amt, mode))


def register(day, cells, wapas=None):
    cols = dict.fromkeys(CR.FIELDS, 0)
    cols.update(cells)
    names = list(cols)
    con.execute("INSERT OR REPLACE INTO clinic_register_day (business_date, %s, note, entered_by, entered_at, updated_by, updated_at, "
                "refund_cash_p, refund_line) VALUES (?,%s,'','walk','x','walk','x',?,?)" % (",".join(names), ",".join("?" * len(names))),
                [day] + [cols[n] for n in names] + [wapas or 0, 0 if wapas is None else 1])


F = int(SL.usual_fee(con, "2026-12-01") or 0)
ok("a usual fee is read from the copy (%s)" % ("set" if F else "none"), F > 0)
X = 50000
DAY = {}


def day(n):
    return "2026-12-%02d" % n


# --- the cases (each its own day) ---------------------------------------------------------------------------------------
def g1():                       # a plain gross day
    d = day(1); a, b = nid(), nid()
    slip(d, "opd", a); dline(d, "consult", a, F)
    slip(d, "opd", b, "upi"); slip(d, "xp", b, "upi", items=[("xray", X, 0)]); dline(d, "consult", b, F, "Online Payment"); dline(d, "xray", b, X, "Online Payment")
    register(d, {"cons_cash_p": F, "cons_upi_p": F, "xray_upi_p": X}, 0); return d


def g2(wapas_full=True):        # a whole OPD refund (UPI paid, cash back), Docterz keeps the bill
    d = day(2 if wapas_full else 3); a, b = nid(), nid()
    s, _ = slip(d, "opd", a, "upi", state="cancelled"); adj(s, None, "cancel", 0, d, d, how="returned", cid=a, refund="cash")
    dline(d, "consult", a, F, "Online Payment")
    slip(d, "opd", b); dline(d, "consult", b, F)
    register(d, {"cons_cash_p": F, "cons_upi_p": F}, F if wapas_full else 0); return d


def g4(lowered=False):          # part of an X-ray line given back in cash
    d = day(5 if not lowered else 6); a = nid()
    slip(d, "opd", a); dline(d, "consult", a, F)
    s, its = slip(d, "xp", a, items=[("xray", X, 20000)]); adj(s, its[0], "discount", 20000, d, d, refund="cash", note="desk refund")
    dline(d, "xray", a, X - (20000 if lowered else 0))
    register(d, {"cons_cash_p": F, "xray_cash_p": X}, 20000); return d


def g6(refund=False):           # an OPD consultation discount (or part given back), Docterz bills the full fee
    d = day(7 if not refund else 8); a = nid()
    s, _ = slip(d, "opd", a); adj(s, None, "discount", 10000, d, d, refund=("cash" if refund else None))
    dline(d, "consult", a, F)
    register(d, {"cons_cash_p": F if refund else F - 10000}, 10000 if refund else 0); return d


def g8():                       # a refund today of yesterday's slip (the money goes back on day 10)
    d0, d = day(9), day(10); a, b = nid(), nid()
    s, _ = slip(d0, "opd", a, state="cancelled"); adj(s, None, "cancel", 0, d0, d, how="returned", cid=a, refund="cash")
    dline(d0, "consult", a, F); register(d0, {"cons_cash_p": F}, 0)
    slip(d, "opd", b); dline(d, "consult", b, F); register(d, {"cons_cash_p": F}, F); return d0, d


def g9():                       # refunded, and Docterz cancelled the bill too
    d = day(11); a, b = nid(), nid()
    s, _ = slip(d, "opd", a, state="cancelled"); adj(s, None, "cancel", 0, d, d, how="returned", cid=a, refund="cash")
    slip(d, "opd", b); dline(d, "consult", b, F)
    register(d, {"cons_cash_p": 2 * F}, F); return d


def g10():                      # the register has more given back than the desk
    d = day(12); a = nid()
    slip(d, "opd", a); dline(d, "consult", a, F)
    register(d, {"cons_cash_p": F}, 30000); return d


def o1():                       # a day written NET (no line): a whole refund, as before
    d = day(13); a, b = nid(), nid()
    s, _ = slip(d, "opd", a, state="cancelled"); adj(s, None, "cancel", 0, d, d, how="returned", cid=a, refund="cash")
    dline(d, "consult", a, F); slip(d, "opd", b); dline(d, "consult", b, F)
    register(d, {"cons_cash_p": F}); return d


def o2():                       # NET day: an OPD discount, Docterz full
    d = day(14); a = nid()
    s, _ = slip(d, "opd", a); adj(s, None, "discount", 10000, d, d)
    dline(d, "consult", a, F); register(d, {"cons_cash_p": F - 10000}); return d


def o3():                       # NET day: part of an X-ray given back, Docterz full
    d = day(15); a = nid()
    slip(d, "opd", a); dline(d, "consult", a, F)
    s, its = slip(d, "xp", a, items=[("xray", X, 20000)]); adj(s, its[0], "discount", 20000, d, d, refund="cash", note="desk refund")
    dline(d, "xray", a, X); register(d, {"cons_cash_p": F, "xray_cash_p": X - 20000}); return d


D = dict(g1=g1(), g2=g2(), g3=g2(False), g4=g4(), g5=g4(True), g6=g6(), g7=g6(True), g10=g10(), g9=g9(), o1=o1(), o2=o2(), o3=o3())
D["g8a"], D["g8"] = g8()
con.commit()


def chk(d):
    try:
        return DC.check_day(con, d)
    except Exception as ex:              # noqa: BLE001
        return {"state": "error:%s" % type(ex).__name__, "cards": []}


for k in ("g1", "g2", "g4", "g5", "g6", "g7", "g8a", "g8", "g9", "o1", "o2", "o3"):
    c = chk(D[k])
    ok("%s: checked, no card, nothing left (cards %d)" % (k, len(c.get("cards") or [])), c.get("state") == "checked" and DC.is_clean(c))
for k, w, r in (("g3", 0, F), ("g10", 30000, 0)):
    c = chk(D[k])
    cs = c.get("cards") or []
    ok("%s: one card for Shavez, the refund line (cards %d)" % (k, len(cs)),
       c.get("state") == "checked" and len(cs) == 1 and cs[0].get("pkind") == "refund_reg" and cs[0]["who"] == "parchi"
       and cs[0]["key"] == "rwap:%d:%d" % (w, r) and not (c.get("top") or {}).get("left"))
c2 = chk(D["g2"])
try:
    bd = DC.breakdown(c2)
except Exception:                         # noqa: BLE001
    bd = ""
ok("g2: the day's sum names the line on both sides", ("wapas" in bd and bd.count("wapas") == 2))
ok("g6: the OPD discount is named in a note", any("OPD parchi" in n[0] for n in (chk(D["g6"]).get("notes") or [])))


# --- review gaps (cold review S561)
def g11():                      # gross day: a radd 'money never taken' -- Docterz bills it, the register never held it
    d = day(16); a, b = nid(), nid()
    s_, _ = slip(d, "opd", a, state="cancelled"); adj(s_, None, "cancel", 0, d, d, how="never_taken", cid=a)
    dline(d, "consult", a, F); slip(d, "opd", b); dline(d, "consult", b, F)
    register(d, {"cons_cash_p": F}, 0); return d


def g12():                      # a consultation free at the desk, nothing in Docterz
    d = day(17); a, b = nid(), nid()
    s_, _ = slip(d, "opd", a); adj(s_, None, "discount", F, d, d)
    slip(d, "opd", b); dline(d, "consult", b, F)
    register(d, {"cons_cash_p": F}, 0); return d


def g13():                      # a discount, then the whole slip refunded; Docterz cancelled the bill too
    d = day(18); a, b = nid(), nid()
    s_, _ = slip(d, "opd", a, state="cancelled"); adj(s_, None, "discount", 10000, d, d)
    adj(s_, None, "cancel", 0, d, d, how="returned", cid=a, refund="cash")
    slip(d, "opd", b); dline(d, "consult", b, F)
    register(d, {"cons_cash_p": 2 * F - 10000}, F - 10000); return d


def g14():                      # gross day, one consultation short in the register: the less card offers no 'refund' tap
    d = day(19); a, b = nid(), nid()
    slip(d, "opd", a); dline(d, "consult", a, F); slip(d, "opd", b); dline(d, "consult", b, F)
    register(d, {"cons_cash_p": F}, 0); return d


E = dict(g11=g11(), g12=g12(), g13=g13(), g14=g14()); con.commit()
for k in ("g11", "g12", "g13"):
    c = chk(E[k])
    ok("%s: checked, no card, nothing left (cards %d)" % (k, len(c.get("cards") or [])), c.get("state") == "checked" and DC.is_clean(c))
c = chk(E["g14"])
lc = [x for x in c.get("cards") or [] if x.get("kind") == "less"]
try:
    html = DC._one_card(con, lc[0], {"user": "alisha", "roles": ["maker"]}, False, E["g14"]) if lc else ""
except Exception as ex:          # noqa: BLE001
    html = "error %s" % ex
ok("g14: the less card on a gross day sends a refund to the register line, no 'Refund tha' tap",
   len(lc) == 1 and lc[0].get("s999") and "lessref" not in html and "Cash wapas diye" in html)

# --- the register module
f = getattr(CR, "net_row", None)
try:
    nr = f(con, D["g2"]) if f else None
    ok("net_row: the line comes off the consultation cash (gross - refund)", nr is not None and nr["cons_cash_p"] == 0 and nr["cons_upi_p"] == F)
except Exception:                         # noqa: BLE001
    ok("net_row: the line comes off the consultation cash (gross - refund)", False)
try:
    ok("expected cash: register cash - the line", CR.expected_cash_p(con, D["g2"]) == F - F + (0))
    ok("expected cash of a net day unchanged", CR.expected_cash_p(con, D["o1"]) == F)
except Exception:                         # noqa: BLE001
    ok("expected cash: register cash - the line", False)
try:
    r2, r4, r8 = CR.desk_refunds(con, D["g2"]), CR.desk_refunds(con, D["g4"]), CR.desk_refunds(con, D["g8"])
    ok("desk_refunds: a whole refund at its paid amount", len(r2) == 1 and r2[0]["whole"] and r2[0]["amount_p"] == F and r2[0]["paid"] == "upi")
    ok("desk_refunds: a part refund on its head", len(r4) == 1 and r4[0]["heads"] == {"xray": 20000})
    ok("desk_refunds: a late refund on the day the cash went back", len(r8) == 1 and len(CR.desk_refunds(con, D["g8a"])) == 0)
    h_new = CR._s999_form_html(con, day(2), None)
    h_old = CR._s999_form_html(con, D["o1"], CR.register_row(con, D["o1"]))
    ok("the form: the line and the question on a new day", "Cash wapas diye" in h_new and "Haan, &#8377;" in h_new and "Register mein nahi hai" in h_new)
    ok("the form: no line on a day written net", h_old == "")
    ok("the form: no line before 29-Nov", CR._s999_form_html(con, "2026-11-20", None) == "")
    os.environ["REGREFUND"] = "0"
    ok("the switch: off, a new day gets no line, a gross day keeps it", CR._s999_form_html(con, day(22), None) == ""
       and "Cash wapas diye" in CR._s999_form_html(con, D["g2"], CR.register_row(con, D["g2"])))
    os.environ["REGREFUND"] = "1"
except Exception as ex:                   # noqa: BLE001
    ok("register helpers (%s)" % type(ex).__name__, False)

# --- the Save, through the page
try:
    from flask import Flask
    app = Flask("walk")

    def _db():
        return con
    CR.init(app, _db, lambda *a, **k: ({"user": "alisha", "roles": ["maker"]}, None), None)
    cl = app.test_client()
    nd = day(20)
    form = dict((fld, "") for fld in CR.FIELDS + CR.PHYSIO_FIELDS)
    form.update(cons_cash_p="1200", refund_cash_p="600", refund_line="1")
    rv = cl.post("/finance/clinic/register/%s" % nd, data=form)
    row = CR.register_row(con, nd)
    ok("Save: a new day keeps its line (gross)", rv.status_code == 200 and row is not None and row["refund_line"] == 1 and row["refund_cash_p"] == 60000
       and row["cons_cash_p"] == 120000)
    form2 = dict(form, cons_cash_p=str(F // 100))
    cl.post("/finance/clinic/register/%s" % D["o1"], data=form2)
    r1 = CR.register_row(con, D["o1"])
    ok("Save: a day written net stays net (the line is not taken)", r1["refund_line"] == 0 and r1["refund_cash_p"] == 0)
    form3 = dict(form, refund_cash_p="6x0")
    cl.post("/finance/clinic/register/%s" % day(21), data=form3)
    ok("Save: a bad refund figure saves nothing", CR.register_row(con, day(21)) is None)
    pg = cl.get("/finance/clinic/register/%s" % D["g2"]).get_data(as_text=True)
    ok("the page: the day's sum and the drawer line", "Galle mein cash" in pg and "jaisa aaya" in pg)
except Exception as ex:                   # noqa: BLE001
    ok("Save through the page (%s: %s)" % (type(ex).__name__, str(ex)[:60]), False)

# --- the money match (clinic_money, the console's line)
try:
    m = CM.match_day(con, D["g2"])
    ok("clinic_money: a gross day matches net (diff 0)", (m.get("p1") or {}).get("diff_p") == 0)
    m1 = CM.match_day(con, D["o1"])
    ok("clinic_money: a net day as before (diff 0)", (m1.get("p1") or {}).get("diff_p") == 0)
except Exception as ex:                   # noqa: BLE001
    ok("clinic_money (%s)" % type(ex).__name__, False)

# --- the evening
try:
    ed = day(25); a, b, cc, e = nid(), nid(), nid(), nid()
    s, its = slip(ed, "xp", a, items=[("xray", X, 20000)]); adj(s, its[0], "discount", 20000, ed, ed, refund="cash", note="desk refund"); slip(ed, "opd", a)
    s, its = slip(ed, "xp", b, items=[("xray", X, 20000)]); adj(s, its[0], "discount", 20000, ed, ed, refund="cash", note="desk refund"); slip(ed, "opd", b)
    s, _ = slip(ed, "opd", cc); adj(s, None, "discount", 10000, ed, ed)
    s, _ = slip(ed, "opd", e); adj(s, None, "discount", 10000, ed, ed, refund="cash")
    con.commit()
    carried = {a: {"opd", "xray"}, b: {"opd", "xray"}, cc: {"opd"}, e: {"opd"}}
    amounts = {a: {"xray": [X, X, 0], "consult": [F, F, 0]}, b: {"xray": [X - 20000, X, 20000], "consult": [F, F, 0]},
               cc: {"consult": [F, F, 0]}, e: {"consult": [F, F, 0]}}
    sh = EV.shape_lines(con, ed, carried, amounts)
    by = {}
    for x in sh:
        by.setdefault(x["cid"], []).append(x)
    ok("evening: a part refund with Docterz full asks nothing", a not in by)
    ok("evening: a part refund with Docterz lowered asks nothing", b not in by)
    ok("evening: an OPD discount asks for the chhoot in Docterz",
       len(by.get(cc, [])) == 1 and by[cc][0]["shape"] == "chhoot" and by[cc][0]["kind"] == "consult" and by[cc][0]["extra"] == 10000)
    ok("evening: an OPD part refund asks nothing", e not in by)
    amounts[cc] = {"consult": [F - 10000, F, 10000]}
    ok("evening: an OPD discount already in Docterz asks nothing", not [x for x in EV.shape_lines(con, ed, carried, amounts) if x["cid"] == cc])
    amounts[cc] = {"consult": [F - 10000, F - 10000, 0]}
    ok("evening: Docterz billed the lowered fee without a discount line -- asks nothing", not [x for x in EV.shape_lines(con, ed, carried, amounts) if x["cid"] == cc])
    amounts[cc] = {"consult": [F, F, 0]}
    hdr = "Consultation Date,Clinic Specific Id,Patient UID,Consultation Amount,Consultation Discount,Laboratory Amount,Laboratory Discount,Radiology Amount,Radiology Discount,Procedure Amount,Procedure Discount\n"
    raw = (hdr + "%s,%s,WALKUID0001,%d,100,0,0,0,0,0,0\n" % ("2026-12-25", cc, F // 100)).encode()
    am = EV.read_amounts(raw, ed)
    ok("evening: the export's consultation money is read", (am or {}).get(cc, {}).get("consult") == [F - 10000, F, 10000])
    tx = EV.shape_text(by[cc][0], eng=False)[0] if by.get(cc) else ""
    ok("evening: its words say Consultation", "Consultation" in tx and "chhoot" in tx)
except Exception as ex:                   # noqa: BLE001
    ok("evening (%s: %s)" % (type(ex).__name__, str(ex)[:80]), False)

n_ok = sum(1 for _n, v in res if v)
print("RESULT %s %d/%d" % (side, n_ok, len(res)))
con.close()
os.remove(work)
