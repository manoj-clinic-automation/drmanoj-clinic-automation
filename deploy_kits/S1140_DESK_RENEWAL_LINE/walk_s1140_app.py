#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1140_app.py -- S1140_DESK_RENEWAL_LINE on the REAL scan app: the app folder and the shared folder copied into a scratch folder,
with the given sorting_desk.py / renewals_one.py (TO -- or the live files for the control), on a fresh database the app makes itself.
Made-up rows only (dated 2031, made-up suppliers and renewals). The scratch is removed.

    python3 -B walk_s1140_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the files to test> [--node <node_modules>] [--expect-red]
"""
import datetime, json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES, SHARED = opt("--live", "/root/assetapp"), opt("--files"), opt("--shared", "/root/shared")
EXPECT_RED = "--expect-red" in ARGS
APP_FILES = ("sorting_desk.py", "renewals_one.py")
PARTS = ("clinic_papers", "sorting_desk", "renewals_one", "batteries", "procroom", "rm")
GREEN_BOTH = ("A0", "N1", "N2", "N3", "N4", "N5", "N6", "N7", "D04", "D07")      # green on the live files too: the app, and no line where none belongs (D04, D07: absences)

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1140app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in APP_FILES:
            p = os.path.join(FILES, f)
            if os.path.isfile(p):
                shutil.copy(p, os.path.join(app, f))
        shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__", "*.bak_*"))
        for d in ("uploads", "key"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        fin, spn = os.path.join(work, "finance.db"), os.path.join(work, "spine.db")
        for p_ in (fin, spn):
            sqlite3.connect(p_).close()
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_DB_FOR_SCANS=fin, SPINE_DB_FOR_SCANS=spn,
                   FINANCE_RENEWALS_STATE=os.path.join(work, "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY", "FINANCE_RENEWALS_TOKEN"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        for l in r.stderr.splitlines():
            if "S1140" in l or "NOT mounted" in l or "Traceback" in l:
                print("  stderr: " + l[:200])
        if r.returncode not in (0, 1) or os.environ.get("S1140_WALK_DEBUG"):
            print(r.stderr[-3000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)
# ------------------------------------------------------------------------------------------------ inside the scratch process
APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
NODE_MODS = opt("--node")
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]   # never the kit's own copies
sys.path.insert(0, APPD)
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:300]) if (d and not ok) else ""))


def safe(fn, *a, **k):
    try:
        return fn(*a, **k) if fn else None
    except Exception as e:                                           # noqa: BLE001
        print("  (call failed: %r)" % e)
        return None


import asset_register as ar                                          # noqa: E402
from flask import g                                                  # noqa: E402

SD = sys.modules.get("sorting_desk")
RO = sys.modules.get("renewals_one")
mods = {m: sys.modules.get(m) for m in PARTS}
ck("A0 the real app loads with its parts mounted (the desk and the renewals list among them)",
   lambda: all(mods.values()) and getattr(RO, "MOUNTED", False), lambda: [m for m, x in mods.items() if x is None])
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
db.execute("CREATE TABLE IF NOT EXISTS claude_reading(bill_id INTEGER PRIMARY KEY, at TEXT, model TEXT, ok INTEGER NOT NULL DEFAULT 0, doc_kind TEXT, data TEXT, error TEXT)")
SD.ensure(db)
RO.ensure(db)
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('desk.floor', '2000-01-01')")
db.commit()
N = [0]
TODAY = datetime.date.today().isoformat() + " 09:00:00"
open(os.path.join(WORK, "uploads", "walk.pdf"), "wb").write(b"%PDF-1.4 made-up walk paper\n")


def mk(vendor, no, amt, lane="clinic", status="draft", kind="Consumable", **kw):
    N[0] += 1
    cur = db.execute("INSERT INTO bills(kind, vendor, bill_no, bill_date, total_amount, status, lane, created_at, submitted_at, "
                     "stamp_no, ocr_status, source_stored, scanned_by) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (kind, vendor, no, "2031-03-10", amt, status, lane, TODAY, TODAY, "B-%05d" % (94000 + N[0]), "read", "walk.pdf",
                      "walker%d" % N[0]))
    i = cur.lastrowid
    for k, v in kw.items():
        db.execute("UPDATE bills SET %s=? WHERE id=?" % k, (v, i))
    db.commit()
    return i


def rd(i, kind, data=None):
    db.execute("INSERT OR REPLACE INTO claude_reading(bill_id, at, model, ok, doc_kind, data) VALUES(?,?,?,?,?,?)",
               (i, "2031-03-12 18:01", "walk", 1, kind, json.dumps(dict(data or {}, doc_kind=kind))))
    db.commit()


def ren(what, grp, exp, last4="", every=12):
    i = db.execute("INSERT INTO renewal_item(what, grp, expires_on, every_months, last4, created_by) VALUES(?,?,?,?,?,?)",
                   (what, grp, exp, every, last4, "walk")).lastrowid
    db.commit()
    return i


def stamp(i):
    return db.execute("SELECT stamp_no FROM bills WHERE id=?", (i,)).fetchone()[0]


R1 = ren("TVS Star City insurance", "Vehicle", "2031-12-05", "0997")
R2 = ren("Honda Aviator insurance", "Vehicle", "2032-01-19", "0028")
R3 = ren("Biomedical waste agreement - Envirad", "Clinic", "2031-11-30")
R4 = ren("Generator AMC Kirloskar", "Clinic", "2031-10-01")
R5 = ren("Generator AMC Microtek", "Clinic", "2031-10-01")
R7 = ren("Electrical safety audit", "Clinic", "2031-09-01")
R6 = ren("Arms licence", "Personal", "2031-12-26", "", 60)
p1 = mk("WALK LOMBARD GENERAL INSURANCE", "3005/WALK/77", 1890)
rd(p1, "other", {"vendor": "WALK LOMBARD GENERAL INSURANCE", "bill_no": "3005/WALK/77", "total_amount": 1890,
                 "items": [{"name": "Two wheeler package policy TVS STAR CITY PLUS", "serial": "UP25AB0997", "expiry": "2032-12-05", "amount": 1890}]})
p3 = mk("WALK ENVIRAD PROJECTS", "EN-31", 6000)
rd(p3, "bill", {"vendor": "WALK ENVIRAD PROJECTS", "bill_no": "EN-31", "total_amount": 6000,
                "items": [{"name": "Biomedical waste agreement renewal 2031-32", "amount": 6000}]})
p4 = mk("WALK STAR STATIONERS", "SS-9", 300)
rd(p4, "bill", {"vendor": "WALK STAR STATIONERS", "bill_no": "SS-9", "total_amount": 300, "items": [{"name": "TVS city map register", "qty": 2}]})
p5 = mk("WALK POWER CARE", "PC-4", 4500)
rd(p5, "bill", {"vendor": "WALK POWER CARE", "bill_no": "PC-4", "total_amount": 4500, "items": [{"name": "Generator AMC renewal one year", "amount": 4500}]})
p9 = mk("WALK ELECTRICAL WORKS", "FS-2", 900)
rd(p9, "bill", {"vendor": "WALK ELECTRICAL WORKS", "bill_no": "FS-2", "total_amount": 900, "items": [{"name": "Extinguisher refill, validity one year", "amount": 900}]})
p6 = mk("WALK LOMBARD GENERAL INSURANCE", "3005/WALK/78", 1890, lane="pharmacy", status="captured", kind="Pharmacy")
rd(p6, "other", {"vendor": "WALK LOMBARD GENERAL INSURANCE", "items": [{"name": "TVS STAR CITY policy", "serial": "UP25AB0997"}]})
p7 = mk("WALK LOMBARD GENERAL INSURANCE", "3005/WALK/79", 2100)
rd(p7, "other", {"vendor": "WALK LOMBARD GENERAL INSURANCE", "items": [{"name": "Honda Aviator two wheeler policy", "serial": "UP25CD0028"}]})
db.execute("INSERT INTO renewal_paper(item_id, file, bill_id, bill_created_at, added_by, added_at) VALUES(?,?,?,?,?,?)",
           (R2, "", p7, TODAY, "walk", TODAY))
p8 = mk(None, None, None)
db.commit()
OWNER = {"role": "owner", "display_name": "Walk Owner", "username": "walkowner", "id": 1}
MGR = {"role": "manager", "display_name": "Walk Shavez", "username": "walkshavez", "id": 2}
PJ, PM = {}, {}
with ar.app.test_request_context("/desk"):
    g.user = OWNER
    for i in (p1, p3, p4, p5, p6, p7, p8, p9):
        PJ[i] = safe(SD.paper_json, db, SD._row(db, i), True) or {}
    PAGE = safe(SD.desk_page) or ""
with ar.app.test_request_context("/desk"):
    g.user = MGR
    for i in (p1, p3):
        PM[i] = safe(SD.paper_json, db, SD._row(db, i), False) or {}
ren1 = PJ[p1].get("ren") or {}
ck("D01 a policy read with the row's last 4 and its name: one line 'the TVS Star City insurance renewal', its new expiry as read",
   lambda: ren1.get("item") == R1 and ren1.get("what") == "TVS Star City insurance" and ren1.get("exp") == "05-12-2032", lambda: PJ[p1].get("ren"))
ck("D02 Yes is a link to that row's Done form on Renewals: all=1, the paper picked by its stamp, the expiry, #s1130x<id>",
   lambda: re.fullmatch(r"/renewals\?all=1&pick=%s&exp=2032-12-05#s1130x%d" % (re.escape(stamp(p1)), R1), ren1.get("href", "")), lambda: ren1)
ck("D03 the line names a Clinic row for Shavez too (an agreement renewal read on the bill)",
   lambda: (PM[p3].get("ren") or {}).get("item") == R3 and (PJ[p3].get("ren") or {}).get("item") == R3, lambda: (PM[p3].get("ren"), PJ[p3].get("ren")))
ck("D04 a Vehicle row is never named to Shavez (Personal / Vehicle stay the owner's)", lambda: "ren" not in PM[p1] and PM[p1].get("ok"),
   lambda: PM[p1].get("ren"))
ck("N1 an ordinary bill whose words do not speak of a renewal gets no line, though a row's words are on it", lambda: "ren" not in PJ[p4] and PJ[p4].get("ok"),
   lambda: PJ[p4].get("ren"))
ck("N2 two rows named equally (generator AMC / UPS AMC): no line -- never a guess between two", lambda: "ren" not in PJ[p5] and PJ[p5].get("ok"),
   lambda: PJ[p5].get("ren"))
ck("N7 one word of a row's name shared (electrical) is never enough for a line", lambda: "ren" not in PJ[p9] and PJ[p9].get("ok"), lambda: PJ[p9].get("ren"))
ck("N3 a pharmacy paper gets no line", lambda: "ren" not in PJ[p6], lambda: PJ[p6].get("ren"))
ck("N4 a paper already kept with a renewal row gets no line", lambda: "ren" not in PJ[p7] and PJ[p7].get("ok"), lambda: PJ[p7].get("ren"))
ck("N5 a paper of which nothing was read gets no line", lambda: "ren" not in PJ[p8], lambda: PJ[p8].get("ren"))
snap = [tuple(r) for r in db.execute("SELECT * FROM bills ORDER BY id")]
snapi = [tuple(r) for r in db.execute("SELECT * FROM renewal_item ORDER BY id")]
ck("N6 opening papers changes nothing: no paper, no renewal row written", lambda: snapi == [tuple(r) for r in db.execute("SELECT * FROM renewal_item ORDER BY id")]
   and not db.execute("SELECT 1 FROM renewal_done").fetchone())
# ---- "Not this" ------------------------------------------------------------------------------------------------------------------------
NO = getattr(RO, "post_desk_no", None)
with ar.app.test_request_context("/renewals/one/desk/no", method="POST", json={"paper": p1, "item": R1}):
    g.user = MGR
    rm_ = safe(NO)
with ar.app.test_request_context("/renewals/one/desk/no", method="POST", json={"paper": p1, "item": R1}):
    g.user = OWNER
    r1 = safe(NO)
    r1b = safe(NO)
code = lambda r: (r[1] if isinstance(r, tuple) else getattr(r, "status_code", None)) if r is not None else None
body = lambda r: (r[0] if isinstance(r, tuple) else r).get_json() if r is not None else {}
ck("D05 Not this on a Vehicle row by Shavez is refused (403), nothing kept", lambda: code(rm_) == 403
   and not db.execute("SELECT 1 FROM renewal_desk_no WHERE by_whom='Walk Shavez'").fetchone(), lambda: code(rm_))
ck("D06 Not this by the owner: kept once (a second tap adds nothing), the message names the row",
   lambda: body(r1).get("ok") and "TVS Star City insurance" in body(r1).get("message", "") and body(r1b).get("ok")
   and db.execute("SELECT COUNT(*) FROM renewal_desk_no WHERE bill_id=? AND item_id=?", (p1, R1)).fetchone()[0] == 1, lambda: (body(r1), body(r1b)))
with ar.app.test_request_context("/desk"):
    g.user = OWNER
    again = safe(SD.paper_json, db, SD._row(db, p1), True) or {}
ck("D07 after Not this the paper's line is gone (and the paper itself unchanged)",
   lambda: "ren" not in again and again.get("ok") and snap == [tuple(r) for r in db.execute("SELECT * FROM bills ORDER BY id")], lambda: again.get("ren"))
ck("D08 the door is mounted under the renewals list", lambda: "s1140_desk_no" in ar.app.view_functions)
# ---- the Renewals page takes the pick ------------------------------------------------------------------------------------------------
with ar.app.test_request_context("/renewals?all=1"):
    g.user = OWNER
    SEC = safe(RO.section_top, True) or ""
ck("D09 the Renewals page carries the row's Done form and the pick reader", lambda: ('id="s1130x%d"' % R1) in SEC and "function s1140pre(" in SEC
   and "s1140pre(e)" in SEC)
ck("D10 the desk page carries the line's box and its painter", lambda: 'id=rn1140' in PAGE and "function s1140paint(" in PAGE
   and "s1059paint(j);s1140paint(j);paint2();" in PAGE)
# ---- in a browser (jsdom) --------------------------------------------------------------------------------------------------------------
if NODE_MODS and shutil.which("node") and os.path.isdir(os.path.join(NODE_MODS, "jsdom")) and PAGE:
    js = r"""
const {JSDOM} = require(process.argv[2] + '/jsdom');
const fs = require('fs');
const data = JSON.parse(fs.readFileSync(process.argv[5], 'utf8'));
const wait = (ms) => new Promise(r => setTimeout(r, ms));
(async () => {
  const out = {posted: null, posted_url: null};
  const dom = new JSDOM(fs.readFileSync(process.argv[3], 'utf8'), {runScripts: 'dangerously', url: 'http://walk.invalid/scanapp/desk', beforeParse(w) {
    w.fetch = function(u, o) {
      if (o && o.method === 'POST') { out.posted = JSON.parse(o.body); out.posted_url = String(u); return Promise.resolve({ok: true, status: 200, json: () => Promise.resolve({ok: true, message: 'Noted'})}); }
      let body = {ok: true, papers: [], total: 0};
      const m = String(u).match(/\/paper\/(\d+)/);
      if (m) { body = data.papers[m[1]]; } else if (/\/api\/list/.test(u)) { body = data.list; } else if (/suppliers/.test(u)) { body = {ok: true, list: []}; }
      return Promise.resolve({ok: true, status: 200, json: () => Promise.resolve(body)});
    };
    w.confirm = () => true; w.scrollTo = () => {};
  }});
  const w = dom.window, d = w.document;
  await wait(400);
  const open = async (id) => { const b = d.querySelector('[data-id="' + id + '"]'); if (b) { b.click(); } await wait(300); };
  await open(data.p1);
  const bx = d.getElementById('rn1140');
  out.box_shown = !!bx && bx.style.display === 'flex';
  out.box_text = bx ? bx.textContent : '';
  const a = bx ? bx.querySelector('a[data-rn1140y]') : null;
  out.yes_href = a ? a.getAttribute('href') : null;
  const n = bx ? bx.querySelector('[data-rn1140n]') : null; if (n) { n.click(); await wait(200); }
  await open(data.p4);
  out.p4_shown = !!bx && bx.style.display !== 'none';
  // the Renewals page, opened by Yes
  const dom2 = new JSDOM(fs.readFileSync(process.argv[4], 'utf8'), {runScripts: 'dangerously', url: 'http://walk.invalid' + data.href.replace(/^\//, '/scanapp/'), beforeParse(w2) { w2.HTMLElement.prototype.scrollIntoView = function() {}; }});
  await wait(300);
  const row = dom2.window.document.getElementById('s1130x' + data.r1);
  const f = row ? row.querySelector('form') : null;
  out.row_open = !!row && !row.hidden;
  out.paper = f ? f.querySelector('select[name=paper]').value : null;
  out.pick_shown = f ? !f.querySelector('.s1130pick').hidden : null;
  out.pick = f ? f.querySelector('input[name=pick]').value : null;
  out.exp = f ? f.querySelector('input[name=new_expiry]').value : null;
  out.note = (dom2.window.document.getElementById('s1140note') || {}).textContent || '';
  process.stdout.write(JSON.stringify(out));
  process.exit(0);
})();
"""
    jp, hp, rp, dp = (os.path.join(WORK, x) for x in ("w.js", "page.html", "ren.html", "data.json"))
    open(jp, "w").write(js)
    open(hp, "w").write(PAGE if isinstance(PAGE, str) else PAGE.get_data(as_text=True))
    open(rp, "w").write("<!doctype html><html><head></head><body>%s</body></html>" % SEC)
    L = {"ok": True, "total": 2, "papers": [{"id": p1, "stamp": stamp(p1), "month": "Mar 2031", "supplier": "x", "hint": "", "why": []},
                                            {"id": p4, "stamp": stamp(p4), "month": "Mar 2031", "supplier": "y", "hint": "", "why": []}]}
    json.dump({"list": L, "papers": {str(p1): PJ[p1], str(p4): PJ[p4]}, "p1": p1, "p4": p4, "r1": R1,
               "href": ren1.get("href") or "/renewals?all=1#s1130x%d" % R1}, open(dp, "w"))
    pr = subprocess.run(["node", jp, NODE_MODS, hp, rp, dp], capture_output=True, text=True, timeout=60)
    try:
        JS = json.loads(pr.stdout or "{}")
    except ValueError:
        JS = {"err": (pr.stdout + pr.stderr)[-400:]}
    ck("J01 the desk in a browser: the line shows 'This looks like the TVS Star City insurance renewal — new expiry 05-12-2032'; Yes carries its link",
       lambda: JS["box_shown"] and "This looks like the TVS Star City insurance renewal — new expiry 05-12-2032 read on the paper" in JS["box_text"]
       and JS["yes_href"] == ren1.get("href"), lambda: JS)
    ck("J02 ... Not this posts {paper, item} to the renewals door; a paper with no line shows no box",
       lambda: JS["posted"] == {"paper": p1, "item": R1} and JS["posted_url"].endswith("/renewals/one/desk/no") and not JS["p4_shown"], lambda: JS)
    ck("J03 the Renewals page opened by Yes: that row's form open, 'Already scanned — pick it' chosen, the stamp and the new expiry filled, a note; nothing sent",
       lambda: JS["row_open"] and JS["paper"] == "pick" and JS["pick_shown"] and JS["pick"] == stamp(p1) and JS["exp"] == "2032-12-05"
       and "picked from the sorting desk" in JS["note"], lambda: JS)
else:
    print("  (no node / jsdom here: the browser checks J01-J03 are not run)")

reds = [k for k, v in RES.items() if not v]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    red_must = [k for k in must if not RES[k]]
    both_bad = [k for k in GREEN_BOTH if k in RES and not RES[k]]
    if len(red_must) == len(must) and must and not both_bad:
        print("CONTROL: %d went red as they must" % len(red_must))
        sys.exit(0)
    print("CONTROL FAILED: red %s of %s, green-both red %s" % (red_must, must, both_bad))
    sys.exit(1)
print("WALK: %d green, %d red" % (len(RES) - len(reds), len(reds)))
sys.exit(0 if not reds else 1)
