#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""scan_checks_s441.py -- kit S441_SCAN_RATE (session 287, 01-Oct-2026, D643 · F-666 · F-667). Lives in /root/shared:
the asset app (the scanning side) and the finance app (Purchase orders, "Scan ka kaam") both import it.

THE OWNER, 01-Oct-2026: staff never wait and never answer questions while scanning. The server checks AFTER the fact:
  * a FORGOTTEN PAGE is joined to its bill by itself -- the same person, within a few minutes, the same bill number (or a
    page with no bill header at all), and a page that does not look like the one before it. Both stamps resolve to the bill.
  * a SURE DOUBLE SCAN is set aside by itself -- the same supplier, the same bill-number digit tail and the amount within
    2%. The paper is kept (status 'rejected' + dup_of, exactly what S409's guard writes), never deleted, and so stays out
    of every count and every pack.
  * a NEAR MATCH, or a LIKELY WRONG LANE (a known pharmacy supplier scanned in the clinic lane), becomes ONE question on
    the existing "Scan ka kaam" list (Purchase orders), which Shavez AND reception both see. The first answer settles it,
    and who answered is shown.
  * the shared "Reception" login says once per sitting who is working (WHO_JS below); every stamp, order sent and
    arrival marked then carries that name.

THE RULES ARE S439's, COPIED IN, NOT IMPORTED. _bill_tails / _vendor_sim below are purchase_app._bill_tails_s439 and
purchase_app._vendor_sim_s439 with their constants, byte-for-byte in behaviour; the kit's walk holds the two against each
other over every vendor name and bill number on the box. Importing purchase_app (6,000 lines, a Flask blueprint, the
finance app's whole import tree) into the asset app's process is the risk this avoids -- the S313 precedent.

ONE WRITER PER DATABASE. Everything that writes assets.db here is called by the asset app (after each OCR read, on the
intake page, from its answer route, and by the installer's first pass). The finance app only READS the questions.

Standard library only. No patient name, no number, no secret (F-185).
"""
import datetime as _dt
import difflib as _difflib
import json as _json
import os as _os
import re as _re
import sqlite3 as _sqlite3

VERSION = "S441.3"   # S651 (D761): clearer() -- when two scans are one paper, the one with item lines is kept; S1101: one duplicate rule (same_paper)
FOLDED = "S1717"     # S1717 (c2g): every name in this file bound once; behaviour unchanged

# ------------------------------------------------------------------ the shared Reception login: who is working
WHO_SHARED_LOGINS = ("reception",)
WHO_NAMES = (("shivani", "Shivani"), ("alisha", "Alisha"), ("darpan", "Darpan"), ("sukhveer", "Sukhveer"), ("shavez", "Shavez"))
WHO_COOKIE = "clinic_who"
WHO_IDLE_SECONDS = 1800          # "remembered until 30 minutes idle"


def is_shared_login(username):
    return str(username or "").strip().lower() in WHO_SHARED_LOGINS


def who_name(cookies):
    """The person the shared login says is working (the cookie the picker sets), or None."""
    try:
        v = str((cookies or {}).get(WHO_COOKIE) or "").strip().lower()
    except Exception:                                          # noqa: BLE001
        return None
    for k, label in WHO_NAMES:
        if v == k:
            return label
    return None


def who_label(username, display_name, cookies):
    """What a stamp / an order / an answer records as WHO. A personal login: its own name, unchanged. The shared login:
    'Shivani (Reception)' when a name was chosen, else the login's own name as before."""
    if is_shared_login(username):
        n = who_name(cookies)
        if n:
            return "%s (Reception)" % n
    return display_name or username or ""


WHO_JS = r"""<script>/* S441 (D643): the shared Reception login -- "Kaun kaam kar raha hai?" once per sitting */
(function(){
 if(!window.WHO_SHARED||window.__whoS441)return; window.__whoS441=1;
 var NAMES=__NAMES__, CK="__COOKIE__", IDLE=__IDLE__;
 function get(){var m=document.cookie.match(new RegExp("(?:^|; )"+CK+"=([^;]*)"));var v=m?decodeURIComponent(m[1]):"";for(var i=0;i<NAMES.length;i++){if(NAMES[i][0]===v)return NAMES[i];}return null;}
 function dom(){var h=location.hostname||"";return /(^|\.)dr-manoj\.in$/.test(h)?"; domain=.dr-manoj.in":"";}
 function put(v,age){document.cookie=CK+"="+encodeURIComponent(v)+"; path=/; max-age="+age+"; samesite=lax"+dom()+(location.protocol==="https:"?"; secure":"");}
 function chip(p){var c=document.getElementById("who441");if(!c){c=document.createElement("div");c.id="who441";
   c.style.cssText="position:fixed;left:10px;bottom:14px;z-index:9998;background:#1f3864;color:#fff;border-radius:20px;padding:8px 14px;font:600 15px system-ui,sans-serif;box-shadow:0 2px 8px rgba(0,0,0,.3)";
   document.body.appendChild(c);}
  c.innerHTML="&#128100; "+p[1]+' &middot; <a href="#" style="color:#ffd76a">badlo</a>';
  c.lastChild.onclick=function(e){e.preventDefault();put("",0);ask();};}
 function ask(){if(document.getElementById("whoask441"))return;var o=document.createElement("div");o.id="whoask441";
  o.style.cssText="position:fixed;inset:0;z-index:9999;background:rgba(10,20,40,.92);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;padding:16px";
  var h='<div style="color:#fff;font:700 24px system-ui,sans-serif;margin-bottom:8px;text-align:center">Kaun kaam kar raha hai?</div>';
  NAMES.forEach(function(p){h+='<button type="button" data-k="'+p[0]+'" style="width:min(340px,90vw);min-height:64px;font:700 22px system-ui,sans-serif;border:0;border-radius:12px;background:#fff;color:#1f3864">'+p[1]+'</button>';});
  o.innerHTML=h;document.body.appendChild(o);
  Array.prototype.forEach.call(o.querySelectorAll("button"),function(b){b.onclick=function(){var k=b.getAttribute("data-k");put(k,IDLE);o.parentNode.removeChild(o);var p=get();if(p){chip(p);}try{window.dispatchEvent(new Event("clinicwho"));}catch(e){}};});}
 function touch(){var p=get();if(p){put(p[0],IDLE);chip(p);}else{var c=document.getElementById("who441");if(c)c.parentNode.removeChild(c);ask();}}
 var last=0;["click","touchstart","keydown"].forEach(function(ev){window.addEventListener(ev,function(){var n=Date.now();if(n-last>20000){last=n;touch();}},true);});
 document.addEventListener("visibilitychange",function(){if(!document.hidden)touch();});
 if(document.body){touch();}else{document.addEventListener("DOMContentLoaded",touch);}
})();</script>""".replace("__NAMES__", _json.dumps([list(p) for p in WHO_NAMES])).replace("__COOKIE__", WHO_COOKIE).replace("__IDLE__", str(WHO_IDLE_SECONDS))


def who_script(username):
    """The picker for a page served to the shared login; '' for everyone else."""
    return ("<script>window.WHO_SHARED=true;</script>" + WHO_JS) if is_shared_login(username) else ""


# ------------------------------------------------------------------ S439's rules, copied in (see the header)
S439_FY_RE = _re.compile(r"(?<!\d)20\d\d\s*[-/]\s*(?:20)?\d\d(?!\d)")
S439_STOP = frozenset(("PVT", "PRIVATE", "LTD", "LIMITED", "MS", "PL", "EXTN", "EXT", "AND", "CO", "THE",
                       "BAREILLY", "BAREILL", "BAREIL", "BAREI"))
S439_TRADE = ("PHARMACEUTICALS", "PHARMACEUTICAL", "PHARMA", "MEDICAL", "MEDICALS", "MEDICOS", "MEDICOSE", "AGENCIES",
              "AGENCY", "SURGICALS", "SURGICAL", "FORMULATIONS", "DISTRIBUTORS", "ENTERPRISES", "TRADERS", "SCIENTIFIC",
              "CHEMIST", "DRUGGIST", "DRUG", "HOUSE", "CENTRE", "AID", "WHOLE", "SALE", "WHOLESALE", "BROS", "STORES",
              "HEALTHCARE")
S439_BUYER = ("SANJEEVNI", "SANJEEVANI", "SANJIVANI")
S439_NAME_MIN = 0.80
S439_SIM_MIN = 0.70
_CITY_TAILS = ("BAREILLY", "BAREILL", "BAREIL", "BAREI", "BARE", "BAR", "BA")
_trade_memo = {}


def bill_tails(s):
    """= purchase_app._bill_tails_s439: the digit runs of a bill number, zeros dropped, the LAST run first."""
    t = str(s if s is not None else "")
    runs = [r.lstrip("0") for r in _re.findall(r"\d+", S439_FY_RE.sub(" ", t))]
    runs = [r for r in runs if r]
    if not runs:
        runs = [r for r in (x.lstrip("0") for x in _re.findall(r"\d+", t)) if r]
    if not runs:
        return []
    out = [runs[-1]]
    for r in reversed(runs[:-1]):
        if len(r) >= 3 and r not in out:
            out.append(r)
    return out


def _tok_sim(a, b):
    if a == b:
        return 1.0
    if len(a) >= 4 and len(b) >= 4 and (a.startswith(b) or b.startswith(a)):
        return 0.9
    return _difflib.SequenceMatcher(None, a, b).ratio()


def _trade_word(w):
    if w not in _trade_memo:
        _trade_memo[w] = (w in S439_TRADE) or any(_tok_sim(w, g) >= 0.85 for g in S439_TRADE)
    return _trade_memo[w]


def vendor_tokens(s):
    """= purchase_app._vendor_tokens_s439."""
    t = _re.sub(r"\bM\s*/\s*S\b\.?", " ", str(s or "").upper())
    out, run = [], ""
    for w in _re.findall(r"[A-Z]+", t):
        if len(w) == 1:
            run += w
            continue
        if len(run) > 1:
            out.append(run)
        run = ""
        out.append(w)
    if len(run) > 1:
        out.append(run)
    while len(out) > 1 and out[-1] in _CITY_TAILS:
        out.pop()
    return [w for w in out if w not in S439_STOP]


def vendor_sim(a, b):
    """= purchase_app._vendor_sim_s439, over token lists."""
    if not a or not b:
        return 0.0
    an = [t for t in a if not _trade_word(t)]
    bn = [t for t in b if not _trade_word(t)]
    if not an or not bn or max(_tok_sim(x, y) for x in an for y in bn) < S439_NAME_MIN:
        return 0.0

    def side(p, q):
        num = den = 0.0
        for t in p:
            w = 0.3 if _trade_word(t) else 1.0
            num += w * max(_tok_sim(t, u) for u in q)
            den += w
        return num / den
    return (side(a, b) + side(b, a)) / 2.0


def is_buyer(toks):
    """= purchase_app._is_buyer_s439."""
    for t in toks:
        if t.startswith(("SANJEEV", "SANJIV", "SANJEV")) or max(_tok_sim(t, x) for x in S439_BUYER) >= 0.8:
            return True
    return (not [t for t in toks if not _trade_word(t)]) and any(t.startswith("MEDICOS") for t in toks)


# ------------------------------------------------------------------ the pass
PAGE_MINUTES = 5                 # a forgotten page: scanned by the same person within this many minutes of its bill
SURE_PCT = 0.02                  # "the amount within 2%"
NEAR_DAYS = 30                   # a near match without a readable bill number is looked for this far back only
WINDOW_DAYS = 90                 # S409's own window
LANE_SIM = 0.85                  # a clinic-lane scan whose supplier is this close to a Marg pharmacy supplier is asked about
FP_SAME_PAPER = 6                # = asset_register.DUP_NEAR: coarse bits at or under which two images are the same paper
SETTLE_MINUTES = 10              # a scan with no OCR verdict is judged once it is this old
PAGES_FROM = _os.environ.get("S441_PAGES_FROM", "2026-10-01")   # pages are joined only for scans made under the new flow;
#                                 history keeps its one-page bills (the old flow's multi-page step existed, unseen -- F-667)
FIN_DB = _os.environ.get("FINANCE_DB_FOR_SCANS", "/root/finance/finance.db")

DDL = (
    "CREATE TABLE IF NOT EXISTS scan_check_s441 (bill_id INTEGER PRIMARY KEY, verdict TEXT NOT NULL, other_id INTEGER, "
    "detail TEXT, at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS scan_question (id INTEGER PRIMARY KEY AUTOINCREMENT, bill_id INTEGER NOT NULL, kind TEXT NOT NULL, "
    "cand_id INTEGER, detail TEXT, asked_at TEXT NOT NULL, answer TEXT, answered_by TEXT, answered_at TEXT, UNIQUE(bill_id, kind))",
)
BILL_COLS = (("scanned_by", "TEXT"), ("client_token", "TEXT"), ("page_of", "INTEGER"))


def now_ist():
    """The asset app's own clock convention (_now_ist: the server's local time, which is IST)."""
    return _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def ensure(db):
    have = {r[1] for r in db.execute("PRAGMA table_info(bills)")}
    for col, typ in BILL_COLS:
        if col not in have:
            db.execute("ALTER TABLE bills ADD COLUMN %s %s" % (col, typ))
    for d in DDL:
        db.execute(d)
    db.execute("CREATE INDEX IF NOT EXISTS ix_bills_client_token ON bills(client_token)")


def _f(v):
    try:
        return None if v in (None, "") else float(v)
    except (TypeError, ValueError):
        return None


def _amount_close(a, b):
    a, b = _f(a), _f(b)
    if a is None or b is None or a <= 0 or b <= 0:
        return False
    return abs(a - b) <= SURE_PCT * max(a, b) + 0.005


def _amounts_differ(a, b):
    """S826 (F-1378, the owner 14-Nov-2026): both amounts read and more than 2% apart -- two papers (a revised bill, a second
    bill), never a double. An amount not read is not a difference."""
    a, b = _f(a), _f(b)
    if a is None or b is None or not (0 < a < 1e12) or not (0 < b < 1e12):   # nan / inf / zero / negative: not a difference
        return False
    return not _amount_close(a, b)


def _s1101_settle_826(db, who="server (S826)"):   # S1717: the first body, under the name the next layer calls
    """S826: a twin question still open whose two scans carry amounts more than 2% apart is settled 'different' (both kept) and
    recorded -- such a pair is never asked about. Returns how many were settled. Does not commit."""
    n = 0
    for q in db.execute("SELECT q.id AS qid, q.bill_id, q.cand_id, b.total_amount AS ba, c.total_amount AS ca FROM scan_question q "
                        "JOIN bills b ON b.id=q.bill_id JOIN bills c ON c.id=q.cand_id WHERE q.kind='twin' AND q.answer IS NULL "
                        "AND b.status<>'rejected' AND c.status<>'rejected'").fetchall():
        if not _amounts_differ(q[3], q[4]):
            continue
        cur = db.execute("UPDATE scan_question SET answer='different', answered_by=?, answered_at=? WHERE id=? AND answer IS NULL",
                         (who, now_ist(), q[0]))
        if cur.rowcount:
            db.execute("UPDATE bills SET dup_flag='no' WHERE id=? AND (dup_flag IS NULL OR dup_flag IN ('','maybe'))", (q[1],))
            _audit(db, q[1], "not_duplicate", {"cand": q[2], "how": "S826: the two amounts differ by more than 2%"}, who)
            n += 1
    return n


def _ham(a, b):
    try:
        if not a or not b or len(a) != len(b):
            return 64
        return bin(int(a, 16) ^ int(b, 16)).count("1")
    except (TypeError, ValueError):
        return 64


def _when(s):
    try:
        return _dt.datetime.strptime(str(s or "")[:16].replace("T", " "), "%Y-%m-%d %H:%M")
    except ValueError:
        return None


def _at(b):
    """When a scan was made: submitted_at (the asset app writes it in IST); created_at is SQLite's UTC default."""
    return _when(b["submitted_at"]) or ((_when(b["created_at"]) + _dt.timedelta(hours=5, minutes=30)) if _when(b["created_at"]) else None)


def _person(b):
    return (b["scanned_by"] or b["submitted_by"] or "").strip().lower()


def _audit(db, bid, action, detail, who="server (S441)"):
    try:
        db.execute("INSERT INTO bill_audit(bill_id, at, who, action, detail) VALUES(?,?,?,?,?)",
                   (bid, now_ist(), who, action, _json.dumps(detail or {}, ensure_ascii=False)[:500]))
    except _sqlite3.Error:
        pass


def _verdict(db, bid, verdict, other=None, detail=""):
    db.execute("INSERT OR REPLACE INTO scan_check_s441 (bill_id, verdict, other_id, detail, at) VALUES (?,?,?,?,?)",
               (bid, verdict, other, str(detail)[:300], now_ist()))


def _fin_ro(path=None):
    p = path or FIN_DB
    try:
        if not p or not _os.path.exists(p):
            return None
        con = _sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=2)
        con.execute("SELECT 1")
        return con
    except Exception:                                          # noqa: BLE001
        return None


def _finance_facts(fin_path=None):
    """(the Marg pharmacy suppliers as token lists, the scans S439 has linked to a Marg bill). Empty when unreachable."""
    sup, linked = [], set()
    con = _fin_ro(fin_path)
    if con is None:
        return sup, linked
    try:
        seen = set()
        for (s,) in con.execute("SELECT DISTINCT supplier FROM purchase_bill WHERE supplier IS NOT NULL"):
            toks = vendor_tokens(s)
            key = " ".join(toks)
            if toks and key not in seen:
                seen.add(key)
                sup.append((s, toks))
        for (a,) in con.execute("SELECT asset_bill_id FROM purchase_scan_link"):
            linked.add(int(a))
    except _sqlite3.Error:
        pass
    finally:
        con.close()
    return sup, linked


def _settled(b, now):
    """OCR has spoken: read / empty / failed, or no OCR at all and the scan is old enough."""
    st = b["ocr_status"]
    if st in ("read", "empty", "failed"):
        return True
    if st == "reading":
        w = _at(b)
        return bool(w and now - w > _dt.timedelta(minutes=60))      # a read lost to a restart
    w = _at(b)
    return bool(w and now - w > _dt.timedelta(minutes=SETTLE_MINUTES))


MERGE_PY = _os.environ.get("S441_MERGE_PY", "/root/wa/venv/bin/python3")      # has pypdf (S440's gate proves it)
_MERGE_SRC = ("import sys\nfrom pypdf import PdfReader, PdfWriter\nw = PdfWriter()\n"
              "for src in sys.argv[2:]:\n    [w.add_page(p) for p in PdfReader(src).pages]\n"
              "w.write(open(sys.argv[1], 'wb'))\n")


def _merge_pdf(upload_dir, head, page):
    """The forgotten page appended to its bill's PDF, as a NEW stored file (both originals stay). pypdf in this process,
    else the venv python's. None when it cannot be done (not two PDFs) -- the link alone then carries the page."""
    if not upload_dir or not head["source_stored"] or not page["source_stored"]:
        return None
    if not (head["source_stored"].lower().endswith(".pdf") and page["source_stored"].lower().endswith(".pdf")):
        return None
    import secrets as _secrets                                 # noqa: PLC0415
    name = "bill_%s.pdf" % _secrets.token_hex(8)
    dst = _os.path.join(upload_dir, name)
    srcs = [_os.path.join(upload_dir, head["source_stored"]), _os.path.join(upload_dir, page["source_stored"])]
    try:
        from pypdf import PdfReader, PdfWriter                 # noqa: PLC0415
        w = PdfWriter()
        for src in srcs:
            for pg in PdfReader(src).pages:
                w.add_page(pg)
        with open(dst, "wb") as fh:
            w.write(fh)
        return name
    except ImportError:
        pass
    except Exception:                                          # noqa: BLE001
        return None
    try:
        import subprocess as _sp                               # noqa: PLC0415
        if _os.path.exists(MERGE_PY):
            r = _sp.run([MERGE_PY, "-c", _MERGE_SRC, dst] + srcs, capture_output=True, timeout=60)
            if r.returncode == 0 and _os.path.exists(dst) and _os.path.getsize(dst) > 0:
                return name
    except Exception:                                          # noqa: BLE001
        pass
    return None


def _join_page(db, page, head, upload_dir, why):
    merged = _merge_pdf(upload_dir, head, page)
    if merged:
        _audit(db, head["id"], "s441_page_merged", {"page": page["id"], "page_stamp": page["stamp_no"], "before": head["source_stored"], "after": merged})
        db.execute("UPDATE bills SET source_stored=? WHERE id=?", (merged, head["id"]))
    if head["total_amount"] in (None, "") and page["total_amount"] not in (None, ""):
        db.execute("UPDATE bills SET total_amount=? WHERE id=?", (page["total_amount"], head["id"]))   # the total sits on the last page
    db.execute("UPDATE bills SET status='rejected', page_of=?, reject_reason=?, approved_by=?, approved_at=? WHERE id=?",
               (head["id"], "page 2 of %s (joined automatically)" % (head["stamp_no"] or "#%d" % head["id"]),
                "server (S441 forgotten page)", now_ist(), page["id"]))
    _audit(db, page["id"], "s441_page_joined", {"to": head["id"], "to_stamp": head["stamp_no"], "how": why, "merged": bool(merged)})
    _verdict(db, page["id"], "page", head["id"], why)


def _set_aside(db, dup, first, why):
    db.execute("UPDATE bills SET status='rejected', dup_of=?, dup_flag='yes', dup_why=?, reject_reason=?, approved_by=?, approved_at=? WHERE id=?",
               (first["id"], why, "duplicate of %s" % (first["stamp_no"] or "#%d" % first["id"]), "server (S441 double-scan rule)", now_ist(), dup["id"]))
    _audit(db, dup["id"], "duplicate", {"of": first["id"], "of_stamp": first["stamp_no"], "how": why, "kit": "S441"})
    _verdict(db, dup["id"], "double", first["id"], why)


# ------------------------------------------------------------------ S651 (D761): when two scans are one paper, keep the clearer
# The owner, 22-Oct-2026 (F-992, Kedar A000211: the bottom-total scan kept, the whole bill set aside): the scan with item lines is
# kept over one with none. Only in the clinic's own lanes (the pharmacy lane's copies are the Sanjeevni side's: its order list
# already reads the clearer copy), both scans read, of the same kind, document kind, person and month, and only when the scan that
# would be given up is UNTOUCHED -- not approved or set aside, no joined pages, not a rescan and none of its own, no other copy
# pointing at it, no record of the scan app on it (a machine, a procedure-room line, stationery, a warranty, a payment, an X-ray
# mark ...), nothing a person did to it after the scan, and no link in the finance database (read only; when that database cannot
# be read, nothing is swapped).
D761_BLOCK = ("desk_", "d664_", "d710_", "challan", "payment", "paid", "machine_link", "subgroup", "kind", "pe_who", "to_accountant",
              "doc_kind", "mixed", "rescan", "blur_kept", "not_duplicate", "s441_page", "s441_answer", "paper_deleted", "kept_clearer",
              "relane", "month")
D761_REF_OK = ("bills", "bill_items", "bill_audit", "claude_reading", "scan_lie", "scan_check_s441", "scan_question")
D761_FIN_COLS = ("asset_bill_id", "scan_bill_id", "scan_id", "done_bill_id")     # a scan's id (read from the live schema, 25-Oct)
D761_FIN_REFS = ("scan_ref", "stamp")                                            # a scan's stamp (or id) as text
D761_FIN_KNOWN = D761_FIN_COLS + D761_FIN_REFS + ("scan_norm", "scan_name", "scan_at")   # every column named *scan* the finance db has
D761_NOT_LANES = ("pharmacy",)


def _c(r, k):
    try:
        return r[k] if k in r.keys() else None
    except Exception:                                          # noqa: BLE001
        return None


def _q(name):
    return '"%s"' % str(name).replace('"', '""')


def _n_items(db, bid):
    return db.execute("SELECT COUNT(*) FROM bill_items WHERE bill_id=?", (bid,)).fetchone()[0]


def _held_here(db, bid, other):
    """Why the scan app itself holds this scan (a reason), or ''."""
    for col in ("page_of", "rescan_of"):
        if db.execute("SELECT 1 FROM bills WHERE %s=? LIMIT 1" % col, (bid,)).fetchone():
            return "another scan is its %s" % col
    if db.execute("SELECT 1 FROM bills WHERE dup_of=? AND id<>? LIMIT 1", (bid, other)).fetchone():
        return "another copy points at it"
    for (act,) in db.execute("SELECT action FROM bill_audit WHERE bill_id=?", (bid,)):
        if str(act or "").startswith(D761_BLOCK):
            return "a person's step on it (%s)" % act
    names = [t for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    if "xray_mark" in names and db.execute("SELECT 1 FROM xray_mark WHERE kind='paper' AND ref_id=? AND removed_at='' LIMIT 1", (bid,)).fetchone():
        return "an X-ray mark on it"
    for t in names:
        if t in D761_REF_OK or t.startswith("sqlite_"):
            continue
        for col in [r[1] for r in db.execute("PRAGMA table_info(%s)" % _q(t))]:
            if col == "bill_id" or col.endswith("_bill_id"):
                if db.execute("SELECT 1 FROM %s WHERE %s=? LIMIT 1" % (_q(t), _q(col)), (bid,)).fetchone():
                    return "a record on it (%s)" % t
    return ""


def _held_in_finance(bid, fin_path=None, stamp=None):
    """Why the finance database holds this scan (a reason), '' when it does not -- None when it cannot be read, or when it has a
    column named *scan* this rule does not know (a link it could not see)."""
    con = _fin_ro(fin_path)
    if con is None:
        return None
    try:
        refs = [str(bid)] + ([str(stamp)] if stamp else [])
        for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
            for col in [r[1] for r in con.execute("PRAGMA table_info(%s)" % _q(t))]:
                if "scan" in col.lower() and col not in D761_FIN_KNOWN:
                    return None
                if col in D761_FIN_COLS:
                    if con.execute("SELECT 1 FROM %s WHERE %s=? LIMIT 1" % (_q(t), _q(col)), (bid,)).fetchone():
                        return "linked in the finance database (%s)" % t
                elif col in D761_FIN_REFS:
                    if con.execute("SELECT 1 FROM %s WHERE CAST(%s AS TEXT) IN (%s) LIMIT 1" % (_q(t), _q(col), ",".join("?" * len(refs))), refs).fetchone():
                        return "named in the finance database (%s)" % t
        return ""
    except _sqlite3.Error:
        return None
    finally:
        con.close()


def _same(a, b):
    return (a or "") == (b or "")


def clearer(db, keep, drop, fin_path=None):
    """D761: the pair as it should be set -- (keep, drop, why). Swapped (the fuller scan kept) only when `drop` has item lines,
    `keep` has none, and every condition above holds; `why` then says so, else None. Never raises; writes nothing."""
    try:
        if keep is None or drop is None or keep["id"] == drop["id"]:
            return keep, drop, None
        k = db.execute("SELECT * FROM bills WHERE id=?", (keep["id"],)).fetchone()
        d = db.execute("SELECT * FROM bills WHERE id=?", (drop["id"],)).fetchone()
        if k is None or d is None:
            return keep, drop, None
        nk, nd = _n_items(db, k["id"]), _n_items(db, d["id"])
        if nk or not nd:
            return keep, drop, None
        if k["status"] not in ("draft", "captured") or d["status"] not in ("draft", "captured"):
            return keep, drop, None
        lane = k["lane"] or "clinic"
        if lane != (d["lane"] or "clinic") or lane in D761_NOT_LANES:
            return keep, drop, None
        if _c(k, "ocr_status") not in ("read", "empty") or _c(d, "ocr_status") != "read":
            return keep, drop, None
        for col in ("kind", "doc_kind", "pe_who"):
            if not _same(_c(k, col), _c(d, col)):
                return keep, drop, None
        if not _same(_c(k, "bill_month"), _c(d, "bill_month")):        # K1 M2: a month confirmed on either is never lost
            return keep, drop, None
        if _c(k, "page_of") or _c(d, "page_of") or _c(k, "rescan_of") or _c(d, "rescan_of"):
            return keep, drop, None
        if _held_here(db, k["id"], d["id"]):
            return keep, drop, None
        if _held_in_finance(k["id"], fin_path, k["stamp_no"]) != "":
            return keep, drop, None
        return drop, keep, "D761: the clearer scan kept -- %s has %d item line%s, %s none" % (
            d["stamp_no"] or "#%d" % d["id"], nd, "" if nd == 1 else "s", k["stamp_no"] or "#%d" % k["id"])
    except Exception:                                          # noqa: BLE001
        return keep, drop, None


def settle_swap(db, kept_id, gone_id, who="server (D761)"):
    """After a D761 swap: the kept scan's amber and open question about the scan set aside are closed, and its verdict that
    pointed at it reads 'clear' -- so no later tap can set the kept scan aside onto the one already set aside."""
    db.execute("UPDATE bills SET dup_flag='no' WHERE id=? AND dup_flag='maybe' AND dup_cand=?", (kept_id, gone_id))
    try:
        db.execute("UPDATE scan_question SET answer='same', answered_by=?, answered_at=? WHERE answer IS NULL AND kind='twin' AND "
                   "((bill_id=? AND cand_id=?) OR (bill_id=? AND cand_id=?))", (who, now_ist(), kept_id, gone_id, gone_id, kept_id))
        db.execute("UPDATE scan_check_s441 SET verdict='clear', other_id=NULL, detail=? WHERE bill_id=? AND other_id=? "
                   "AND verdict IN ('double','twin_q')", ("kept; %d set aside (D761)" % gone_id, kept_id, gone_id))
    except _sqlite3.Error:
        pass


def _ask(db, bid, kind, cand, detail):
    cur = db.execute("INSERT OR IGNORE INTO scan_question (bill_id, kind, cand_id, detail, asked_at) VALUES (?,?,?,?,?)",
                     (bid, kind, cand, str(detail)[:300], now_ist()))
    if cur.rowcount:
        _audit(db, bid, "s441_question", {"kind": kind, "cand": cand, "detail": detail})
    return bool(cur.rowcount)


def _s1091_refused_pair_before(db, a, b):   # S1717: the first body, under the name the next layer calls
    """A person already said these two are different papers (S409's 'Not duplicate' or an S441 answer)."""
    r = db.execute("SELECT 1 FROM scan_question WHERE kind='twin' AND answer='different' AND "
                   "((bill_id=? AND cand_id=?) OR (bill_id=? AND cand_id=?))", (a, b, b, a)).fetchone()
    return bool(r)


def run_pass(db, only=None, upload_dir=None, fin_path=None, now=None, limit_days=WINDOW_DAYS):
    """One pass over the scans of the last 90 days that have not been judged yet (or only bill `only`). Writes assets.db
    through `db` (the asset app's own connection) and commits. Returns the counts."""
    ensure(db)
    try:
        settle_differing_s826(db)                                # S826 (F-1378): a pair of two amounts is never left asked
    except _sqlite3.Error:
        pass
    now = now or _dt.datetime.now()
    since = (now.date() - _dt.timedelta(days=limit_days)).isoformat()
    db.row_factory = _sqlite3.Row
    rows = [dict(r) for r in db.execute("SELECT * FROM bills WHERE stamp_no IS NOT NULL AND "
                                        "substr(COALESCE(submitted_at, created_at, ''),1,10)>=? ORDER BY id", (since,))]
    done = {r[0] for r in db.execute("SELECT bill_id FROM scan_check_s441")}
    suppliers, linked = _finance_facts(fin_path)
    out = dict(checked=0, page=0, double=0, twin=0, lane=0, clear=0, waiting=0)
    by_id = {r["id"]: r for r in rows}
    toks = {r["id"]: vendor_tokens(r["vendor"]) for r in rows}
    tails = {r["id"]: bill_tails(r["bill_no"]) for r in rows}
    for b in rows:
        if only is not None and b["id"] != only:
            continue
        if b["id"] in done or b["status"] == "rejected" or b["page_of"]:
            continue
        if not _settled(b, now):
            out["waiting"] += 1
            continue
        out["checked"] += 1
        done.add(b["id"])
        bw = _at(b)
        lane = b["lane"] or "clinic"
        tb, vb = tails[b["id"]], toks[b["id"]]
        no_header = not (b["vendor"] or "").strip() and not (b["bill_no"] or "").strip()
        # 1 -- a forgotten page: the same person, minutes before, the same lane, the same bill number or no header here
        joined = False
        _st754 = _s754_statement(db, b)                         # S754: a complete statement is never a page
        for a in (reversed(rows) if (str(b["submitted_at"] or "")[:10] >= PAGES_FROM and _st754 != "whole") else ()):
            if a["id"] >= b["id"]:
                continue
            aw = _at(a)
            if not aw or not bw:
                continue
            gap = bw - aw
            if gap > _dt.timedelta(minutes=PAGE_MINUTES):
                break
            if gap < _dt.timedelta(0):
                continue
            head = by_id.get(a["page_of"]) if a["page_of"] else a
            if head is None or head["status"] == "rejected":
                continue
            if _st754 == "continued" and str(head.get("kind") or "") != "Summary":
                continue                                            # S754: a statement's continued page joins a Summary only
            if _person(a) != _person(b) or (a["lane"] or "clinic") != lane:
                continue
            same_no = bool(tb and set(tb) & set(tails[head["id"]] + tails[a["id"]]))
            if not (same_no or (no_header and (b["total_amount"] not in (None, "") or b["ocr_status"] == "read"))):
                continue
            if _ham(a["fpc"], b["fpc"]) <= FP_SAME_PAPER:          # the same paper again: not a page (S409 / the double rule)
                continue
            _join_page(db, b, head, upload_dir, "same person within %d min, %s" % (PAGE_MINUTES, "same bill number" if same_no else "no bill header"))
            b.update(status="rejected", page_of=head["id"])
            out["page"] += 1
            joined = True
            break
        if joined:
            continue
        # 2 -- a sure double / 3 -- a near match: S1101 -- ONE rule decides (same_paper, at the foot of this file)
        best_sure, best_near, near_why = None, None, ""
        for a in rows:
            if a["id"] == b["id"] or a["status"] == "rejected" or a["page_of"]:
                continue
            if a["id"] > b["id"] and a["id"] not in done:
                continue                                            # a later scan is judged on its own turn
            same_tail = bool(set(tb) & set(tails[a["id"]]))
            if not (same_tail or _amount_close(a["total_amount"], b["total_amount"])):
                continue
            if b["dup_flag"] == "no" or _refused_pair(db, a["id"], b["id"]):
                continue
            verdict, why = same_paper(db, a, b)
            if verdict == "one":
                if best_sure is None or a["id"] < best_sure["id"]:
                    best_sure = a
            elif verdict == "ask":
                aw = _at(a)
                if not same_tail and not (aw and bw and abs((bw - aw).days) <= NEAR_DAYS):
                    continue                                        # with no bill number in common, looked for 30 days back only
                if best_near is None or a["id"] < best_near["id"]:
                    best_near, near_why = a, why
        if best_sure is not None:
            keep, drop = best_sure, b
            if b["id"] in linked and best_sure["id"] not in linked:
                keep, drop = b, best_sure                        # the scan S439 linked to a Marg bill is the one kept
            keep, drop, why761 = clearer(db, keep, drop, fin_path)     # S651 (D761): the clearer scan kept
            if drop["status"] == "approved":                     # an approved clinic bill is never set aside by a rule
                if _ask(db, b["id"], "twin", best_sure["id"], "same supplier, bill number and amount -- one is approved"):
                    out["twin"] += 1
                _verdict(db, b["id"], "twin_q", best_sure["id"], "sure, but approved")
            else:
                _set_aside(db, drop, keep, "S441 sure: the S1101 rule -- the same dealer, bill number and amount" + ("; " + why761 if why761 else ""))
                if why761:
                    settle_swap(db, keep["id"], drop["id"])
                drop.update(status="rejected", dup_of=keep["id"])
                out["double"] += 1
                if drop["id"] != b["id"]:
                    _verdict(db, b["id"], "clear", None, "kept; %d set aside" % drop["id"])
            continue
        if best_near is not None:
            if _ask(db, b["id"], "twin", best_near["id"], "near: %s / %s / %s -- %s" % (
                    (b["vendor"] or "-")[:40], (b["bill_no"] or "-")[:20], b["total_amount"], near_why)):
                out["twin"] += 1
            _verdict(db, b["id"], "twin_q", best_near["id"], "near match")
            continue
        # 4 -- a likely wrong lane: a known Marg pharmacy supplier, scanned in the clinic lane, not yet approved
        if lane == "clinic" and b["status"] == "draft" and vb and suppliers and not is_buyer(vb) \
                and s1101_class(db, b) not in ("statement", "estimate"):      # S1106 (A-D219): a statement moves, an estimate stays
            top, sc = None, 0.0
            for name, st in suppliers:
                s_ = vendor_sim(vb, st)
                if s_ > sc:
                    top, sc = name, s_
            if top is not None and sc >= LANE_SIM:
                known_clinic = any(a["id"] != b["id"] and (a["lane"] or "clinic") == "clinic" and a["status"] == "approved"
                                   and toks[a["id"]] and vendor_sim(toks[a["id"]], vb) >= S439_SIM_MIN for a in rows)
                if not known_clinic:                             # the owner has never approved this supplier as a clinic bill
                    if _ask(db, b["id"], "lane", None, "the supplier looks like Marg's %s (%.2f)" % (top, sc)):
                        out["lane"] += 1
                    _verdict(db, b["id"], "lane_q", None, top)
                    continue
        _verdict(db, b["id"], "clear")
        out["clear"] += 1
    db.commit()
    return out


# ------------------------------------------------------------------ the questions, read by Purchase orders and answered in the asset app
def open_questions(adb, days=60):
    """[{q, kind, bill: {...}, cand: {...} or None, asked_at}] -- the questions nobody has answered (assets.db, read only)."""
    out = []
    try:
        adb.row_factory = _sqlite3.Row
        since = (_dt.date.today() - _dt.timedelta(days=days)).isoformat()
        qs = adb.execute("SELECT * FROM scan_question WHERE answer IS NULL AND substr(asked_at,1,10)>=? ORDER BY id", (since,)).fetchall()
        for q in qs:
            b = adb.execute("SELECT * FROM bills WHERE id=?", (q["bill_id"],)).fetchone()
            if b is None or (b["status"] == "rejected" and q["kind"] == "twin") or b["page_of"]:
                continue
            c = adb.execute("SELECT * FROM bills WHERE id=?", (q["cand_id"],)).fetchone() if q["cand_id"] else None
            out.append(dict(q=q["id"], kind=q["kind"], asked_at=q["asked_at"], detail=q["detail"], bill=_brief(b), cand=_brief(c) if c else None))
    except _sqlite3.Error:
        return []
    return out


def answered_recent(adb, days=2):
    out = []
    try:
        adb.row_factory = _sqlite3.Row
        since = (_dt.date.today() - _dt.timedelta(days=days)).isoformat()
        for q in adb.execute("SELECT q.*, b.stamp_no FROM scan_question q JOIN bills b ON b.id=q.bill_id WHERE q.answer IS NOT NULL "
                             "AND substr(q.answered_at,1,10)>=? ORDER BY q.answered_at DESC LIMIT 30", (since,)):
            out.append(dict(q=q["id"], kind=q["kind"], stamp=q["stamp_no"], answer=q["answer"], by=q["answered_by"], at=(q["answered_at"] or "")[11:16]))
    except _sqlite3.Error:
        return []
    return out


def _brief(b):
    return dict(id=b["id"], stamp=b["stamp_no"] or "#%d" % b["id"], vendor=b["vendor"] or "", bill_no=b["bill_no"] or "",
                amount=b["total_amount"], lane=b["lane"] or "clinic", status=b["status"], by=(b["scanned_by"] or b["submitted_by"] or ""),
                at=(b["submitted_at"] or b["created_at"] or "")[:16])


ANSWERS = {"twin": ("same", "different"), "lane": ("pharmacy", "stay")}


def _s1091_answer_before(db, qid, ans, who):   # S1717: the first body, under the name S1091 calls
    """The first answer settles it. -> (ok, message). twin/same: the newer paper set aside as a duplicate of the other;
    twin/different: both kept (and S409's amber, if any, cleared). lane/pharmacy: the draft moves to the pharmacy lane
    (captured); lane/stay: nothing moves."""
    ensure(db)
    db.row_factory = _sqlite3.Row
    q = db.execute("SELECT * FROM scan_question WHERE id=?", (qid,)).fetchone()
    if q is None:
        return False, "no_such_question"
    if q["answer"]:
        return True, "already: %s (%s)" % (q["answer"], q["answered_by"] or "")
    if ans not in ANSWERS.get(q["kind"], ()):
        return False, "bad_answer"
    b = db.execute("SELECT * FROM bills WHERE id=?", (q["bill_id"],)).fetchone()
    if b is None:
        return False, "no_such_bill"
    cur = db.execute("UPDATE scan_question SET answer=?, answered_by=?, answered_at=? WHERE id=? AND answer IS NULL", (ans, who, now_ist(), qid))
    if not cur.rowcount:
        db.commit()
        return True, "already"
    if q["kind"] == "twin":
        c = db.execute("SELECT * FROM bills WHERE id=?", (q["cand_id"],)).fetchone()
        if ans == "same" and c is not None and _amounts_differ(b["total_amount"], c["total_amount"]):
            db.execute("UPDATE scan_question SET answer='different', answered_by=? WHERE id=?", ((who or "")[:60] + " -- S826: the amounts differ, both kept", qid))
            db.execute("UPDATE bills SET dup_flag='no' WHERE id=? AND (dup_flag IS NULL OR dup_flag IN ('','maybe'))", (b["id"],))
            _audit(db, b["id"], "not_duplicate", {"cand": q["cand_id"], "how": "S826: answered same, but the two amounts differ by more than 2% -- both kept"}, who)
        elif ans == "same" and c is not None:
            keep, drop = (c, b) if c["id"] < b["id"] else (b, c)
            if drop["status"] == "approved":
                keep, drop = drop, keep
            keep, drop, why761 = clearer(db, keep, drop)               # S651 (D761): the clearer scan kept
            if drop["status"] != "rejected" and drop["status"] != "approved" and keep["status"] != "rejected":   # S651: never onto a set-aside
                _set_aside(db, drop, keep, "S441 person: the same paper (%s)" % who + ("; " + why761 if why761 else ""))
                if why761:
                    settle_swap(db, keep["id"], drop["id"])
        else:
            db.execute("UPDATE bills SET dup_flag='no' WHERE id=? AND (dup_flag IS NULL OR dup_flag IN ('','maybe'))", (b["id"],))
            _audit(db, b["id"], "not_duplicate", {"cand": q["cand_id"], "how": "S441 Scan ka kaam"}, who)
    elif q["kind"] == "lane" and ans == "pharmacy" and b["status"] == "draft":
        db.execute("UPDATE bills SET lane='pharmacy', kind='Pharmacy', status='captured' WHERE id=?", (b["id"],))
        _audit(db, b["id"], "relane", {"from": b["lane"] or "clinic", "to": "pharmacy", "status": "captured", "via": "S441 Scan ka kaam"}, who)
    _audit(db, b["id"], "s441_answer", {"q": qid, "kind": q["kind"], "answer": ans}, who)
    db.commit()
    return True, "ok"


# ------------------------------------------------------------------ S754 (08-Nov-2026, the Scan App chat's session 409, kit S754_SUMMARY_RECOGNISE)
# THE FORGOTTEN-PAGE RULE (check 1) never joins a COMPLETE STATEMENT to the scan before it. B-0296 (L.K. Drug House's sales statement,
# no seller name printed, so no vendor and no bill number read) was joined to Janta's B-0295 as its 'page 2' because it was scanned a
# minute later by the same person. A paper is a complete statement when it is a Summary (kind 'Summary' / doc_kind 'summary') whose
# reading does not say it only continues a table, or when its reading carries two or more numbered bill lines and a total. A page that
# only continues a statement's table (no heading, no seller, no buyer block: the reading's 'continued' true) may still join -- a Summary
# head only. Every other paper is judged exactly as before. Read from assets.db's claude_reading; never raises.

def _s754_reading(db, bid):
    try:
        r = db.execute("SELECT ok, doc_kind, data FROM claude_reading WHERE bill_id=?", (bid,)).fetchone()
    except _sqlite3.Error:
        return None
    if not r or not r[0]:
        return None
    try:
        d = _json.loads(r[2]) if r[2] else {}
    except ValueError:
        return None
    return d if isinstance(d, dict) else None


def _s754_statement(db, b):
    """None (not a statement: the rule as before) | 'whole' (never joined) | 'continued' (may join a Summary head)."""
    try:
        d = _s754_reading(db, b["id"]) or {}
        summary = (str(b.get("kind") or "") == "Summary" or str(b.get("doc_kind") or "") == "summary"
                   or (d.get("doc_kind") == "summary" and d.get("is_summary") is not False))
        if summary and d.get("continued") is True:
            return "continued"
        if summary:
            return "whole"
        lines = d.get("lines") if isinstance(d.get("lines"), list) else []
        nos = [ln for ln in lines if isinstance(ln, dict) and ln.get("kind") == "bill" and str(ln.get("no") or "").strip()]
        if len(nos) >= 2 and (_f(d.get("total_bills")) is not None or _f(d.get("closing")) is not None):
            return "whole"
        return None
    except Exception:                                          # noqa: BLE001
        return None
# ------------------------------------------------------------------ S754 end


# ---- S1091 (04-Dec-2026, the Scan App chat's session 605, kit S1091_STATEMENT_NOT_BILL; Sanjeevni S612's ask, his word 11:12) ----
#  THE FAULT (03-Dec, 13 November statements scanned 17:56-19:40): a dealer's month STATEMENT and that month's only BILL carry the
#  same dealer and the same total, and the statement carries no bill number -- so check 3 above asked reception "same paper?" and
#  the answer "same" set the statement aside (B-0391, B-0392); S409's triple made an amber of the same shape (B-0303); and S409's
#  image look-alike (a printed form) stayed amber for ever, because it clears only when both sides read a bill number.
#  THE RULE: a statement, a stock voucher (return slip) and a bill are three kinds of paper -- two papers of different kinds are
#  never one paper: never a sure double, never a twin question, never set aside, never amber. Two statements of two different
#  months are two papers. An image look-alike is also two papers when both dealers are read and differ, or both amounts are read
#  and differ by more than 2%. A dealer name with no name of its own (only trade words, "dealer", the city) is not a dealer's name.
#  Here: s1091_class / s1091_apart / s1091_no_name; _refused_pair and answer() re-bound (run_pass and the answer route read the
#  module's names when they are called); s1091_settle() -- the asset app calls it at start: open twin questions of two kinds
#  answered 'different', ambers of two papers cleared, and a scan the server set aside as a double of a paper of another kind put
#  back (the pharmacy lane, as S826; a checker's own Duplicate tap is kept). Nothing above this block is edited. Never raises.
KIT_S1091 = "S1091_STATEMENT_NOT_BILL"
S1091_NONAME = ("DEAL", "DEALS", "DEALER", "DEALERS", "DEALING", "WHOLESALER", "WHOLESALERS", "DISTRIBUTOR", "STOCKIST",
                "STOCKISTS", "SUPPLIER", "SUPPLIERS", "AUTHORISED", "AUTHORIZED", "GENERAL", "OF", "IN", "FOR", "ALL", "KINDS")
_S1091_WORD = {"statement": "a statement", "voucher": "a stock voucher", "bill": "a bill"}


def s1091_no_name(s):
    """True when a dealer name as read has no name of its own: every word a trade word, a 'dealer' word or the city."""
    if not str(s or "").strip():
        return False
    toks = [t for t in vendor_tokens(s) if t not in S1091_NONAME and not _trade_word(t)]
    return not toks


def s1091_class(db, b):
    """'statement' | 'voucher' | 'bill' -- from the row's kind, then the reading."""
    kind = str(_c(b, "kind") or "")
    dk = str(_c(b, "doc_kind") or "").lower()
    if kind == "Summary" or dk in ("summary", "statement"):
        return "statement"
    if kind == "Stock voucher" or dk == "stock_voucher":
        return "voucher"
    try:
        d = _s754_reading(db, _c(b, "id")) or {}
        if d.get("doc_kind") == "summary" and d.get("is_summary") is not False:
            return "statement"
        if d.get("doc_kind") == "stock_voucher":
            return "voucher"
    except Exception:                                          # noqa: BLE001
        pass
    return "bill"


def _s1091_month(b):
    m = str(_c(b, "bill_month") or "")[:7] or str(_c(b, "bill_date") or "")[:7]
    return m if _re.fullmatch(r"\d{4}-\d{2}", m) else ""


def _s1101_apart_narrow(db, a, b, image=False):   # S1717: the first body, under the name the next layer calls
    """'' when the two may be one paper; else why they are two, in words. image=True adds the dealer and amount tests."""
    ca, cb = s1091_class(db, a), s1091_class(db, b)
    if ca != cb:
        return "%s and %s are two papers" % (_S1091_WORD[ca], _S1091_WORD[cb])
    if ca == "statement":
        ma, mb = _s1091_month(a), _s1091_month(b)
        if ma and mb and ma != mb:
            return "statements of two months (%s, %s)" % (ma, mb)
    if image:
        va, vb = vendor_tokens(_c(a, "vendor")), vendor_tokens(_c(b, "vendor"))
        if va and vb and not s1091_no_name(_c(a, "vendor")) and not s1091_no_name(_c(b, "vendor")) \
                and vendor_sim(va, vb) < S439_SIM_MIN:
            return "two dealers"
        if _amounts_differ(_c(a, "total_amount"), _c(b, "total_amount")):
            return "two amounts"
    return ""


def _s1091_row(db, bid):
    cur = db.cursor()
    cur.row_factory = _sqlite3.Row
    return cur.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()


def s1091_apart_ids(db, a_id, b_id, image=False):
    a, b = _s1091_row(db, a_id), _s1091_row(db, b_id)
    if a is None or b is None:
        return ""
    return s1091_apart(db, a, b, image=image)


def _refused_pair(db, a, b):                                   # noqa: F811 -- S1091: two kinds of paper are refused like a person's 'different'
    if _s1091_refused_pair_before(db, a, b):
        return True
    try:
        return bool(s1091_apart_ids(db, a, b))
    except Exception:                                          # noqa: BLE001
        return False


def _s1101_answer_before(db, qid, ans, who):                   # S1717 (was answer, S1091): 'same' on two kinds of paper is kept as 'different'
    try:
        if ans == "same":
            cur = db.cursor()
            cur.row_factory = _sqlite3.Row
            q = cur.execute("SELECT * FROM scan_question WHERE id=?", (qid,)).fetchone()
            if q is not None and q["kind"] == "twin" and not q["answer"] and q["cand_id"]:
                why = s1091_apart_ids(db, q["bill_id"], q["cand_id"])
                if why:
                    ans, who = "different", (who or "")[:60] + " -- S1091: " + why + ", both kept"
    except Exception:                                          # noqa: BLE001
        pass
    return _s1091_answer_before(db, qid, ans, who)


def _s1101_settle_1091(db, who="server (S1091 settle)", days=WINDOW_DAYS):   # S1717: the first body, under the name the next layer calls
    """The one pass (the asset app at start; the installer's proof). -> counts. Compare-and-set; safe to run again."""
    ensure(db)
    out = dict(questions=0, ambers=0, restored=0, kept_checker=0)
    since = (_dt.date.today() - _dt.timedelta(days=days)).isoformat()
    cur = db.cursor()
    cur.row_factory = _sqlite3.Row
    for q in cur.execute("SELECT id, bill_id, cand_id FROM scan_question WHERE kind='twin' AND answer IS NULL AND cand_id IS NOT NULL").fetchall():
        why = s1091_apart_ids(db, q["bill_id"], q["cand_id"])
        if why and db.execute("UPDATE scan_question SET answer='different', answered_by=?, answered_at=? WHERE id=? AND answer IS NULL",
                              (who + " -- " + why, now_ist(), q["id"])).rowcount:
            _audit(db, q["bill_id"], "not_duplicate", {"cand": q["cand_id"], "how": "S1091: " + why}, who)
            out["questions"] += 1
    for b in cur.execute("SELECT id, dup_cand FROM bills WHERE dup_flag='maybe' AND dup_cand IS NOT NULL AND COALESCE(status,'')<>'rejected' "
                         "AND substr(created_at,1,10)>=?", (since,)).fetchall():
        why = s1091_apart_ids(db, b["id"], b["dup_cand"], image=True)
        if why and db.execute("UPDATE bills SET dup_flag='no', dup_why=? WHERE id=? AND dup_flag='maybe' AND dup_cand=?",
                              (("S1091: " + why)[:200], b["id"], b["dup_cand"])).rowcount:
            _audit(db, b["id"], "not_duplicate", {"cand": b["dup_cand"], "how": "S1091: " + why}, who)
            out["ambers"] += 1
    for b in cur.execute("SELECT id, dup_of, dup_why, stamp_no FROM bills WHERE status='rejected' AND dup_of IS NOT NULL AND page_of IS NULL "
                         "AND lane='pharmacy' AND substr(created_at,1,10)>=?", (since,)).fetchall():
        why = s1091_apart_ids(db, b["id"], b["dup_of"])
        if not why:
            continue
        if str(b["dup_why"] or "").startswith("checker"):
            out["kept_checker"] += 1                           # a checker's own Duplicate tap on the paper stays his
            continue
        if not db.execute("UPDATE bills SET status='captured', dup_of=NULL, dup_flag='no', dup_why=?, reject_reason=NULL, approved_by=NULL, "
                          "approved_at=NULL WHERE id=? AND status='rejected' AND dup_of=? AND page_of IS NULL AND lane='pharmacy'",
                          (("S1091: " + why)[:200], b["id"], b["dup_of"])).rowcount:
            continue
        db.execute("UPDATE bills SET dup_flag='no' WHERE id=? AND (dup_flag IS NULL OR dup_flag IN ('','maybe'))", (b["dup_of"],))
        for x, y in ((b["id"], b["dup_of"]), (b["dup_of"], b["id"])):
            db.execute("UPDATE scan_question SET answer='different', answered_by=?, answered_at=? WHERE bill_id=? AND kind='twin' AND cand_id=?",
                       (who + " -- " + why, now_ist(), x, y))
        db.execute("INSERT OR IGNORE INTO scan_question(bill_id, kind, cand_id, detail, asked_at, answer, answered_by, answered_at) "
                   "VALUES(?,'twin',?,?,?,'different',?,?)", (b["id"], b["dup_of"], "S1091 restore", now_ist(), who + " -- " + why, now_ist()))
        _audit(db, b["id"], "restore_s1091", {"was_dup_of": b["dup_of"], "was_why": str(b["dup_why"] or "")[:120], "how": "S1091: " + why}, who)
        _audit(db, b["dup_of"], "not_duplicate", {"cand": b["id"], "how": "S1091: " + why}, who)
        out["restored"] += 1
    db.commit()
    return out
# ---- S1091 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1101 (06-Dec-2026, the Scan App chat's session 619, kit S1101_ONE_DUP_RULE; plan S616 v1.3 K1, F-1985) ----------------------
#  ONE RULE decides whether two scans are one paper: same_paper(db, a, b, image=False) -> (verdict, why), verdict 'one' | 'ask' | 'two'.
#  Before this kit the decision was taken in five places with four tests (S409's image bits, S409's vendor+bill+total triple, S441's
#  check 2/3, S826's amounts, S1091's kinds); none agreed on what "the same dealer" or "the same number" is. Now:
#   * two papers of two KINDS are two papers (a bill, a statement, a stock voucher, a credit note, an estimate, a challan);
#     two statements of two months are two papers;
#   * two READ dealers that differ, two READ bill numbers with no digit run in common, two READ amounts more than 2% apart, two READ
#     dates that differ -- two papers (A-D220: a different number or date is never a double);
#   * a same read number with a DIFFERENT read total (even inside 2%) is never set aside: on two different images it is the dealer's
#     corrected re-issue (two papers, both kept); on the same image (coarse bits <= FP_SAME_PAPER) the rule cannot tell OCR noise from a
#     re-issue -- 'ask', one twin question naming both totals (Sanjeevni S617 point 1);
#   * ONE paper only when the dealer, the bill number and the amount are all read on both sides and all agree;
#   * anything else that has something in common (a number, an equal amount, the same image) -- 'ask'; nothing in common -- 'two'.
#  The names that already exist stay, as readers of the rule: s1091_apart = the why of a 'two' (s1091_settle keeps S1091's own narrow
#  rule, so the start of the app changes nothing the owner has not seen); settle_differing_s826 reads the rule once the one-time pass
#  is applied. run_pass's check 2/3 reads the rule (an exact edit above, marked S1101). s1101_pass() is the one-time pass
#  (check | apply | undo): open twin questions, ambers and the server's own set-asides of the last 90 days re-judged; nothing a person
#  decided is touched; it never sets anything new aside. Tables: assets.db only -- bills, scan_question, bill_audit, s1101_state.
#  Never raises into a caller.
import threading as _s1101_threading

KIT_S1101 = "S1101_ONE_DUP_RULE"
# VERSION "S441.3" (S1101): set once at the top (S1717)
S1101_NONAME = tuple(w for w in S1091_NONAME if w not in ("DEAL", "DEALS"))     # DRUG DEAL is a real dealer (fact f)
_S1101_WORD = {"statement": "a statement", "voucher": "a stock voucher", "bill": "a bill", "credit": "a credit note",
               "estimate": "an estimate", "challan": "a challan"}
_s1101_local = _s1101_threading.local()


def s1101_no_name(s):
    """True when a dealer name as read has no name of its own (S1091's list, DEAL/DEALS taken out)."""
    if not str(s or "").strip():
        return False
    return not [t for t in vendor_tokens(s) if t not in S1101_NONAME and not _trade_word(t)]


def s1101_class(db, b):
    """The kind of paper: from the row's kind, then the row's doc_kind, then the reading."""
    kind = str(_c(b, "kind") or "")
    dk = str(_c(b, "doc_kind") or "").lower()
    if kind == "Summary" or dk in ("summary", "statement"):
        return "statement"
    if kind == "Stock voucher" or dk == "stock_voucher":
        return "voucher"
    if kind == "Estimate" or dk in ("estimate", "quotation"):
        return "estimate"
    if dk == "credit_note":
        return "credit"
    if dk == "challan":
        return "challan"
    try:
        d = _s754_reading(db, _c(b, "id")) or {}
        rk = str(d.get("doc_kind") or "").lower()
        if rk == "summary" and d.get("is_summary") is not False:
            return "statement"
        if rk == "stock_voucher":
            return "voucher"
        if rk in ("estimate", "quotation"):
            return "estimate"
        if rk == "credit_note":
            return "credit"
        if rk == "challan":
            return "challan"
    except Exception:                                          # noqa: BLE001
        pass
    return "bill"


def _s1101_dealer(b):
    v = _c(b, "vendor")
    if not str(v or "").strip() or s1101_no_name(v):
        return []
    return vendor_tokens(v)


def _s1101_amount(b):
    a = _f(_c(b, "total_amount"))
    return a if (a is not None and 0 < a < 1e12) else None


def _s1101_date(b):
    d = str(_c(b, "bill_date") or "")[:10]
    return d if _re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) else ""


def _s1101_img(a, b, image):
    """(the same image?, is that known?) -- from the coarse hashes; image=True: known to be the same paper."""
    if image:
        return True, True
    fa, fb = _c(a, "fpc"), _c(b, "fpc")
    if not (fa and fb):
        return False, False
    return _ham(fa, fb) <= FP_SAME_PAPER, True


def _s1101_norm_no(s):
    return _re.sub(r"[^A-Z0-9]", "", str(s or "").upper())


def _s1101_money(x):
    return ("Rs %.2f" % x).replace(".00", "")


def same_paper(db, a, b, image=False):
    """(verdict, why): 'one' | 'ask' | 'two' -- THE rule (header above). image=True: the two images are known to be one paper."""
    try:
        ca, cb = s1101_class(db, a), s1101_class(db, b)
        if ca != cb:
            return "two", "%s and %s are two papers" % (_S1101_WORD[ca], _S1101_WORD[cb])
        ma, mb = _s1091_month(a), _s1091_month(b)
        if ca == "statement" and ma and mb and ma != mb:
            return "two", "statements of two months (%s, %s)" % (ma, mb)
        va, vb = _s1101_dealer(a), _s1101_dealer(b)
        if va and vb and vendor_sim(va, vb) < S439_SIM_MIN:
            return "two", "two dealers"
        img, img_known = _s1101_img(a, b, image)
        ta, tb = bill_tails(_c(a, "bill_no")), bill_tails(_c(b, "bill_no"))
        common = set(ta) & set(tb)
        if ta and tb and not common:
            return "two", "two bill numbers (%s / %s)" % (str(_c(a, "bill_no"))[:20], str(_c(b, "bill_no"))[:20])
        xa, xb = _s1101_amount(a), _s1101_amount(b)
        if _amounts_differ(xa, xb):
            return "two", "two amounts (%s / %s)" % (_s1101_money(xa), _s1101_money(xb))
        same_no = bool(ta and tb and common)
        long_no = same_no and max(len(x) for x in common) >= 2
        na_, nb_ = _s1101_norm_no(_c(a, "bill_no")), _s1101_norm_no(_c(b, "bill_no"))
        num_eq = bool(na_ and nb_ and na_ == nb_)
        da, dbb = _s1101_date(a), _s1101_date(b)
        if ca != "statement" and da and dbb and da != dbb:
            if same_no and img:
                return "ask", "the same paper's image, two dates read (%s / %s)" % (da, dbb)
            return "two", "two dates (%s / %s)" % (da, dbb)
        equal = xa is not None and xb is not None and abs(xa - xb) <= 0.005
        if xa is not None and xb is not None and not equal:
            if same_no and (img or not img_known):
                return "ask", "the same bill number, two totals read (%s / %s) -- one paper read twice, or a corrected re-issue?" % (
                    _s1101_money(xa), _s1101_money(xb))
            if same_no:
                return "two", "a corrected re-issue: the same bill number, a new total (%s / %s)" % (_s1101_money(xa), _s1101_money(xb))
            if (va and vb) or img:
                return "ask", "two totals close together (%s / %s)" % (_s1101_money(xa), _s1101_money(xb))
            return "two", "nothing in common"
        if not (long_no or (equal and va and vb) or img):
            return "two", "nothing in common"
        unread = []
        if not (va and vb):
            unread.append("the dealer")
        if not num_eq:
            unread.append("the bill number" if not same_no else "the whole bill number (only a part agrees)")
        if not equal:
            unread.append("the amount")
        if ca == "statement" and not (ma and mb):
            unread.append("the month")
        if not unread:
            return "one", "the same dealer, bill number and amount"
        return "ask", "may be one paper -- %s not read on both" % " and ".join(unread)
    except Exception as e:                                      # noqa: BLE001
        return "ask", "the rule could not read the two papers (%s)" % type(e).__name__


def same_paper_ids(db, a_id, b_id, image=False):
    a, b = _s1091_row(db, a_id), _s1091_row(db, b_id)
    if a is None or b is None:
        return "two", "the other paper is gone"
    return same_paper(db, a, b, image=image)


def s1091_apart(db, a, b, image=False):                        # noqa: F811 -- S1101: the why of the rule's 'two'
    if getattr(_s1101_local, "narrow", False):
        return _s1101_apart_narrow(db, a, b, image=image)
    v, why = same_paper(db, a, b, image=image)
    return why if v == "two" else ""


def answer(db, qid, ans, who):                                 # noqa: F811 -- S1101: a person's tap keeps S1091's narrow rule only
    _s1101_local.narrow = True
    try:
        return _s1101_answer_before(db, qid, ans, who)
    finally:
        _s1101_local.narrow = False


def s1091_settle(db, who="server (S1091 settle)", days=WINDOW_DAYS):   # noqa: F811 -- S1101: S1091's own pass keeps S1091's narrow rule
    _s1101_local.narrow = True
    try:
        return _s1101_settle_1091(db, who=who, days=days)
    finally:
        _s1101_local.narrow = False


def _s1101_state(db, k, v=None):
    db.execute("CREATE TABLE IF NOT EXISTS s1101_state (k TEXT PRIMARY KEY, v TEXT, at TEXT)")
    if v is not None:
        db.execute("INSERT OR REPLACE INTO s1101_state(k, v, at) VALUES(?,?,?)", (k, v, now_ist()))
        return v
    r = db.execute("SELECT v FROM s1101_state WHERE k=?", (k,)).fetchone()
    return r[0] if r else None


def settle_differing_s826(db, who="server (S826)"):            # noqa: F811 -- S1101: once the pass is applied, the rule settles
    n = _s1101_settle_826(db, who=who)
    try:
        if _s1101_state(db, "pass_applied") != "1":
            return n
        cur = db.cursor()
        cur.row_factory = _sqlite3.Row
        for q in cur.execute("SELECT q.id, q.bill_id, q.cand_id FROM scan_question q JOIN bills b ON b.id=q.bill_id JOIN bills c ON c.id=q.cand_id "
                             "WHERE q.kind='twin' AND q.answer IS NULL AND b.status<>'rejected' AND c.status<>'rejected'").fetchall():
            v, why = same_paper_ids(db, q["bill_id"], q["cand_id"])
            if v == "two" and db.execute("UPDATE scan_question SET answer='different', answered_by=?, answered_at=? WHERE id=? AND answer IS NULL",
                                         ("server (S1101 rule) -- " + why, now_ist(), q["id"])).rowcount:
                db.execute("UPDATE bills SET dup_flag='no' WHERE id=? AND (dup_flag IS NULL OR dup_flag IN ('','maybe')) AND (dup_cand IS NULL OR dup_cand=?)",
                           (q["bill_id"], q["cand_id"]))
                _audit(db, q["bill_id"], "not_duplicate", {"cand": q["cand_id"], "how": "S1101: " + why}, "server (S1101 rule)")
                n += 1
    except _sqlite3.Error:
        pass
    return n


# ---- the one-time pass ----------------------------------------------------------------------------------------------------------------
S1101_WHO = "server (S1101 pass)"
S1101_SERVER_WHY = ("S441 sure", "vendor+bill+amount")          # the server's own set-asides; a checker's, the desk's, a person's stay
_S1101_BILL_COLS = ("status", "dup_of", "dup_flag", "dup_why", "dup_cand", "reject_reason", "approved_by", "approved_at")


def _s1101_mark(db, bid, did, before, after, extra=None):
    d = dict(did=did, before=before, after=after)
    d.update(extra or {})
    db.execute("INSERT INTO bill_audit(bill_id, at, who, action, detail) VALUES(?,?,?,?,?)",
               (bid, now_ist(), S1101_WHO, "s1101_pass", _json.dumps(d, ensure_ascii=False)))


def _s1101_cols(db, bid):
    r = _s1091_row(db, bid)
    return {k: (r[k] if r is not None and k in r.keys() else None) for k in _S1101_BILL_COLS}


def _s1101_stamp(r):
    return _c(r, "stamp_no") or "#%s" % _c(r, "id")


def _s1101_person_same(db, a, b):
    """A person said these two are one paper: the desk's 'same' on the set-aside, an S441 'same' answer, or a person's twin answer."""
    try:
        if db.execute("SELECT 1 FROM bill_audit WHERE bill_id IN (?,?) AND (action='desk_dup_same' OR (action='s441_answer' AND "
                      "detail LIKE '%\"answer\": \"same\"%'))", (a, b)).fetchone():
            return True
        return bool(db.execute("SELECT 1 FROM scan_question WHERE kind='twin' AND answer='same' AND COALESCE(answered_by,'') NOT LIKE 'server%' "
                               "AND ((bill_id=? AND cand_id=?) OR (bill_id=? AND cand_id=?))", (a, b, b, a)).fetchone())
    except _sqlite3.Error:
        return True


def s1101_pass(db, apply=False, days=WINDOW_DAYS):
    """The one-time pass. apply=False (--check): nothing written, the lists returned. -> dict of lists (stamps) and counts."""
    ensure(db)
    since = (_dt.date.today() - _dt.timedelta(days=days)).isoformat()
    out = dict(questions_two=[], questions_one=[], questions_ask=0, ambers_cleared=[], ambers_kept=0, restored=[], restored_pharmacy=[],
               person_kept=[], server_kept=0)
    qdone = set()
    cur = db.cursor()
    cur.row_factory = _sqlite3.Row
    for q in cur.execute("SELECT q.id, q.bill_id, q.cand_id FROM scan_question q JOIN bills b ON b.id=q.bill_id JOIN bills c ON c.id=q.cand_id "
                         "WHERE q.kind='twin' AND q.answer IS NULL AND b.status<>'rejected' AND c.status<>'rejected' AND b.page_of IS NULL "
                         "ORDER BY q.id").fetchall():
        b, c = _s1091_row(db, q["bill_id"]), _s1091_row(db, q["cand_id"])
        v, why = same_paper(db, b, c)
        if v == "one":
            out["questions_one"].append(_s1101_stamp(b))           # the rule says one paper -- left to the person; nothing set aside here
            continue
        if v != "two":
            out["questions_ask"] += 1
            continue
        out["questions_two"].append(_s1101_stamp(b))
        qdone.add((b["id"], c["id"]))
        if apply:
            before = _s1101_cols(db, b["id"])
            if db.execute("UPDATE scan_question SET answer='different', answered_by=?, answered_at=? WHERE id=? AND answer IS NULL",
                          (S1101_WHO + " -- " + why, now_ist(), q["id"])).rowcount:
                db.execute("UPDATE bills SET dup_flag='no' WHERE id=? AND (dup_flag IS NULL OR dup_flag IN ('','maybe')) AND (dup_cand IS NULL OR dup_cand=?)",
                           (b["id"], c["id"]))
                _s1101_mark(db, b["id"], "question answered 'different'", before, _s1101_cols(db, b["id"]), dict(q=q["id"], why=why))
    for b in cur.execute("SELECT * FROM bills WHERE dup_flag='maybe' AND dup_cand IS NOT NULL AND COALESCE(status,'')<>'rejected' "
                         "AND substr(created_at,1,10)>=? ORDER BY id", (since,)).fetchall():
        c = _s1091_row(db, b["dup_cand"])
        if c is None or (b["id"], c["id"]) in qdone:
            continue
        v, why = same_paper(db, b, c, image=str(b["dup_why"] or "").startswith("image"))
        if v != "two":
            out["ambers_kept"] += 1
            continue
        out["ambers_cleared"].append(_s1101_stamp(b))
        if apply:
            before = _s1101_cols(db, b["id"])
            if db.execute("UPDATE bills SET dup_flag='no', dup_why=? WHERE id=? AND dup_flag='maybe' AND dup_cand=?",
                          (("S1101: " + why)[:200], b["id"], b["dup_cand"])).rowcount:
                _s1101_mark(db, b["id"], "amber cleared", before, _s1101_cols(db, b["id"]), dict(cand=b["dup_cand"], why=why))
    for b in cur.execute("SELECT * FROM bills WHERE status='rejected' AND dup_of IS NOT NULL AND page_of IS NULL "
                         "AND substr(created_at,1,10)>=? ORDER BY id", (since,)).fetchall():
        c = _s1091_row(db, b["dup_of"])
        if c is None:
            continue
        dw, ab = str(b["dup_why"] or ""), str(b["approved_by"] or "")
        v, why = same_paper(db, b, c)
        server = (dw.startswith(S1101_SERVER_WHY) and ab.startswith("server") and "checker" not in dw and "desk" not in dw
                  and not _s1101_person_same(db, b["id"], b["dup_of"]))
        if v != "two":
            if server:
                out["server_kept"] += 1
            continue
        if not server:
            out["person_kept"].append(_s1101_stamp(b))              # a person's own decision stays -- named only
            continue
        lane = str(b["lane"] or "clinic")
        back = "draft" if lane == "clinic" else "captured"
        out["restored"].append(_s1101_stamp(b))
        if lane == "pharmacy":
            out["restored_pharmacy"].append(_s1101_stamp(b))
        if apply:
            before = _s1101_cols(db, b["id"])
            if not db.execute("UPDATE bills SET status=?, dup_of=NULL, dup_flag='no', dup_why=?, reject_reason=NULL, approved_by=NULL, approved_at=NULL "
                              "WHERE id=? AND status='rejected' AND dup_of=? AND page_of IS NULL", (back, ("S1101: " + why)[:200], b["id"], b["dup_of"])).rowcount:
                continue
            fb = _s1101_cols(db, b["dup_of"])
            db.execute("UPDATE bills SET dup_flag='no' WHERE id=? AND (dup_flag IS NULL OR dup_flag IN ('','maybe')) AND (dup_cand IS NULL OR dup_cand=?)",
                       (b["dup_of"], b["id"]))
            qs = [r_[0] for r_ in db.execute("SELECT id FROM scan_question WHERE kind='twin' AND (answer IS NULL OR answer<>'different') AND "
                                             "((bill_id=? AND cand_id=?) OR (bill_id=? AND cand_id=?))", (b["id"], b["dup_of"], b["dup_of"], b["id"]))]
            prev_q = {r_[0]: (r_[1], r_[2], r_[3]) for r_ in db.execute("SELECT id, answer, answered_by, answered_at FROM scan_question WHERE id IN (%s)"
                                                                        % (",".join("?" * len(qs)) or "NULL"), qs)} if qs else {}
            for qx in qs:
                db.execute("UPDATE scan_question SET answer='different', answered_by=?, answered_at=? WHERE id=?", (S1101_WHO + " -- " + why, now_ist(), qx))
            qi = db.execute("INSERT OR IGNORE INTO scan_question(bill_id, kind, cand_id, detail, asked_at, answer, answered_by, answered_at) "
                            "VALUES(?,'twin',?,'S1101 restore',?,'different',?,?)", (b["id"], b["dup_of"], now_ist(), S1101_WHO + " -- " + why, now_ist()))
            _s1101_mark(db, b["id"], "put back", before, _s1101_cols(db, b["id"]),
                        dict(was_dup_of=b["dup_of"], why=why, q_added=(qi.lastrowid if qi.rowcount else None),
                             q_changed={str(k): v for k, v in prev_q.items()}))
            _s1101_mark(db, b["dup_of"], "the other paper of a put-back", fb, _s1101_cols(db, b["dup_of"]), dict(cand=b["id"]))
    if apply:
        _s1101_state(db, "pass_applied", "1")
        db.commit()
    else:
        db.rollback()
    return out


_S1101_UNDO = {}


def s1101_undo(db):
    """Every change the pass made, put back where it still stands as the pass left it (compare-and-set). -> how many."""
    n = skipped = 0
    cur = db.cursor()
    cur.row_factory = _sqlite3.Row
    for a in cur.execute("SELECT id, bill_id, detail FROM bill_audit WHERE action='s1101_pass' AND who=? ORDER BY id DESC", (S1101_WHO,)).fetchall():
        try:
            d = _json.loads(a["detail"] or "{}")
        except ValueError:
            continue
        before, after = d.get("before") or {}, d.get("after") or {}
        if _s1101_cols(db, a["bill_id"]) != after:
            skipped += 1
        elif before != after:
            db.execute("UPDATE bills SET %s WHERE id=?" % ", ".join("%s=?" % k for k in _S1101_BILL_COLS),
                       tuple(before.get(k) for k in _S1101_BILL_COLS) + (a["bill_id"],))
            n += 1
        if d.get("q"):
            db.execute("UPDATE scan_question SET answer=NULL, answered_by=NULL, answered_at=NULL WHERE id=? AND answered_by LIKE ?",
                       (d["q"], S1101_WHO + "%"))
        if d.get("q_added"):
            db.execute("DELETE FROM scan_question WHERE id=? AND detail='S1101 restore'", (d["q_added"],))
        for qx, prev in (d.get("q_changed") or {}).items():
            db.execute("UPDATE scan_question SET answer=?, answered_by=?, answered_at=? WHERE id=? AND answered_by LIKE ?",
                       (prev[0], prev[1], prev[2], int(qx), S1101_WHO + "%"))
        db.execute("UPDATE bill_audit SET action='s1101_pass_undone' WHERE id=?", (a["id"],))
    _s1101_state(db, "pass_applied", "0")
    _S1101_UNDO["skipped"] = skipped
    _S1101_UNDO["reopened"] = db.execute("UPDATE scan_question SET answer=NULL, answered_by=NULL, answered_at=NULL WHERE answered_by LIKE "
                                         "'server (S1101 rule) -- %'").rowcount
    db.execute("UPDATE bills SET dup_flag='maybe', dup_why=substr(dup_why, 7) WHERE COALESCE(dup_flag,'')='' AND dup_why LIKE 'held: %' "
               "AND COALESCE(status,'')<>'rejected'")                # a look-alike held at capture: the amber, as the old code shows it
    db.commit()
    return n
# ---- S1101 end --------------------------------------------------------------------------------------------------------------------------


if __name__ == "__main__":                                    # the installer's first pass: python3 scan_checks_s441.py pass <assets.db> <uploads>
    import sys as _sys
    if len(_sys.argv) >= 3 and _sys.argv[1] == "pass":
        _db = _sqlite3.connect(_sys.argv[2], timeout=30)
        r = run_pass(_db, upload_dir=(_sys.argv[3] if len(_sys.argv) > 3 else None))
        print("S441 pass", _json.dumps(r, sort_keys=True))
        n = _db.execute("SELECT COUNT(*) FROM scan_question WHERE answer IS NULL").fetchone()[0]
        print("S441 open questions", n)
    elif len(_sys.argv) >= 4 and _sys.argv[1] == "s1101" and _sys.argv[2] in ("check", "apply", "undo"):     # S1101: the one-time pass
        _db = _sqlite3.connect(_sys.argv[3], timeout=30)
        if _sys.argv[2] == "undo":
            _n = s1101_undo(_db)
            print("S1101 undo: %d paper(s) put back as they were . %d changed since, left as they are . %d later answers of the rule reopened"
                  % (_n, _S1101_UNDO.get("skipped", 0), _S1101_UNDO.get("reopened", 0)))
        else:
            r = s1101_pass(_db, apply=(_sys.argv[2] == "apply"))
            print("S1101 %s: questions answered 'different' %d (%s) . left open, the rule says one paper %d (%s) . still asked %d . "
                  "ambers cleared %d (%s) . ambers kept %d . put back %d (%s; pharmacy %s) . a person's set-aside kept %d (%s) . "
                  "the server's set-asides that stand %d" % (
                      _sys.argv[2], len(r["questions_two"]), " ".join(r["questions_two"]) or "-", len(r["questions_one"]),
                      " ".join(r["questions_one"]) or "-", r["questions_ask"], len(r["ambers_cleared"]), " ".join(r["ambers_cleared"]) or "-",
                      r["ambers_kept"], len(r["restored"]), " ".join(r["restored"]) or "-", " ".join(r["restored_pharmacy"]) or "none",
                      len(r["person_kept"]), " ".join(r["person_kept"]) or "-", r["server_kept"]))
    else:
        print("usage: scan_checks_s441.py pass <assets.db> [uploads dir] | s1101 check|apply|undo <assets.db>")
