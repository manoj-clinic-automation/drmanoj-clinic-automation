#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1296_app.py -- S1296_NN_ENAGARSEWA_RECEIPT (S1287's whole walk + the e-NagarSewa receipt) on the REAL scan app: the live app folder copied into a scratch folder with the given
licences.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up logins, made-up licences (dated
2099) and a made-up file only; no patient, no row of his. Nothing leaves the process; the scratch is removed.
    python3 -B walk_s1285_app.py --live <the app folder> --shared <the shared folder> --files <folder holding licences.py> [--expect-red]
"""
import os, re, shutil, subprocess, sys, tempfile, uuid

ARGS = sys.argv[1:]
ONE = ("licences.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
STUB = """import json, os
def queue(kind, vendor, to, text, caller, db_path=None, now=None):
    if not to:
        return {"ok": False, "error": "no_number"}
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rpq_sent.jsonl")
    n = sum(1 for _ in open(p)) + 1 if os.path.exists(p) else 1
    open(p, "a").write(json.dumps({"kind": kind, "vendor": vendor, "to": to, "text": text, "caller": caller}) + "\\n")
    return {"ok": True, "id": n, "status": "queued"}
"""
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("L0",)                                            # the app loads; the list still opens as before

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1296app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in ONE:
            shutil.copy(os.path.join(FILES, f), os.path.join(app, f))
        SHARED = opt("--shared")
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        open(os.path.join(work, "rpq_stub.py"), "w").write(STUB)
        for d in ("uploads", "key", "fin"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"), RECEPTION_PHONE_QUEUE=os.path.join(work, "rpq_stub.py"),
                   FINANCE_RENEWALS_TOKEN=uuid.uuid4().hex, FINANCE_DB_FOR_STOCK=os.path.join(work, "fin", "finance.db"),
                   FINANCE_DB_FOR_SCANS=os.path.join(work, "fin", "finance.db"), SPINE_DB_FOR_SCANS=os.path.join(work, "fin", "none2.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1285_WALK_DEBUG"):
            print(r.stderr[-3000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import io, sqlite3                                                   # noqa: E402
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:300]) if (d and not ok) else ""))


F = sqlite3.connect(os.environ["FINANCE_DB_FOR_SCANS"])
F.executescript("CREATE TABLE purchase_scan_link(id INTEGER PRIMARY KEY, asset_bill_id INTEGER, bill_id INTEGER);")
F.commit()
F.close()
import asset_register as ar                                          # noqa: E402
LI = sys.modules.get("licences")
RN = sys.modules.get("renewals_one")
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=20)
db.row_factory = sqlite3.Row

import datetime, io                                                 # noqa: E402
for u, n, r in (("walk_own_s1285", "Walk owner", "owner"), ("walk_mgr_s1285", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('lic.on', 'on')")
NN = RN.add_item(db, "Nagar Nigam municipal taxes", "Civic", "2099-06-30", remind_days=60, every_months=12, source="licences", who="walk")
OT = RN.add_item(db, "Walk other licence", "Clinic", "2099-04-01", remind_days=45, every_months=12, source="licences", who="walk")
db.commit()


def mk(seed, tail):                                                  # made-up numbers, built here (F-185)
    return ("%02d" % seed) + "".join(str((seed * 7 + k * 3) % 10) for k in range(14)) + tail


PA, PB = mk(1, "Q"), mk(2, "W")
RA, RB, RC, RD = (mk(s, "")[:15] for s in (3, 4, 5, 6))


def receipt_text(prop, rno, per, tax, reb, paid, day):
    y1, y2 = per.split("-")
    return ("%s, 6:00:17 pm\nरसीद सं० %s लेनदेन आई०डी० BNNTX%sZ\nपुस्तक सं० AUTO-GENERATED वार्ड/मोहल्ला 12/WALK NAGAR\n"
            "%s Walk Lane, Bareilly, Pin-\ncode-%s\n%s-%s संपत्ति कर %s\n"
            "भुगतान का प्रकार: UPI अग्रिम राशि: 0.00/- छूट राशि (6.0%%): %s/- कुल प्राप्त: %s/-\nभुगतान तिथि %s बरेली नगर निगम\n"
            % (day, rno, mk(9, "")[:14], prop, "0" * 6, y1, y2, tax, reb, paid, day))


TEXT = {"t": ""}
LI.pdf_text = lambda path: TEXT["t"]                                 # the real reader is pypdf on the box; here the text is made up


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
    return c


O, M = client("walk_own_s1285"), client("walk_mgr_s1285")


def page(c, path):
    r = c.get(path)
    return r.status_code, r.get_data(as_text=True)


def n(q, a=()):
    try:
        return db.execute(q, a).fetchone()[0]
    except sqlite3.Error:
        return -1


def up(c, item, name="r.pdf", data=b"%PDF-1.4 walk"):
    return c.post("/licences/%d/nn/read" % item, data={"file": (io.BytesIO(data), name)}, content_type="multipart/form-data")


def fields(h):
    return dict(re.findall(r'name="(\w+)" value="([^"]*)"', h))


def save(c, item, f):
    return c.post("/licences/%d/nn/save" % item, data=f)


s0, h0 = page(O, "/licences")
ck("L0 the licences list opens as before", lambda: s0 == 200 and "id=s1265up" in h0)
sn, hn = page(O, "/licences/%d" % NN)
so, ho = page(O, "/licences/%d" % OT)
sm, hm = page(M, "/licences/%d" % NN)
ck("P1 the Nagar Nigam page: 'Your properties', the year due 2099–2100 (by 30-06-2099), the portal button, + Add a receipt",
   lambda: sn == 200 and "id=s1285" in hn and "this year due: 2099–2100 (by 30-06-2099)" in hn and "ptms-citizen.nagarnigambareilly.com" in hn
   and "/nn/read" in hn and hn.find("id=s1285") < hn.find("id=s1229set"))
ck("P2 another licence has no properties box; Shavez sees the box without the add form", lambda: "id=s1285" not in ho and "id=s1285" in hm and "/nn/read" not in hm)
TEXT["t"] = receipt_text(PA, RA, "2098-2099", "1000.00", "60.00", "940.00", "10/12/2098")
r1 = up(O, NN)
h1 = r1.get_data(as_text=True)
f1 = fields(h1)
ck("R1 a receipt read: shown before saving, every figure as printed (property, ward, year, receipt, tax, rebate, paid, date, UPI); nothing saved yet",
   lambda: r1.status_code == 200 and "What the receipt says" in h1 and f1.get("prop_no") == PA and f1.get("ward") == "12/WALK NAGAR"
   and f1.get("period") == "2098-2099" and f1.get("receipt_no") == RA and f1.get("demand") == "1000.00" and f1.get("rebate") == "60.00"
   and f1.get("paid") == "940.00" and f1.get("paid_on") == "10-12-2098" and f1.get("mode") == "UPI" and f1.get("address") == "Walk Lane, Bareilly"
   and n("SELECT COUNT(*) FROM lic_prop_rcpt") == 0, lambda: f1)
w1 = save(O, NN, f1)
sa, ha = page(O, "/licences/%d" % NN)
ck("S1 Save keeps it: the property made, its 2098–99 receipt listed with View receipt; this year (2099–2100) not paid yet; not renewed",
   lambda: w1.status_code == 302 and n("SELECT COUNT(*) FROM lic_prop") == 1 and n("SELECT COUNT(*) FROM lic_prop_rcpt WHERE file<>''") == 1
   and "2098–99 · tax ₹1,000.00 · rebate ₹60.00 · paid ₹940.00 on 10-12-2098 (UPI)" in ha and "View receipt" in ha
   and "2099–2100 not paid yet" in ha and n("SELECT closed FROM renewal_item WHERE id=?", (NN,)) == 0, lambda: (n("SELECT COUNT(*) FROM lic_prop_rcpt WHERE file<>''"), re.findall(r"<div class=m>2098[^\n]*", ha), "View receipt" in ha, "not paid yet" in ha))
w2 = save(O, NN, f1)
ck("S2 the same receipt again is refused ('already kept'); nothing added", lambda: w2.status_code == 400 and "already kept" in w2.get_data(as_text=True)
   and n("SELECT COUNT(*) FROM lic_prop_rcpt") == 1)
w2b = save(O, NN, dict(f1, period="2097-2098"))
ck("S2b the same receipt number under another year is refused too", lambda: w2b.status_code == 400 and "already kept" in w2b.get_data(as_text=True)
   and n("SELECT COUNT(*) FROM lic_prop_rcpt") == 1)
bad = dict(f1, receipt_no=RD)
w3 = [save(O, NN, dict(bad, period="2099-2101")), save(O, NN, dict(bad, paid="")), save(O, NN, dict(bad, prop_no="x")), save(O, NN, dict(bad, paid_on="31-02-2099"))]
ck("S3 a wrong year, no amount, a bad property number, a date that is not a date: each refused, nothing added",
   lambda: all(x.status_code == 400 for x in w3) and n("SELECT COUNT(*) FROM lic_prop_rcpt") == 1)
TEXT["t"] = receipt_text(PB, RB, "2098-2099", "500.00", "30.00", "470.00", "11/12/2098")
save(O, NN, fields(up(O, NN).get_data(as_text=True)))
TEXT["t"] = receipt_text(PA, RC, "2099-2100", "1000.00", "60.00", "940.00", "01/06/2099")
RN.TODAY = "2099-06-01"
save(O, NN, fields(up(O, NN).get_data(as_text=True)))
PE = mk(21, "N")
TEXT["t"] = receipt_text(PE, mk(22, "")[:15], "2096-2097", "50.00", "5.50", "44.50", "13/06/2096")
save(O, NN, fields(up(O, NN).get_data(as_text=True)))
sx, hx = page(O, "/licences/%d" % NN)
ck("A1 a property whose last receipt is 2096–97: 2097–98 and 2098–99 shown as not paid, overdue; the box counts it",
   lambda: "2097–98 not paid — overdue since 30-06-2097" in hx and "2098–99 not paid — overdue since 30-06-2098" in hx
   and "1 with an earlier year unpaid" in hx, lambda: re.findall(r"[0-9–]+ not paid[^<]*", hx))
ck("S4 two properties; the first paid for 2099–2100, the second not: the licence stays (one still due)",
   lambda: n("SELECT COUNT(*) FROM lic_prop") == 3 and n("SELECT closed FROM renewal_item WHERE id=?", (NN,)) == 0)
for per, k in (("2099-2100", 23),):
    TEXT["t"] = receipt_text(PE, mk(k, "")[:15], per, "50.00", "3.00", "47.00", "02/06/2099")
    save(O, NN, fields(up(O, NN).get_data(as_text=True)))
TEXT["t"] = receipt_text(PB, RD, "2099-2100", "500.00", "30.00", "470.00", "02/06/2099")
w5a = save(O, NN, fields(up(O, NN).get_data(as_text=True)))
ck("A2 every property paid the year due, but one still owes earlier years: the licence does NOT move on",
   lambda: n("SELECT closed FROM renewal_item WHERE id=?", (NN,)) == 0 and n("SELECT COUNT(*) FROM lic_prop_rcpt WHERE period='2099-2100'") == 3)
for per, k in (("2097-2098", 24), ("2098-2099", 25)):
    TEXT["t"] = receipt_text(PE, mk(k, "")[:15], per, "50.00", "3.00", "47.00", "02/06/2099")
    w5 = save(O, NN, fields(up(O, NN).get_data(as_text=True)))
new = n("SELECT replaced_by FROM renewal_item WHERE id=?", (NN,))
s5, h5 = page(O, "/licences/%d" % (new or 0))
ck("S5 the last property paid: the licence moves to 30-06-2100 by itself; the properties and their receipts go with it; 2100–01 not paid yet",
   lambda: new and n("SELECT expires_on='2100-06-30' FROM renewal_item WHERE id=?", (new,)) == 1 and n("SELECT COUNT(*) FROM lic_prop WHERE item_id=?", (new,)) == 3
   and s5 == 200 and h5.count("2100–01 not paid yet") == 3 and "2099–2100 · tax" in h5 and w5.headers.get("Location", "").endswith("/licences/%d#s1285" % new),
   lambda: (new, n("SELECT expires_on FROM renewal_item WHERE id=?", (new,)), n("SELECT COUNT(*) FROM lic_prop WHERE item_id=?", (new,)), s5, h5.count("2100–01 not paid yet"), "2099–2100 · tax" in h5, w5.headers.get("Location")))
RN.TODAY = None
ck("M1 Shavez cannot read or save a receipt (403)", lambda: up(M, new or NN).status_code == 403 and save(M, new or NN, f1).status_code == 403)
rid = n("SELECT MIN(id) FROM lic_prop_rcpt")
ck("V1 View receipt opens the kept file; a wrong number does not", lambda: O.get("/licences/nn/receipt/%d" % rid).status_code == 200
   and O.get("/licences/nn/receipt/%d" % (rid + 999)).status_code == 404)
TEXT["t"] = receipt_text(mk(7, "Z"), mk(8, "")[:15], "2100-2101", "100.00", "6.00", "90.00", "03/06/2100")
fx = fields(up(O, new or NN).get_data(as_text=True))
wx = save(O, new or NN, dict(fx, file="../assets.db"))
ck("F1 a tampered file name is not kept (the receipt saves without a file)", lambda: wx.status_code == 302
   and n("SELECT file FROM lic_prop_rcpt WHERE receipt_no=?", (fx.get("receipt_no"),)) == "")
TEXT["t"] = receipt_text(mk(5, "Y"), mk(4, "")[:15], "2100-2101", "100.00", "6.00", "99.00", "03/06/2100")
hn2 = up(O, new or NN).get_data(as_text=True)
TEXT["t"] = ""
hj = up(O, new or NN, "p.jpg", b"\xff\xd8\xff walk").get_data(as_text=True)
ck("F2 figures that do not agree are flagged; a photo is left for him to type (empty fields, said so)",
   lambda: "the tax less the rebate is not the amount paid" in hn2 and "no text to read" in hj and fields(hj).get("prop_no", "") == "")
N2 = RN.add_item(db, "Nagar Nigam house tax (walk two)", "Civic", "2099-06-30", remind_days=60, every_months=12, source="licences", who="walk")
db.commit()
PC, PD = mk(11, "E"), mk(12, "R")
RN.TODAY = "2100-08-01"
so2, ho2 = page(O, "/licences/%d" % N2)
TEXT["t"] = receipt_text(PC, mk(13, "")[:15], "2099-2100", "200.00", "12.00", "188.00", "01/08/2100")
wl = save(O, N2, fields(up(O, N2).get_data(as_text=True)))
hl = wl.get_data(as_text=True)
ck("T1 a receipt added after the next 30 June has passed: the receipt is KEPT, the licence left for Renew by hand, said so",
   lambda: wl.status_code == 200 and "Receipt kept" in hl and n("SELECT COUNT(*) FROM lic_prop WHERE prop_no=?", (PC,)) == 1
   and n("SELECT COUNT(*) FROM lic_prop_rcpt c JOIN lic_prop p ON p.id=c.prop_id WHERE p.prop_no=?", (PC,)) == 1
   and n("SELECT closed FROM renewal_item WHERE id=?", (N2,)) == 0, lambda: re.findall(r"Receipt kept[^<]*|Not saved[^<]*", hl))
ck("T2 the page says the year due is overdue", lambda: "overdue since 30-06-2099" in ho2)
RN.TODAY = "2099-06-01"
TEXT["t"] = receipt_text(PD, mk(14, "")[:15], "2098-2099", "300.00", "18.00", "282.00", "01/06/2099")
save(O, N2, fields(up(O, N2).get_data(as_text=True)))
pdid = n("SELECT id FROM lic_prop WHERE prop_no=?", (PD,))
wr = O.post("/licences/nn/prop/%d/remove" % pdid)
new2 = n("SELECT replaced_by FROM renewal_item WHERE id=?", (N2,))
ck("T3 a property removed (sold): it leaves the list, its receipts kept; the one left had paid, so the licence moves on",
   lambda: wr.status_code == 302 and n("SELECT voided_at IS NOT NULL FROM lic_prop WHERE id=?", (pdid,)) == 1
   and n("SELECT COUNT(*) FROM lic_prop_rcpt WHERE prop_id=?", (pdid,)) == 1 and new2 and new2 > 0
   and M.post("/licences/nn/prop/%d/remove" % pdid).status_code == 403)
RN.TODAY = None
os.makedirs(os.path.join(os.environ["ASSETS_UPLOADS"], "renewals"), exist_ok=True)
other = "renewals/%s.pdf" % ("ab" * 16)
open(os.path.join(os.environ["ASSETS_UPLOADS"], other), "wb").write(b"%PDF other paper")
TEXT["t"] = receipt_text(mk(15, "T"), mk(16, "")[:15], "2100-2101", "100.00", "6.00", "94.00", "03/06/2100")
fo = fields(up(O, new or NN).get_data(as_text=True))
save(O, new or NN, dict(fo, file=other))
ck("T4 a file not uploaded in this reading (another paper's) is never attached to a receipt", lambda: n("SELECT file FROM lic_prop_rcpt WHERE receipt_no=?", (fo.get("receipt_no"),)) == "")
tx = ("BNNTX%sZ %s\nरसीद सं० %s\n%s Walk Lane\n2099-2100 कर 10.00\nUPI (6.0%%): 0.60/- : 9.40/-\nभुगतान तिथि 05/06/2099\nvalid upto 31/03/2100\n"
      % (mk(17, "")[:14], mk(18, "")[:15], mk(19, "")[:15], mk(20, "U")))
px = LI.parse_receipt(tx) if hasattr(LI, "parse_receipt") else {}
ck("T5 the reader takes the receipt number beside its label and the date beside 'तिथि', not another number or a later date",
   lambda: px.get("receipt_no") == mk(19, "")[:15] and px.get("paid_on") == "05-06-2099", lambda: px)
old = ("10/12/2098, 6:00:17 pm\nरसीद सं० %s लेनदेन आई०डी० BNNTX%sZ\nपुस्तक सं० AUTO-GENERATED वाडर्/मोहल्ला 12/WALK NAGAR\n"
       "मॉग रिजस्टर की क्रम सं० भवन पता अविध\n%sWalk Lane, Bareilly, Pin-\ncode-%s2098-2099 संपित्त कर 1,250.00\n"
       "भुगतान का प्रकार: UPI अिग्रम रािश: 0.00/- छूट रािश (6.0%%): 75.00/- कुल प्राप्त: 1,175.00/-\nभुगतान ितिथ 10/12/2098 बरेली नगर िनगम\n"
       % (mk(31, "")[:15], mk(32, "")[:14], mk(33, "K"), "0" * 6))
po = LI.parse_receipt(old)
ck("O1 the box's older pypdf layout (words run together) is read whole: property, address, year, tax, rebate, paid, date, receipt",
   lambda: po.get("prop_no") == mk(33, "K") and po.get("address") == "Walk Lane, Bareilly" and po.get("period") == "2098-2099"
   and po.get("demand") == "1250.00" and po.get("rebate") == "75.00" and po.get("paid") == "1175.00" and po.get("paid_on") == "10-12-2098"
   and po.get("receipt_no") == mk(31, "")[:15] and po.get("mode") == "UPI", lambda: po)
pu = LI.parse_receipt("रसीद सं० %sUPI\nमो० %sABC\n" % (mk(34, "")[:15], mk(35, "")[:10]))
ck("O2 a receipt number run into 'UPI', or a phone-length number before capitals, is never taken for a property number",
   lambda: "prop_no" not in pu, lambda: pu)

# ---------------------------------------------------------------------------------------------- S1296: the e-NagarSewa receipt
def ens_text(prop, ref, day, fees, split=False):
    pr, ba = ("Pr operty", "Bar eilly") if split else ("Property", "Bareilly")
    return ("Property Tax %s ID. [ %s ]\nPayment for  Property Tax Successful for  %s ID. [ %s ], NN %s\nTransaction Number WALKTXN%s\n"
            "Property ID. %s\nTransaction Date %s\nE-NagarSewa Ref No. %s\nUser Code 1\nOwner Name Walk Owner\nFather/Husband Name NA\n"
            "Address Walk  Lane %s Pincode %s\nFees(Rs.) %s\nThis is Computer Generated Receipt. It does not require a signature.\n"
            "This receipt is printed through EODB, e-nagarsewa portal GoUP .\nPrint\n"
            % (pr, prop, pr, prop, ba, mk(42, "")[:3], prop, day, ref, ba, "0" * 6, fees))


PF = mk(43, "N")
REF = lambda y1, y2, tail: "PT%s%02d%02dN%s" % (mk(44, "")[2:5], y1, y2, mk(tail, "")[:7])
e1 = LI.parse_receipt(ens_text(PF, REF(99, 0, 45), "13-12-2099", "757.0"))
e1s = LI.parse_receipt(ens_text(PF, REF(97, 98, 46), "03-01-2098", "1,047.5", split=True))
e1b = LI.parse_receipt("Bank Ref No. UTR" + mk(50, "")[:12] + "\n" + ens_text(PF, REF(99, 0, 45), "13-12-2099", "75 7.0"))
ck("E1 an e-NagarSewa receipt is read: property, date, amount, its reference, the year from the reference (2099-2100 across the century), online; no owner name",
   lambda: e1.get("prop_no") == PF and e1.get("paid_on") == "13-12-2099" and e1.get("paid") == "757.00" and e1.get("period") == "2099-2100"
   and e1.get("receipt_no") == REF(99, 0, 45) and e1.get("mode") == "ONLINE" and e1.get("txn") == "WALKTXN" + mk(42, "")[:3]
   and e1.get("address") == "Walk Lane Bareilly" and "Walk Owner" not in str(e1)
   and e1b.get("receipt_no") == REF(99, 0, 45) and "paid" not in e1b, lambda: (e1, e1b))
ck("E2 the same receipt from the box's older pypdf (words split: 'Pr operty', 'Bar eilly') reads the same",
   lambda: e1s.get("prop_no") == PF and e1s.get("paid_on") == "03-01-2098" and e1s.get("paid") == "1047.50" and e1s.get("period") == "2097-2098", lambda: e1s)
N3 = RN.add_item(db, "Nagar Nigam property tax (walk three)", "Civic", "2099-06-30", remind_days=60, every_months=12, source="licences", who="walk")
db.commit()
RN.TODAY = "2099-06-01"
TEXT["t"] = receipt_text(PF, mk(47, "")[:15], "2096-2097", "50.00", "5.50", "44.50", "13/06/2096")
save(O, N3, fields(up(O, N3).get_data(as_text=True)))
TEXT["t"] = ens_text(PF, REF(98, 99, 52), "13-12-2098", "53.0")
h3x = up(O, N3).get_data(as_text=True)
TEXT["t"] = ens_text(PF, REF(97, 98, 48), "13-12-2098", "53.0")
r3 = up(O, N3)
h3 = r3.get_data(as_text=True)
f3 = fields(h3)
w3 = save(O, N3, f3)
s3, p3 = page(O, "/licences/%d" % N3)
ck("E3 his case: an e-NagarSewa receipt for an owed year is read, the note names the portal, Save keeps it; that year is no longer owed",
   lambda: r3.status_code == 200 and f3.get("period") == "2097-2098" and "an e-NagarSewa receipt" in h3 and w3.status_code == 302
   and n("SELECT COUNT(*) FROM lic_prop_rcpt c JOIN lic_prop p ON p.id=c.prop_id WHERE p.prop_no=?", (PF,)) == 2
   and "2097–98 not paid" not in p3 and "2098–99 not paid — overdue since 30-06-2098" in p3,
   lambda: (r3.status_code, f3.get("period"), w3.status_code, re.findall(r"Not saved[^<]*|[0-9–]+ not paid[^<]*", w3.get_data(as_text=True) + p3)))
ck("E4 its line shows what was paid, without an empty tax or rebate", lambda: "2097–98 · paid ₹53.00 on 13-12-2098 (ONLINE)" in p3 and "tax ₹ ·" not in p3,
   lambda: re.findall(r"2097–98[^<]*", p3))
TEXT["t"] = ens_text(PF, "EN" + mk(49, "")[:9], "14-12-2098", "53.0")
h4 = up(O, N3).get_data(as_text=True)
f4 = fields(h4)
w4 = save(O, N3, dict(f4, period="2098–99"))
w4b = save(O, N3, dict(f4, receipt_no="", period="2099-01"))
ck("E5 a reference without a year: the year filled with the property's oldest unpaid one (2098-2099) and said so; '2098–99' typed is taken as 2098-2099; '2099-01' refused",
   lambda: f4.get("period") == "2098-2099" and "oldest unpaid year, 2098–99" in h4 and w4.status_code == 302 and w4b.status_code == 400
   and "tax year should read like" in w4b.get_data(as_text=True)
   and n("SELECT COUNT(*) FROM lic_prop_rcpt c JOIN lic_prop p ON p.id=c.prop_id WHERE p.prop_no=? AND c.period='2098-2099'", (PF,)) == 1,
   lambda: (f4.get("period"), re.findall(r"oldest[^<]*", h4), w4.status_code, w4b.status_code))
TEXT["t"] = ens_text(PF, REF(99, 0, 51), "15-12-2098", "53.0")
h5 = up(O, N3).get_data(as_text=True)
ck("E7 a reference year that skips an owed year is flagged ('check which year was paid'); the year due, with nothing older owed, is not",
   lambda: "check which year was paid" not in h5 and "check which year was paid" in h3x, lambda: re.findall(r"the reference says[^<]*", h5 + h3x))
RN.TODAY = None
s6, p6 = page(O, "/licences/%d" % N3)
ck("E6 the first button is e-NagarSewa's home page, the login steps beside it; the Nagar Nigam's own portal stays as the second link",
   lambda: getattr(LI, "S1296_BOX_OK", False) and 'class="btn small" href="https://e-nagarsewaup.gov.in/"' in p6 and "Proceed to Citizen Login" in p6
   and "View Your Property Bill &amp; Pay Online" in p6 and "ptms-citizen.nagarnigambareilly.com" in p6 and "citlogin" not in p6,
   lambda: re.findall(r'<a class="btn small"[^>]*>[^<]*', p6))
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = ["E1", "E2", "E3", "E4", "E5", "E7", "E6"]               # on S1292's file every other check stays green
    wrong = [k for k in must if RES[k]] + [k for k in RES if k not in must and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
