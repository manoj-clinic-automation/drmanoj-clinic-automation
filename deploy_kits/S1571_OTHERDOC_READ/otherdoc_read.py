#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""otherdoc_read.py -- S1571_OTHERDOC_READ (the Scan App chat, session 763, 23-Dec-2026; his 'Proceed' 18:50 IST). NEW file, this project's.

WHY: a paper on the Other document lane is never put to the reader (D747: a person's papers stay private). Reception scanned Jugnu's
X-ray film bill there on 23-Dec (B-0470): no supplier, no amount, and the list said 'Read failed -- scan again'. B-0234 (27-Oct) the same.

WHAT, every 10 minutes (cron), for each paper on Other document that was never read and is not in a person's section:
  1. OUR OWN SERVER reads its text (tesseract when present, else RapidOCR in /root/xray_ocr/venv; a PDF's pages through pdftoppm,
     else its own JPEG pictures). Nothing leaves the server at this step.
  2. The text is judged: 'private' (a patient's paper, a CV, an ID or a person's record -- never sent out), 'bill' (a GSTIN or a
     known supplier's name with a bill word, or three bill words with a total), 'not_bill', or 'cannot' (the text could not be read
     here). The verdict is kept in otherdoc_gate; a paper is judged once.
  3. A 'bill' is read through the app's OWN reading step (asset_register._s550_claude: the S601/S731 test now lets it pass). When the
     paper is still unsorted and its supplier's other papers go to one lane (at least two, 80 %), it is moved to that lane first --
     the same change and the same audit line ('relane', via S1571) as the one-tap lane button; Undo is that button. Then the app's own
     filling step (_bg_extract with the reading): only what is empty, the after-checks, the way home.
OFF: the setting odr.on = off (the Switches card), or /root/finance/_off/ALL_OFF. The reader stopped or at its day's limit: nothing read.

    /usr/bin/python3 -B /root/assetapp/otherdoc_read.py tick        (cron, every 10 minutes)
    /usr/bin/python3 -B /root/assetapp/otherdoc_read.py show        (what it would do now; writes nothing, reads nothing out)
    /root/xray_ocr/venv/bin/python3 -B otherdoc_read.py selftest    (the installer's proof that this server reads text)
No number and no person's name in this file (F-185)."""
import datetime as dt
import glob
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

VERSION = "S1571"
HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("ASSETS_DB", os.path.join(HERE, "assets.db"))
UPLOADS = os.environ.get("ASSETS_UPLOADS", os.path.join(HERE, "uploads"))
OCR_PY = os.environ.get("OTHERDOC_OCR_PY", "/root/xray_ocr/venv/bin/python3")
ALL_OFF = os.environ.get("OTHERDOC_ALL_OFF", "/root/finance/_off/ALL_OFF")
OCR_SECS = int(os.environ.get("OTHERDOC_OCR_SECS", "150"))
PER_TICK = int(os.environ.get("OTHERDOC_PER_TICK", "4"))
SETTLE_MIN = int(os.environ.get("OTHERDOC_SETTLE_MIN", "3"))          # a new scan's own reading step finishes first
MAX_TRIES = 3
RESERVE = 50                                                          # leave the day's last calls to new scans (claude_reread's rule)
PRIVATE = ("personal", "resume", "patient_paper")
KIND_LANE_SQL = ("COALESCE(NULLIF(b.lane,''), CASE b.kind WHEN 'Pharmacy' THEN 'pharmacy' WHEN 'Lab' THEN 'lab_purchase' "
                 "WHEN 'Expense' THEN 'owner_expense' WHEN 'Document' THEN 'other_doc' ELSE 'clinic' END)")
SCHEMA = ("CREATE TABLE IF NOT EXISTS otherdoc_gate (bill_id INTEGER PRIMARY KEY, verdict TEXT NOT NULL DEFAULT '', "
          "why TEXT NOT NULL DEFAULT '', engine TEXT NOT NULL DEFAULT '', tries INTEGER NOT NULL DEFAULT 0, "
          "result TEXT NOT NULL DEFAULT '', moved_to TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '')")

GSTIN = re.compile(r"\d{2}[A-Z]{5}\d{4}[A-Z][0-9A-Z]Z[0-9A-Z]")
# Matched on the text squeezed to letters and digits (one OCR joins words, another splits them): 'TAX INVOICE' = 'TAXINVOICE'.
BILL_WORDS = ("taxinvoice", "invoice", "billno", "billnumber", "challan", "cashmemo", "estimate", "quotation", "gstin", "cgst", "sgst",
              "igst", "hsn", "qty", "quantity", "rate", "amount", "total", "grandtotal", "netamount", "netpayable", "deliverynote",
              "purchaseorder", "receipt", "\u20b9")
TOTAL_WORDS = ("total", "amount", "netpayable")
PRIVATE_WORDS = ("patient", "uhid", "ipdno", "opdno", "diagnos", "prescri", "dischargesummary", "admission", "clinicalnotes",
                 "clinicalhistory", "bloodgroup", "dateofbirth", "resume", "curriculumvitae", "aadhaar", "aadhar", "passport",
                 "pancard", "voterid", "marksheet", "salaryslip", "bankstatement", "policyholder", "insured", "medicalreport",
                 "testreport", "radiology", "impression")
SUFFIX = {"m", "s", "ms", "pvt", "ltd", "private", "limited", "and", "co", "the", "llp"}


def now_ist():
    return dt.datetime.utcnow() + dt.timedelta(minutes=330)


def say(msg):
    print("%s %s" % (now_ist().strftime("%d-%b %H:%M:%S"), msg), flush=True)


# ------------------------------------------------------------------ the text, read on this server (no app, stdlib + the OCR python)
def _pdf_pictures(path, work):
    """A PDF's first two pages as pictures: pdftoppm when present, else the PDF's own JPEG pictures (the scanner's PDFs hold them)."""
    if shutil.which("pdftoppm"):
        try:
            subprocess.run(["pdftoppm", "-r", "150", "-f", "1", "-l", "2", "-png", path, os.path.join(work, "p")],
                           capture_output=True, timeout=60)
            got = sorted(glob.glob(os.path.join(work, "p*.png")))
            if got:
                return got, "pdftoppm"
        except (OSError, subprocess.SubprocessError):
            pass
    raw = open(path, "rb").read()
    out = []
    for m in re.finditer(rb"/DCTDecode", raw):
        s = raw.find(b"stream", m.end())
        if s < 0:
            continue
        s += 6
        if raw[s:s + 2] == b"\r\n":
            s += 2
        elif raw[s:s + 1] in (b"\n", b"\r"):
            s += 1
        e = raw.find(b"endstream", s)
        if e < 0 or raw[s:s + 2] != b"\xff\xd8":
            continue
        p = os.path.join(work, "j%d.jpg" % len(out))
        open(p, "wb").write(raw[s:e].rstrip(b"\r\n"))
        out.append(p)
        if len(out) >= 2:
            break
    return out, "jpeg-in-pdf"


def ocr_file(path):
    """{'engine', 'text', 'pages'} for one stored scan. Runs in the OCR python. Never raises (an error is {'error': ...})."""
    work = tempfile.mkdtemp(prefix="s1571_")
    try:
        if path.lower().endswith(".pdf"):
            pics, how = _pdf_pictures(path, work)
        elif re.search(r"\.(jpe?g|png|webp|bmp|tiff?)$", path.lower()):
            pics, how = [path], "picture"
        else:
            return {"error": "not a picture or a PDF", "text": "", "engine": "", "pages": 0}
        if not pics:
            return {"error": "no picture in the PDF", "text": "", "engine": how, "pages": 0}
        texts, eng = [], ""
        if shutil.which("tesseract"):
            eng = "tesseract"
            for p in pics:
                r = subprocess.run(["tesseract", p, "stdout", "--psm", "3"], capture_output=True, timeout=90)
                texts.append(r.stdout.decode("utf-8", "replace"))
        else:
            from rapidocr_onnxruntime import RapidOCR                  # the OCR python's own reader
            eng = "rapidocr"
            o = RapidOCR()
            for p in pics:
                res, _ = o(p)
                texts.append(" ".join(x[1] for x in (res or [])))
        return {"engine": "%s/%s" % (eng, how), "text": "\n".join(texts), "pages": len(pics)}
    except Exception as e:                                             # noqa: BLE001
        return {"error": type(e).__name__, "text": "", "engine": "", "pages": 0}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def ocr(path):
    """The text of one scan, read by the OCR python in a child process (so this process needs no OCR library)."""
    py = OCR_PY if os.path.exists(OCR_PY) else sys.executable
    try:
        r = subprocess.run([py, "-B", os.path.abspath(__file__), "ocr", path], capture_output=True, timeout=OCR_SECS)
        out = r.stdout.decode("utf-8", "replace").strip().splitlines()
        return json.loads(out[-1]) if out else {"error": "no answer", "text": ""}
    except subprocess.TimeoutExpired:
        return {"error": "took too long", "text": ""}
    except (OSError, ValueError) as e:
        return {"error": type(e).__name__, "text": ""}


# ------------------------------------------------------------------ the verdict
def skey(name):
    w = [x for x in re.split(r"[^a-z0-9]+", (name or "").lower()) if x and x not in SUFFIX]
    return " ".join(w)


def known_suppliers(con):
    """The suppliers on other lanes' papers (their keys, five letters or more)."""
    out = set()
    try:
        for (v,) in con.execute("SELECT DISTINCT b.vendor FROM bills b WHERE COALESCE(b.vendor,'')<>'' AND COALESCE(b.status,'')<>'rejected' "
                                "AND " + KIND_LANE_SQL + "<>'other_doc'"):
            k = skey(v)
            if len(k) >= 5:
                out.add(k)
    except sqlite3.Error:
        pass
    return out


def squeeze(text):
    return re.sub(r"[^a-z0-9\u20b9]", "", (text or "").lower())


def judge(text, known):
    """(verdict, why): 'private' | 'bill' | 'not_bill' | 'cannot'. A person's paper is decided first and is never sent out."""
    sq = squeeze(text)
    if len(sq) < 25:
        return "cannot", "too little text read on this server"
    priv = [w for w in PRIVATE_WORDS if w in sq]
    if priv:
        return "private", "a person's paper (%d sign%s)" % (len(priv), "" if len(priv) == 1 else "s")
    words = [w for w in BILL_WORDS if w in sq]
    gst = bool(GSTIN.search(sq.upper()))
    sup = next((k for k in sorted(known, key=len, reverse=True) if len(k.replace(" ", "")) >= 6 and k.replace(" ", "") in sq), "")
    tot = any(w in sq for w in TOTAL_WORDS)
    if (gst or sup) and words:
        return "bill", ("GSTIN" if gst else "a known supplier") + " and %d bill word%s" % (len(words), "" if len(words) == 1 else "s")
    if len(words) >= 3 and tot:
        return "bill", "%d bill words with a total" % len(words)
    return "not_bill", "%d bill word%s, no GSTIN or known supplier" % (len(words), "" if len(words) == 1 else "s")


# ------------------------------------------------------------------ the database
def _con(path=None):
    c = sqlite3.connect(path or DB, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute(SCHEMA)
    c.execute("CREATE TABLE IF NOT EXISTS claude_reading(bill_id INTEGER PRIMARY KEY, at TEXT NOT NULL, model TEXT, "
              "ok INTEGER NOT NULL DEFAULT 0, doc_kind TEXT, data TEXT, error TEXT)")      # claude_reader's own table, as it makes it
    c.commit()
    return c


def _setting(con, key, default=""):
    try:
        r = con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return default if (r is None or r[0] is None) else str(r[0])
    except sqlite3.Error:
        return default


def candidates(con, limit=None):
    """Other document papers with a scan, not in a person's section, not set aside, older than SETTLE_MIN minutes, oldest first: never
    judged and never put to the reader; or judged 'bill', not yet read well, tried fewer than MAX_TRIES times."""
    return con.execute(
        "SELECT b.id, b.source_stored, b.stamp_no FROM bills b LEFT JOIN otherdoc_gate g ON g.bill_id=b.id "
        "WHERE COALESCE(b.source_stored,'')<>'' AND COALESCE(b.status,'')<>'rejected' AND b.dup_of IS NULL "
        "AND " + KIND_LANE_SQL + "='other_doc' AND COALESCE(b.subgroup,'') NOT IN ('personal','resume','patient_paper') "
        "AND ((g.bill_id IS NULL AND NOT EXISTS (SELECT 1 FROM claude_reading c WHERE c.bill_id=b.id)) "
        " OR (g.verdict='bill' AND g.tries<? AND g.result IN ('', 'the reader gave nothing') "
        "     AND NOT EXISTS (SELECT 1 FROM claude_reading c WHERE c.bill_id=b.id AND c.ok=1))) "
        "AND COALESCE(b.created_at,'') <= datetime('now', ?) ORDER BY b.id LIMIT ?",
        (MAX_TRIES, "-%d minutes" % SETTLE_MIN, limit or PER_TICK)).fetchall()


def usual_lane(con, vendor, bid):
    """The lane this supplier's papers go to: at least two papers, 80 % on one lane (never Other document). '' when not sure."""
    k = skey(vendor)
    if len(k) < 4:
        return ""
    n, by = 0, {}
    for r in con.execute("SELECT b.vendor, " + KIND_LANE_SQL + " lane FROM bills b WHERE b.id<>? AND COALESCE(b.vendor,'')<>'' "
                         "AND COALESCE(b.status,'')<>'rejected' AND b.dup_of IS NULL ORDER BY b.id DESC LIMIT 4000", (bid,)):
        if skey(r["vendor"]) == k:
            n += 1
            by[r["lane"]] = by.get(r["lane"], 0) + 1
            if n >= 20:
                break
    if n < 2:
        return ""
    lane, c = max(by.items(), key=lambda x: x[1])
    return lane if (lane != "other_doc" and c * 5 >= n * 4) else ""


def unsorted(con, bid):
    r = con.execute("SELECT status, subgroup, dup_of FROM bills WHERE id=?", (bid,)).fetchone()
    return bool(r) and (r["status"] or "") not in ("approved", "rejected") and not (r["subgroup"] or "") and r["dup_of"] is None


def put(con, bid, **kw):
    kw["at"] = now_ist().strftime("%Y-%m-%d %H:%M")
    con.execute("INSERT OR IGNORE INTO otherdoc_gate(bill_id) VALUES(?)", (bid,))
    con.execute("UPDATE otherdoc_gate SET %s WHERE bill_id=?" % ",".join("%s=?" % k for k in kw), (*kw.values(), bid))
    con.commit()


_APP = {}


def the_app():
    """The scan app's own module (its reading and filling steps), loaded once; None when it cannot be loaded."""
    if "m" not in _APP:
        os.environ.setdefault("ASSETS_DB", DB)
        os.environ.setdefault("ASSETS_UPLOADS", UPLOADS)
        if HERE not in sys.path:
            sys.path.insert(0, HERE)
        try:
            import asset_register as m                                 # noqa: E402
            _APP["m"] = m if hasattr(m, "_bg_extract") and hasattr(m, "_s550_claude") else None
        except Exception as e:                                         # noqa: BLE001
            say("the app could not be loaded (%s): nothing is read" % type(e).__name__)
            _APP["m"] = None
    return _APP["m"]


def reader_ready(con):
    try:
        if HERE not in sys.path:
            sys.path.insert(0, HERE)
        import claude_reader as CR                                     # noqa: E402
        if CR.state(con) != "on":
            return "the reader is %s" % CR.state(con)
        if CR.calls_today(con) >= CR.cap(con) - RESERVE:
            return "the reader's day limit is near"
        return ""
    except Exception as e:                                             # noqa: BLE001
        return "the reader cannot be asked (%s)" % type(e).__name__


def handle(con, r, dry=False):
    """One paper. Returns a short line for the log."""
    bid, stamp = r["id"], r["stamp_no"] or ("#%d" % r["id"])
    path = os.path.join(UPLOADS, r["source_stored"])
    g = con.execute("SELECT verdict, tries FROM otherdoc_gate WHERE bill_id=?", (bid,)).fetchone()
    if not (g and g["verdict"] == "bill"):
        if not os.path.exists(path):
            if not dry:
                put(con, bid, verdict="cannot", why="the scan file is missing")
            return "%s: cannot -- the scan file is missing" % stamp
        o = ocr(path)
        verdict, why = judge(o.get("text", ""), known_suppliers(con)) if not o.get("error") else ("cannot", "text not read here: %s" % o["error"])
        if dry:
            return "%s: would be %s (%s)" % (stamp, verdict, why)
        put(con, bid, verdict=verdict, why=why, engine=o.get("engine", ""))
        if verdict != "bill":
            return "%s: %s (%s) -- not sent out" % (stamp, verdict, why)
    if dry:
        return "%s: a bill -- would be read" % stamp
    why_not = reader_ready(con)
    if why_not:
        return "%s: a bill -- waits: %s" % (stamp, why_not)
    app = the_app()
    if app is None:
        return "%s: a bill -- waits: the app could not be loaded" % stamp
    con.execute("UPDATE otherdoc_gate SET tries=tries+1 WHERE bill_id=?", (bid,))
    con.commit()
    cr = app._s550_claude(bid, path)
    if cr is None:
        put(con, bid, result="the reader gave nothing")
        return "%s: a bill -- the reader gave nothing (try %d of %d)" % (stamp, (g["tries"] if g else 0) + 1, MAX_TRIES)
    hdr = cr[0] if isinstance(cr, tuple) and cr else {}
    vendor = (hdr or {}).get("vendor") or ""
    moved = ""
    if vendor and unsorted(con, bid):
        to = usual_lane(con, vendor, bid)
        if to:
            kind, status = app._lane_kind_status(to)
            db = sqlite3.connect(DB, timeout=30); db.row_factory = sqlite3.Row
            try:
                b = db.execute("SELECT lane, kind FROM bills WHERE id=?", (bid,)).fetchone()
                frm = (b["lane"] or app.KIND_LANE.get(b["kind"], "clinic")) if b else ""
                if frm == "other_doc":
                    db.execute("UPDATE bills SET lane=?, kind=?, status=? WHERE id=?", (to, kind, status, bid))
                    app._audit_bill(db, bid, "relane", {"from": frm, "to": to, "status": status,
                                                        "via": "S1571 auto: this supplier's papers go to %s" % to})
                    db.commit()
                    moved = to
            finally:
                db.close()
    res = app._bg_extract(bid, path, _reading=cr)
    put(con, bid, result=str(res or ""), moved_to=moved)
    return "%s: a bill -- read (%s)%s" % (stamp, res, (" and moved to %s" % moved) if moved else "")


def tick(dry=False):
    if os.path.exists(ALL_OFF):
        say("ALL_OFF: nothing done"); return 0
    con = _con()
    try:
        if _setting(con, "odr.on", "on").strip().lower() == "off":
            say("odr.on is off: nothing done"); return 0
        try:
            rows = candidates(con)
        except sqlite3.Error as e:
            say("the papers could not be listed (%s): nothing done" % type(e).__name__); return 0
        if not rows:
            return 0
        t0 = time.time()
        for r in rows:
            try:
                say(handle(con, r, dry=dry))
            except sqlite3.Error as e:
                say("#%s: database busy (%s) -- next run" % (r["id"], type(e).__name__))
            except Exception as e:                                     # noqa: BLE001 -- one paper never stops the rest
                say("#%s: %s" % (r["id"], type(e).__name__))
            if time.time() - t0 > 480:
                break
    finally:
        con.close()
    return 0


def selftest():
    """This server reads text: a made-up bill drawn and read back. Prints 'SELFTEST OK <engine>' or 'SELFTEST RED <why>'."""
    work = tempfile.mkdtemp(prefix="s1571_st_")
    try:
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (1200, 700), "white")
        d = ImageDraw.Draw(im)
        for i, line in enumerate(("MADE UP TRADERS", "TAX INVOICE", "Bill No 77  Qty 1  Rate 100", "TOTAL AMOUNT 100")):
            d.text((60, 80 + 130 * i), line, fill="black", font=_font(d))
        p = os.path.join(work, "t.pdf")
        im.save(p, "PDF", resolution=150)
        o = ocr_file(p)
        v, why = judge(o.get("text", ""), set())
        if v == "bill":
            print("SELFTEST OK %s (%s)" % (o.get("engine"), why)); return 0
        print("SELFTEST RED %s / %s / %r" % (v, o.get("error") or o.get("engine"), (o.get("text") or "")[:80])); return 1
    except Exception as e:                                             # noqa: BLE001
        print("SELFTEST RED %s" % type(e).__name__); return 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _font(d):
    from PIL import ImageFont
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, 64)
    try:
        return ImageFont.load_default(size=64)
    except TypeError:
        return ImageFont.load_default()


if __name__ == "__main__":
    a = sys.argv[1:] or ["show"]
    if a[0] == "ocr" and len(a) > 1:
        print(json.dumps(ocr_file(a[1])))
        sys.exit(0)
    if a[0] == "selftest":
        sys.exit(selftest())
    if a[0] == "tick":
        sys.exit(tick())
    if a[0] == "show":
        sys.exit(tick(dry=True))
    print(__doc__)
