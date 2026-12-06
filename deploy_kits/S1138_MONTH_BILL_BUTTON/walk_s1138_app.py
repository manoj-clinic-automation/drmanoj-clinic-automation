#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1138_app.py -- S1138_MONTH_BILL_BUTTON (with every S1137 check, W0-W15) on the REAL scan app: asset_register.py and every part it mounts, copied into a scratch folder
with the given procroom.py (TO -- or FROM for the control), on a fresh database the app makes itself. Made-up rows only, dated 2031
(papers "Z-2031-..."), made-up photos (a few bytes); the reader's ONE call (claude_reader._post) is replaced by made-up answers -- no paid
call, nothing sent; Flask's test client, no port. The scratch folder is removed at the end.

    python3 -B walk_s1137_app.py --live <the app folder> --files <folder holding procroom.py to test> [--expect-red]
"""
import datetime
import io
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = tuple("W%d" % i for i in range(16))   # S1137's own checks -- the same on the live file (S1137)

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1138app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):                                   # the app's CODE only (top-level .py / .js / .json) -- never a stored scan
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        shutil.copy(os.path.join(FILES, "procroom.py"), os.path.join(app, "procroom.py"))
        for d in ("uploads", "key"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "noshared"), SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_DB_FOR_SCANS=os.path.join(work, "no_finance.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=300)
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1138_WALK_DEBUG"):
            print(r.stderr[-3000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

# ------------------------------------------------------------------------------------------------ inside the scratch process
APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me,)]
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


def txt(h):
    return re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", h)).replace("&#34;", '"').replace("&quot;", '"').replace("&#39;", "'").replace("&amp;", "&")


import asset_register as ar                                          # noqa: E402

pr = sys.modules.get("procroom")
import claude_reader as cr                                           # noqa: E402

TODAY = datetime.date(2031, 5, 28)
for m in ("sorting_desk", "procroom", "stationery", "asset_machine", "batteries", "xray_costs", "clinic_papers"):
    if sys.modules.get(m) is not None and hasattr(sys.modules[m], "TODAY"):
        sys.modules[m].TODAY = TODAY
pr.NO_THREAD = True
ANSWERS, SENT = [], []


def fake_post(body, key):                                            # the reader's one call, answered with made-up text
    SENT.append(body)
    t = ANSWERS.pop(0) if ANSWERS else "no answer"
    return 200, {"content": [{"type": "text", "text": t}], "stop_reason": "end_turn"}, ""


cr._post = fake_post
cr.time.sleep = lambda *_: None
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for k, v in (("read.claude", "on"), ("read.claude_model", "claude-sonnet-5-5"), ("desk.on", "on"), ("proc.morning", "on"), ("proc.morning_from", "2031-03-01")):
    db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, v))
have = {r[1] for r in db.execute("PRAGMA table_info(bills)")}
for col, spec in (("page_of", "INTEGER"), ("mixed", "INTEGER"), ("subgroup", "TEXT")):
    if col not in have:
        db.execute("ALTER TABLE bills ADD COLUMN %s %s" % (col, spec))
for u, role in (("walk_own_s1137", "owner"), ("walk_mgr_s1137", "manager")):
    if not db.execute("SELECT 1 FROM users WHERE username=?", (u,)).fetchone():
        db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, "Walk " + role, role))
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
pr.seed_step(dbp, out=lambda *_: None)


def client(user):
    c = ar.app.test_client()
    uid = db.execute("SELECT id FROM users WHERE username=?", (user,)).fetchone()[0]
    with c.session_transaction() as ss:
        ss["uid"] = uid
        ss["epoch"] = epoch
    return c


own, mgr = client("walk_own_s1137"), client("walk_mgr_s1137")


def flashes(cl):
    with cl.session_transaction() as ss:
        fl = list(ss.get("_flashes") or [])
        ss.pop("_flashes", None)
    return " | ".join(x[1] for x in fl)


def iid(name):
    r = db.execute("SELECT id FROM proc_item WHERE name=?", (name,)).fetchone()
    return r[0] if r else None


def mk(tag, day, items, **cols):
    created = day + " 05:00:00"
    vals = dict(kind="Consumable", vendor="WALK1137 YUVIKA SURGICALS", stamp_no="Z-2031-" + tag, status="draft", lane="clinic", created_at=created,
                submitted_at=created[:16], submitted_by="Walk", doc_kind="estimate", bill_date=day, subgroup="procedure")
    vals.update(cols)
    bid = db.execute("INSERT INTO bills(%s) VALUES(%s)" % (",".join(vals), ",".join("?" * len(vals))), tuple(vals.values())).lastrowid
    for nm, q in items:
        db.execute("INSERT INTO bill_items(bill_id, item_name, quantity) VALUES(?,?,?)", (bid, nm, q))
    db.commit()
    return bid


def PARTS(db_, pid):                                                 # F-2030: a new function through getattr
    return getattr(pr, "s1137_parts", lambda *a: [])(db_, pid)


def bill(bid):
    return db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()


def live(bid):
    return [dict(r) for r in db.execute("SELECT * FROM proc_line WHERE bill_id=? AND voided_at='' ORDER BY line_no", (bid,))]


def ans(vendor, slips):
    return json.dumps({"vendor": vendor, "slips": slips})


def sl(date, items, total=None):
    return {"date": date, "items": [{"name": n, "qty": q, "unit": None, "rate": r, "amount": a} for n, q, r, a in items], "total": total}


def add_photo(ym, raw, name):
    r = own.post("/procroom/month/photos", data={"ym": ym, "photos": (io.BytesIO(raw), name)}, content_type="multipart/form-data")
    flashes(own)
    return r, db.execute("SELECT * FROM proc_photo WHERE orig_name=? ORDER BY id DESC", (name,)).fetchone()


def month(ym, **q):
    r = own.get("/procroom/month", query_string=dict(ym=ym, **q))
    return r.status_code, r.get_data(as_text=True)


def rows_of(h):
    t = h[h.find("id=s635tab"):h.find("id=s635total")]
    return re.findall(r'<tr data-photo="(\d+)"', t), t


def total_of(h):
    return txt(h[h.find("id=s635total"):h.find("</tr>", h.find("id=s635total"))])


def counted(ym):
    return round(sum(d["amt"] or 0 for d in pr.counted_rows(db) if d["mo"] == ym and d["place"] == "proc" and d["amt"] is not None), 2)


def form_from(h, ym, pid, over=None):
    """The editor's own fields as the browser would send them (inputs' values, selects' selected option), with his changes."""
    i = h.find('id=s1137form')
    f = h[i:h.find("</form>", i)]
    data = {}
    for m in re.finditer(r'<input[^>]*>', f):
        tag = m.group(0)
        n = re.search(r'name="?([^" >]+)', tag)
        if n:
            v = re.search(r'value="([^"]*)"', tag)
            data[n.group(1)] = (v.group(1) if v else "").replace("&#34;", '"').replace("&quot;", '"')
    for m in re.finditer(r'<select name="?([^" >]+)"?[^>]*>(.*?)</select>', f, re.S):
        sel = re.search(r'<option value="?([^" >]*)"?\s+selected', m.group(2))
        data[m.group(1)] = sel.group(1) if sel else ""
    data.update(over or {})
    return data


F4, F5, GL, ZZ = iid('Fibrecast bandage 4"'), iid('Fibrecast bandage 5"'), iid("Examination gloves"), iid("Zig-zag cotton 500 g")
JPG = b"\xff\xd8\xff\xe0walk1137-"
# ---- May 2031: a TWO-slip photo; P2 (13-05) has its lines saved, P1 (16-05) is waiting (no lines), P3 (20-05) is in no photo
P1 = mk("P1", "2031-05-16", [('Fibrecast bandage 5"', 5), ("Examination gloves", 1)])
P2 = mk("P2", "2031-05-13", [('Fibrecast bandage 5"', 6)])
P3 = mk("P3", "2031-05-20", [("Zig-zag cotton 500 g", 1)])
pr.save_lines(db, bill(P2), [{"no": 1, "item": str(F5), "name": 'Fibrecast bandage 5"', "brand": "Gloster", "qty": "6", "place": "proc"}], who="walk", owner=True)
db.commit()
L2 = (live(P2) or [{"id": 0}])[0]["id"]
ANSWERS.append(ans("Yuvika Surgicals", [sl("2031-05-13", [('Fibrecast bandage 5"', 6, None, 1440)], 1440),
                                        sl("16/05", [('Fibrecast bandage 5"', 5, None, 1200), ("Examination gloves", 1, 320, 320)], 1520)]))
rA, pA = add_photo("2031-05", JPG + b"A", "yuvika may.jpeg")
A = pA["id"] if pA else 0
rdA = json.loads((pA["read_json"] if pA else None) or "{}")
ck("W0 the real app loads; procroom.py carries S1137 (S831's page, S1133 kept): its Save door, its two tables",
   lambda: pr.MOUNTED and getattr(pr, "K_S1137", "") == "S1137" and getattr(pr, "K_S1133", "") == "S1133" and "s1137_save" in ar.app.view_functions
   and db.execute("SELECT count(*) FROM sqlite_master WHERE name IN ('proc_photo_part','proc_photo_reread')").fetchone()[0] == 2)
ck("W1 a two-slip photo is read SLIP BY SLIP in ONE call: slips 13-05 and 16-05 (the year taken from the month), 3 lines; the old flat keys "
   "kept (items 3, bill_date the first, total 2,960); the rate worked out from the amount (240)",
   lambda: len(SENT) == 1 and pA["read_state"] == "read" and [s["day"] for s in rdA.get("slips", [])] == ["2031-05-13", "2031-05-16"]
   and len(rdA["items"]) == 3 and rdA["bill_date"] == "2031-05-13" and rdA["total_amount"] == 2960 and rdA["slips"][0]["items"][0]["rate"] == 240
   and "ONE OR MORE" in json.dumps(SENT[0]), lambda: (pA and dict(pA), len(SENT)))
st, h = month("2031-05")
ids, tab = rows_of(h)
ck("W2 the month table: ONE ROW PER SLIP (13-05 on Z-2031-P2 'same', 16-05 on Z-2031-P1), the total Rs 2,960 = the slips; 'On the desk, not in "
   "these photos' names only Z-2031-P3",
   lambda: st == 200 and ids.count(str(A)) == 2 and "Z-2031-P2" in tab and "Z-2031-P1" in tab and "2,960" in total_of(h)
   and "Z-2031-P3" in txt(h[h.find("id=s635deskonly"):h.find("</p>", h.find("id=s635deskonly"))])
   and "Z-2031-P1" not in txt(h[h.find("id=s635deskonly"):h.find("</p>", h.find("id=s635deskonly"))]), lambda: (st, ids, txt(tab)[:400], total_of(h)))
st, h = month("2031-05", photo=A)
ed = h[h.find("id=s1137"):]
s1 = ed[ed.find('data-s1137slip="1"'):ed.find('data-s1137slip="2"')]
s2 = ed[ed.find('data-s1137slip="2"'):ed.find("id=s1137spare")]
ck("W3 the check screen: a block per slip -- slip 1 on Z-2031-P2 'lines match the scan' (rate 240), slip 2 on Z-2031-P1 'scan has no lines "
   "yet' (2 lines, 240 and 320); '+ a slip the reader missed'; Photo total = slips total ✓; one Save the month bill",
   lambda: st == 200 and ('<option value="%d" selected' % P2) in s1 and "lines match the scan" in txt(s1) and 'value="240"' in s1
   and ('<option value="%d" selected' % P1) in s2 and "scan has no lines yet" in txt(s2) and 'value="320"' in s2
   and "a slip the reader missed" in ed and "✓" in txt(ed[ed.find("id=s1137tot"):ed.find("</span>", ed.find("id=s1137tot"))])
   and txt(ed).count("Save the month bill") == 1, lambda: (st, txt(ed)[:600]))
r = own.post("/procroom/month/s1137/save", data=form_from(h, "2031-05", A, {"s1": str(P2), "s2": str(P2)}))
f6 = flashes(own)
ck("W4 one scan for two slips is refused in plain words; nothing saved (no part, P1 still without lines, P2's rate untouched)",
   lambda: "one scan, one slip" in f6 and "Nothing was saved" in f6 and not PARTS(db, A) and live(P1) == []
   and live(P2)[0]["rate"] is None, lambda: f6)
r = own.post("/procroom/month/s1137/save", data=form_from(h, "2031-05", A))
f5 = flashes(own)
pa = PARTS(db, A)
l1 = live(P1)
ck("W5 ONE Save: Z-2031-P2 gets the rate 240 on its own line (not replaced), Z-2031-P1 gets its 2 lines with 240 and 320; 2 parts; the "
   "photo checked; May counts Rs 2,960",
   lambda: r.status_code == 302 and "2 slips" in f5 and len(pa) == 2 and [t["bill_id"] for t in pa] == [P2, P1] and live(P2)[0]["id"] == L2
   and live(P2)[0]["rate"] == 240 and len(l1) == 2 and sorted((x["item_id"], x["rate"]) for x in l1) == sorted([(F5, 240), (GL, 320)])
   and db.execute("SELECT checked_at FROM proc_photo WHERE id=?", (A,)).fetchone()[0] and counted("2031-05") == 2960, lambda: (f5, pa, l1, counted("2031-05")))
pg = own.get("/procroom", query_string={"ym": "2031-05"}).get_data(as_text=True)
st, h = month("2031-05")
ids, tab = rows_of(h)
ck("W6 after it: Z-2031-P1 is no longer waiting on his page, the photo no longer waiting; the month table shows both slips checked, Rs 2,960",
   lambda: ('id="w%d"' % P1) not in pg and ('data-wphoto="%d"' % A) not in pg and ids.count(str(A)) == 2 and txt(tab).count("checked") == 2
   and "2,960" in total_of(h), lambda: (('id="w%d"' % P1) in pg, txt(tab)[:300]))
# ---- the cold review's items: the scan chooser's address, a reading changed while open, another photo's scan, every line posted
ANSWERS[:] = [ans("Yuvika", [sl("2031-05-16", [("Zig-zag cotton 500 g", 1, None, 150)], 150)])]
rE, pE = add_photo("2031-05", JPG + b"E", "yuvika may extra.jpeg")
E = pE["id"] if pE else 0
st, hE = month("2031-05", photo=E)
_i = hE.find("<script>", hE.find("id=s1137form"))
scr = hE[_i:hE.find("</script>", _i)] if _i >= 0 else ""
m_base = re.search(r'<div id=s1137 data-base="([^"]+)"', hE)
cnt = re.search(r'name="c1" value="(\d+)"', hE)
ck("W14 the scan chooser reads the page's address from the page (never written into the script, so it opens this photo again); "
   "each slip posts its own line count (1 line + 2 spare = 3)",
   lambda: st == 200 and m_base and m_base.group(1).replace("&amp;", "&").endswith("photo=%d" % E) and "getAttribute('data-base')" in scr
   and "&amp;" not in scr and "/procroom/month?" not in scr and cnt and cnt.group(1) == "3", lambda: (st, m_base and m_base.group(1), scr[:200]))
r = own.post("/procroom/month/s1137/save", data=form_from(hE, "2031-05", E, {"s1": str(P1)}))
f15 = flashes(own)
r = own.post("/procroom/month/s1137/save", data=form_from(hE, "2031-05", E, {"s1": "none", "md5": "0" * 32}))
f15b = flashes(own)
ck("W15 a scan another photo is already on (Z-2031-P1, May's photo) is refused when this slip's lines are not on it; a Save over a "
   "reading that changed while the screen was open is refused; nothing saved, Z-2031-P1 untouched",
   lambda: "already on the photo" in f15 and "Nothing was saved" in f15 and "read again while you had it open" in f15b
   and not PARTS(db, E) and len(live(P1)) == 2 and counted("2031-05") == 2960, lambda: (f15, f15b, len(live(P1))))
own.post("/procroom/month/remove", data={"ym": "2031-05", "photo": str(E)})
flashes(own)
# ---- April 2031: a THREE-slip photo; P4 (16-04) waiting; 06-04 and 25-04 not scanned
P4 = mk("P4", "2031-04-16", [('Fibrecast bandage 5"', 5)])
ANSWERS.append(ans(None, [sl("06-04-2031", [('Fibrecast bandage 4"', 7, None, 1610), ("Examination gloves", 1, None, 320)], 1930),
                          sl("2031-04-16", [('Fibrecast bandage 5"', 5, None, 1200)], 1200),
                          sl("2031-04-25", [('Fibrecast bandage 4"', 5, None, 1150)], 1150)]))
rB, pB = add_photo("2031-04", JPG + b"B", "yuvika april.jpeg")
B = pB["id"] if pB else 0
st, h = month("2031-04", photo=B)
r = own.post("/procroom/month/s1137/save", data=form_from(h, "2031-04", B))
f7 = flashes(own)
pb = PARTS(db, B)
nsl = db.execute("SELECT count(*) FROM proc_slip WHERE voided_at='' AND day LIKE '2031-04%'").fetchone()[0]
ck("W7 a three-slip photo: 3 parts -- 06-04 and 25-04 as slips from the bill (never merged: Fibrecast 4\" stays 7 and 5), 16-04 on Z-2031-P4; "
   "April counts Rs 4,280",
   lambda: "3 slips" in f7 and [(t["day"], t["bill_id"]) for t in pb] == [("2031-04-06", None), ("2031-04-16", P4), ("2031-04-25", None)]
   and nsl == 2 and counted("2031-04") == 4280
   and sorted(r_[0] for r_ in db.execute("SELECT qty FROM proc_line WHERE item_id=? AND voided_at='' AND day LIKE '2031-04%'", (F4,))) == [5, 7],
   lambda: (f7, pb, nsl, counted("2031-04")))
st, h = month("2031-04", photo=B)
r = own.post("/procroom/month/s1137/save", data=form_from(h, "2031-04", B))
f8 = flashes(own)
nsl2 = db.execute("SELECT count(*) FROM proc_slip WHERE voided_at='' AND day LIKE '2031-04%'").fetchone()[0]
ck("W8 Save again (nothing changed): the earlier slips voided and made again -- still 2 live slips, still Rs 4,280 (counted once); 3 live parts",
   lambda: "3 slips" in f8 and nsl2 == 2 and counted("2031-04") == 4280 and len(PARTS(db, B)) == 3, lambda: (f8, nsl2, counted("2031-04")))
# ---- March 2031: a photo read the OLD way (one slip) and checked the old way -> the data step reads it slip by slip; nothing saved for him
updir = os.path.join(os.environ["ASSETS_UPLOADS"], pr.PHOTO_DIR)
os.makedirs(updir, exist_ok=True)
open(os.path.join(updir, "proc_2031-03_c0c0c0c0c0c0.jpg"), "wb").write(JPG + b"C")
old_json = json.dumps({"doc_kind": "estimate", "bill_date": "2031-03-06", "total_amount": 2760,
                       "items": [{"name": 'Fibrecast bandage 4"', "qty": 12, "rate": 230, "amount": 2760}]})
C = db.execute("INSERT INTO proc_photo(ym, stored, orig_name, md5, bytes, by_whom, at, read_state, read_json, read_at) VALUES('2031-03', "
               "'proc_2031-03_c0c0c0c0c0c0.jpg', 'yuvika march.jpeg', 'c0c0', 10, 'walk', '2031-03-31 10:00:00', 'read', ?, '2031-03-31 10:00:00')", (old_json,)).lastrowid
db.commit()
own.post("/procroom/month/check", data={"ym": "2031-03", "photo": str(C), "scan": "none", "day": "06-03-2031", "i1": str(F4), "q1": "12", "r1": "230", "p1": "proc"})
flashes(own)
oldsid = db.execute("SELECT slip_id FROM proc_photo WHERE id=?", (C,)).fetchone()[0]
st0, h0 = month("2031-03", photo=C)
ANSWERS.append(ans("Yuvika", [sl("2031-03-06", [('Fibrecast bandage 4"', 7, None, 1610)], 1610), sl("2031-03-25", [('Fibrecast bandage 4"', 5, None, 1150)], 1150)]))
o1 = []
getattr(pr, "s1137_reread", lambda *a, **k: None)(dbp, updir, out=o1.append)
pc = db.execute("SELECT * FROM proc_photo WHERE id=?", (C,)).fetchone()
try:
    kept = db.execute("SELECT old_json FROM proc_photo_reread WHERE photo_id=?", (C,)).fetchone()
except sqlite3.Error:                                                # the control: no such table on the live file
    kept = None
pg = own.get("/procroom", query_string={"ym": "2031-03"}).get_data(as_text=True)
ck("W9 the data step: the old-way photo read again slip by slip (2 slips, printed); its old reading kept; its earlier check stands (the "
   "one-slip photo slip still live, March still Rs 2,760) -- nothing saved for him; it is 'waiting' on his page; photos read slip by "
   "slip are skipped (one call only)",
   lambda: oldsid and "id=s635scan" in h0 and any("2 slips" in x for x in o1) and o1[-1].startswith("S1137 data: done") and len(SENT) == 4
   and kept and kept[0] == old_json and pc["checked_at"] and pc["slip_id"] == oldsid and counted("2031-03") == 2760
   and ('data-wphoto="%d"' % C) in pg, lambda: (o1, len(SENT), kept and kept[0][:60], counted("2031-03")))
o2 = []
getattr(pr, "s1137_reread", lambda *a, **k: None)(dbp, updir, out=o2.append)
st, h = month("2031-03", photo=C)
ck("W10 the data step a second time reads nothing (already done); the check screen says his earlier check stands until his Save",
   lambda: o2 and "already done" in o2[0] and len(SENT) == 4 and "Checked before as one slip" in txt(h), lambda: (o2, txt(h)[:200]))
r = own.post("/procroom/month/s1137/save", data=form_from(h, "2031-03", C))
f11 = flashes(own)
ck("W11 his Save: the earlier one-slip photo slip voided (kept), 2 slips from the bill instead -- March Rs 2,760 counted ONCE (7 + 5 rolls, "
   "not 12 again)", lambda: "voided" in f11 and db.execute("SELECT voided_at FROM proc_slip WHERE id=?", (oldsid,)).fetchone()[0]
   and counted("2031-03") == 2760 and len(PARTS(db, C)) == 2
   and sorted(r_[0] for r_ in db.execute("SELECT l.qty FROM proc_line l JOIN proc_slip s ON s.id=l.slip_id WHERE l.voided_at='' AND s.voided_at='' AND l.day LIKE '2031-03%'")) == [5, 7],
   lambda: (f11, counted("2031-03")))
own.post("/procroom/month/remove", data={"ym": "2031-04", "photo": str(B)})
f12 = flashes(own)
ck("W12 a photo taken off the month: its slips from the bill voided with it (kept); April counts only Z-2031-P4's lines (Rs 1,200); "
   "Shavez (a manager) is refused the Save door",
   lambda: "slips from the bill voided" in f12 and counted("2031-04") == 1200
   and mgr.post("/procroom/month/s1137/save", data={"ym": "2031-05", "photo": str(A), "nk": "1"}).status_code == 403, lambda: (f12, counted("2031-04")))
ANSWERS[:] = ["sorry, I cannot read this", "still nothing"]          # this photo's own answers (the control leaves others unused)
rD, pD = add_photo("2031-02", JPG + b"D", "yuvika feb.jpeg")
codes = {u: own.get(u).status_code for u in ("/procroom", "/procroom/month?ym=2031-05", "/procroom/morning")}
st, hD = month("2031-02", photo=pD["id"] if pD else 0)
ck("W13 a photo that cannot be read says so and opens the old screen to type its lines; his page, the month end and the morning screen answer",
   lambda: pD and pD["read_state"] == "failed" and "type its lines" in (pD["read_error"] or "") and "id=s635scan" in hD
   and set(codes.values()) == {200}, lambda: (pD and dict(pD), codes))
# ---- S1138: the buttons at the top of the month page; the totals line after his Save
ANSWERS[:] = [ans("Yuvika", [sl("2031-05-20", [("Zig-zag cotton 500 g", 1, None, 150)], 150)])]
rF, pF = add_photo("2031-05", JPG + b"F", "yuvika may late.jpeg")
F = pF["id"] if pF else 0
st, h = month("2031-05")
top = h[h.find("id=s1138check"):h.find("</div>", h.find("id=s1138check"))] if "id=s1138check" in h else ""
ck("W16 the month page: a clear “Check and save this month's bill” button for the photo not saved (it opens that photo's screen), and "
   "“Open the month bill · saved ✓” for the one he saved; a photo taken off the month has neither",
   lambda: st == 200 and ('data-s1138="%d"' % F) in top and ("photo=%d#s635edit" % F) in top and "Check and save this month" in txt(top)
   and ('data-s1138saved="%d"' % A) in top and "saved ✓" in txt(top) and ('data-s1138="%d"' % A) not in top
   and ('="%d"' % E) not in top, lambda: (st, txt(top)[:300]))
st, h = month("2031-05", photo=A)
tl = txt(h[h.find("id=s1137tot"):h.find("</span>", h.find("id=s1137tot"))])
st2, h2 = month("2031-05", photo=F)
tl2 = txt(h2[h2.find("id=s1137tot"):h2.find("</span>", h2.find("id=s1137tot"))])
ck("W17 the photo's screen: after his Save the totals line is his (“Saved total ₹2,960 ✓”, no “they differ”); before a Save it reads "
   "“Read from the photo ₹150 · slips total ₹150 ✓”",
   lambda: "Saved total" in tl and "2,960" in tl and "differ" not in tl and "Read from the photo" in tl2 and "150" in tl2, lambda: (tl, tl2))
db.close()
red = [k for k, v in RES.items() if not v]
if EXPECT_RED:
    bad_ = [k for k in GREEN_BOTH if not RES.get(k)] + [k for k, v in RES.items() if v and k not in GREEN_BOTH]
    print("CONTROL: %d red; %s" % (len(red), ("went red as they must" if not bad_ else "NOT AS IT MUST BE: " + ", ".join(bad_))))
    sys.exit(0 if not bad_ else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
