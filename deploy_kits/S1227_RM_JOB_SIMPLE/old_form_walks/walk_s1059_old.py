#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1059_app.py -- S1059_RM_CORE on the REAL scan app: the app folder copied into a scratch folder with the given asset_register.py,
sorting_desk.py, clinic_papers.py and rm.py (TO -- or the live files for the control, where rm.py is absent), on a fresh database the app
makes itself. Made-up rows only (dated 2031, made-up names, made-up numbers built at run time). Nothing leaves the process; the scratch is
removed.

    python3 -B walk_s1059_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the files to test> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
KIT_FILES = ("asset_register.py", "sorting_desk.py", "clinic_papers.py", "rm.py")
PARTS = ("clinic_papers", "sorting_desk", "asset_machine", "stationery", "batteries", "xray_costs", "procroom")
GREEN_BOTH = ("A0", "K1", "K2", "K3", "M2", "M3", "M5", "S4")   # the app loads; Construction stays Construction; a consumable stays one; The month
#                                                          renders; and the three refusals to Shavez (no choice, Save refused, a Dr MK card refused)

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1059app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f) and f != "rm.py":
                shutil.copy(p, os.path.join(app, f))
        for f in KIT_FILES:
            p = os.path.join(FILES, f)
            if os.path.isfile(p):
                shutil.copy(p, os.path.join(app, f))
        SHARED = opt("--shared")
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        for d in ("uploads", "key"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        fin, spn = os.path.join(work, "finance.db"), os.path.join(work, "spine.db")
        for p_ in (fin, spn):
            sqlite3.connect(p_).close()
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_DB_FOR_SCANS=fin, SPINE_DB_FOR_SCANS=spn,
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        for l in r.stderr.splitlines():
            if "NOT mounted" in l or "S1059" in l:
                print("  stderr: " + l[:200])
        if r.returncode not in (0, 1) or os.environ.get("S1059_WALK_DEBUG"):
            print(r.stderr[-4000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

# ------------------------------------------------------------------------------------------------ inside the scratch process
APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]   # never the kit's own copies (F-1415)
sys.path.insert(0, APPD)
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:400]) if (d and not ok) else ""))


import asset_register as ar                                          # noqa: E402
from flask import url_for                                            # noqa: E402

mods = {m: sys.modules.get(m) for m in PARTS}
ck("A0 the real app loads with its seven parts mounted", lambda: all(mods.values()), lambda: [m for m, x in mods.items() if x is None])
RM = sys.modules.get("rm")
ck("A1 rm.py is mounted and its six tables exist", lambda: RM is not None and RM.MOUNTED and all(
    sqlite3.connect(os.environ["ASSETS_DB"]).execute("SELECT 1 FROM sqlite_master WHERE name=?", (t,)).fetchone() for t in RM.TABLES))
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for c, t in (("page_of", "INTEGER"), ("mixed", "INTEGER NOT NULL DEFAULT 0")):
    try:
        db.execute("ALTER TABLE bills ADD COLUMN %s %s" % (c, t))
    except sqlite3.OperationalError:
        pass
for u, r in (("walk_own_s1059", "owner"), ("walk_mgr_s1059", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, u.replace("_s1059", "").replace("walk_", "Walk "), r))
for k, v in (("desk.floor", "2031-01-01"), ("desk.on", "on")):
    db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, v))
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(u):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (u,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


own, mgr, rcp = client("walk_own_s1059"), client("walk_mgr_s1059"), ar.app.test_client()      # rcp: signed out (the app has no reception login)
with ar.app.test_request_context():
    U = {e: url_for(e) for e in ("s551_desk", "s551_api_save", "s551_month")}
    U["paper"] = url_for("s551_api_paper", bid=0)[:-1]
    if RM is not None:
        U.update({e: url_for(e) for e in ("s1059_rm", "s1059_people", "s1059_view", "s1059_job_new", "s1059_tap", "s1059_join")})
        U["job"] = url_for("s1059_job", jid=0)[:-1]
        U["person"] = url_for("s1059_person", pid=0)[:-1]
    else:
        U.update({"s1059_rm": "/rm", "s1059_people": "/rm/people", "s1059_view": "/rm/view", "s1059_job_new": "/rm/job/new",
                  "s1059_tap": "/rm/tap", "s1059_join": "/rm/join", "job": "/rm/job/", "person": "/rm/people/"})
N = [0]


def mk(vendor, total, dk="challan", lane="other_doc", status="captured", sub=None, stamp=None, date="2031-03-01"):
    N[0] += 1
    f = os.path.join(os.environ["ASSETS_UPLOADS"], "walk1059_%d.pdf" % N[0])
    open(f, "wb").write(b"%PDF-1.4 made-up walk paper\n")
    cur = db.execute("INSERT INTO bills(kind, vendor, bill_no, bill_date, total_amount, status, lane, subgroup, doc_kind, challan_state, created_at, stamp_no, source_stored) "
                     "VALUES('Other document',?,?,?,?,?,?,?,?,?,?,?,?)",
                     (vendor, "W%d" % N[0], date, total, status, lane, sub, dk, "awaiting" if dk == "challan" else None, "2031-03-02 06:%02d:00" % N[0],
                      stamp or "B-%04d" % (10590 + N[0]), "walk1059_%d.pdf" % N[0]))
    db.commit()
    return cur.lastrowid


def row(i):
    return db.execute("SELECT * FROM bills WHERE id=?", (i,)).fetchone()


def save(c, body):
    r = c.post(U["s551_api_save"], json=body)
    try:
        return r.status_code, r.get_json() or {}
    except Exception:                                                # noqa: BLE001
        return r.status_code, {}


def get(c, u):
    r = c.get(u)
    return r.status_code, r.get_data(as_text=True)


def groups_of(html):
    """The desk page's own 'Where does it go?' list (var C=...;), as the browser reads it."""
    import json as _j
    line = html.split("var C=", 1)[1].split("\n", 1)[0].rstrip().rstrip(";")
    return [d[0] for _t, items in _j.loads(line)["groups"] for d in items]


def q(sql, a=()):
    """A read of the R&M tables; [] when they do not exist (the control on the live files)."""
    try:
        return db.execute(sql, a).fetchall()
    except sqlite3.OperationalError:
        return []


def jid_of(bid):
    r = q("SELECT job_id FROM rm_job_paper WHERE bill_id=? AND voided_at=''", (bid,))
    return r[0][0] if r else None


def jrow(j):
    r = q("SELECT * FROM rm_job WHERE id=?", (j,))
    return dict(r[0]) if r else {}


# ---- F: the first entries (the installer's data step) on a made-up B-0368 -----------------------------------------------------------
F1 = mk("Agarwal Associates", 5593, stamp="B-0368", date="2031-02-28")
gen0 = db.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
if RM is not None:
    db.execute("UPDATE bills SET subgroup='construction' WHERE id=?", (F1,))
    db.commit()
    neg = RM.first_entries(dbp)
    neg_counts = (db.execute("SELECT COUNT(*) FROM assets").fetchone()[0], db.execute("SELECT COUNT(*) FROM rm_job").fetchone()[0])
    db.execute("UPDATE bills SET subgroup=NULL, lane='owner_expense' WHERE id=?", (F1,))
    db.commit()
    neg2 = RM.first_entries(dbp)
    neg2_counts = (db.execute("SELECT COUNT(*) FROM assets").fetchone()[0], db.execute("SELECT COUNT(*) FROM rm_job").fetchone()[0], row(F1)["lane"])
    db.execute("UPDATE bills SET lane='other_doc' WHERE id=?", (F1,))
    db.commit()
    first = RM.first_entries(dbp)
    again = RM.first_entries(dbp)
else:
    neg = first = again = "rm.py absent"
    neg_counts = None
    neg2, neg2_counts = "rm.py absent", None
ck("F1 first entries refused while B-0368 is placed by a person -- nothing written", lambda: neg.startswith("first entries NOT made") and neg_counts == (gen0, 0), lambda: (neg, neg_counts))
ck("F7 CONTROL: refused when B-0368 was put on another lane by a person (M3) -- nothing written, not moved", lambda: neg2.startswith("first entries NOT made")
   and neg2_counts == (gen0, 0, "owner_expense"), lambda: (neg2, neg2_counts))
ck("F2 first entries: RM-0001 from B-0368 through the desk's own Save", lambda: first.startswith("first entries made: RM-0001") and jid_of(F1) == 1, lambda: first)
ck("F3 B-0368: estimate slip, clinic lane, group rm, accepted; printed 5593 kept", lambda: (row(F1)["doc_kind"], row(F1)["lane"], row(F1)["subgroup"], row(F1)["status"],
   row(F1)["total_amount"]) == ("estimate", "clinic", "rm", "approved", 5593), lambda: tuple(row(F1)))
ck("F4 RM-0001: Genset service, machine, Generator room, Clinic, final 5200, unpaid, repeat 6", lambda: (lambda j: (j["title"], j["trade"], j["place"], j["for_whom"],
   j["final_amount"], j["paid_mode"], j["repeat_months"], db.execute("SELECT name FROM assets WHERE id=?", (j["asset_id"],)).fetchone()[0],
   db.execute("SELECT name FROM rm_person WHERE id=?", (j["person_id"],)).fetchone()[0]))(jrow(1)) ==
   ("Genset service", "machine", "Generator room", "clinic", 5200, "", 6, "Genset — Eicher 15 kVA", "Agarwal Associates"), lambda: jrow(1))
ck("F5 the contractor has NO contact number (he types them)", lambda: db.execute("SELECT COUNT(*) FROM rm_contact").fetchone()[0] == 0)
ck("F6 first entries a second time: already made, nothing new", lambda: again.startswith("first entries: already made") and
   db.execute("SELECT COUNT(*) FROM rm_job").fetchone()[0] == 1, lambda: again)

# ---- D: the desk -------------------------------------------------------------------------------------------------------------------
P1 = mk("Walk Fixers 1059", 4100)
s, d = get(own, U["s551_desk"])
ck("D1 the desk offers 'Repair & maintenance' to the owner, right after Construction work", lambda: s == 200 and
   groups_of(d).index("rm") == groups_of(d).index("construction") + 1, lambda: (s, groups_of(d) if s == 200 else ""))
s, pj = own.get(U["paper"] + str(P1)).status_code, own.get(U["paper"] + str(P1)).get_json() or {}
ck("D2 the paper's panel: trades, places, people, machines, the supplier not yet on the list", lambda: s == 200 and pj.get("rm") and
   pj["rm"]["vendor"] == "Walk Fixers 1059" and not pj["rm"]["vendor_known"] and len(pj["rm"]["trades"]) == 8, lambda: (s, list(pj)[:5]))
before = tuple(row(P1))
s, j = save(own, {"id": P1, "kind": "estimate", "dest": "rm", "rm": {"trade": "electrical", "place": "OPD", "fw": ""}})
ck("D3 CONTROL: no 'For whom' -> refused, the paper unchanged, no job", lambda: s == 400 and "for whom" in (j.get("error") or "").lower() and
   tuple(row(P1)) == before and jid_of(P1) is None, lambda: (s, j))
s, j = save(own, {"id": P1, "kind": "estimate", "dest": "rm", "rm": {"trade": "electrical", "place": "OPD", "addv": True, "fw": "clinic", "final": "3,900", "paid": ""}})
J1 = jid_of(P1)
ck("D4 Save with For whom = Clinic: job made, the card to open, paper clinic / rm / accepted", lambda: s == 200 and j.get("ok") and J1 and
   (j.get("open1059") or "").endswith("/rm/job/%d" % J1) and (row(P1)["lane"], row(P1)["subgroup"], row(P1)["status"]) == ("clinic", "rm", "approved"), lambda: (s, j, tuple(row(P1))))
ck("D5 the supplier added to the list by the tap, with its trade", lambda: db.execute("SELECT trades FROM rm_person WHERE name='Walk Fixers 1059'").fetchone()[0] == "electrical")
ck("D6 CONTROL: the final amount never overwrites the printed total (3900 on the job, 4100 on the paper)", lambda: jrow(J1)["final_amount"] == 3900 and row(P1)["total_amount"] == 4100)
s, h = get(own, U["job"] + str(J1))
ck("D7 the job card shows both: the final 3900 in its box, beside 'paper printed Rs 4,100'", lambda: s == 200 and 'name=final inputmode=decimal value="3900"' in h and "paper printed Rs 4,100" in h and "RM-%04d" % J1 in h, lambda: (s, re.findall(r"Rs [0-9,]+", h)[:12]))
P2 = mk("Walk Fixers 1059", 3900, dk="bill", date="2031-03-05")
s, j = save(own, {"id": P2, "kind": "bill", "dest": "rm", "rm": {"join": str(J1)}})
ck("D8 a bill joins its job: two papers, counted once (the bill's 3900, not 7999)", lambda: s == 200 and jid_of(P2) == J1 and RM.printed(db, J1) == 3900, lambda: (s, j))
P3 = mk("Walk Fixers 1059", 2500)
s, j = save(own, {"id": P3, "kind": "estimate", "dest": "rm", "rm": {"trade": "plumbing", "place": "Residence (Dr MK personal)", "fw": "mk"}})
J3 = jid_of(P3)
ck("D9 For whom = Dr MK personal: his expense lane, no group, its own job", lambda: s == 200 and J3 and (row(P3)["lane"], row(P3)["subgroup"]) == ("owner_expense", None) and
   jrow(J3)["for_whom"] == "mk", lambda: (s, j, tuple(row(P3))))
P4 = mk("Walk Lab Fixer", 1800)
s, j = save(own, {"id": P4, "kind": "bill", "dest": "rm", "rm": {"trade": "ac", "place": "Lab (NK Pathology)", "fw": "nk"}})
ck("D10 For whom = NK Pathology: the lab lane, its own job", lambda: s == 200 and jid_of(P4) and row(P4)["lane"] == "lab_purchase", lambda: (s, j, tuple(row(P4))))

R1 = mk("Walk Fixers 1059", 3900, dk="receipt", date="2031-03-06")
s, j = save(own, {"id": R1, "kind": "receipt", "dest": "rm", "receipt": {"pays": str(P2), "paid_on": "06-03-2031", "amount": "3900", "mode": "cash", "ref": ""}})
ck("R1 a receipt paying an R&M bill saves (M1): filed with RM's job as its receipt, no job of its own, never accepted; the job reads paid",
   lambda: s == 200 and jid_of(R1) == J1 and (row(R1)["lane"], row(R1)["subgroup"]) == ("clinic", "rm") and row(R1)["status"] != "approved"
   and db.execute("SELECT COUNT(*) FROM rm_job WHERE made_from=?", (R1,)).fetchone()[0] == 0
   and [v for v in RM.jobs(db, True) if v["j"]["id"] == J1][0]["paid"] and RM.printed(db, J1) == 3900, lambda: (s, j, tuple(row(R1))))

CN1 = mk("Walk Fixers 1059", 200, dk="credit_note", date="2031-03-07")
s, j = save(own, {"id": CN1, "kind": "credit_note", "dest": "rm", "cn": {"against": str(P2)}})
ck("C1 a credit note against an R&M bill saves: kept with its job as a credit note -- counted nowhere, pays nothing", lambda: s == 200 and jid_of(CN1) == J1
   and q("SELECT role FROM rm_job_paper WHERE bill_id=? AND voided_at=''", (CN1,))[0][0] == "credit_note" and RM.printed(db, J1) == 3900, lambda: (s, j))

# ---- K: the controls on the neighbours (green before and after) ----------------------------------------------------------------------
P5 = mk("Walk Builders 1059", 9000)
s, j = save(own, {"id": P5, "kind": "bill", "dest": "construction"})
ck("K1 CONTROL: a paper put on Construction stays Construction -- never in R&M", lambda: s == 200 and row(P5)["subgroup"] == "construction" and
   (RM is None or (jid_of(P5) is None and row(P5)["stamp_no"] not in get(own, U["s1059_rm"])[1])), lambda: (s, j, tuple(row(P5))))
P6 = mk("Walk Cotton 1059", 600)
s, j = save(own, {"id": P6, "kind": "bill", "dest": "procedure"})
ck("K2 CONTROL: a Procedure-room paper stays a consumable (no job)", lambda: s == 200 and row(P6)["subgroup"] == "procedure" and (RM is None or jid_of(P6) is None), lambda: (s, j))
s, h = get(own, U["s551_month"] + "?ym=2031-03")
ck("K3 The month renders", lambda: s == 200, lambda: s)
ck("K4 The month carries a 'Repair & maintenance' section with the clinic R&M papers", lambda: "Repair &amp; maintenance" in h or "Repair & maintenance" in h)
cp = sys.modules.get("clinic_papers")
ck("K5 clinic_papers keeps 'rm' apart from the consumables (APART_KEYS, SUB)", lambda: "rm" in cp.APART_KEYS and cp.SUB.get("rm") == "Repair & maintenance" and "rm" not in cp.CONSUMABLE)
lanes, groups = cp.supplier_history(db, cp._supplier_key("Walk Fixers 1059"), -1) if hasattr(cp, "supplier_history") else ({}, {})
ck("K6 an R&M supplier counts as its own group, so no later paper of theirs is auto-put in a consumable", lambda: groups.get("rm", 0) >= 1, lambda: (lanes, groups))

# ---- M: the manager (Shavez) and reception -----------------------------------------------------------------------------------------
s, _h = get(mgr, U["s1059_rm"])
ck("M1 rm.on OFF: Shavez is refused the section", lambda: s == 403, lambda: s)
s, d = get(mgr, U["s551_desk"])
pjm = mgr.get(U["paper"] + str(P6)).get_json() or {}
ck("M2 rm.on OFF: no R&M choice and no panel on Shavez's desk", lambda: s == 200 and "rm" not in groups_of(d) and not pjm.get("rm"), lambda: s)
P7 = mk("Walk Fixers 1059", 700)
s, j = save(mgr, {"id": P7, "kind": "estimate", "dest": "rm", "rm": {"fw": "clinic"}})
ck("M3 rm.on OFF: Shavez's Save to R&M refused, nothing changed", lambda: s == 400 and jid_of(P7) is None and row(P7)["subgroup"] is None, lambda: (s, j))
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('rm.on','on')")
db.commit()
s, h = get(mgr, U["s1059_rm"])
ck("M4 rm.on ON: Shavez sees the section -- and NOT the Dr MK personal job", lambda: s == 200 and ('/rm/job/%d"' % J1) in h and ('/rm/job/%d"' % J3) not in h and ("RM-%04d" % J3) not in h, lambda: s)
pj3 = (mgr.get(U["paper"] + str(P3)).get_json() or {}).get("rm") or {}
ck("S4 CONTROL: a Dr MK paper opened by Shavez names no job and pre-chooses no 'For whom'", lambda: not pj3 or pj3.get("on_job") == 0 and pj3.get("fw") == ""
   and not any(x[0] == J3 for x in pj3.get("jobs", [])), lambda: {k: pj3.get(k) for k in ("on_job", "fw")})
ck("M5 CONTROL: a Dr MK job's card is refused to Shavez", lambda: mgr.get(U["job"] + str(J3)).status_code == 404)
ck("M6 the owner sees the Dr MK job", lambda: ('/rm/job/%d"' % J3) in get(own, U["s1059_rm"])[1])
s, j = save(mgr, {"id": P7, "kind": "estimate", "dest": "rm", "rm": {"trade": "carpentry", "place": "OPD", "fw": "clinic", "final": "650"}})
J7 = jid_of(P7)
ck("M7 Shavez's final amount differing from the paper carries 'to confirm'", lambda: s == 200 and J7 and "final amount" in (jrow(J7)["confirm"] or ""), lambda: (s, j))
own.post(U["job"] + str(J7), data={"title": "Door fix", "trade": "carpentry", "place": "OPD", "what": "", "work_date": "01-03-2031", "person": "",
                                    "machine": "", "for_whom": "clinic", "final": "650", "paid": "cash", "paid_on": "", "repeat": "", "note": ""})
ck("M8 the owner's Save clears 'to confirm'; paid in cash today", lambda: (jrow(J7)["confirm"], jrow(J7)["paid_mode"]) == ("", "cash"), lambda: jrow(J7))
ck("M9 his view: the owner 200, Shavez refused", lambda: own.get(U["s1059_view"]).status_code == 200 and mgr.get(U["s1059_view"]).status_code == 403)
ck("M10 anyone not signed in as the owner or a manager never reaches the section (sent to sign in)", lambda: rcp.get(U["s1059_rm"]).status_code == 302)
with ar.app.test_request_context():
    from flask import g as _g
    _g.user = {"role": "manager", "display_name": "x", "username": "x"}
    bar_m = [x[0] for x in ar._s559_items(db.execute("SELECT * FROM users WHERE username='walk_mgr_s1059'").fetchone())]
    bar_o = [x[0] for x in ar._s559_items(db.execute("SELECT * FROM users WHERE username='walk_own_s1059'").fetchone())]
ck("M11 the bar's tile beside Batteries: the owner; Shavez while rm.on is ON", lambda: "s1059_rm" in bar_o and "s1059_rm" in bar_m and
   bar_o.index("s1059_rm") == bar_o.index("renewals") - 1, lambda: (bar_o, bar_m))

# ---- P: people, contacts, the tap ----------------------------------------------------------------------------------------------------
mob = "9" * 10                                                       # made-up, built at run time (no number in the kit -- F-185)
land = "0" + "5" * 3 + "2" * 6
pid = (q("SELECT id FROM rm_person WHERE name='Walk Fixers 1059'") or [[0]])[0][0]
own.post(U["person"] + str(pid), data={"name": "Walk Fixers 1059", "trades": ["electrical"], "does": "", "usual": "", "note": "",
                                        "c_id": [""], "c_name": ["Walk Owner"], "c_role": ["Owner"], "c_phone": [mob]})
own.post(U["person"] + str(pid), data={"name": "Walk Fixers 1059", "trades": ["electrical"], "does": "", "usual": "", "note": "",
                                        "c_id": [str(x[0]) for x in q("SELECT id FROM rm_contact WHERE person_id=? AND active=1", (pid,))] + [""],
                                        "c_name": ["Walk Owner", "Walk Desk"], "c_role": ["Owner", "Office"], "c_phone": [mob, land]})
cts = q("SELECT id, phone FROM rm_contact WHERE person_id=? AND active=1 ORDER BY sort", (pid,))
ck("P1 several contacts per person (a mobile and a landline)", lambda: [c[1] for c in cts] == [mob, land], lambda: [tuple(c) for c in cts])
r = mgr.post(U["s1059_tap"], data={"contact": cts[0][0], "job": J1, "msg": "due", "channel": "wa"}) if cts else None
ck("P2 WhatsApp: the tap recorded (Shavez, the job, 'due'), then wa.me with a ready message -- nothing sent by the server",
   lambda: r.status_code == 302 and r.headers["Location"].startswith("https://wa.me/91" + mob + "?text=") and
   db.execute("SELECT who, job_id, msg, channel FROM rm_msg ORDER BY id DESC LIMIT 1").fetchone()[1:] == (J1, "due", "wa"), lambda: r and (r.status_code, r.headers.get("Location", "")[:40]))
r = own.post(U["s1059_tap"], data={"contact": cts[1][0], "channel": "wa"}) if len(cts) > 1 else None
ck("P3 CONTROL: a landline has no WhatsApp (refused)", lambda: r.status_code == 400)
r = own.post(U["s1059_tap"], data={"contact": cts[1][0], "channel": "call"}) if len(cts) > 1 else None
ck("P4 a landline's Call: tel: as typed, recorded", lambda: r.status_code == 302 and r.headers["Location"] == "tel:" + land)
ck("P5 the people page lists the person with 2 contacts", lambda: own.get(U["s1059_people"]).status_code == 200 and "Walk Fixers 1059" in get(own, U["s1059_people"])[1])

# ---- U: recurring upkeep -------------------------------------------------------------------------------------------------------------
s, h = get(own, U["s1059_rm"])
ck("U1 RM-0001's upkeep: due 28-08-2031 (6 months after 28-02-2031) under Recurring upkeep", lambda: "28-08-2031" in h.split('id=rmupkeep')[1], lambda: s)
ck("U2 CONTROL: a job without repeat makes no upkeep line", lambda: RM is not None and all(u["j"]["id"] == 1 for u in RM.upkeep(db, True)))
r = own.post(U["s1059_job_new"] + "?old=1&again=1", data={"again": "1", "title": "Genset service", "trade": "machine", "place": "Generator room", "what": "",
                                                    "work_date": "01-09-2031", "person": str(jrow(1).get("person_id") or ""), "machine": str(jrow(1).get("asset_id") or ""),
                                                    "for_whom": "clinic", "final": "5400", "paid": "", "paid_on": "", "repeat": "6", "note": ""})
ups = RM.upkeep(db, True) if RM is not None else []
ck("U3 'Done again -- new job' moves the upkeep forward once: one line, due 01-03-2032", lambda: r.status_code == 302 and len(ups) == 1 and ups[0]["due"] == "2032-03-01",
   lambda: [(u["j"]["id"], u["due"]) for u in ups])

s, j = save(own, {"id": P1, "kind": "estimate", "dest": "construction"})
ck("R2 a paper put on Construction by a person leaves its job (voided link, never counted)", lambda: s == 200 and jid_of(P1) is None and
   all(b["id"] != P1 for _l, b in RM.papers_of(db, J1)), lambda: (s, j))
r = own.post(U["job"] + str(J1), data={"title": "Wiring", "trade": "electrical", "place": "OPD", "what": "", "work_date": "01-03-2031", "person": "",
                                        "machine": "", "for_whom": "nk", "final": "3900", "paid": "", "paid_on": "", "repeat": "", "note": ""})
ck("R3 For whom changed on the card (M2): its papers follow to the lab lane; the paper placed elsewhere is not moved; no 500",
   lambda: r.status_code == 302 and row(P2)["lane"] == "lab_purchase" and row(R1)["lane"] == "lab_purchase" and row(P1)["subgroup"] == "construction",
   lambda: (r.status_code, row(P2)["lane"], row(R1)["lane"], row(P1)["subgroup"]))
P8 = mk("Walk Fixers 1059", 111)
save(own, {"id": P8, "kind": "bill", "dest": "rm", "rm": {"trade": "misc", "fw": "clinic"}})
J8 = jid_of(P8)
r = own.post(U["job"] + "%s/void" % J8) if J8 else None
ck("R4 the owner voids a job made by mistake: kept, out of the lists; its paper waits under 'not yet a job'", lambda: r.status_code == 302 and
   jrow(J8)["voided_at"] and jid_of(P8) is None and row(P8)["stamp_no"] in get(own, U["s1059_rm"])[1].split("id=rmloose")[1].split("id=rmmonths")[0])
ck("R5 Shavez cannot void", lambda: mgr.post(U["job"] + "1/void").status_code == 403)
db.execute("UPDATE bills SET subgroup='procedure' WHERE id=?", (P7,))      # as the papers page's group tap would place it (no desk Save)
db.commit()
ck("R6 a paper moved off R&M on the papers page is not counted on its job and shows 'placed elsewhere'", lambda: RM.papers_of(db, J7) == [] and
   "placed elsewhere since by a person" in get(own, U["job"] + str(J7))[1])

# ---- V: pages render ---------------------------------------------------------------------------------------------------------------
ck("V1 every page renders for the owner (section, card, people, person, view, new job)", lambda: all(
    own.get(u).status_code == 200 for u in (U["s1059_rm"], U["job"] + "1", U["s1059_people"], U["person"] + str(pid), U["s1059_view"], U["s1059_job_new"])))
ck("V2 his view counts the FY's spend apart by whom", lambda: "Dr MK" in get(own, U["s1059_view"])[1])
ck("V3 the console line", lambda: RM.console_line(db).startswith("R&M: "), lambda: RM.console_line(db) if RM else "")

reds = [k for k, v in RES.items() if not v]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    bad_green = [k for k in must if RES[k]]
    bad_red = [k for k in GREEN_BOTH if not RES.get(k)]
    if bad_green or bad_red:
        print("CONTROL FAILED: green on the live files %s ; red that must stay green %s" % (bad_green, bad_red))
        sys.exit(1)
    print("CONTROL: %d went red as they must" % len(must))
    sys.exit(0)
print("WALK: %d green, %d red" % (len(RES) - len(reds), len(reds)))
sys.exit(1 if reds else 0)
