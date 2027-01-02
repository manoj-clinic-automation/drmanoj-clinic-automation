#!/usr/bin/env python3
"""walk_s1800.py <folder of the finance files> -- S1800 on made-up data.  The scan_register.py before it is the control (red)."""
import ast, collections, os, re, sqlite3, sys, types
R = os.path.abspath(sys.argv[1]); os.chdir(R); sys.path.insert(0, R); sys.dont_write_bytecode = True
bad = n_ = 0
def ck(what, f):
    global bad, n_
    try: ok = bool(f())
    except Exception as e: ok = False; what += "  (%r)" % (e,)
    n_ += 1; bad += (not ok); print("%s  %s" % ("ok  " if ok else "FAIL", what))
src = open("scan_register.py", encoding="utf-8").read(); body = ast.parse(src).body
n = collections.Counter(x.name for x in body if isinstance(x, (ast.FunctionDef, ast.ClassDef)))
ck("W01 every function of scan_register.py is written once", lambda: max(n.values()) == 1 and not re.search(r"^_\w*before\w* *= *\w", src, re.M))
import scan_register as SR
CALLED = """Ctx accept_nopaper agree asset_scans autolink_choice autolink_ok autolink_pick billno billno_compat check_body check_month entered_at links month_class month_data_ month_name months_with_bills noise_p owner_lines page_body
register rs2 s726_quiet_bills s726_state s736_decide s738_fixes s738_scan_ok s738_sync s738_tracked s740_answer_put s740_choices s740_cn_look s740_ensure s740_flag_put s740_model s740_pending s740_record s740_same_put s740_sync
s740_undo_answer s740_withdraw s749_audit_states s749_confirm_put s749_ensure s749_lock_reasons s749_month_open s749_month_strip s749_months s749_owner_supplier s749_pair s749_pick_options s749_reception_asks s749_scan_asked s749_undo_act
s749_unpair s750_amir_enter s750_answer_put s750_dealer_pick s750_dealers s750_reception_asks s750_sheet s750_summary_scans s750_undo s755_awaited s756_pause_put s756_queue s756_withdraw_all s1017_awaited_list s1017_rule_b s1017_words
s1020_release s1020_sheet_words sarvam sarvam_flags scan_month setting shavez_line sup_norm supplier verified _s755_ended_months _s749_owner_sups _s749_counted_bill _s740_unit _s740_nl _s740_answers _pa _date _amount_p S738_JS _s749_hint_no""".replace("month_data_ ", "").split()
ck("W02 what the other files call is there", lambda: not [x for x in CALLED if not hasattr(SR, x)])
ck("W03 a counted month is equal to the rupee, a parked one within its noise", lambda: [SR.total(*a)[0] for a in ((10099, 10000, 0), (10100, 10000, 0), (10100, 10000, 1000), (10900, 10000, 1000), (11100, 10000, 1000), (0, 10000, 0))]
   == ["equal", "differ", "equal", "noise", "differ", "not_read"])
cx = types.SimpleNamespace(chosen={}, paper={}, learned={}, alias={}, noise=1000, first="2026-10", s736={}, likely={}, amount_state={}, no={}, why={})
SR.supplier = lambda *a, **k: "agree"
S = lambda i, p, no="4501": dict(id=i, vendor="ALPHA", bill_no=no, bill_date="2026-12-10", amount_p=p); B = lambda p, no="4501": dict(id=9, supplier="ALPHA", bill_no=no, bill_date="2026-12-10", amount_p=p, month="2026-12")
ck("W04 a purchase return is compared by its size", lambda: SR.agree(cx, S(1, -25000), B(-25000))["total"] == "equal" and SR.agree(cx, S(1, 25000), B(-25000))["total"] == "equal" and SR.agree(cx, S(1, 25200), B(-25000))["total"] == "differ")
ck("W05 a financial year at the end is no part of a bill number", lambda: SR._s753_same_no("YS/0803/2026-27", "803") and SR._s750_tail_match("YS/0803/2026-27", "803") and not SR._s753_same_no("Z-1", "11") and not SR._s753_same_no("803", "804"))
def second():
    c = types.SimpleNamespace(**dict(vars(cx), paper={1: 9000})); a = SR.agree(c, S(1, 25000), B(9000)); x = SR.s726_state(c, S(1, 25000), a); c.s736 = {1: dict(decision="scan_misread", raw_p=25000, paper_p=9000)}
    return x == "second_look" and SR.s726_state(c, S(1, 25000), a) == "verified" and SR._note(c, "verified", a, B(9000), S(1, 25000), {})[0].startswith("Your second look: the scan misread")
ck("W06 a second look he decided is an ordinary pair, his word in the note", second)
# ---- what holds the NEFT
RET = [dict(key="a", month="2026-12", stage="waiting", resolved=False, amount_p=100, kind="own", supplier="ALPHA"), dict(key="b", month="2026-12", stage="do_own", resolved=False, amount_p=200, kind="own", supplier="BETA"), dict(key="c", month="2026-11", stage="paper", resolved=True, amount_p=5, kind="own")]
SR.s740_model = lambda con: dict(returns=[dict(x) for x in RET]); RULE = ["B"]; REL = {}
SR.setting = lambda con, k, d="": RULE[0] if k == "preturn.month_rule" else d
SR.s1020_released = lambda con, m: REL.get(m, {})
def hold(): return [[x["key"] for x in SR.s740_holding(None, "2026-12")[0]], SR.s740_holding(None, "2026-12")[1:]]
ck("W07 rule B: what is awaited does not hold", lambda: hold() == [["b"], (True, 0)])
def rule_a():
    RULE[0] = "A"; x = hold(); REL["2026-12"] = {"a": 1, "b": 1}; y = hold(); REL.clear(); REL["2026-11"] = {"a": 1}; z = hold(); REL.clear()
    return x == [["a", "b"], (False, 0)] and y == [["b"], (False, 1)] and z == x
ck("W08 rule A: it holds until he releases it for that month; what Amir must enter holds always", rule_a)
def shut():
    was = SR.s1020_released; SR.s1020_released = lambda *a: 1 / 0
    try: return hold() == [["a", "b"], (False, 0)]
    finally: SR.s1020_released = was
ck("W09 a release that cannot be read holds everything", shut)
ck("W10 every other reader sees every pending return", lambda: [x["key"] for x in SR.s740_pending(None)] == ["a", "b"])
SR._s749_groups = lambda con, r, c: dict(amir=[1], confirm=[], reception=[], you=[], n_reception=2, n_you=0)
SR.Ctx = lambda con: cx; SR.month_class = lambda con, m: "counted"; SR.s750_open = lambda con, m, r=None: dict(n=3, differ=1, asked=0, awaited=2, unread=0, words="w", holds=["the dealers"])
SR.register = lambda con, m: dict(counts=dict(verified=5), total=9, rows=[], month=m, cls="counted")
ck("W11 what a page says of the month: every hold in one count", lambda: (lambda x: x["open"] == 1 + 2 + 2 + 3 and x["neft"] == "NEFT on hold" and x["words"]
   == "5 paper matches · 1 difference → Amir · 2 with reception · 2 returns pending · 1 dealer summary differs · 2 dealer summaries awaited")(SR.s749_month_open(None, "2026-12")))
ck("W12 the lock reads the same holds, the dealers' last", lambda: (lambda x: len(x) == 4 and x[-1] == "the dealers")(SR.s749_lock_reasons(None, "2026-12")))
# ---- the step view
PAGE = '<div id="s726chk"><h1 id="s726head">D</h1><div id="s736msg"></div><details class="strip hold" id="s726strip"><summary>NEFT <div>x</div></summary></details><details class="row" data-row="1"></details></div>'
def page(**k):
    for a, f in dict(dict(_ck_snapshot=lambda c, m, p, h: h + "1", _ck_asks=lambda c, m, p, h: h + "2", _ck_open_paths=lambda c, m, p, h: h + "3", _ck_step1=lambda c, m, p, h: h + "4", _ck_awaited=lambda c, m, p, h: h + "5", _ck_release=lambda c, m, p, h: h + "6"), **k).items(): setattr(SR, a, f)
    SR._check_page = lambda *a: PAGE; return SR.check_body(None, "2026-12", "/p", [])
KEEP = {a: getattr(SR, a, None) for a in ("_ck_snapshot", "_ck_asks", "_ck_open_paths", "_ck_step1", "_ck_awaited", "_ck_release")}
ck("W13 the step view: the page, then its six parts in their order", lambda: page() == PAGE + "123456")
ck("W14 a part that fails is left out, the page stands", lambda: page(_ck_open_paths=lambda *a: 1 / 0) == PAGE + "12456")
def note():
    RULE[0] = "B"; h = KEEP["_ck_awaited"](None, "2026-12", "/p", PAGE); RULE[0] = "A"
    return h.index("</details>") < h.index('id="s1017aw"') < h.index('data-row="1"') and KEEP["_ck_awaited"](None, "2026-12", "/p", PAGE) == PAGE
ck("W15 rule B's note stands under the strip, holding or clear; none under rule A", note)
D = lambda **k: dict(dict(state="agrees", bills=[dict(amount_p=1)], net_p=5000, summary=dict(day="2027-01-02"), diff_p=0), **k)
ck("W16 a summary the reader misread says so, once", lambda: SR._s750_words(D(s1200=dict(misread=2))).count("2 lines misread by the reader") == 1 and "misread" not in SR._s750_words(D()))
def proof():
    c = sqlite3.connect(":memory:"); c.row_factory = sqlite3.Row; c.execute("CREATE TABLE purchase_bill (id INTEGER PRIMARY KEY, supplier_norm, supplier, bill_no, bill_date, amount_p, month)")
    ins = lambda i, no: c.execute("INSERT INTO purchase_bill VALUES (?,'ALPHA','ALPHA',?,'2026-12-10',5000,'2026-12')", (i, no)); ins(1, "4501")
    SR._pa = lambda: types.SimpleNamespace(EFF_BILL="1=1", _audit=lambda *a: None); SR._s738_newest_billwise = lambda con: "2026-12-31T00:00:00"; SR.links = lambda con: {}; SR.asset_scans = lambda con=None: {}
    f = dict(bill_id=1, kind="number", month="2026-12", marg_p=5000, bill_no="4501", paper_no="4511", scan=7, stamp="B-7")
    a = SR.s738_sync(c, [f], "2026-12-20T10:00:00"); b = SR.s738_sync(c, [f], "2026-12-21T10:00:00"); c.execute("UPDATE purchase_bill SET bill_no='x' WHERE id=1"); ins(2, "4511"); d = SR.s738_sync(c, [], "2027-01-01T10:00:00")
    return (a, b, d) == ((1, 0), (0, 0), (0, 1)) and tuple(c.execute("SELECT settled_at IS NOT NULL, gone_at IS NULL FROM s738_fix").fetchone()) == (1, 1)
ck("W17 a bill number Amir corrected is proved by the paper's number in his export", proof)
print("RESULT %d/%d" % (n_ - bad, n_)); sys.exit(1 if bad else 0)
