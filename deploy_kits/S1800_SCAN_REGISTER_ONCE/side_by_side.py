"""side_sr.py FOLDER ASSETS OUT.json PART -- every reading, page and door of scan_register.py on a copy of the night's database."""
import sys, os, json, re, sqlite3, time
R, AS, OUT, PART = sys.argv[1:5]; os.chdir(R); sys.path[:0] = [R, R + "/spine"]; DB = R + "/finance.db"
os.environ.update(SPINE_DB=R + "/spine/spine.db", FINANCE_DB=DB, ASSETS_DB=AS)
if PART == "running": os.environ["ORDER_TODAY"] = "2026-12-15"
import datetime as dt, socket
def _shut(self, a): raise OSError("the walk speaks to nobody")
socket.socket.connect = _shut; socket.socket.connect_ex = lambda self, a: 111
import purchase_app as PA, scan_register as SR
from flask import Flask, g
USER = {"u": "manoj"}; ROLE = {"manoj": ["checker"], "shavez": ["maker"], "amir": ["viewer"]}
app = Flask("x")
def db():
    if "cx" not in g: g.cx = sqlite3.connect(DB, timeout=30); g.cx.row_factory = sqlite3.Row
    return g.cx
@app.teardown_appcontext
def bye(e):
    c = g.pop("cx", None)
    if c: c.close()
def req(*roles, unit=None):
    r = ROLE[USER["u"]]
    if roles and not set(roles) & set(r): return None, (json.dumps(dict(ok=False, error="role")), 403)
    return dict(user=USER["u"], username=USER["u"], name=USER["u"], roles=r), None
PA.init(app, db, req, unit="medical", assets_db=AS, marg_token="tok")
c = app.test_client(); O = {}; T = {}; DAY = dt.date.today().isoformat(); P = "/finance/purchase"
def n(t):
    t = re.sub(DAY + r"[T ]\d\d:\d\d(:\d\d(\.\d+)?)?(\+05:30)?", "<t>", t); t = re.sub(r"\b\d\d:\d\d IST", "<h> IST", t); return re.sub(r"\b[6-9]\d{9}\b", "<m>", t)
def call(k, u, **kw):
    post = kw.pop("post", 0); t0 = time.time()
    try: r = (c.post if post else c.get)(u, **kw); O[k] = "%d %s" % (r.status_code, n(r.get_data().decode("utf-8", "replace")))
    except Exception as e: O[k] = "RAISED %r" % e
    T[k] = round(time.time() - t0, 2)
def clean(o):
    if isinstance(o, sqlite3.Row): return {q: clean(o[q]) for q in o.keys()}
    if isinstance(o, dict): return {str(q): clean(v) for q, v in sorted(o.items(), key=lambda z: str(z[0]))}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, set): return sorted(map(str, o))
    if hasattr(o, "__dict__"): return clean(vars(o))
    return o if isinstance(o, (int, float, str, type(None))) else str(o)
def fn(k, f, web=True):
    t0 = time.time()
    try:
        if web:
            with app.test_request_context(P + "/"): r = f(db())
        else:
            cx = sqlite3.connect(DB, timeout=30); cx.row_factory = sqlite3.Row
            try: r = f(cx)
            finally: cx.close()
    except Exception as e: r = "RAISED %r" % e
    O["fn:" + k] = n(json.dumps(clean(r), ensure_ascii=False, default=str)); T[k] = round(time.time() - t0, 2)
def dump(k):
    x = sqlite3.connect(DB)
    for (t,) in x.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
        if t.startswith(("purchase_", "s1", "s7", "s454", "bws", "supplier_msg", "preturn", "audit")): O["db:%s:%s" % (k, t)] = [n(repr(tuple(r))) for r in x.execute('SELECT * FROM "%s"' % t)]
    x.close()
def sql(*q):
    x = sqlite3.connect(DB)
    for s in q: x.execute(*(s if isinstance(s, tuple) else (s,)))
    x.commit(); x.close()
M = ("2026-08", "2026-09", "2026-10", "2026-11", "2026-12", "2027-01")
def read(tag, months=M, web=True):
    f = lambda k, g_: fn(tag + k, g_, web)
    for m in months:
        f("check " + m, lambda cx: SR.check_body(cx, m, P, list(M))); f("list " + m, lambda cx: SR.page_body(cx, m, P, True, list(M))); f("register " + m, lambda cx: SR.register(cx, m))
        f("open " + m, lambda cx: SR.s749_month_open(cx, m)); f("lock " + m, lambda cx: SR.s749_lock_reasons(cx, m)); f("rows " + m, lambda cx: SR.s749_rows(cx, SR.register(cx, m), SR.Ctx(cx), P))
        f("groups " + m, lambda cx: SR._s749_groups(cx, SR.register(cx, m), SR.Ctx(cx))); f("dealers " + m, lambda cx: SR.s750_dealers(cx, m)); f("sheet " + m, lambda cx: SR.s750_sheet(cx, m))
        f("snap " + m, lambda cx: SR.s756_snapshot(cx, m, P)); f("owner row " + m, lambda cx: SR.s740_owner_row(cx, m, P)); f("sheet words " + m, lambda cx: SR.s1020_sheet_words(cx, m)); f("awaited " + m, lambda cx: SR.s755_awaited(cx, m))
        f("states " + m, lambda cx: SR.s749_audit_states(cx, m)); f("awaited credits " + m, lambda cx: SR.s1017_awaited_list(cx, m)); f("sarvam " + m, lambda cx: SR.sarvam(cx, m)); f("box " + m, lambda cx: SR.s1020_box(cx, m, P))
    f("fixes", SR.s738_fixes); f("fixes fast", lambda cx: SR.s738_fixes(cx, fast=True)); f("model", SR.s740_model); f("pending", SR.s740_pending); f("asks", SR.s750_reception_asks); f("enter", SR.s750_amir_enter)
    f("owner lines", SR.owner_lines); f("shavez", SR.shavez_line); f("month", lambda cx: SR.check_month(cx, list(M))); f("ready", SR.readiness); f("wait", SR.scan_wait); f("ctx", lambda cx: SR.Ctx(cx))
    f("dealer of", lambda cx: (lambda s: SR._s750_dealer_of(cx, s))(SR.s750_summary_scans(cx)))
def pairs(cx):
    sc = SR.asset_scans(cx); k = SR.Ctx(cx); out = []; B = [dict(r) for r in cx.execute("SELECT * FROM purchase_bill ORDER BY id DESC LIMIT 260")]; S = list(sc.values())
    lk = {v["scan"]: b for b, v in SR.links(cx).items()}; by = {b["id"]: b for b in B}
    for i, s in enumerate(S):
        for b in ([by[lk[s["id"]]]] if lk.get(s["id"]) in by else []) + [B[(i * 7) % len(B)], B[(i * 13 + 5) % len(B)]]:
            a = SR.agree(k, s, b); st = SR.s726_state(k, s, a); out.append((s["id"], b["id"], a, st, SR._note(k, st, a, b, s, dict(grade=("CONFIRMED", "AUTO", "")[i % 3], rule="S726" if i % 2 else ""))))
    for p in (None, 0, 100, 199, 99, 250, 1000, 1100, -500):
        for q in (0, 100, 200, 1100, None):
            for z in (0, 100, 1000): out.append((p, q, z, SR.total(p, q, z)))
    N = ["803", "YS/0803/2026-27", "Z-1", "1", "11", "SF 004043", "4043", "YS070620262", "YS/0706/2026-27", "", None, "0803", "22", "122", "T008948", "2026-27", "A/2026/27", "3"]
    out += [(a, b, SR._s750_tail_match(a, b), SR._s753_same_no(a, b)) for a in N for b in N]
    return out
def may(cx): return [(s, d, SR.s738_scan_ok(cx, s, d, "amir")) for s in list(range(300, 620)) + ["x", None] for d in (False, True)]
bills = lambda q: [r[0] for r in sqlite3.connect(DB).execute(q)]
if os.environ.get("RM"): fn("rematch", lambda cx: PA._rematch(cx, "walk"))
if PART == "read": read("1 "); fn("pairs", pairs); fn("may", may); [SR.__dict__.get("s740_sync") and fn("sync", lambda cx: (SR.s740_sync(cx), SR.s738_sync(cx, SR.s738_fixes(cx)), SR.s749_ensure(cx)))]; dump("read")
if PART == "plain": read("p ", M[2:5], web=False)
if PART == "running": read("r ", M[2:])
if PART in ("ruleb", "release"):
    sql("UPDATE purchase_month SET status='open' WHERE month>='2026-11'")
    if PART == "ruleb": sql("UPDATE setting SET value='B' WHERE key='preturn.month_rule'"); read("b ", M[2:]); sql("UPDATE setting SET value='2026-12' WHERE key='preturn.month_rule_from'"); read("b12 ", M[3:5])
    else:
        for m in ("2026-11", "2026-12"):
            for s in ("SHIVAAZ FORMULATIONS", "L.K. DRUG HOUSE"): fn("release %s %s" % (m, s), lambda cx: SR.s1020_release(cx, "manoj", m, s))
        fn("sup of box", lambda cx: SR.s1020_dealers(cx, "2026-12")); x = [d["sup"] for d in json.loads(O["fn:sup of box"]) if isinstance(d, dict) and d.get("sup")] if O["fn:sup of box"][:1] == "[" else []
        for s in x[:2]: fn("release2 " + s, lambda cx: SR.s1020_release(cx, "manoj", "2026-12", s))
        read("a ", M[2:]); fn("undo release", lambda cx: SR.s1020_release(cx, "manoj", "2026-11", "SHIVAAZ FORMULATIONS", undo=True)); read("a2 ", M[3:5]); dump("release")
if PART == "doors":
    sql("UPDATE purchase_month SET status='open' WHERE month>='2026-11'"); fn("sync0", lambda cx: SR.s738_sync(cx, SR.s738_fixes(cx))); fn("rsync0", SR.s740_sync)
    ds = {m: [d["key"] for d in json.loads(O["fn:d"])] for m in ("2026-11", "2026-12") if fn("d", lambda cx: SR.s750_dealers(cx, m)) is None}
    for m, ks in ds.items():
        for i, k in enumerate(ks):
            kind = ("ask", "ask", "carry", "accept", "none", "scan", "rescan", "ask")[i % 8]; fn("answer %s %s %s" % (m, k, kind), lambda cx: SR.s750_answer_put(cx, "manoj", k, m, kind)); 
    fn("answer bad", lambda cx: [SR.s750_answer_put(cx, "manoj", *a) for a in (("X", "2026-12", "ask"), (ds["2026-12"][0], "junk", "ask"), (ds["2026-12"][0], "2026-12", "fly"), (ds["2026-12"][0], "2026-10", "ask"))])
    read("d ", M[3:5]); dump("answers")
    for a in bills("SELECT id FROM s750_answer WHERE undone_at IS NULL ORDER BY id")[::2]: fn("undo %d" % a, lambda cx: SR.s750_undo(cx, "manoj", a))
    fn("undo none", lambda cx: [SR.s750_undo(cx, "manoj", a) for a in (0, 99999, "x", None)] if 0 else [SR.s750_undo(cx, "manoj", a) for a in (0, 99999)]); dump("undone")
    for h in ("2027-01-02T07:00", "2027-01-02T11:35", "2027-01-02T10:45", "2027-01-05T11:00", "2027-01-08T12:00", "2027-01-08T22:30"): fn("tick " + h, lambda cx: SR.s756_queue(cx, dt.datetime.fromisoformat(h))); dump("tick " + h)
    sql("UPDATE supplier_msg SET status='sent', sent_at='2027-01-02T11:00:00' WHERE id%3=0", "UPDATE supplier_msg SET status='failed' WHERE id%5=0"); read("t ", ("2026-11", "2026-12"))
    fl = json.loads(O["fn:d fixes"]); sc = bills("SELECT asset_bill_id FROM purchase_scan_link ORDER BY bill_id DESC LIMIT 12"); pr = sqlite3.connect(DB).execute("SELECT asset_bill_id, bill_id FROM purchase_scan_link ORDER BY bill_id DESC LIMIT 12").fetchall()
    un = bills("SELECT id FROM purchase_bill WHERE month='2026-12' AND id NOT IN (SELECT bill_id FROM purchase_scan_link) ORDER BY (supplier LIKE 'YOGENDRA%') DESC, id")
    sl = [(x["scan"], x["id"]) for m in ("2026-12",) for x in json.loads(O["fn:d register 2026-12"])["rows"] if x["state"] in ("second_look", "unread_pair")]; pr = [p_ for s_ in zip(sl, pr) for p_ in s_] + pr
    for i, b in enumerate(un[:9]): fn("confirm %d" % i, lambda cx: SR.s749_confirm_put(cx, "manoj", b, ("confirm", "scan", "undo", "entry_ok")[i % 4])); fn("nopaper %d" % i, lambda cx: SR.accept_nopaper(cx, "manoj", b, i % 2))
    for i, (s, b) in enumerate(pr): fn("decide %d" % i, lambda cx: SR.s736_decide(cx, "manoj", dict(scan=s, bill=b, decision=("paper", "scan_misread", "accept", "undo")[i % 4]))); i < 4 and fn("unpair %d" % i, lambda cx: SR.s749_unpair(cx, "manoj", s, b)); i < 4 and fn("pick %d" % i, lambda cx: SR.s749_pick_options(cx, s)); i < 3 and fn("pair %d" % i, lambda cx: SR.s749_pair(cx, "manoj", s, un[i + 9] if len(un) > i + 9 else b))
    for i, b in enumerate(bills("SELECT id FROM purchase_bill WHERE month='2026-12' AND amount_p>90000 ORDER BY id LIMIT 6")): fn("ret %d" % i, lambda cx: SR.s740_answer_put(cx, "alisha", b, i % 2)); i > 3 and fn("unret %d" % i, lambda cx: SR.s740_undo_answer(cx, "manoj", b))
    fn("record", lambda cx: SR.s740_record(cx, "manoj", "KEDAR PHARMACEUTICAL", "TYCOB FORTE", 2)); fn("sync1", lambda cx: SR.s738_sync(cx, SR.s738_fixes(cx))); fn("rsync1", SR.s740_sync); dump("taps")
    # Amir corrects: Marg takes the paper's figure / number in a later export
    for f in fl:
        if f["kind"] in ("less", "more", "roundoff"): sql(("UPDATE purchase_bill SET amount_p=? WHERE id=?", (f["paper_p"], f["bill_id"])))
        if f["kind"] == "number": sql(("INSERT INTO purchase_bill (%s) SELECT %s FROM purchase_bill WHERE id=?" % ((", ".join(K), ", ".join("'%s'" % f["paper_no"] if q == "bill_no" else q for q in K))), (f["bill_id"],)) if (K := [r[1] for r in sqlite3.connect(DB).execute("PRAGMA table_info(purchase_bill)") if r[1] != "id"]) else "SELECT 1")
    sql("UPDATE purchase_export SET export_stamp='20270103-090000' WHERE id=(SELECT MAX(id) FROM purchase_export WHERE type LIKE '%BILL%')") if "id" in [r[1] for r in sqlite3.connect(DB).execute("PRAGMA table_info(purchase_export)")] else sql("UPDATE purchase_export SET export_stamp='20270103-090000' WHERE rowid=(SELECT MAX(rowid) FROM purchase_export WHERE type LIKE '%BILL%')")
    sql("UPDATE s738_fix SET first_seen='2026-12-01T00:00:00'"); O["kinds"] = str(sorted((k, sum(f["kind"] == k for f in fl)) for k in {f["kind"] for f in fl})); fn("sync2", lambda cx: SR.s738_sync(cx, SR.s738_fixes(cx), "2027-01-03T10:00:00")); read("e ", ("2026-12",)); dump("proved")
if PART == "fail":
    import month_asks, purchase_statement, wrong_paper
    boom = lambda *a, **k: 1 / 0
    for name, mod, at in (("returns", SR, "s740_model"), ("dealers", SR, "_s753_lines_month"), ("asks", month_asks, "card_html"), ("row8", month_asks, "row8_lines"), ("items", month_asks, "open_items"), ("step1", purchase_statement, "owner_card"), ("typos", SR, "s1122_typos"),
                          ("half", SR, "_s1092_half"), ("half2", SR, "_s1092_bill_hits"), ("misread", SR, "s1200_check"), ("status", SR, "_s1093_status"), ("paper", SR, "_s750_panel"), ("box", SR, "s1020_box"), ("rule", SR, "s1017_rule_b"), ("open", SR, "s750_open"), ("final", SR, "_s867_states"),
                          ("words", SR, "_s756_words"), ("overlay", SR, "_s740_overlay"), ("overlay2", SR, "_s749_overlay"), ("rel", SR, "s1020_released")):
        was = getattr(mod, at); setattr(mod, at, boom); read(name + " ", ("2026-12",)); setattr(mod, at, was)
    fn("may", may)
if PART == "live":
    read("1 "); fn("sync", lambda cx: (SR.s740_sync(cx), SR.s738_sync(cx, SR.s738_fixes(cx)))); fn("tick", SR.s756_queue); dump("live")
if PART in ("pages", "live"):
    for u in ("manoj", "shavez", "amir"):
        USER["u"] = u
        for p in ("/page/hub", "/page/pay", "/page/ledger"): call(u + p, P + p)
        for m in M[2:]:
            for p in ("/page/check?month=%s", "/page/scans?month=%s", "/page/pay/%s", "/page/month/%s", "/page/ledger?month=%s", "/page/pay/%s/pack"): call(u + p % m, P + p % m)
json.dump(dict(O=O, T=T), open(OUT, "w"), ensure_ascii=False)
print(len(O), "answers; raised", sum(isinstance(v, str) and v.startswith(("RAISED", '"RAISED')) for v in O.values()), "| 200s", sum(isinstance(v, str) and v.startswith("200") for v in O.values()), O.get("kinds", ""), "| slowest", sorted(((v, k) for k, v in T.items()), reverse=True)[:2])
