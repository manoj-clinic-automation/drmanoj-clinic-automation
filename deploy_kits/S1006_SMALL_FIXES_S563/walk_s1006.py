#!/usr/bin/env python3
"""walk_s1006.py -- S1006_SMALL_FIXES_S563's walk on MADE-UP data. Nothing real is read or written.
    python3 walk_s1006.py <dir holding the seven files flat, beside the rest of /root/finance's *.py>
The dir is copied to a temp folder and imported from there. The control: the same walk on the FROM files goes RED."""
import ast
import os
import shutil
import sqlite3
import sys
import tempfile

SRC = os.path.abspath(sys.argv[1])
T = tempfile.mkdtemp(prefix="w1006.")
CODE = os.path.join(T, "finance")
shutil.copytree(SRC, CODE, ignore=shutil.ignore_patterns("*.db", "__pycache__", "*.bak*"))
DB = os.path.join(T, "finance.db")
os.environ["SLIP_NOW"] = "2026-11-28T12:30:00"
os.environ["FINANCE_DB"] = DB
sys.path.insert(0, CODE)
P = F = 0
OUT = []


def chk(name, ok, why=""):
    global P, F
    if ok:
        P += 1
        OUT.append("PASS  " + name)
    else:
        F += 1
        OUT.append("FAIL  " + name + (("  -- " + str(why)[:300]) if why else ""))


def done():
    print("\n".join(OUT))
    print("WALK S1006: %d PASS, %d FAIL" % (P, F))
    shutil.rmtree(T, ignore_errors=True)
    sys.exit(0)


def _hook(_t, v, _tb):
    chk("W99 the walk ran to its end", False, repr(v))
    done()


sys.excepthook = _hook

from flask import Flask, g                                  # noqa: E402
import slip_log as SL                                       # noqa: E402
import slip_adjust as SA                                    # noqa: E402
import desk_money as DM                                     # noqa: E402

con0 = sqlite3.connect(DB)
con0.executescript("""
CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT);
CREATE TABLE clinic_day_line (business_date TEXT NOT NULL, section TEXT NOT NULL, sn INTEGER NOT NULL, patient TEXT NOT NULL DEFAULT '',
  clinic_id TEXT NOT NULL DEFAULT '', amount_p INTEGER NOT NULL DEFAULT 0, mode TEXT NOT NULL DEFAULT '', gateway_ref TEXT NOT NULL DEFAULT '',
  shift TEXT NOT NULL DEFAULT '', PRIMARY KEY (business_date, section, sn));
CREATE TABLE audit (id INTEGER PRIMARY KEY, tbl TEXT, row_id INTEGER, action TEXT, before TEXT, after TEXT, who TEXT);
""")
con0.commit()
con0.close()


def db():
    c = getattr(g, "_c", None)
    if c is None:
        c = sqlite3.connect(DB)
        c.row_factory = sqlite3.Row
        g._c = c
    return c


USER = {"u": "manoj"}
ROLES = {"shavez": ["maker", "checker"], "manoj": ["checker"]}


def require(*roles, unit="slips"):
    from flask import jsonify
    u = USER["u"]
    if not u or not set(ROLES.get(u, [])).intersection(roles):
        return None, (jsonify(ok=False, error="not_permitted"), 403)
    return {"user": u, "role": "staff", "roles": ROLES[u]}, None


def audit(con, table, row_id, action, before=None, after=None, who=""):
    con.execute("INSERT INTO audit (tbl, row_id, action, before, after, who) VALUES (?,?,?,?,?,?)", (table, row_id, action, before, after, who))


app = Flask("w1006")
app.secret_key = os.urandom(16)
SL.init(app, db, require, audit)
import owner_sheets as OS                                   # noqa: E402
OS.init(app, db, lambda *r, unit="clinic": ({"user": "manoj", "roles": ["checker"]}, None), audit)
import clinic_lists as CLS                                  # noqa: E402
CLS.init(app, db, require, audit)
DM.PUSHER = lambda *a: (1, "")
cl = app.test_client()
c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row
SL.ensure(c)
SA.ensure(c)
BASE = 7 * 10 ** 5


def slip(no, cidn, items, state="ok"):
    cur = c.execute("INSERT INTO slip (series, slip_no, day, clinic_id, state, logged_by, logged_at) VALUES ('xp',?,?,?,?,?,?)",
                    (no, "2026-11-28", str(BASE + 1111 * cidn), state, "shavez", "2026-11-28 10:00:00"))
    sid = cur.lastrowid
    for k, (kind, nm, p) in enumerate(items):
        c.execute("INSERT INTO slip_item (slip_id, kind, name, side, price_p, sort) VALUES (?,?,?,?,?,?)", (sid, kind, nm, "", p, k))
    c.commit()
    return sid


def item(sid):
    return c.execute("SELECT id FROM slip_item WHERE slip_id=? LIMIT 1", (sid,)).fetchone()[0]


# ---- the seven that waited for ever: a pending chhoot on a slip later made void
A = slip(1301, 1, [("proc", "Plaster", 200000)])
V = slip(1302, 2, [("proc", "Slab", 150000)])
SA.add_discount(c, "shavez", A, item(A), 80000, False, "other", "walk")     # above the limit: pending
SA.add_discount(c, "shavez", V, item(V), 70000, False, "other", "walk")
c.execute("UPDATE slip SET state='void' WHERE id=?", (V,))                 # voided the old way: its entry still pending
c.commit()
pend = SA.pending(c)
chk("W1 a pending chhoot on a void slip leaves the approval list", [r["slip_id"] for r in pend] == [A], [r["slip_id"] for r in pend])
chk("W2 the approval list's own lines (manoj) show one entry", SA.approve_html(c, {"user": "manoj"}, True).count("/finance/slips/decide/") == 1)
sm = SA.month_summary(c, "2026-11")
chk("W3 month_summary's pending: only the live slip's", (sm["pending"], sm["pending_p"]) == (1, 80000), (sm["pending"], sm["pending_p"]))
mt = cl.get("/finance/slips/discounts?m=2026-11").get_data(as_text=True)
chk("W4 the month page: Rs 800 pending, the void one named and not counted", "₹800 pending" in mt and "slip void — not counted" in mt,
    mt[mt.find('class="card"'):][:300])
chk("W5 the void slip's row is still listed (nothing hidden from him)", mt.count("<tr") >= 3)

# ---- the list's own Hatao (remove) now takes its waiting chhoot with it, as the desk's void does
H = slip(1303, 3, [("proc", "Dressing", 50000)])
SA.add_discount(c, "shavez", H, item(H), 30000, False, "other", "walk")   # pending (a dressing as a procedure: above Rs 500? no -- made pending below)
c.execute("UPDATE slip_adjust SET state='pending', checked_by='', check_note='' WHERE slip_id=?", (H,))
c.commit()
USER["u"] = "shavez"
rv = cl.post("/finance/slips/state/%d" % H, data={"act": "void", "why": "galat parchi"})
USER["u"] = "manoj"
st = c.execute("SELECT state FROM slip_adjust WHERE slip_id=? ORDER BY id DESC LIMIT 1", (H,)).fetchone()[0]
chk("W5b the list's Hatao: the slip void and its waiting chhoot taken back", rv.status_code in (302, 303) and st == "replaced",
    (rv.status_code, st))

# ---- money that left the drawer stays for him: a waiting cash refund and a waiting radd on void slips
M1 = slip(1304, 4, [("proc", "Plaster big", 300000)])
SA.add_discount(c, "shavez", M1, item(M1), 90000, False, "other", "walk", refund_cash=True)   # a cash part refund, waiting
M2 = slip(1305, 5, [("xray", "Knee AP", 40000)])
SA.add_cancel(c, "shavez", M2, str(BASE + 1111 * 5), "returned", tender="cash")             # a radd, money returned, waiting
c.execute("UPDATE slip_adjust SET state='pending' WHERE slip_id IN (?,?)", (M1, M2))
c.commit()
USER["u"] = "shavez"
cl.post("/finance/slips/state/%d" % M2, data={"act": "void", "why": "walk"})
USER["u"] = "manoj"
c.execute("UPDATE slip SET state='void' WHERE id=?", (M1,))
c.commit()
ids_now = {r["slip_id"] for r in SA.pending(c)}
chk("W5h a waiting cash refund and a waiting radd on void slips stay on his list", {M1, M2} <= ids_now, ids_now)
chk("W5i Hatao leaves a waiting radd as it was", c.execute("SELECT state FROM slip_adjust WHERE slip_id=? AND kind='cancel'", (M2,)).fetchone()[0] == "pending")

# ---- the data repair (run once by the installer): the old void slips' waiting entries closed, and undone exactly
import importlib.util                                       # noqa: E402
spec = importlib.util.spec_from_file_location("void_pending", os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "void_pending.py"))
VP = importlib.util.module_from_spec(spec)
spec.loader.exec_module(VP)
idf = os.path.join(T, "ids.txt")
n0 = VP.count(DB)
na = VP.apply(DB, idf)
chk("W5c the repair closes the old void slip's waiting entry (1) and writes its id", n0 == 1 and na == 1 and VP.count(DB) == 0
    and open(idf).read().strip() != "", (n0, na))
row = dict(c.execute("SELECT state, checked_by, check_note FROM slip_adjust WHERE slip_id=?", (V,)).fetchone())
chk("W5d ... marked replaced by 'auto', noted", row == {"state": "replaced", "checked_by": "auto", "check_note": "slip void (S1006)"}, row)
try:
    VP.apply(DB, idf)
    chk("W5e it never runs twice", False)
except SystemExit:
    chk("W5e it never runs twice", True)
os.replace(idf, idf + ".lost")                              # the ids file lost: the repair still never runs twice
try:
    VP.apply(DB, idf)
    chk("W5e2 ... even without its ids file (found by its note)", False)
except SystemExit:
    chk("W5e2 ... even without its ids file (found by its note)", True)
nu = VP.undo(DB, idf)
chk("W5f undo puts exactly that one back to pending (found by its note, no file needed)", nu == 1 and VP.count(DB) == 1 and VP.marked(DB) == 0)
chk("W5g ... and leaves the Hatao one as the app wrote it", c.execute("SELECT state FROM slip_adjust WHERE slip_id=? ORDER BY id DESC LIMIT 1", (H,)).fetchone()[0] == "replaced")

# ---- F-1775: the headings and the landings
with app.test_request_context("/finance/slips/xray?tab=prices&kind=xray"):
    g.xp_inner = True
    try:
        h = OS.page()
        h = h if isinstance(h, str) else h.get_data(as_text=True)
    except Exception as ex:                                 # noqa: BLE001
        h = "ERR %r" % ex
chk("W6 the prices sheet's heading: Procedures & prices", "<h1>Procedures &amp; prices</h1>" in h and "X-rays &amp; procedures" not in h, h[:200])
chk("W7 drawn inside the X-rays page, every form says where it came from",
    h.count("</form>") > 0 and h.count("</form>") == h.count("<input type='hidden' name='from' value='xp'></form>"), h.count("</form>"))
with app.test_request_context("/finance/clinic/sheets?kind=xray"):
    g.xp_inner = False
    h2 = OS.page()
    h2 = h2 if isinstance(h2, str) else h2.get_data(as_text=True)
chk("W8 on its own page the forms carry no marker", "name='from' value='xp'" not in h2)
r1 = cl.post("/finance/clinic/sheets/add", data={"kind": "xray", "name": "", "from": "xp"})
chk("W9 a save from the Prices tab (no JavaScript) lands back on the X-rays page", r1.status_code in (301, 302, 303)
    and r1.headers.get("Location", "").startswith("/finance/slips/xray?tab=prices&kind=xray"), (r1.status_code, r1.headers.get("Location")))
r2 = cl.post("/finance/clinic/sheets/add", data={"kind": "xray", "name": ""})
chk("W10 a save from the old sheets page still lands there", r2.headers.get("Location", "").startswith("/finance/clinic/sheets?kind=xray"),
    r2.headers.get("Location"))
chk("W11 the message rides along, encoded", "&m=" in (r1.headers.get("Location") or "") and " " not in (r1.headers.get("Location") or ""),
    r1.headers.get("Location"))
with app.test_request_context("/finance/slips/lists/proc"):
    try:
        hp = CLS.page("proc")
        hp = hp if isinstance(hp, str) else hp.get_data(as_text=True)
    except Exception as ex:                                 # noqa: BLE001
        hp = "ERR %r" % ex
with app.test_request_context("/finance/slips/lists/xray"):
    g.xp_inner = True
    try:
        hx = CLS.page("xray")
        hx = hx if isinstance(hx, str) else hx.get_data(as_text=True)
    except Exception as ex:                                 # noqa: BLE001
        hx = "ERR %r" % ex
chk("W12 the Procedures page's heading", "<title>Procedures</title>" in hp and "X-ray &amp; procedures</title>" not in hp
    and "X-ray & procedures</title>" not in hp, hp[:160])
chk("W13 the X-ray list's heading", "<title>X-ray list</title>" in hx, hx[:160])
src = open(os.path.join(CODE, "month_read.py"), encoding="utf-8").read()
tree = ast.parse(src)
fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "xray")
seg = ast.get_source_segment(src, fn)
chk("W14 the month page's 'the X-rays list' link goes to the X-rays list", 'lists_href=P["lists_x"]' in seg)
chk("W15 the month page's X-ray revenue head links the X-rays list", '("xray", "X-ray", t[1], P["lists_x"])' in src)
import month_read as MR                                     # noqa: E402
chk("W16 that address is the X-ray list (which opens on his X-rays page)", MR.P["lists_x"] == "/finance/slips/lists/xray")

# ---- F-1785: cert_land's vh_root, phone_check's patience
sys.path.insert(0, CODE)
import cert_land as CLD                                     # noqa: E402
lsws = os.path.join(T, "lsws")
os.makedirs(os.path.join(lsws, "conf"))
open(os.path.join(lsws, "conf", "httpd_config.conf"), "w").write(
    "serverName x\nvirtualhost other {\n  vhRoot /home/other/\n}\nVirtualHost followup.example {\n  VhRoot /srv/followup/\n}\n")
CLD.LSWS = lsws
chk("W17 cert_land reads 'VirtualHost' / 'VhRoot' written in capitals", CLD.vh_root("followup.example") == "/srv/followup", CLD.vh_root("followup.example"))
chk("W18 ... and the lower-case one as before", CLD.vh_root("other") == "/home/other")
chk("W19 ... and falls back for a site not there", CLD.vh_root("nosuch") == "/home/nosuch")
os.makedirs(os.path.join(lsws, "conf", "vhosts", "followup.example"))
open(os.path.join(lsws, "conf", "vhosts", "followup.example", "vhost.conf"), "w").write(
    "docRoot x\nVhSSL  {\n  KeyFile /k/key.pem\n  CertFile /k/cert.pem\n}\n")
kf, cf = CLD.vhost_files("followup.example")
chk("W19b cert_land reads 'VhSSL' / 'KeyFile' / 'CertFile' in capitals too", bool(kf) and bool(cf) and kf.endswith("key.pem") and cf.endswith("cert.pem"), (kf, cf))
pc = open(os.path.join(CODE, "phone_check.py"), encoding="utf-8").read()
ptree = ast.parse(pc)
rd = ast.get_source_segment(pc, next(n for n in ast.walk(ptree) if isinstance(n, ast.FunctionDef) and n.name == "run_doctor"))
chk("W20 phone_check waits 420 s for the clinic doctor", "timeout=420" in rd and "timeout=240" not in rd)
chk("W21 ... and says 7 minutes when it gives up", "did not finish in 7 minutes" in rd)
chk("W22 a second tick still stands aside while one runs (the lock kept)", "fcntl.LOCK_EX | fcntl.LOCK_NB" in pc)

# ---- F-1774: the nightly code bundle carries cert_doctor.py
cb = open(os.path.join(CODE, "code_bundle.py"), encoding="utf-8").read()
allow = next(n for n in ast.walk(ast.parse(cb)) if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "DEPLOY_ALLOW")
vals = [e.value for e in allow.value.elts]
chk("W23 code_bundle's DEPLOY_ALLOW names root/deploy/cert_doctor.py", "root/deploy/cert_doctor.py" in vals, vals)
chk("W24 ... and keeps every name it had", all(x in vals for x in ("root/deploy/clinic_doctor.py", "root/deploy/email_agent.py",
                                                                    "root/deploy/gen_live_pins.py", "root/deploy/verify_live_pins.py")))
done()
