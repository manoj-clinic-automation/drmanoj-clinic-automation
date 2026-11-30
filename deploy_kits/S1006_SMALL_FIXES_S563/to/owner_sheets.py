#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""owner_sheets.py -- S316 (18-Sep-2026), over S315. The owner's own two lists, on a page he can work:
the X-RAY INVENTORY and the PROCEDURE -> CONSUMABLES map (D546).

WHAT CHANGED AT S316, IN HIS WORDS. "The form you made me fill is not the proper one -- extract the
X-rays from the excel sheet, remove the X-ray word from the item name, do your own spelling
corrections, make a list of the various X-rays you find, and then I will only edit those or approve
those or reject those or maybe add some. Same for procedures -- I have shared a list with you
previously. No backfill; future work is what matters."

So nothing here asks him to fill a blank page. Both lists arrive ALREADY WRITTEN and every line waits
for one tap -- approve, or reject, or a corrected name:
  * THE X-RAYS come from `xray_seed.json`, which is the S223 extraction of the clinic's OWN
    "X-RAY DETAIL RAGISTER" -- 6,177 entries, 1,197 distinct typed forms, reduced to 19 studies in
    frequency order, spellings corrected (SHUOLDER/SHOLDER/SHOUKDER -> SHOULDER, CARVICAL ->
    CERVICAL, SPAINE -> SPINE, ELWOB -> ELBOW, CLAVICAL -> CLAVICLE, FORAM -> FOREARM), the word
    X-RAY itself dropped, and PROSISER taken out because he ruled it a PROCEDURE, not an X-ray.
  * THE PROCEDURES come from `proc_seed.json`, which is his own ruling of 04-Sep-2026: the eleven
    cast/slab sites (U slab may be a cast too; the clavicle bandage is neither), the five ILI sites,
    and dressing -- with the consumables exactly as he ruled them (size x quantity where he asked for
    dropdowns, stockinette used/not-used only, Loftypred OR Viracort, the D600 drape selectable).
NO BACKFILL. Past rows are never loaded as history; this is a list for the work that comes next.

WHY IT EXISTS. The chamber screen S267 designed fills a price by itself and, later, takes the
consumables off stock. Neither list exists anywhere in the system: Docterz's day lines carry a
section (consult / xray / proc) and an amount, never the name of the X-ray or the procedure. The
owner was asked for "one sheet, your words" -- this is that sheet, on the portal instead of on paper,
so nothing has to be typed twice and the chamber screen reads it directly.

WHAT IT SHOWS HIM, AND WHERE THE SEED COMES FROM
  * Every distinct amount actually billed under X-ray and under procedures in the last 180 days,
    with how many times and when it was last seen -- read from clinic_day_line, the store, not a page.
    He puts a name against an amount; the row is then a price-list line.
  * The consumables he can tap: the pharmacy's own item master. stock_item_section (S313) when it is
    there -- Consumables first, then the rest -- else the newest stock_snapshot. Read-only: this page
    never writes a pharmacy table.

WHAT IT WRITES. Two tables of its own in finance.db, created on first request (F-303):
    owner_service        one row per X-ray or procedure: name, price, active, who set it and when
    owner_service_item   the consumables of a procedure: item, quantity, unit, note
Nothing else is touched. No money, no ledger, no stock.

WHO. The doctor only: the clinic unit's checker AND a name in OWNER_SHEET_USERS (default manoj).
Reception and the staff never see it; the tile is doctor-only too.

THE READ-BACK DOOR. /finance/clinic/sheets/api/services returns both lists as JSON for the chamber
screen that comes next -- one authored source, no second copy.

S441 (01-Oct-2026, F-665, the owner's preference of 28-Sep for collapsible sections and no long scroll):
  * ONE SHORT LINE PER ITEM -- name · price · side · his call. Tap the line and it opens to edit; the
    consumables stay folded inside it. Procedures are grouped and every group folds.
  * EVERY SAVE HAPPENS IN PLACE (fetch): the line redraws itself, nothing reloads, nothing jumps to the top.
  * THE FAULT: _back() dropped ?kind=xray, so every X-ray save landed on the procedures view. Every form now
    carries its kind, and the no-JavaScript fallback redirects back to the same view.

S691 (01-Nov-2026, kit S691_LISTS_FILM_STUDY, the owner 06:55 IST: "When adding x-rays film size option and number of films
for the study are also missing, it's required also"): every X-ray line carries its FILM -- size (8x10 / 11x14), films per
study, and "both sides on one film" -- shown on the line and changed inside it; a NEW X-ray cannot be added without a film
size. Kept in the film log's own table xf_study through xray_film.set_study (one store; the film log and his lists page read
it). The film log's separate per-study setting is retired to a link here.

Flask and the standard library only. No patient name, no number, no secret (F-185).
"""
import datetime as dt
import json
import os

from flask import Blueprint, g, jsonify, redirect, request

bp = Blueprint("owner_sheets", __name__)

_db = None
_require = None
_audit = None
UNIT = "clinic"
OWNERS = tuple(x.strip().lower() for x in
               os.environ.get("OWNER_SHEET_USERS", "manoj").split(",") if x.strip())
SEED_DAYS = int(os.environ.get("OWNER_SHEET_SEED_DAYS", "180"))
KINDS = (("xray", "X-ray"), ("proc", "Procedure"))
# S321: the folder every relative form action on this page resolves against.
# Set from the blueprint's own url_prefix in init(), with the trailing slash
# a browser needs -- see the header of patch_owner_sheets_s321.py.
BASE = "/finance/clinic/sheets/"
KIND_OF = dict(KINDS)
FILM_SIZES = (("8x10", "8×10"), ("11x14", "11×14"))                 # S691
FILM_LABEL = dict(FILM_SIZES)


def _xf():
    """The film log module (xray_film.py, beside this app); None when it cannot be loaded."""
    try:
        import xray_film as XF                                         # noqa: PLC0415
        return XF
    except Exception:                                                  # noqa: BLE001
        return None

SCHEMA = """
CREATE TABLE IF NOT EXISTS owner_service (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  kind       TEXT    NOT NULL,                 -- xray | proc
  name       TEXT    NOT NULL,
  price_p    INTEGER NOT NULL DEFAULT 0,
  active     INTEGER NOT NULL DEFAULT 1,
  code       TEXT    NOT NULL DEFAULT '',      -- S316: the seed's own code (KNEE, LS, AK, ILI-HE ...)
  status     TEXT    NOT NULL DEFAULT 'pending',  -- pending | approved | rejected (his tap)
  seen       INTEGER NOT NULL DEFAULT 0,       -- how often the register carried it (evidence, not a figure to use)
  grp        TEXT    NOT NULL DEFAULT '',      -- Cast / slab · Injection (ILI) · Dressing
  forms      TEXT    NOT NULL DEFAULT '',      -- cast,slab -- what the chamber screen may offer
  source     TEXT    NOT NULL DEFAULT '',      -- register-S223 | ruling-S225 | owner
  note       TEXT    NOT NULL DEFAULT '',
  created_by TEXT    NOT NULL DEFAULT '',
  created_ts TEXT    NOT NULL DEFAULT '',
  updated_by TEXT    NOT NULL DEFAULT '',
  updated_ts TEXT    NOT NULL DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_owner_service ON owner_service(kind, name);

CREATE TABLE IF NOT EXISTS owner_service_item (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  service_id INTEGER NOT NULL REFERENCES owner_service(id),
  item       TEXT    NOT NULL,
  qty        REAL    NOT NULL DEFAULT 1,
  unit       TEXT    NOT NULL DEFAULT '',
  ask        TEXT    NOT NULL DEFAULT '',      -- S316: size_qty | used_yesno | one_of | selectable
  sizes      TEXT    NOT NULL DEFAULT '',
  note       TEXT    NOT NULL DEFAULT '',
  added_by   TEXT    NOT NULL DEFAULT '',
  added_ts   TEXT    NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_owner_service_item ON owner_service_item(service_id);
"""

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def _now():
    return dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")


def _today():
    return dt.datetime.now(IST).date()


def init(app, db_getter, require_fn, audit_fn=None, unit="clinic",
         url_prefix="/finance/clinic/sheets"):
    """Mounted by finance_app inside the CLINIC namespace, so the front gate's
    _unit_for_path already resolves this page to the clinic unit -- no change to
    the gate, and a login with no clinic role never reaches a route here."""
    global _db, _require, _audit, UNIT, BASE
    _db, _require, _audit, UNIT = db_getter, require_fn, audit_fn, unit
    BASE = (url_prefix or "").rstrip("/") + "/"          # S321
    app.register_blueprint(bp, url_prefix=url_prefix)


NEW_COLS = (("owner_service", "code", "TEXT NOT NULL DEFAULT ''"),
            ("owner_service", "status", "TEXT NOT NULL DEFAULT 'pending'"),
            ("owner_service", "seen", "INTEGER NOT NULL DEFAULT 0"),
            ("owner_service", "grp", "TEXT NOT NULL DEFAULT ''"),
            ("owner_service", "forms", "TEXT NOT NULL DEFAULT ''"),
            ("owner_service", "source", "TEXT NOT NULL DEFAULT ''"),
            ("owner_service", "side", "TEXT NOT NULL DEFAULT ''"),      # S322 / S323: '' or 'ask'
            ("owner_service_item", "ask", "TEXT NOT NULL DEFAULT ''"),
            ("owner_service_item", "sizes", "TEXT NOT NULL DEFAULT ''"))


def ensure(con):
    """Idempotent, and safe over an S315 table that has none of the S316 columns:
    the table is created if absent, then each new column is added if missing, then the
    two seed files are loaded ONCE (a row already there is never overwritten)."""
    con.executescript(SCHEMA)
    for table, col, decl in NEW_COLS:
        have = [r[1] for r in con.execute("PRAGMA table_info(%s)" % table)]
        if col not in have:
            con.execute("ALTER TABLE %s ADD COLUMN %s %s" % (table, col, decl))
    con.commit()
    seed(con)


SEED_DIR = os.environ.get("OWNER_SHEET_SEED_DIR", os.path.dirname(os.path.abspath(__file__)))


def _seed_file(name):
    path = os.path.join(SEED_DIR, name)
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:                                   # noqa: BLE001 -- a missing seed is not a fault
        return None


def seed(con):
    """Load the two lists the FIRST time only. Keyed on (kind, code): a row he has already
    touched -- renamed, priced, approved or rejected -- is never written over, and nothing
    is ever deleted here. Returns how many rows were added."""
    added = 0
    x = _seed_file("xray_seed.json")
    if x:
        for st in x.get("studies", []):
            if con.execute("SELECT 1 FROM owner_service WHERE kind='xray' AND code=?",
                           (st["code"],)).fetchone():
                continue
            con.execute("INSERT INTO owner_service (kind,name,price_p,code,status,seen,grp,source,"
                        "created_by,created_ts,updated_by,updated_ts) "
                        "VALUES ('xray',?,0,?,'pending',?,'X-ray','register-S223','seed',?,'seed',?)",
                        (st["label"], st["code"], int(st.get("seen", 0)), _now(), _now()))
            added += 1
    p = _seed_file("proc_seed.json")
    if p:
        items = p.get("items", {})
        for pr in p.get("procedures", []):
            row = con.execute("SELECT id FROM owner_service WHERE kind='proc' AND code=?",
                              (pr["code"],)).fetchone()
            if row:
                continue
            cur = con.execute("INSERT INTO owner_service (kind,name,price_p,code,status,grp,forms,source,"
                              "created_by,created_ts,updated_by,updated_ts) "
                              "VALUES ('proc',?,0,?,'pending',?,?,'ruling-S225','seed',?,'seed',?)",
                              (pr["label"], pr["code"], pr.get("group", ""),
                               ",".join(pr.get("forms", [])), _now(), _now()))
            sid = cur.lastrowid
            added += 1
            for key in pr.get("items", []):
                it = items.get(key)
                if not it:
                    continue
                con.execute("INSERT INTO owner_service_item (service_id,item,qty,unit,ask,sizes,"
                            "added_by,added_ts) VALUES (?,?,?,'',?,?,'seed',?)",
                            (sid, it["label"], 1, it.get("ask", ""), ",".join(it.get("sizes", [])), _now()))
    con.commit()
    return added


def _owner():
    """(user, None) for the doctor; (None, response) for anyone else. Two gates:
    the clinic unit's checker role, then the name allow-list."""
    u, err = _require("checker", unit=UNIT)
    if err:
        return None, err
    name = (u if isinstance(u, str) else (u or {}).get("user", "")).strip().lower()
    if name not in OWNERS:
        return None, (jsonify(ok=False, error="not_the_owner",
                              message="These two sheets are the doctor's own."), 403)
    return name, None


def rupees(p):
    return "%s" % ("{:,}".format(int(round(p / 100.0))))


def _paise(text):
    """'500' or '500.50' or '₹1,500' -> paise. Refuses anything else."""
    s = (text or "").strip().replace(",", "").replace("₹", "").replace("Rs", "").replace("rs", "")
    if not s:
        raise ValueError("a price is needed")
    try:
        v = float(s)
    except ValueError:
        raise ValueError("the price is a number, like 500")
    if v < 0 or v > 1000000:
        raise ValueError("that price looks wrong")
    return int(round(v * 100))


# ---------------------------------------------------------------- the seed
def billed_amounts(con, kind, days=None):
    """Every distinct amount actually billed under this section, newest activity
    first. READ from clinic_day_line -- the store Docterz's own export lands in."""
    days = SEED_DAYS if days is None else days
    since = (_today() - dt.timedelta(days=days)).isoformat()
    rows = []
    try:
        for r in con.execute(
                "SELECT amount_p, COUNT(*) AS times, MAX(business_date) AS last_seen "
                "FROM clinic_day_line WHERE section=? AND business_date>=? AND amount_p>0 "
                "GROUP BY amount_p ORDER BY times DESC, amount_p", (kind, since)):
            rows.append({"amount_p": r["amount_p"], "amount": rupees(r["amount_p"]),
                         "times": r["times"], "last_seen": r["last_seen"]})
    except Exception:                                   # noqa: BLE001 -- no Docterz rows yet
        return []
    return rows


def consumable_items(con, limit=400):
    """The pharmacy's own item master, read-only. stock_item_section (S313) when
    it exists -- Consumables first -- else the newest stock_snapshot."""
    out, seen = [], set()
    try:
        for r in con.execute("SELECT item, section FROM stock_item_section "
                             "ORDER BY CASE WHEN LOWER(section)='consumables' THEN 0 ELSE 1 END, item"):
            if r["item"] not in seen:
                seen.add(r["item"])
                out.append({"item": r["item"], "section": r["section"]})
    except Exception:                                   # noqa: BLE001
        pass
    if not out:
        try:
            as_on = con.execute("SELECT (SELECT as_on FROM stock_snapshot GROUP BY as_on ORDER BY "      # S488: the newest by date
                                "substr(as_on,7,4)||substr(as_on,4,2)||substr(as_on,1,2) DESC LIMIT 1) AS a").fetchone()["a"]
            if as_on:
                for r in con.execute("SELECT item FROM stock_snapshot WHERE as_on=? ORDER BY item",
                                     (as_on,)):
                    if r["item"] not in seen:
                        seen.add(r["item"])
                        out.append({"item": r["item"], "section": ""})
        except Exception:                               # noqa: BLE001
            pass
    return out[:limit]


# ---------------------------------------------------------------- the sheets
def services(con, kind=None):
    ensure(con)
    where, args = ("WHERE kind=?", (kind,)) if kind else ("", ())
    rows = []
    films = None                                                       # S691: {service_id: (size, films, both_one)}
    if kind in (None, "xray"):
        XF = _xf()
        if XF is not None:
            try:
                XF._ensure(con)
                films = XF.studies(con)
            except Exception:                                          # noqa: BLE001
                films = None
    for r in con.execute("SELECT * FROM owner_service %s ORDER BY kind, "
                         "CASE status WHEN 'pending' THEN 0 WHEN 'approved' THEN 1 ELSE 2 END, "
                         "seen DESC, name" % where, args):
        items = [dict(id=i["id"], item=i["item"], qty=i["qty"], unit=i["unit"], note=i["note"],
                      ask=i["ask"], sizes=i["sizes"])
                 for i in con.execute("SELECT * FROM owner_service_item WHERE service_id=? ORDER BY item",
                                      (r["id"],))]
        rows.append({"id": r["id"], "kind": r["kind"], "name": r["name"],
                     "price_p": r["price_p"], "price": rupees(r["price_p"]),
                     "active": bool(r["active"]), "note": r["note"],
                     "code": r["code"], "status": r["status"], "seen": r["seen"],
                     "grp": r["grp"], "forms": r["forms"], "source": r["source"],
                     "side": r["side"],                                  # S322
                     "film": (films.get(r["id"], ("", 1, 0)) if films is not None else None) if r["kind"] == "xray" else None,

                     "updated_by": r["updated_by"], "updated_ts": r["updated_ts"],
                     "items": items})
    return rows


def add_service(con, who, kind, name, price_text, note="", size=None, films=None):
    ensure(con)
    kind = (kind or "").strip().lower()
    if kind not in KIND_OF:
        raise ValueError("X-ray or procedure -- nothing else")
    name = " ".join((name or "").split())[:80]
    if not name:
        raise ValueError("a name is needed")
    price_p = _paise(price_text) if (price_text or "").strip() else 0
    XF = None
    if kind == "xray":                                                 # S691: a new X-ray needs its film size
        size = (size or "").strip()
        if size not in FILM_LABEL:
            raise ValueError("pick the film size, 8x10 or 11x14")
        try:
            films = int(films or 1)
        except ValueError:
            raise ValueError("films per study is a number")
        XF = _xf()
        if XF is None:
            raise ValueError("the film log is not loaded -- the film size cannot be saved now")
        if not (1 <= films <= XF.FILMS_MAX):
            raise ValueError("films per study: 1 to %d" % XF.FILMS_MAX)
    dup = con.execute("SELECT id FROM owner_service WHERE kind=? AND LOWER(name)=LOWER(?)",
                      (kind, name)).fetchone()
    if dup:
        raise ValueError("%s is already on the list" % name)
    cur = con.execute("INSERT INTO owner_service (kind,name,price_p,note,status,source,grp,"
                      "created_by,created_ts,updated_by,updated_ts) "
                      "VALUES (?,?,?,?,'approved','owner',?,?,?,?,?)",
                      (kind, name, price_p, (note or "").strip()[:200],
                       "X-ray" if kind == "xray" else "", who, _now(), who, _now()))
    con.commit()
    if XF is not None:
        XF.set_study(con, cur.lastrowid, size, films, 0, who)
    if _audit:
        try:
            _audit("owner_service", str(cur.lastrowid), "add", "", "%s %s %d" % (kind, name, price_p), who)
        except Exception:                               # noqa: BLE001
            pass
    return cur.lastrowid


def set_price(con, who, sid, price_text):
    ensure(con)
    price_p = _paise(price_text)
    r = con.execute("SELECT price_p FROM owner_service WHERE id=?", (sid,)).fetchone()
    if not r:
        raise ValueError("no such line")
    con.execute("UPDATE owner_service SET price_p=?, updated_by=?, updated_ts=? WHERE id=?",
                (price_p, who, _now(), sid))
    con.commit()
    if _audit:
        try:
            _audit("owner_service", str(sid), "price", str(r["price_p"]), str(price_p), who)
        except Exception:                               # noqa: BLE001
            pass
    return price_p


def set_active(con, who, sid, on):
    ensure(con)
    con.execute("UPDATE owner_service SET active=?, updated_by=?, updated_ts=? WHERE id=?",
                (1 if on else 0, who, _now(), sid))
    con.commit()


def set_film(con, who, sid, size, films, both_one):
    """S691: an X-ray line's film -- size, films per study, both sides on one film -- through xray_film.set_study."""
    XF = _xf()
    if XF is None:
        raise ValueError("the film log is not loaded -- the film size cannot be saved now")
    r = con.execute("SELECT kind, name FROM owner_service WHERE id=?", (sid,)).fetchone()
    if not r or r["kind"] != "xray":
        raise ValueError("film size belongs to an X-ray")
    size = (size or "").strip()
    if size not in FILM_LABEL and size != "":
        raise ValueError("film size 8x10 or 11x14")
    try:
        films, both_one = int(films or 1), int(both_one or 0)
    except ValueError:
        raise ValueError("films per study is a number")
    if (r["name"] or "").strip().lower().startswith("both"):
        both_one = 0                                                   # a 'Both' study never doubles anyway (the film log's rule)
    XF.set_study(con, sid, size, films, both_one, who)


def set_side(con, who, sid, ask):
    """S322: does this line ask which side, right or left? His tap, per row.
    Side is never part of the name and never a second row -- the two sides are
    one line at one charge, and which side it was belongs to the visit, not to
    the list."""
    ensure(con)
    con.execute("UPDATE owner_service SET side=?, updated_by=?, updated_ts=? WHERE id=?",
                ("ask" if ask else "", who, _now(), sid))
    con.commit()
    return "ask" if ask else ""


def set_status(con, who, sid, status):
    """His tap: approved or rejected. Nothing is deleted -- a rejected line stays,
    greyed, and can be brought back, because 'rejected' is itself an answer."""
    ensure(con)
    if status not in ("approved", "rejected", "pending"):
        raise ValueError("approve or reject -- nothing else")
    r = con.execute("SELECT status FROM owner_service WHERE id=?", (sid,)).fetchone()
    if not r:
        raise ValueError("no such line")
    con.execute("UPDATE owner_service SET status=?, updated_by=?, updated_ts=? WHERE id=?",
                (status, who, _now(), sid))
    con.commit()
    if _audit:
        try:
            _audit("owner_service", str(sid), "status", r["status"], status, who)
        except Exception:                               # noqa: BLE001
            pass
    return status


def rename(con, who, sid, name):
    ensure(con)
    name = " ".join((name or "").split())[:80]
    if not name:
        raise ValueError("a name is needed")
    r = con.execute("SELECT kind, name FROM owner_service WHERE id=?", (sid,)).fetchone()
    if not r:
        raise ValueError("no such line")
    if con.execute("SELECT id FROM owner_service WHERE kind=? AND LOWER(name)=LOWER(?) AND id<>?",
                   (r["kind"], name, sid)).fetchone():
        raise ValueError("%s is already on the list" % name)
    con.execute("UPDATE owner_service SET name=?, updated_by=?, updated_ts=? WHERE id=?",
                (name, who, _now(), sid))
    con.commit()
    if _audit:
        try:
            _audit("owner_service", str(sid), "rename", r["name"], name, who)
        except Exception:                               # noqa: BLE001
            pass
    return name


def counts(con, kind):
    ensure(con)
    out = {"pending": 0, "approved": 0, "rejected": 0}
    for r in con.execute("SELECT status, COUNT(*) AS n FROM owner_service WHERE kind=? GROUP BY status",
                         (kind,)):
        out[r["status"]] = r["n"]
    return out


def add_item(con, who, sid, item, qty_text="1", unit="", note=""):
    ensure(con)
    s = con.execute("SELECT kind FROM owner_service WHERE id=?", (sid,)).fetchone()
    if not s:
        raise ValueError("no such line")
    if s["kind"] != "proc":
        raise ValueError("consumables belong to a procedure, not to an X-ray")
    item = " ".join((item or "").split())[:100]
    if not item:
        raise ValueError("pick an item")
    try:
        qty = float((qty_text or "1").strip())
    except ValueError:
        raise ValueError("the quantity is a number")
    if qty <= 0 or qty > 1000:
        raise ValueError("that quantity looks wrong")
    if con.execute("SELECT id FROM owner_service_item WHERE service_id=? AND LOWER(item)=LOWER(?)",
                   (sid, item)).fetchone():
        raise ValueError("%s is already on this procedure" % item)
    cur = con.execute("INSERT INTO owner_service_item (service_id,item,qty,unit,note,added_by,added_ts) "
                      "VALUES (?,?,?,?,?,?,?)",
                      (sid, item, qty, (unit or "").strip()[:20], (note or "").strip()[:200], who, _now()))
    con.commit()
    return cur.lastrowid


def drop_item(con, who, iid):
    ensure(con)
    con.execute("DELETE FROM owner_service_item WHERE id=?", (iid,))
    con.commit()


def unnamed(con, kind):
    """The seed amounts that still carry no name -- what is left for him to do."""
    have = {r["price_p"] for r in con.execute("SELECT price_p FROM owner_service WHERE kind=?", (kind,))}
    return [a for a in billed_amounts(con, kind) if a["amount_p"] not in have]


def _esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def _shell(body, msg="", cls="ok"):
    note = ("<div class='%s' id='note'>%s</div>" % (cls, _esc(msg))) if msg else "<div id='note' style='display:none'></div>"
    html = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=5">
<title>Procedures &amp; prices</title><style>
body{margin:0;padding:12px;background:#dfe5e9;color:#14181c;font:16px/1.45 "Segoe UI",system-ui,sans-serif}
h1{font-size:21px;color:#14456e;margin:0 0 4px}
.mut{color:#3c464e;font-size:14px}
.ok{background:#e6f4ea;border-left:6px solid #2f7d5c;padding:8px 12px;margin-bottom:10px}
.bad{background:#fadbd8;border-left:6px solid #9c2a20;padding:8px 12px;margin-bottom:10px}
details.sec{background:#fffdf7;border:2px solid #8a9aa6;border-radius:10px;margin:0 0 10px}
details.sec>summary{cursor:pointer;padding:12px 14px;font-weight:700;font-size:18px;color:#14456e;list-style:none}
details.sec>summary::after{content:" ▾";color:#8a9aa6}details.sec[open]>summary::after{content:" ▴"}
details.grp{border-top:1px solid #d5dde3}details.grp>summary{cursor:pointer;padding:9px 14px;font-weight:600;color:#14456e;background:#eef2f5}
details.it{border-top:1px solid #e3e8ec}details.it>summary{cursor:pointer;padding:8px 12px;display:flex;gap:8px;align-items:center;list-style:none;font-size:15px}
details.it>summary::-webkit-details-marker,details.sec>summary::-webkit-details-marker{display:none}
details.it[open]>summary{background:#f4f7fa}
.nm{flex:1 1 auto;min-width:0}.pr{font-weight:700;white-space:nowrap}
.chip{font-size:12px;padding:1px 6px;border-radius:10px;white-space:nowrap;min-width:14px;text-align:center}
.c-ok{background:#e6f4ea;color:#2f7d5c}.c-no{background:#fadbd8;color:#9c2a20}.c-wait{background:#fff1c9;color:#7a5b00}.c-side{background:#e3ecf7;color:#14456e}
details.it.off>summary .nm{opacity:.5;text-decoration:line-through}
.ed{padding:6px 14px 12px;display:flex;flex-direction:column;gap:8px}
input,select{font:16px "Segoe UI",system-ui,sans-serif;padding:7px;border:1px solid #8a9aa6;border-radius:7px;background:#fff}
input.name{min-width:0;flex:1 1 180px}input.p{width:100px}
button{font:15px "Segoe UI",system-ui,sans-serif;padding:7px 13px;border:0;border-radius:8px;background:#14456e;color:#fff;cursor:pointer}
button.lite{background:#eef2f5;color:#14456e;border:1px solid #8a9aa6}
form.inline{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:0}
.items{margin:4px 0 0;padding-left:18px;font-size:14px}.tag{font-size:13px;color:#3c464e}
details.cons>summary{cursor:pointer;color:#3c464e;font-size:14px}
.card{background:#fffdf7;border:2px solid #8a9aa6;border-radius:10px;padding:12px 14px;margin:0 0 10px}
#toast{position:fixed;left:50%%;bottom:18px;transform:translateX(-50%%);background:#14456e;color:#fff;padding:9px 16px;border-radius:20px;display:none;z-index:50;font-size:15px}
#toast.bad{background:#9c2a20}
</style></head><body><h1>Procedures &amp; prices</h1>
<p class="mut">Tap a line to change it. Every change saves where you are — the chamber screen reads what you approve.</p>
%s%s<div id="toast"></div><p class="mut"><a href="/portal">&larr; Portal</a></p>
<script>
(function(){
 var T=document.getElementById("toast"),tt=null;
 function toast(m,bad){T.textContent=m;T.className=bad?"bad":"";T.style.display="block";clearTimeout(tt);tt=setTimeout(function(){T.style.display="none";},2600);}
 document.addEventListener("submit",function(e){
  var f=e.target; if(!f.matches("form[data-live]"))return; e.preventDefault();
  var it=f.closest("details.it"), btn=e.submitter||f.querySelector("button"); if(btn)btn.disabled=true;
  var fd=new FormData(f); if(e.submitter&&e.submitter.name){fd.append(e.submitter.name,e.submitter.value);}
  fetch(f.action,{method:"POST",body:fd,headers:{"X-Requested-With":"fetch","Accept":"application/json"},credentials:"same-origin"})
   .then(function(r){return r.json().catch(function(){return {ok:false,msg:"HTTP "+r.status};});})
   .then(function(j){
    if(btn)btn.disabled=false;
    if(!j.ok){toast(j.msg||"Not saved",true);return;}
    if(it&&j.html){var w=document.createElement("div");w.innerHTML=j.html;var n=w.firstElementChild;if(n){n.open=true;it.parentNode.replaceChild(n,it);}}
    if(j.counts){Object.keys(j.counts).forEach(function(k){var c=document.getElementById("cnt-"+k);if(c)c.textContent=j.counts[k];});}
    toast(j.msg||"Saved");
   }).catch(function(){if(btn)btn.disabled=false;toast("Not saved — check the connection",true);});
 },true);
})();
</script></body></html>""" % (note, body)
    # S321: every form on this page posts to a RELATIVE action, and without this
    # tag a browser drops the last path segment and posts to a route that does
    # not exist (the owner got "page not accessible" on Approve, 19-Sep).
    return html.replace('<meta charset="utf-8">',
                        '<meta charset="utf-8"><base href="%s">' % BASE, 1)


_STATUS_CHIP = {"approved": ("c-ok", "✓"), "rejected": ("c-no", "✕"), "pending": ("c-wait", "?")}
_STATUS_WORD = {"approved": "approved", "rejected": "rejected", "pending": "waiting for you"}


def _form(action, kind, sid, inner, extra=""):
    return ("<form class='inline' method='post' action='%s' data-live='1'>"
            "<input type='hidden' name='id' value='%d'><input type='hidden' name='kind' value='%s'>%s%s</form>"
            % (action, sid, kind, extra, inner))


def _item_html(s_):
    """ONE short line per item (S441): name · price · side · his call. Tapped, it opens to edit; consumables fold inside."""
    kind, sid = s_["kind"], s_["id"]
    cls, word = _STATUS_CHIP.get(s_["status"], ("c-wait", s_["status"]))
    asks = (s_.get("side") or "") == "ask"
    fl = s_.get("film")                                                # S691: (size, films, both_one) or None
    fchip = ""
    if kind == "xray" and fl is not None:
        fchip = ("<span class='chip c-side'>%s &times; %d</span>" % (FILM_LABEL[fl[0]], fl[1]) if fl[0] in FILM_LABEL
                 else "<span class='chip c-wait'>film?</span>")
    line = ("<summary><span class='nm'>%s</span><span class='pr'>%s</span>%s%s<span class='chip %s' title='%s'>%s</span></summary>"
            % (_esc(s_["name"]), ("&#8377;" + s_["price"]) if s_["price_p"] else "<span class='tag'>no price</span>",
               fchip, "<span class='chip c-side'>R/L</span>" if asks else "", cls, _STATUS_WORD.get(s_["status"], ""), word))
    ed = [_form("rename", kind, sid, "<input class='name' name='name' value='%s' aria-label='name'>"
                "<button class='lite' type='submit'>rename</button>" % _esc(s_["name"])),
          _form("price", kind, sid, "<span class='tag'>price &#8377;</span><input class='p' name='price' value='%s' inputmode='decimal' "
                "placeholder='—'><button type='submit'>save</button>" % (s_["price"] if s_["price_p"] else ""))]
    calls = []
    if s_["status"] != "approved":
        calls.append("<button type='submit' name='s' value='approved'>Approve</button>")
    if s_["status"] != "rejected":
        calls.append("<button class='lite' type='submit' name='s' value='rejected'>Reject</button>")
    side = "" if asks else ("<form class='inline' method='post' action='side' data-live='1'><input type='hidden' name='id' value='%d'>"
                            "<input type='hidden' name='kind' value='%s'><input type='hidden' name='ask' value='1'>"
                            "<button class='lite' type='submit'>ask R / L</button></form>" % (sid, kind))
    ed.append("<div class='inline' style='display:flex;gap:6px;flex-wrap:wrap'>%s%s</div>"
              % (_form("status", kind, sid, " ".join(calls)), side))
    if kind == "xray" and fl is not None:
        both_name = (s_["name"] or "").strip().lower().startswith("both")
        so = "".join("<option value='%s'%s>%s</option>" % (k, " selected" if fl[0] == k else "", v) for k, v in FILM_SIZES)
        if fl[0] not in FILM_LABEL:
            so = "<option value='' selected>film size not set</option>" + so
        fo = "".join("<option%s>%d</option>" % (" selected" if fl[1] == n else "", n) for n in range(1, 7))
        bo = ("" if both_name else "<select name='both_one' aria-label='both sides'>%s</select>" % "".join(
            "<option value='%s'%s>%s</option>" % (k, " selected" if fl[2] == int(k) else "", v)
            for k, v in (("0", "both sides: twice the films"), ("1", "both sides on one film"))))
        ed.append(_form("film", kind, sid, "<span class='tag'>film</span><select name='size' aria-label='film size'>%s</select>"
                        "<select name='films' aria-label='films per study'>%s</select><span class='tag'>films</span>%s"
                        "<button type='submit'>save</button>" % (so, fo, bo)))
    if kind == "xray":
        ed.append("<span class='tag'>%s%s</span>" % (("%d times in the register" % s_["seen"]) if s_["seen"] else "not in the register",
                                                     (" &middot; " + _esc(s_["code"])) if s_["code"] else ""))
    else:
        lis = "".join("<li>%s%s</li>" % (_esc(i["item"]), _ask_text(i)) for i in s_["items"]) or "<li class='mut'>nothing tracked</li>"
        forms = (" <span class='tag'>%s</span>" % _esc(s_["forms"].replace(",", " or "))) if s_["forms"] else ""
        ed.append("<details class='cons'><summary>Consumables (%d)%s</summary><ul class='items'>%s</ul></details>"
                  % (len(s_["items"]), forms, lis))
    if s_.get("updated_by"):
        ed.append("<span class='tag'>last change: %s %s</span>" % (_esc(s_["updated_by"]), _esc((s_.get("updated_ts") or "")[:16])))
    return "<details class='it%s' id='it-%d'>%s<div class='ed'>%s</div></details>" % (
        " off" if s_["status"] == "rejected" else "", sid, line, "".join(ed))


def _section_html(kind, rows, c, open_):
    title = "X-rays" if kind == "xray" else "Procedures"
    head = ("<summary>%s <span class='mut'>(<span id='cnt-%s-approved'>%d</span> approved &middot; "
            "<span id='cnt-%s-pending'>%d</span> waiting)</span></summary>"
            % (title, kind, c["approved"], kind, c["pending"]))
    if not rows:
        return "<details class='sec'%s>%s<p class='mut' style='padding:0 14px 12px'>Nothing on this list yet.</p></details>" % (
            " open" if open_ else "", head)
    out = []
    if kind == "xray":
        out.append("".join(_item_html(r) for r in rows))
    else:
        by = {}                                      # S447 (F-681): one block per group, wherever its rows sort
        for r in rows:
            by.setdefault(r["grp"] or "Other", []).append(r)
        first = ("Cast / slab", "Injection (ILI)", "Dressing")
        order = sorted(by, key=lambda g: (first.index(g) if g in first else len(first), g == "Other", g.lower()))
        groups = [(g, sorted(by[g], key=lambda r: (r["status"] != "pending", r["name"].lower()))) for g in order]
        for g, items in groups:
            pend = sum(1 for r in items if r["status"] == "pending")
            out.append("<details class='grp'%s><summary>%s <span class='tag'>%d%s</span></summary>%s</details>"
                       % (" open" if pend else "", _esc(g), len(items), (" &middot; %d waiting" % pend) if pend else "",
                          "".join(_item_html(r) for r in items)))
    return "<details class='sec' id='sec-%s'%s>%s%s</details>" % (kind, " open" if open_ else "", head, "".join(out))


_ASK = {"size_qty": "size &times; quantity, each time",
        "used_yesno": "used / not used only",
        "one_of": "one or the other",
        "selectable": "selectable, 1 piece"}


def _ask_text(i):
    bits = []
    if i.get("sizes"):
        bits.append(i["sizes"].replace(",", " &middot; "))
    if i.get("ask") in _ASK:
        bits.append(_ASK[i["ask"]])
    elif i.get("qty"):
        bits.append("&times; %g" % i["qty"])
    return (" <span class='tag'>(%s)</span>" % " &mdash; ".join(bits)) if bits else ""


def _amounts_hint(con, kind):
    """What the days actually carry, as a hint for pricing only. NOT a backfill and not a list
    to name: his ruling of 04-Sep stands -- history is evidence, never data for this module."""
    seeds = billed_amounts(con, kind)[:6]
    if not seeds:
        return ""
    return ("<p class='mut'>For the price, what your own days carry (%s): %s. "
            "(Only a hint — nothing from the past is loaded.)</p>"
            % ("X-ray" if kind == "xray" else "procedures",
               " &middot; ".join("&#8377;%s <span class='tag'>%d&times;</span>" % (a["amount"], a["times"]) for a in seeds)))


def _view():
    k = (request.values.get("kind") or "").strip().lower()
    return "xray" if k == "xray" else "proc"


@bp.route("", methods=["GET"])
@bp.route("/", methods=["GET"])
def page():
    who, err = _owner()
    if err:
        return err
    con = _db()
    ensure(con)
    msg, cls = request.args.get("m", ""), ("bad" if request.args.get("c") == "bad" else "ok")
    all_rows = services(con)
    items = consumable_items(con)
    only = _view()
    body = []
    for kind, _label in (("proc", "Procedure"), ("xray", "X-ray")):
        rows = [r for r in all_rows if r["kind"] == kind]
        body.append(_section_html(kind, rows, counts(con, kind), kind == only))
    body.append("<details class='sec'><summary>Add one that is not on either list</summary><div class='ed'>"
                "<form class='inline' method='post' action='add'>"
                "<select name='kind'><option value='proc'%s>Procedure</option><option value='xray'%s>X-ray</option></select>"
                "<input class='name' name='name' placeholder='name' required>"
                "<input class='p' name='price' placeholder='price (optional)' inputmode='decimal'>"
                "<span id='addfilm'%s><select name='size' aria-label='film size'><option value=''>film size…</option>%s</select>"
                "<select name='films' aria-label='films per study'>%s</select><span class='tag'>films</span></span>"
                "<button type='submit'>Add</button></form>"
                "<p class='mut'>Anything you add is approved already — it is your own line. An X-ray needs its film size.</p></div></details>"
                "<script>(function(){var k=document.querySelector(\"form[action='add'] select[name='kind']\"),f=document.getElementById('addfilm');"
                "if(!k||!f)return;function s(){f.style.display=k.value==='xray'?'':'none';}k.addEventListener('change',s);s();})();</script>"
                % ((" selected" if only == "proc" else ""), (" selected" if only == "xray" else ""),
                   "" if only == "xray" else " style='display:none'",
                   "".join("<option value='%s'>%s</option>" % kv for kv in FILM_SIZES),
                   "".join("<option>%d</option>" % n for n in range(1, 7))))
    body.append("<details class='sec'><summary>Price hints</summary><div class='ed'>%s%s</div></details>"
                % (_amounts_hint(con, "xray") or "<p class='mut'>No X-ray days yet.</p>", _amounts_hint(con, "proc")))
    body.append("<datalist id='items'>%s</datalist>"
                % "".join("<option value='%s'>" % _esc(i["item"]) for i in items))
    html = _shell("".join(body), msg, cls)
    if getattr(g, "xp_inner", False):                      # S1006 F-1775: drawn inside the X-rays page -- its forms say so
        html = html.replace("</form>", "<input type='hidden' name='from' value='xp'></form>")
    return html


def _live():
    return request.headers.get("X-Requested-With") == "fetch"


def _back(msg="", bad=False, sid=None):
    """S441 (F-665): the answer comes back to the SAME view. In place (fetch): JSON with the redrawn line and the counts.
    Without JavaScript: a redirect that keeps ?kind -- the old one dropped it, so X-ray saves landed on the procedures."""
    kind = _view()
    if _live():
        out = {"ok": not bad, "msg": msg}
        if sid:
            con = _db()
            row = next((r for r in services(con) if r["id"] == sid), None)
            if row is not None:
                out["html"] = _item_html(row)
                c = counts(con, row["kind"])
                out["counts"] = {"%s-approved" % row["kind"]: c["approved"], "%s-pending" % row["kind"]: c["pending"]}
        return jsonify(**out), (200 if not bad else 400)
    q = "?kind=%s" % kind
    if msg:
        q += "&m=%s&c=%s" % (msg.replace(" ", "+").replace("&", ""), "bad" if bad else "ok")
    if (request.values.get("from") or "") == "xp":        # S1006 F-1775: a save from his X-rays page's Prices tab goes back there
        import urllib.parse                                # noqa: PLC0415
        return redirect("/finance/slips/xray?" + urllib.parse.urlencode(
            [("tab", "prices"), ("kind", kind)] + ([("m", msg), ("c", "bad" if bad else "ok")] if msg else [])))
    return redirect("/finance/clinic/sheets" + q)


def _sid():
    try:
        return int(request.form.get("id", "0"))
    except ValueError:
        return 0


@bp.route("/add", methods=["POST"])
def route_add():
    who, err = _owner()
    if err:
        return err
    con = _db()
    try:
        add_service(con, who, request.form.get("kind"), request.form.get("name"),
                    request.form.get("price"), request.form.get("note", ""),
                    request.form.get("size"), request.form.get("films"))
    except ValueError as e:
        return _back(str(e), True)
    return _back("Added.")


@bp.route("/status", methods=["POST"])
def route_status():
    who, err = _owner()
    if err:
        return err
    sid = _sid()
    try:
        st = set_status(_db(), who, sid, request.form.get("s", ""))
    except ValueError as e:
        return _back(str(e), True, sid)
    return _back("Marked %s." % st, False, sid)


@bp.route("/rename", methods=["POST"])
def route_rename():
    who, err = _owner()
    if err:
        return err
    sid = _sid()
    try:
        rename(_db(), who, sid, request.form.get("name"))
    except ValueError as e:
        return _back(str(e), True, sid)
    return _back("Name saved.", False, sid)


@bp.route("/price", methods=["POST"])
def route_price():
    who, err = _owner()
    if err:
        return err
    sid = _sid()
    try:
        set_price(_db(), who, sid, request.form.get("price"))
    except ValueError as e:
        return _back(str(e), True, sid)
    return _back("Price saved.", False, sid)


@bp.route("/film", methods=["POST"])
def route_film():
    """S691: an X-ray line's film size, films per study, both sides on one film."""
    who, err = _owner()
    if err:
        return err
    sid = _sid()
    try:
        set_film(_db(), who, sid, request.form.get("size"), request.form.get("films"), request.form.get("both_one", "0"))
    except ValueError as e:
        return _back(str(e), True, sid)
    return _back("Film saved.", False, sid)


@bp.route("/active", methods=["POST"])
def route_active():
    who, err = _owner()
    if err:
        return err
    sid = _sid()
    set_active(_db(), who, sid, request.form.get("on") == "1")
    return _back("Done.", False, sid)


@bp.route("/side", methods=["POST"])
def route_side():
    who, err = _owner()
    if err:
        return err
    sid = _sid()
    on = set_side(_db(), who, sid, request.form.get("ask") == "1")
    return _back("Side asked." if on else "Side not asked.", False, sid)


@bp.route("/item/add", methods=["POST"])
def route_item_add():
    who, err = _owner()
    if err:
        return err
    sid = _sid()
    try:
        add_item(_db(), who, sid, request.form.get("item"),
                 request.form.get("qty", "1"), request.form.get("unit", ""))
    except ValueError as e:
        return _back(str(e), True, sid)
    return _back("Added to the procedure.", False, sid)


@bp.route("/item/drop", methods=["POST"])
def route_item_drop():
    who, err = _owner()
    if err:
        return err
    drop_item(_db(), who, int(request.form.get("id", "0")))
    return _back("Removed.")


@bp.route("/api/services")
def api_services():
    """The read-back door for the chamber screen (D546). Active lines only."""
    who, err = _owner()
    if err:
        return err
    con = _db()
    rows = [s for s in services(con) if s["active"] and s["status"] == "approved"]
    return jsonify(ok=True, count=len(rows), note="approved lines only (S316)",
                   xray=[s for s in rows if s["kind"] == "xray"],
                   proc=[s for s in rows if s["kind"] == "proc"])


@bp.route("/api/healthz")
def healthz():
    con = _db()
    ensure(con)
    n = con.execute("SELECT COUNT(*) AS n FROM owner_service").fetchone()["n"]
    return jsonify(ok=True, services=n)
