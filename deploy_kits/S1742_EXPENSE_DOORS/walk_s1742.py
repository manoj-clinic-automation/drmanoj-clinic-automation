#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1742.py -- S1742_EXPENSE_DOORS: the real scan app on a made-up root (nothing of the box's data is opened, nothing leaves the machine).
  --live DIR  the app as it is on the box     --files DIR  the kit's files laid over a copy of it (absent = the control)
Proves: the three doors answer the made-up month to the paisa; each rupee once; the owning pages' own totals agree; the owner only;
nothing written; every other page byte for byte as now; a missing module or a broken table answers ok:false, never a zero."""
import hashlib, json, os, re, shutil, sqlite3, subprocess, sys, tempfile


def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


LIVE, FILES, PROBE = opt("--live", "/root/assetapp"), opt("--files"), opt("--probe")
LIVE_SH = opt("--shared", os.path.join(os.path.dirname(os.path.abspath(LIVE)), "shared"))
KIT = ("asset_register.py", "expense_doors.py")
U = {"manoj": {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1},
     "shavez": {"id": 2, "username": "shavez", "display_name": "Shavez", "role": "manager", "active": 1},
     "shivani": {"id": 3, "username": "shivani", "display_name": "Shivani", "role": "reception", "active": 1}}
D1, D2, D3 = "/papers/api/lanes?ym=2026-11", "/procroom/api/fy?ym=2026-11", "/stationery/api/month?ym=2026-11"
PAGES = ("/", "/desk/month?ym=2026-11", "/papers", "/procroom", "/stationery", "/rm", "/rm/view?p=fy", "/xray", "/xray/api/fy", "/statements", "/intake", "/desk")


def build(files):
    w = tempfile.mkdtemp(prefix="walk_s1742_"); app = os.path.join(w, "app")
    for d in ("app", "app/static", "uploads", "key", "shared"):
        os.makedirs(os.path.join(w, d))
    for f in os.listdir(LIVE):
        q = os.path.join(LIVE, f)
        if os.path.isfile(q) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f) and f != "expense_doors.py":
            shutil.copy2(q, os.path.join(app, f))
    for f in KIT:
        if files and os.path.exists(os.path.join(files, f)):
            shutil.copy(os.path.join(files, f), os.path.join(app, f))
    for f in os.listdir(LIVE_SH):
        if re.fullmatch(r"[A-Za-z0-9_]+\.py", f):
            shutil.copy2(os.path.join(LIVE_SH, f), os.path.join(w, "shared", f))
    open(os.path.join(w, "key", "k"), "w").write("made-up\n")
    no = lambda n: os.path.join(w, "none", n)                          # noqa: E731
    os.environ.update(ASSETS_DB=os.path.join(w, "assets.db"), ASSETS_UPLOADS=os.path.join(w, "uploads"), SHARED_LIB_DIR=os.path.join(w, "shared"),
                      SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(w, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", SARVAM_API_KEY="",
                      CLINIC_PORTAL_DIR=no("p"), FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=no("s"), READER_WATCH_STATE=no("r"),
                      READER_WATCH_STUB=no("rl"), READER_WATCH_ALL_OFF=no("off"), FINANCE_DB_FOR_STOCK=no("f"), FINANCE_DB_FOR_SCANS=no("f2"),
                      SPINE_DB_FOR_SCANS=no("n3"), OTHERDOC_ALL_OFF=no("AO"), OTS_LIBRARY_DB=no("lib"), OTS_FINANCE_DB=no("f"), LAB_DB_FOR_STK=no("lab"))
    os.chdir(app)
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path = [app] + [x for x in sys.path if os.path.abspath(x or ".") != here]
    import urllib.request as ur
    def _no(*a, **k): raise OSError("walk: no network")
    ur.urlopen = _no
    import asset_register as A                                         # noqa: E402
    return A, w


def ins(con, t, **kv):
    """a row; the NOT NULL columns a table asks for and the walk does not care about are filled with '' / 0"""
    for r in con.execute("PRAGMA table_info(%s)" % t).fetchall():
        if r[3] and r[4] is None and not r[5] and r[1] not in kv:
            kv[r[1]] = 0 if ("INT" in r[2].upper() or "REAL" in r[2].upper()) else ""
    return con.execute("INSERT INTO %s(%s) VALUES(%s)" % (t, ",".join(kv), ",".join("?" * len(kv))), tuple(kv.values())).lastrowid


def seed(w):
    con = sqlite3.connect(os.path.join(w, "assets.db")); con.execute("PRAGMA foreign_keys=OFF")
    N = [0]; C = {}

    def bill(name, lane, sub, amt, day="2026-11-10", vendor="Made-up Traders", kind="Clinic", status="draft", **kv):
        N[0] += 1; ts = "2026-11-12 05:00:%02d" % (N[0] % 60)
        C[name] = (ins(con, "bills", lane=lane, subgroup=sub, total_amount=amt, bill_date=day, bill_month=day[:7], vendor=vendor, kind=kind, status=status, created_at=ts, stamp_no="W-%03d" % N[0], **kv), ts)
        return C[name][0]

    def pay(name, amt):
        x = ins(con, "paper_payment", paid_on="2026-11-20", amount=amt, mode="cash", at="2026-11-20 10:00:00")
        ins(con, "paper_payment_bill", payment_id=x, bill_id=C[name][0], bill_created_at=C[name][1], amount=amt)
    # the clinic lane
    bill("c_paid", "clinic", "others", 1000.0); pay("c_paid", 1000.0)
    bill("c_part", "clinic", "others", 500.5); pay("c_part", 200.25)
    bill("c_blank", "clinic", "others", None)
    bill("c_dup", "clinic", "others", 1000.0, dup_of=C["c_paid"][0]); bill("c_rej", "clinic", "others", 77.0, status="rejected")
    bill("c_oct", "clinic", "others", 333.0, day="2026-10-05"); bill("c_ch", "clinic", "others", 444.0, doc_kind="challan", challan_state="awaiting")
    bill("c_final", "clinic", "others", 60.0, doc_kind="challan", challan_state="final")
    bill("c_cn", "clinic", "", 100.0, doc_kind="credit_note"); ins(con, "credit_note", cn_bill_id=C["c_cn"][0], cn_created_at=C["c_cn"][1], against_bill_id=C["c_paid"][0], against_created_at=C["c_paid"][1], amount=100.0)
    bill("c_equip", "clinic", "others", 9000.0); loc = con.execute("SELECT id FROM locations LIMIT 1").fetchone()[0]
    ins(con, "assets", name="Made-up fridge", location_id=loc, category="Appliance", kind="Asset", bill_id=C["c_equip"][0], created_at="2026-11-12 06:00:00")
    bill("c_reag", "lab_purchase", "", 150.0, kind="Lab", status="captured")
    ins(con, "assets", name="Made-up reagent", location_id=loc, category="Other", kind="Consumable", bill_id=C["c_reag"][0], created_at="2026-11-12 06:00:01")
    bill("c_xray", "clinic", "others", 700.0); ins(con, "xray_mark", kind="paper", ref_id=C["c_xray"][0], ref_created_at=C["c_xray"][1])
    bill("film", "clinic", "xray_small", 5929.0); bill("proc", "clinic", "procedure", 800.0); bill("build", "clinic", "construction", 2260.0)
    bill("buildmk", "owner_expense", "construction", 40.0, kind="Expense", status="captured"); bill("impl", "clinic", "implant_stock", 4000.0)
    bill("sort", "clinic", "", 55.0); bill("mine", "clinic", "personal", 66.0)
    # stationery: a listed supplier and one that is not
    ins(con, "settings", key="stationery.suppliers", value="?")
    bill("s_other", "clinic", "stationery", 210.0, vendor="Kagaz Corner"); bill("s_list", "clinic", "stationery", 320.0, vendor="Walk Paper House")
    bill("s_bill", "clinic", "stationery", 1234.5, vendor="Walk Paper House"); bill("s_nk", "lab_purchase", "", 450.0, vendor="Walk Paper House", kind="Lab", status="captured")
    # R&M
    def job(fw, final, paid="", day="2026-11-15", papers=()):
        j = ins(con, "rm_job", title="Walk job", for_whom=fw, final_amount=final, paid_mode=paid, work_date=day, made_at=day + " 10:00:00")
        for b in papers:
            ins(con, "rm_job_paper", job_id=j, bill_id=C[b][0], bill_created_at=C[b][1], role="bill")
    bill("r1", "clinic", "rm", 5593.0); job("clinic", 5200.0, "cash", papers=("r1",)); job("clinic", 300.0); job("sanj", 250.0, "cash"); job("mk", 90.0); job("clinic", 999.0, day="2026-10-20")
    bill("r_nk", "lab_purchase", "", 610.0, kind="Lab", status="captured"); job("nk", None, "bank", papers=("r_nk",))
    bill("r_loose", "clinic", "rm", 120.0)
    # the lab lane, the personal lane, the pharmacy
    bill("lab1", "lab_purchase", "", 2000.0, kind="Lab", status="captured"); pay("lab1", 2000.0)
    bill("lab2", "lab_purchase", "", 1500.0, kind="Lab", status="captured"); bill("labch", "lab_purchase", "", 70.0, kind="Lab", status="captured", doc_kind="challan")
    bill("mk1", "owner_expense", "", 10350.0, kind="Expense", status="captured"); pay("mk1", 10350.0); bill("bh1", "owner_expense", "", 410.0, kind="Expense", status="captured", pe_who="bhawna")
    bill("px", "pharmacy", "", 888.0, kind="Pharmacy expense", status="captured"); bill("med", "pharmacy", "", 5555.0, kind="Pharmacy", status="captured")
    aid = con.execute("SELECT id FROM assets LIMIT 1").fetchone()[0]; ins(con, "rm_fuel", asset_id=aid, day="2026-11-03", litres=10.0, rupees=900.0)
    # statements: Oct's paid in Nov (clinic, bill read; NK, its total not read -> its lines); Nov's joined and waiting
    bill("s_nk2", "lab_purchase", "", None, vendor="Walk Paper House", kind="Lab", status="captured")
    s1 = ins(con, "stationery_stmt", supplier="KEY", ym="2026-10", made_at="2026-11-01 09:00:00", bill_id=C["s_bill"][0], billed_at="2026-11-05 09:00:00", paid_at="2026-11-06 09:00:00",
             nk_bill_id=C["s_nk2"][0], nk_billed_at="2026-11-05 09:00:00", nk_paid_at="2026-11-07 09:00:00")
    s2 = ins(con, "stationery_stmt", supplier="KEY", ym="2026-11", made_at="2026-11-29 09:00:00", bill_id=C["s_list"][0], billed_at="2026-11-29 09:00:00")
    for sid, bn, side, q, r in ((s1, "s_bill", "clinic", 5, 200.0), (s1, "s_nk", "nk", 3, 100.5), (s2, "s_list", "clinic", 2, 160.0)):
        ins(con, "stationery_line", bill_id=C[bn][0], bill_created_at=C[bn][1], line_no=1, name="Register", qty=q, unit="pc", rate=r, day="2026-11-10", ts=1.0, side=side, stmt_id=sid)
    # the procedure room: 2 lines with a rate, one read, one without, one for the OT, one voided, one October slip
    for q, r, rr, pl, vo in ((2, 150.0, None, "proc", ""), (4, None, 62.5, "proc", ""), (1, None, None, "proc", ""), (9, 100.0, None, "ot", ""), (9, 100.0, None, "proc", "2026-11-20")):
        ins(con, "proc_line", bill_id=C["proc"][0], bill_created_at=C["proc"][1], line_no=1, name="Plaster", qty=q, rate=r, rate_read=rr, place=pl, day="2026-11-10", ts=1.0, voided_at=vo)
    sl = ins(con, "proc_slip", day="2026-10-09", supplier="Walk Surgicals"); ins(con, "proc_line", slip_id=sl, line_no=1, name="Roll", qty=3, rate=33.35, day="2026-10-09", ts=1.0)
    con.commit(); con.close()


def fix_keys(A, w):
    st = sys.modules["stationery"]; k = st._skey("Walk Paper House"); con = sqlite3.connect(os.path.join(w, "assets.db"))
    con.execute("UPDATE settings SET value=? WHERE key='stationery.suppliers'", (k,)); con.execute("UPDATE stationery_stmt SET supplier=?", (k,))
    con.execute("DELETE FROM settings WHERE key=?", (st.SUPPLIERS_KEY,)); con.execute("INSERT INTO settings(key,value) VALUES(?,?)", (st.SUPPLIERS_KEY, k)); con.commit(); con.close()


def dump(w):
    con = sqlite3.connect(os.path.join(w, "assets.db")); h = hashlib.md5("\n".join(con.iterdump()).encode()).hexdigest(); con.close(); return h


if PROBE:
    import time as _t, datetime as _d
    _FIX = 1798617000.0; _LT, _GM = _t.localtime, _t.gmtime; _t.time = lambda: _FIX
    _t.localtime = lambda s=None: _LT(_FIX if s is None else s); _t.gmtime = lambda s=None: _GM(_FIX if s is None else s)
    A, w = build(FILES); seed(w); fix_keys(A, w)
    A._now_ist = lambda: "2026-12-30 16:40:00"
    WHO = {"u": U["manoj"]}; A.current_user = lambda: WHO["u"]; c = A.app.test_client(); out = {"pages": {}, "gate": {}}
    for u in PAGES:
        r = c.get(u); out["pages"][u] = [r.status_code, r.get_data(as_text=True)]
    h0 = dump(w)
    for k, u in (("lanes", D1), ("proc", D2), ("stat", D3), ("oct", D1.replace("-11", "-10")), ("stat_oct", D3.replace("-11", "-10")), ("bad", D1.replace("2026-11", "2026-13")), ("ahead", D1.replace("2026-11", "2027-01"))):
        r = c.get(u); out[k] = [r.status_code, r.get_json(silent=True), r.headers.get("Cache-Control")]
    out["same"] = dump(w) == h0
    out["post"] = c.post(D1).status_code
    for who in ("shavez", "shivani", ""):
        WHO["u"] = U.get(who); out["gate"][who] = [c.get(u).status_code for u in (D1, D2, D3)]
    WHO["u"] = U["manoj"]
    try:                                                               # the owning pages' own figures
        sd, rm, pr, st = (sys.modules[m] for m in ("sorting_desk", "rm", "procroom", "stationery"))
        with A.app.test_request_context("/"):
            A.g.user = U["manoj"]; db = A.get_db()
            out["month_total"] = sd.month_total(db, "2026-11"); out["rmbills"] = sd._s566_total(sum(map(list, sd._s566_paid_rows(db, "rm", ("rm",), "2026-11")), []))
            out["rm_nov"] = sum(v["spend"] for v in rm.jobs(db, True) if v["month"] == "2026-11")
            out["ro"] = "no door"
            ED = sys.modules.get("expense_doors")
            if ED is not None:
                x = ED.open_ro()
                try: x.execute("INSERT INTO settings(key,value) VALUES('walk','x')"); out["ro"] = "WROTE"
                except sqlite3.OperationalError as ex: out["ro"] = str(ex)
                x.close()
    except Exception as ex:                                            # noqa: BLE001
        out["err"] = repr(ex)
    keep = sys.modules.pop("rm"); r = c.get(D1); out["nomod"] = [r.status_code, r.get_json(silent=True)]; sys.modules["rm"] = keep
    con = sqlite3.connect(os.path.join(w, "assets.db")); con.execute("ALTER TABLE credit_note RENAME TO credit_note_x"); con.commit(); con.close()
    r = c.get(D1); out["broken"] = [r.status_code, r.get_json(silent=True)]
    json.dump(out, open(PROBE, "w")); shutil.rmtree(w, ignore_errors=True); os._exit(0)

R = []


def ok(cond, name, extra=""):
    R.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)[:700]) if extra and not cond else ""))


def run(files):
    q = tempfile.mktemp(prefix="s1742_"); a = [sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--live", LIVE, "--shared", LIVE_SH, "--probe", q] + (["--files", files] if files else [])
    r = subprocess.run(a, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    try:
        d = json.load(open(q)); os.remove(q)
        if "-v" in sys.argv: print(r.stdout.decode(errors="replace")[-1500:])
        return d
    except Exception:                                                  # noqa: BLE001
        print(r.stdout.decode(errors="replace")[-1500:]); return {}


old, new = run(None), run(FILES)
J = lambda k: (new.get(k) or [0, None])[1] or {}                        # noqa: E731
T = lambda rows: {(x["lane"], x["unit"]): (x["paid_p"], x["unpaid_p"], x["n"], x["no_amount"]) for x in rows or []}   # noqa: E731
WANT = {("consumables", "clinic"): (110025 - 10000, 30025 + 6000 + 0, 5, 1), ("stationery", "clinic"): (0, 21000, 1, 0),
        ("repair_maintenance", "clinic"): (520000, 30000 + 12000, 3, 0), ("repair_maintenance", "sanjeevni"): (25000, 0, 1, 0), ("repair_maintenance", "mk"): (0, 9000, 1, 0),
        ("repair_maintenance", "lab"): (61000, 0, 1, 0), ("pathology", "lab"): (200000, 150000 + 15000, 3, 0), ("mk_expense", "mk"): (1035000, 0, 1, 0), ("mk_expense", "bhawna"): (0, 41000, 1, 0)}
WANT[("consumables", "clinic")] = (100000 + 20025 - 10000, 30025 + 6000, 5, 1)
APART = {("equipment_new", "clinic"): (0, 900000, 1, 0), ("xray", "clinic"): (0, 592900 + 70000, 2, 0), ("procedure_room", "clinic"): (0, 80000, 1, 0), ("construction", "clinic"): (0, 226000 + 4000, 2, 0),
         ("implant_stock", "clinic"): (0, 400000, 1, 0), ("to_sort", "clinic"): (0, 5500, 1, 0), ("personal", "clinic"): (0, 6600, 1, 0), ("stationery_statement", "clinic"): (0, 32000 + 123450, 2, 0),
         ("stationery_statement", "lab"): (0, 45000, 2, 1), ("pharmacy_expense", "sanjeevni"): (0, 88800, 1, 0), ("diesel", "clinic"): (90000, 0, 1, 0)}
gl, ga = T(J("lanes").get("lanes")), T(J("lanes").get("apart"))
ok(gl == WANT, "the lanes of the made-up month, to the paisa, paid and unpaid apart", {k: (gl.get(k), WANT.get(k)) for k in set(gl) | set(WANT) if gl.get(k) != WANT.get(k)})
ok(ga == APART and all(x.get("why") for x in J("lanes")["apart"]), "what another door counts, and what is no month's expense, stands apart with its reason", {k: (ga.get(k), APART.get(k)) for k in set(ga) | set(APART) if ga.get(k) != APART.get(k)})
s = lambda d, ks: sum(d[k][0] + d[k][1] for k in ks if k in d)          # noqa: E731
C4 = [("consumables", "clinic"), ("stationery", "clinic")]; A4 = [("equipment_new", "clinic"), ("xray", "clinic"), ("procedure_room", "clinic"), ("construction", "clinic"), ("implant_stock", "clinic"), ("stationery_statement", "clinic")]
ok(gl and s(gl, C4) + s(ga, A4) + int(new.get("rmbills", 0) * 100) == round(new.get("month_total", -1) * 100), "The month's own grand total agrees: its sections = these lanes + these apart", (s(gl, C4) + s(ga, A4), new.get("rmbills"), new.get("month_total"), new.get("err")))
ok(gl and s(gl, [k for k in gl if k[0] == "repair_maintenance"]) - 12000 == round(new.get("rm_nov", -1) * 100), "R&M = his R&M view's month (jobs) + the one paper with no job")
ok(T((J("oct")).get("lanes")) == {("consumables", "clinic"): (0, 33300, 1, 0), ("repair_maintenance", "clinic"): (0, 99900, 1, 0)}, "another month answers its own papers only", J("oct"))
P = {r["ym"]: r for r in J("proc").get("rows", [])}
ok(sorted(P) == ["2026-%02d" % m for m in range(4, 13)] and P["2026-11"] == {"ym": "2026-11", "bought_p": 55000, "slips": 1, "no_rate": 1} and P["2026-10"]["bought_p"] == 10005 and P["2026-12"]["bought_p"] == 0, "the procedure room's 'Bought', April to this month", P)
S = J("stat").get("rows", [])
ok([(r["unit"], r["paid_p"], r["statement"], r["basis"], r["paid_on"]) for r in S] == [("clinic", 123450, "2026-10", "bill", "2026-11-06"), ("lab", 30150, "2026-10", "lines", "2026-11-07")] and all(r["supplier"] == "Walk Paper House" for r in S), "the statements paid in the month, clinic and lab, in the month of the payment", J("stat"))
ok([(r["unit"], r["due_p"], r["statement"]) for r in J("stat").get("waiting", [])] == [("clinic", 32000, "2026-11")] and J("stat_oct").get("rows") == [], "a statement not paid yet waits; October has none paid", J("stat"))
ok([(new.get(k) or [0])[0] for k in ("lanes", "proc", "stat")] == [200] * 3 and all((new.get(k) or [0, 0, ""])[2] == "no-store" for k in ("lanes", "proc", "stat")), "the three addresses answer, never kept by a browser")
ok(new.get("gate") == {"shavez": [403] * 3, "shivani": [403] * 3, "": [302] * 3} and new.get("post") == 405, "the owner only; nothing can be sent to them", (new.get("gate"), new.get("post")))
ok(new.get("lanes") and new.get("same") is True and "readonly" in str(new.get("ro")), "not a byte of the database changed; the doors' own connection refuses a write", (new.get("same"), new.get("ro")))
ok([(new.get(k) or [0])[0] for k in ("bad", "ahead", "nomod", "broken")] == [400, 400, 503, 500] and not any(J(k).get("ok", True) for k in ("bad", "ahead", "nomod", "broken")), "a bad month, a missing part or a broken table says ok:false, never a zero", [new.get(k) for k in ("bad", "ahead", "nomod", "broken")])
op, np = old.get("pages", {}), new.get("pages", {})
same = [u for u in PAGES if op.get(u) and op.get(u) == np.get(u)]
if FILES: ok(len(same) == len(PAGES) and all(op[u][0] in (200, 302) for u in PAGES), "every other page as now: %d pages byte for byte" % len(same), [(u, (op.get(u) or [0])[0], (np.get(u) or [0])[0]) for u in PAGES if u not in same or op[u][0] not in (200, 302)])
print("FAILS %d of %d" % (R.count(False), len(R)))
