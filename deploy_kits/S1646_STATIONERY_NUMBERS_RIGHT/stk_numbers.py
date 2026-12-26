#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stk_numbers.py -- the numbered stationery's numbers (the Scan App). Written once at S1646_STATIONERY_NUMBERS_RIGHT (session
784, 26-Dec-2026) from S1625 + S1626 + S1628 + S1629 + S1630 + S1634's mount line (six patches, read whole first).

  1  'Numbers to enter' (S1625): every line of a NUMBERED item on a live stationery paper (Clinic or NK side; an all-NK paper on
     the NK Pathology lane too, S1626), whose paper was FIRST SORTED on or after stationery.numfor_since (default 14-Dec-2026),
     that has no number range yet, asks its range: From = printed up to + 1, To = From + the numbers that came - 1 (editable).
     Save makes the print (stk_print, the paper's day); a print already typed by hand on or after that day can be taken ('This
     is it'); 'No numbers on these' closes a line with none. A line takes up to six ranges (S1628); a range that wholly covers a
     print entered and not yet tied takes it as part of these books. The card stands on his Stationery page, Stationery diya and
     the sort page, for the owner and whoever may sort. English for every login (his rule of 15-Dec).
  2  The one page's numbered rows whose number in use cannot be read show 'printed up to N' (S1625) and the books that last came
     (S1629); the Booking slip's books LEFT are read from NK Pathology's /root/labdata/lab.db READ ONLY (S1630).
  S1646 (S780's review, kit 2): A6 the line asks by its paper's first sort, not the paper's date . B7 a line counted in pieces
     ('Booking slip 1000') is read as numbers, not books, and a long range is not pre-filled . B6 a new print below the number
     in use is marked 'spare' as the print form does . B3 a print marked 'used' (a finished book entered for the record) is
     never a book left and never offered . B9 English for every login . B15 'No numbers on these' has an Undo for the owner
     (on the card, for 30 days) . the in-use number, the ties on a re-save and the print void: stk_books.py.
Its own tables: stk_numfor(line_id PRIMARY KEY, print_id, how 'print' / 'link' / 'none', by_whom, at) and (S1628)
stk_numfor_part(line_id, print_id, how 'new' / 'taken', by_whom, at) -- every print a line's ranges hold. It writes stk_print (insert
only, and marks a new print 'spare', S1646) and stk_numfor (an owner's Undo deletes a 'none' row, S1646); nothing else.
No number in this file."""
import datetime
import html as _html
import json
import os
import re
import sqlite3
import sys

from flask import jsonify, request

VERSION = "S1646"
ST = None
AR = None
MOUNTED = False
SINCE_KEY = "stationery.numfor_since"
SINCE_DEFAULT = "2026-12-14"
DDL = "CREATE TABLE IF NOT EXISTS stk_numfor(line_id INTEGER PRIMARY KEY, print_id INTEGER, how TEXT NOT NULL, by_whom TEXT, at TEXT)"
DDL_PART = ("CREATE TABLE IF NOT EXISTS stk_numfor_part(id INTEGER PRIMARY KEY, line_id INTEGER NOT NULL, print_id INTEGER NOT NULL, "
            "how TEXT NOT NULL, by_whom TEXT, at TEXT)")
MAX_RANGES = 6
PAGES = ("s568_stock", "s568_issue", "s674_sort")
MAX_SPAN = 100000
# S1626: a paper whose lines all went to NK is moved by the stationery sort to the NK Pathology lane (lab_purchase) -- outside the
# stationery-lane rule; its lines are still the listed supplier's (account_rows' own rule: not a second scan, not set aside).
NK_LANE = "(b.dup_of IS NULL AND b.status<>'rejected' AND COALESCE(b.lane,'')='lab_purchase' AND COALESCE(%s,'')='nk')"

EN = {"title": "Numbers to enter", "lead": "These numbered books came on a challan. Type the first and the last number printed on them "
      "(checked from the books) — numbered stock is counted by number, so it shows only once this is saved.",
      "books": "books", "a_book": "a book", "challan": "challan", "from": "From", "to": "To", "save": "Save", "this": "This is it",
      "typed": "Already entered", "none": "No numbers on these", "saved": "Saved", "for_nk": "for NK", "for_clinic": "Clinic",
      "up": "printed up to %s", "bad": "Type the first and the last number (the last not below the first).",
      "clash": "%s %s–%s is already entered (%s–%s).", "gone": "This line is already done.", "net": "Not saved — check the internet and tap Save again.",
      "more": "+ another range (a book skipped in the numbering)", "two": "Two ranges overlap each other.",
      "taken": "%s was already entered (%s) — taken as part of these books", "count": "%s numbers = %s books", "of": "numbers",
      "came": "%s %s (%s)", "book1": "book", "bookn": "books", "inuse_no": "number in use not read yet",
      "left": "%s %s", "out": "%s with the doctors and desks", "last": "No. %s last used", "month": "%s used in 30 days",
      "nones": "Closed with no numbers (Undo puts it back on this list)", "undo": "Undo", "undone": "Back on the list.",
      "pieces": "%s numbers (%s books)"}
PIECES = ("number", "numbers", "slip", "slips", "leaf", "leaves", "page", "pages")         # never "pcs" / "nos": books come so on challans
PREFILL_BOOKS = 20
HI = None                                                            # S1646 (B9): English for every login


def _w():
    return EN


def ensure(db):
    db.execute(DDL)
    db.execute(DDL_PART)


def _linked(db):
    out = set()
    for sql in ("SELECT print_id FROM stk_numfor WHERE print_id IS NOT NULL", "SELECT print_id FROM stk_numfor_part"):
        try:
            out |= {r[0] for r in db.execute(sql)}
        except sqlite3.Error:
            pass
    return out


def _since(db):
    try:
        r = db.execute("SELECT value FROM settings WHERE key=?", (SINCE_KEY,)).fetchone()
        v = (r[0] if r else "") or ""
        return v[:10] if len(v) >= 10 else SINCE_DEFAULT
    except sqlite3.Error:
        return SINCE_DEFAULT


def _rows(db, sql, args=()):
    return [dict(zip([c[0] for c in cur.description], r)) for cur in [db.execute(sql, args)] for r in cur.fetchall()]


def _has_state(db):
    try:
        return "state" in {r[1] for r in db.execute("PRAGMA table_info(stk_print)")}
    except sqlite3.Error:
        return False


def live_prints(db, iid=None, cols="id, item_id, from_no, to_no, day"):
    """B3: the item's prints that hold books -- not voided, and not marked 'used' (a finished book entered for the record)."""
    w = "COALESCE(voided_at,'')=''" + (" AND COALESCE(state,'')<>'used'" if _has_state(db) else "")
    if iid is None:
        return _rows(db, "SELECT %s FROM stk_print WHERE %s ORDER BY from_no, id" % (cols, w))
    return _rows(db, "SELECT %s FROM stk_print WHERE item_id=? AND %s ORDER BY from_no, id" % (cols, w), (iid,))


def _pieces(unit, qty, size):
    """B7: the line's quantity is numbers, not books -- more than 100 of them, or a unit that names numbers and at least a book's worth."""
    u = re.sub(r"[^a-z]", "", (unit or "").lower())
    return (qty or 0) > 100 or (u in PIECES and (qty or 0) >= (size or 1))


def _has_side(db):
    return "side" in {r[1] for r in db.execute("PRAGMA table_info(stationery_line)")}


def pending(db, done=None):
    """The lines of numbered items that still want their number range, oldest first, each with its suggested From / To."""
    meta = ST.s1214_meta(db)
    items = {i["id"]: i for i in ST.item_rows(db, active_only=True)}
    num = {i for i in items if ST._s1214_kind(meta, i)[0] == "numbered"}
    if not num:
        return []
    if done is None:
        try:
            done = {r[0] for r in db.execute("SELECT line_id FROM stk_numfor")}
        except sqlite3.Error:
            done = set()
        linked = _linked(db)
    else:
        done, linked = done
    side = "l.side" if _has_side(db) else "'clinic'"
    first = ("COALESCE(NULLIF(substr((SELECT MIN(COALESCE(x.at,'')) FROM stationery_line x WHERE x.bill_id=l.bill_id "
             "AND x.bill_created_at=l.bill_created_at),1,10),''), l.day)")          # A6: the paper's first sort, not its date
    sql = ("SELECT l.id AS line, l.item_id AS item, l.qty AS qty, l.unit AS lunit, l.day AS lday, l.ts AS ts, %s AS side, b.id AS bill, "
           "b.stamp_no AS stamp, b.bill_no AS no, b.bill_date AS bdate " % side + ST._JOIN +
           " WHERE l.voided_at='' AND l.item_id IS NOT NULL AND l.not_stock=0 AND l.qty IS NOT NULL AND l.qty>0 AND " + first + ">=? AND "
           + "(" + ST._paper_sql(db, "b") + " OR " + NK_LANE % side + ") ORDER BY l.ts, l.id")
    lines = [x for x in _rows(db, sql, (_since(db),)) if x["item"] in num and x["line"] not in done]
    if not lines:
        return []
    top = {}
    for p in _rows(db, "SELECT item_id, from_no, to_no FROM stk_print WHERE voided_at='' ORDER BY id"):
        top[p["item_id"]] = max(top.get(p["item_id"], 0), p["to_no"])          # printed up to: every print, a 'used' one too
    prints = live_prints(db)
    out = []
    for x in lines:
        it = items[x["item"]]
        src = ST._s1214_kind(meta, x["item"])[2]
        size = ST._s1357_book(src, it["name"])
        whole = abs(x["qty"] - round(x["qty"])) < 1e-9
        if _pieces(x.get("lunit") or it.get("unit"), x["qty"], size) and whole:          # B7: a line counted in numbers, not books
            nums = int(round(x["qty"]))
            books = (nums // size) if (size and nums % size == 0) else (round(nums / float(size), 1) if size else nums)
        else:
            books = int(round(x["qty"])) if whole else x["qty"]
            nums = int(round(x["qty"] * size)) if isinstance(books, int) else None
        day = (x["bdate"] or x["lday"] or "")[:10]
        frm = top.get(x["item"], 0) + 1 if x["item"] in top else ""
        to = (frm + nums - 1) if (frm != "" and nums and nums <= PREFILL_BOOKS * size) else ""
        if to != "":
            top[x["item"]] = to                                      # a second line of the same item follows the first
        cand = [{"id": p["id"], "a": p["from_no"], "b": p["to_no"], "day": ST._dmy(p["day"])}
                for p in prints if p["item_id"] == x["item"] and (p["day"] or "") >= day and p["id"] not in linked]
        out.append({"line": x["line"], "item": x["item"], "name": it["name"], "books": books, "nums": nums, "size": size, "nk": (x["side"] or "") == "nk",
                    "stamp": x["stamp"] or "", "no": x["no"] or "", "day": day, "dmy": ST._dmy(day), "from": frm, "to": to, "cand": cand})
    return out


def _int(v):
    try:
        n = int(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return None
    return n if 0 < n < 10 ** 9 else None


def save(db, body, who, now):
    """One line closed: 'print' (a new range), 'link' (a print already typed by hand), or 'none'. Returns the answer; no commit."""
    w = _w()
    if not isinstance(body, dict):
        raise ValueError(w["bad"])
    try:
        lid = int(body.get("line") or 0)
    except (TypeError, ValueError):
        lid = 0
    row = next((p for p in pending(db) if p["line"] == lid), None)
    if row is None:
        raise LookupError(w["gone"])
    how = body.get("how") or "print"
    if how == "print":
        raw = body.get("ranges")
        if not isinstance(raw, list) or not raw:
            raw = [{"from": body.get("from"), "to": body.get("to")}]
        rs = []
        for x in raw:
            if not isinstance(x, dict) or (str(x.get("from") or "").strip() == "" and str(x.get("to") or "").strip() == ""):
                continue
            a, b = _int(x.get("from")), _int(x.get("to"))
            if a is None or b is None or b < a or b - a + 1 > MAX_SPAN:
                raise ValueError(w["bad"])
            rs.append((a, b))
        if not rs or len(rs) > MAX_RANGES:
            raise ValueError(w["bad"])
        rs.sort()
        if any(rs[k][0] <= rs[k - 1][1] for k in range(1, len(rs))):
            raise ValueError(w["two"])
        linked = _linked(db)
        old = _rows(db, "SELECT id, from_no, to_no, day FROM stk_print WHERE item_id=? AND voided_at='' ORDER BY from_no", (row["item"],))
        taken, parts = [], []
        for a, b in rs:
            inside = []
            for p in old:
                if p["to_no"] < a or p["from_no"] > b:
                    continue
                if p["from_no"] >= a and p["to_no"] <= b and p["id"] not in linked:
                    inside.append(p)
                else:
                    raise ValueError(w["clash"] % (row["name"], a, b, p["from_no"], p["to_no"]))
            cur_a = a
            for p in sorted(inside, key=lambda z: z["from_no"]):
                if p["from_no"] > cur_a:
                    parts.append((cur_a, p["from_no"] - 1))
                cur_a = p["to_no"] + 1
                taken.append(p)
            if cur_a <= b:
                parts.append((cur_a, b))
        note = ("challan %s · %s" % (row["no"], row["stamp"])) if row["no"] else ("paper %s" % row["stamp"])
        ids = []
        for a, b in parts:
            cur = db.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, note, by_whom, at) VALUES(?,?,?,?,?,?,?)",
                             (row["item"], a, b, row["day"] or now[:10], note[:120], who, now))
            ids.append(cur.lastrowid)
            db.execute("INSERT INTO stk_numfor_part(line_id, print_id, how, by_whom, at) VALUES(?,?,?,?,?)", (lid, cur.lastrowid, "new", who, now))
            _spare(db, row["item"], cur.lastrowid, b)
        for p in taken:
            db.execute("INSERT INTO stk_numfor_part(line_id, print_id, how, by_whom, at) VALUES(?,?,?,?,?)", (lid, p["id"], "taken", who, now))
        first = ids[0] if ids else taken[0]["id"]
        db.execute("INSERT INTO stk_numfor(line_id, print_id, how, by_whom, at) VALUES(?,?,?,?,?)", (lid, first, "print", who, now))
        ST._audit(db, "stationery_print", {"ids": ids, "taken": [p["id"] for p in taken], "ranges": rs, "item": row["item"], "day": row["day"],
                                           "line": lid, "by": VERSION})
        n = sum(b - a + 1 for a, b in rs)
        txt = "%s %s" % (w["saved"], ", ".join("%s–%s" % r for r in rs))
        if taken:
            txt += " · " + w["taken"] % (", ".join("%s–%s" % (p["from_no"], p["to_no"]) for p in taken), ", ".join(ST._dmy(p["day"]) for p in taken))
        size = row["size"] or 1
        txt += " · " + w["count"] % (format(n, ","), ("%g" % (n / float(size))))
        return {"ok": True, "line": lid, "text": txt}
    if how == "link":
        try:
            pid = int(body.get("print") or 0)
        except (TypeError, ValueError):
            pid = 0
        p = next((c for c in row["cand"] if c["id"] == pid), None)
        if p is None:
            raise ValueError(w["gone"])
        db.execute("INSERT INTO stk_numfor(line_id, print_id, how, by_whom, at) VALUES(?,?,?,?,?)", (lid, pid, "link", who, now))
        ST._audit(db, "stationery_print_linked", {"line": lid, "print": pid, "by": VERSION})
        return {"ok": True, "line": lid, "text": "%s %s–%s" % (w["saved"], p["a"], p["b"])}
    if how == "none":
        db.execute("INSERT INTO stk_numfor(line_id, print_id, how, by_whom, at) VALUES(?,?,?,?,?)", (lid, None, "none", who, now))
        ST._audit(db, "stationery_print_none", {"line": lid, "by": VERSION})
        return {"ok": True, "line": lid, "text": w["saved"]}
    raise ValueError(w["bad"])


def _spare(db, iid, pid, to_no):
    """B6: a print wholly below the number in use is a spare book (the print form's own S1260 rule)."""
    try:
        if not _has_state(db):
            return
        ser = ST.SLIP_SRC_S1214.get(ST._s1214_kind(ST.s1214_meta(db), iid)[2])
        now = ST.s1214_slips(ST._today()).get(ser, (None, None))[0] if ser else None
        if now is not None and to_no < now:
            db.execute("UPDATE stk_print SET state='spare' WHERE id=? AND COALESCE(state,'')=''", (pid,))
    except Exception as ex:                                          # noqa: BLE001
        print("stk_numbers S1646: spare rule left out (%r)" % ex, file=sys.stderr)


def nones(db, days=30):
    """B15: the lines closed with 'No numbers on these' in the last days, newest first (the owner's Undo)."""
    since = (ST._today() - datetime.timedelta(days=days)).isoformat()
    try:
        return _rows(db, "SELECT f.line_id AS line, f.at AS at, l.qty AS qty, i.name AS name, b.stamp_no AS stamp, b.bill_no AS no "
                         "FROM stk_numfor f JOIN stationery_line l ON l.id=f.line_id JOIN bills b ON b.id=l.bill_id "
                         "JOIN stationery_item i ON i.id=l.item_id WHERE f.how='none' AND l.voided_at='' AND substr(COALESCE(f.at,''),1,10)>=? "
                         "ORDER BY f.at DESC, f.line_id DESC LIMIT 20", (since,))
    except sqlite3.Error:
        return []


def undo_none(db, lid, who):
    if not db.execute("DELETE FROM stk_numfor WHERE line_id=? AND how='none'", (lid,)).rowcount:
        raise LookupError(_w()["gone"])
    ST._audit(db, "stationery_print_none_undone", {"line": lid, "by": VERSION, "who": who})
    return {"ok": True, "line": lid, "text": _w()["undone"]}


def undo_view():
    db = AR.get_db()
    if ST._role() != "owner":
        return jsonify(ok=False, error="403"), 403
    try:
        lid = int((request.get_json(silent=True) or {}).get("line") or 0)
        out = undo_none(db, lid, ST._who())
        db.commit()
        return jsonify(out)
    except LookupError as e:
        db.rollback()
        return jsonify(ok=False, error=str(e)), 409
    except (ValueError, TypeError) as e:
        db.rollback()
        return jsonify(ok=False, error=str(e)), 400


def _may(db):
    try:
        return ST._role() == "owner" or bool(ST.may_sort(db))
    except Exception:                                                # noqa: BLE001
        return False


def save_view():
    db = AR.get_db()
    if not _may(db):
        return jsonify(ok=False, error="403"), 403
    try:
        ensure(db)
        out = save(db, request.get_json(silent=True) or {}, ST._who(), ST._now())
        db.commit()
        return jsonify(out)
    except LookupError as e:
        db.rollback()
        return jsonify(ok=False, error=str(e)), 409
    except (ValueError, TypeError) as e:
        db.rollback()
        return jsonify(ok=False, error=str(e)), 400


def card(db):
    """The 'Numbers to enter' card, or '' when nothing waits or this login may not sort."""
    if not _may(db):
        return ""
    ps = pending(db)
    nn = nones(db) if ST._role() == "owner" else []
    if not ps and not nn:
        return ""
    w = _w()
    e = lambda s: _html.escape(str(s), quote=True)                   # noqa: E731
    rows = []
    for p in ps:
        if p["nums"] is not None and p["nums"] != (p["books"] * p["size"] if isinstance(p["books"], int) else None):
            books = w["pieces"] % (format(p["nums"], ","), p["books"])
        else:
            books = "%s %s (%s %s)" % (p["books"], w["books"], w["a_book"], p["size"])
        who = w["for_nk"] if p["nk"] else w["for_clinic"]
        paper = " · ".join(x for x in ((w["challan"] + " " + p["no"]) if p["no"] else "", p["stamp"], p["dmy"]) if x)
        cand = "".join('<div class=s1625c>%s: <b>%s–%s</b> (%s) <button type=button class=s1625l data-print="%d">%s</button></div>'
                       % (e(w["typed"]), p_["a"], p_["b"], e(p_["day"]), p_["id"], e(w["this"])) for p_ in p["cand"])
        rows.append('<div class=s1625r data-line="%d"><div><b>%s</b> · %s · %s</div><div class=s1625m>%s</div>'
                    '<div class=s1625g><div class="s1625f s1625p"><label>%s <input class=s1625a inputmode=numeric value="%s"></label>'
                    '<label>%s <input class=s1625b inputmode=numeric value="%s"></label></div></div>'
                    '<div class=s1625f><button type=button class=s1625m2>%s</button><span class=s1625t data-want="%s"></span></div>'
                    '<div class=s1625f><button type=button class=s1625s>%s</button><button type=button class=s1625n>%s</button></div>%s'
                    '<div class=s1625x></div></div>'
                    % (p["line"], e(p["name"]), e(books), e(who), e(paper), e(w["from"]), e(p["from"]), e(w["to"]), e(p["to"]),
                       e(w["more"]), e(p["nums"] if p["nums"] is not None else ""),
                       e(w["save"]), e(w["none"]), cand))
    return ("<style>#s1625{background:#FFF7E6;border:2px solid #C98A1B;border-radius:12px;padding:12px 14px;margin:10px 0 14px;font-size:15px}"
            "#s1625 h3{margin:0 0 4px;font-size:17px}#s1625 .s1625r{background:#fff;border-radius:10px;padding:8px 10px;margin:8px 0}"
            "#s1625 .s1625m{color:#5C5C57;font-size:13px}#s1625 .s1625f{display:flex;flex-wrap:wrap;gap:8px;align-items:end;margin-top:6px}"
            "#s1625 input{width:120px;font-size:17px;padding:6px;text-align:center}#s1625 button{min-height:38px;border-radius:8px;"
            "border:1px solid #1D4E89;background:#fff;color:#1D4E89;font-weight:700;padding:0 12px}#s1625 .s1625s{background:#1D4E89;color:#fff}"
            "#s1625 .s1625n{border-color:#9C978C;color:#5C5C57;font-weight:400}#s1625 .s1625c{margin-top:6px;font-size:14px}"
            "#s1625 .s1625x{font-size:14px;margin-top:4px}#s1625 .s1625r.done{opacity:.6}#s1625 .s1625m2{border-style:dashed;font-weight:400}"
            "#s1625 .s1625t{font-size:14px;align-self:center}#s1625 .s1625t.off{color:#8A1C12;font-weight:700}#s1625 .s1625k{border-color:#9C978C;color:#8A1C12;width:38px;padding:0}</style>"
            '<div id=s1625><h3>%s — %d</h3><div class=s1625m>%s</div>%s%s</div>'
            % (e(w["title"]), len(ps), e(w["lead"]), "".join(rows), _nones_html(nn, w, e)) +
            "<script>(function(){var R=document.getElementById('s1625');if(!R)return;var U=%s,NET=%s,OF=%s,FR=%s,TO=%s,MAX=%d;"
            "function nums(r){var t=0,ok=true;r.querySelectorAll('.s1625p').forEach(function(p){var a=parseInt(p.querySelector('.s1625a').value,10),b=parseInt(p.querySelector('.s1625b').value,10);"
            "if(!isNaN(a)&&!isNaN(b)&&b>=a)t+=b-a+1;else if(p.querySelector('.s1625a').value||p.querySelector('.s1625b').value)ok=false;});return [t,ok];}"
            "function tot(r){var s=r.querySelector('.s1625t'),n=nums(r),want=s.getAttribute('data-want');s.textContent=n[0]?('= '+n[0].toLocaleString('en-IN')+' '+OF+(want?' / '+(+want).toLocaleString('en-IN'):'')):'';"
            "s.classList.toggle('off',!!(want&&n[0]&&n[0]!=+want));}"
            "function wire(r,p){p.querySelectorAll('input').forEach(function(i){i.addEventListener('input',function(){i.value=i.value.replace(/[^0-9]/g,'').slice(0,9);tot(r);});});"
            "var k=p.querySelector('.s1625k');if(k)k.onclick=function(){p.remove();tot(r);r.querySelector('.s1625m2').disabled=false;};}"
            "function go(r,b){b.line=+r.getAttribute('data-line');var x=r.querySelector('.s1625x');x.textContent='\\u2026';x.style.color='';"
            "fetch(U,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)})"
            ".then(function(q){return q.json();}).then(function(j){if(j.ok){x.textContent='\\u2713 '+j.text;x.style.color='#17603C';r.classList.add('done');"
            "r.querySelectorAll('button,input').forEach(function(z){z.disabled=true;});}else{x.textContent=j.error||'';x.style.color='#8A1C12';}})"
            ".catch(function(){x.textContent=NET;x.style.color='#8A1C12';});}"
            "R.querySelectorAll('.s1625r').forEach(function(r){"
            "r.querySelectorAll('.s1625p').forEach(function(p){wire(r,p);});tot(r);"
            "r.querySelector('.s1625m2').onclick=function(){var g=r.querySelector('.s1625g'),ps=g.querySelectorAll('.s1625p');if(ps.length>=MAX)return;"
            "var d=document.createElement('div');d.className='s1625f s1625p';d.innerHTML='<label>'+FR+' <input class=s1625a inputmode=numeric></label><label>'+TO+' <input class=s1625b inputmode=numeric></label><button type=button class=s1625k aria-label=x>\\u2715</button>';"
            "g.appendChild(d);wire(r,d);d.querySelector('input').focus();if(ps.length+1>=MAX)this.disabled=true;};"
            "r.querySelector('.s1625s').onclick=function(){var rs=[];r.querySelectorAll('.s1625p').forEach(function(p){rs.push({from:p.querySelector('.s1625a').value,to:p.querySelector('.s1625b').value});});go(r,{how:'print',ranges:rs});};"
            "r.querySelector('.s1625n').onclick=function(){go(r,{how:'none'});};"
            "r.querySelectorAll('.s1625l').forEach(function(l){l.onclick=function(){go(r,{how:'link',print:+l.getAttribute('data-print')});};});"
            "});"
            "R.querySelectorAll('.s1646u').forEach(function(u){u.onclick=function(){var x=u.parentNode.querySelector('.s1625x');u.disabled=true;x.textContent='\\u2026';"
            "fetch(%s,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({line:+u.getAttribute('data-line')})})"
            ".then(function(q){return q.json();}).then(function(j){if(j.ok){x.textContent='\\u2713 '+j.text;x.style.color='#17603C';setTimeout(function(){location.reload();},700);}"
            "else{x.textContent=j.error||'';x.style.color='#8A1C12';u.disabled=false;}}).catch(function(){x.textContent=NET;x.style.color='#8A1C12';u.disabled=false;});};});"
            "})();</script>" % (json.dumps(_url()), json.dumps(w["net"]), json.dumps(w["of"]), json.dumps(_html.escape(w["from"])), json.dumps(_html.escape(w["to"])), MAX_RANGES, json.dumps(_url("s1646_undo"))))


def _url(ep="s1625_save"):
    from flask import url_for
    return url_for(ep)


def _nones_html(nn, w, e):
    if not nn:
        return ""
    rows = "".join('<div class=s1625f><span>%s · %s · %s</span><button type=button class=s1646u data-line="%d">%s</button><span class=s1625x></span></div>'
                   % (e(n["name"]), e(n["qty"] if n["qty"] is not None else ""), e(" ".join(x for x in ((w["challan"] + " " + n["no"]) if n["no"] else "",
                      n["stamp"] or "") if x)), n["line"], e(w["undo"])) for n in nn)
    return '<details class=s1625m style="margin-top:8px"><summary>%s — %d</summary>%s</details>' % (e(w["nones"]), len(nn), rows)


def _inject(orig):
    def w(*a, **kw):
        rv = orig(*a, **kw)
        try:
            db = AR.get_db()
            c = card(db)
            if not c:
                return rv
            if isinstance(rv, str):
                t = rv
            elif hasattr(rv, "get_data") and (getattr(rv, "mimetype", "") or "") == "text/html" and getattr(rv, "status_code", 200) == 200:
                t = rv.get_data(as_text=True)
            else:
                return rv
            i = t.find("<main")
            j = t.find(">", i) if i >= 0 else -1
            if j < 0:
                return rv
            t = t[:j + 1] + c + t[j + 1:]
            if isinstance(rv, str):
                return t
            rv.set_data(t)
            return rv
        except Exception as ex:                                      # noqa: BLE001
            print("stk_numbers S1625: card left out (%r)" % ex, file=sys.stderr)
            return rv
    w.__name__ = getattr(orig, "__name__", "s1625_wrapped")
    w._s1625 = True
    return w


def _last_came(db, iid):
    """(numbers, day) of the books that last came for this item: the newest challan line tied to it, else its newest print."""
    r = db.execute("SELECT f.line_id, f.print_id FROM stk_numfor f JOIN stationery_line l ON l.id=f.line_id WHERE l.item_id=? "
                   "AND f.how IN ('print','link') ORDER BY l.ts DESC, l.id DESC LIMIT 1", (iid,)).fetchone()
    ids = set()
    if r:
        ids.add(r[1])
        try:
            ids |= {x[0] for x in db.execute("SELECT print_id FROM stk_numfor_part WHERE line_id=?", (r[0],))}
        except sqlite3.Error:
            pass
        ps = [p for p in _rows(db, "SELECT id, from_no, to_no, day FROM stk_print WHERE item_id=? AND voided_at=''", (iid,)) if p["id"] in ids]
    else:
        ps = _rows(db, "SELECT id, from_no, to_no, day FROM stk_print WHERE item_id=? AND voided_at='' ORDER BY day DESC, id DESC LIMIT 1", (iid,))
    if not ps:
        return None, None
    return sum(p["to_no"] - p["from_no"] + 1 for p in ps), max(p["day"] or "" for p in ps)


def _lab_db():
    return os.environ.get("LAB_DB_FOR_STK", "/root/labdata/lab.db")


def _num(v):
    s = ("%s" % (v,)).strip() if v is not None else ""
    if re.fullmatch(r"\d+\.0+", s):
        s = s.split(".")[0]
    s = s.lstrip("0")
    return int(s) if s.isdigit() and len(s) < 10 else None


def booking_state(db, iid, size):
    """S1630: the Booking slip's books left, read from NK's lab.db (read only). None when it cannot be read."""
    prints = live_prints(db, iid, "from_no, to_no")                  # B3: a 'used' print holds no book left
    if not prints or not size:
        return None
    path = _lab_db()
    if not os.path.exists(path):
        return None
    used, reg = {}, []
    try:
        con = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=5)
        try:
            names = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            q = []
            if "lab_sample" in names:
                q.append("SELECT slip_no, day FROM lab_sample WHERE cancelled_at IS NULL AND slip_no IS NOT NULL")
            if "lab_collect" in names:
                q.append("SELECT slip_no, day FROM lab_collect WHERE cancelled_at IS NULL AND COALESCE(state,'')<>'cancelled' AND slip_no IS NOT NULL")
            if "lab_slip_cancel" in names:
                q.append("SELECT slip_no, '' FROM lab_slip_cancel")
            if not q:
                return None
            for sql in q:
                for s, d in con.execute(sql):
                    n = _num(s)
                    if n is not None and (d or "") >= used.get(n, ""):
                        used[n] = d or ""
            if "lab_book" in names:
                reg = [(a, b) for a, b in con.execute("SELECT first_no, last_no FROM lab_book") if a is not None and b is not None]
        finally:
            con.close()
    except sqlite3.Error:
        return None
    inside = lambda n: any(p["from_no"] <= n <= p["to_no"] for p in prints)      # noqa: E731
    mine = {n: d for n, d in used.items() if inside(n)}
    total = left = 0
    for p in prints:
        k = p["from_no"]
        while k <= p["to_no"]:
            e = min(k + size - 1, p["to_no"])
            total += 1
            if not any(k <= n <= e for n in mine) and not any(not (b < k or a > e) for a, b in reg):
                left += 1
            k = e + 1
    since = (ST._today() - datetime.timedelta(days=30)).isoformat()
    return {"left": left, "out": total - left, "last": max(mine) if mine else None, "month": sum(1 for d in mine.values() if d and d[:10] >= since)}


def _issue_rows(old):
    def f(db, ok):
        reg, prn = old(db, ok)
        try:
            meta = ST.s1214_meta(db)
            up = dict(db.execute("SELECT item_id, MAX(to_no) FROM stk_print WHERE voided_at='' GROUP BY item_id").fetchall())
            w = _w()
            for r in prn:
                if ST._s1214_kind(meta, r["id"])[0] == "numbered" and r.get("stock_text") == "—" and up.get(r["id"]):
                    extra = w["up"] % format(up[r["id"]], ",")
                    if ST._s1214_kind(meta, r["id"])[2] == "lab_booking":
                        bs = booking_state(db, r["id"], ST._s1357_book("lab_booking", r.get("name") or ""))
                        if bs is not None:
                            r["stock_text"] = w["left"] % (bs["left"], w["book1"] if bs["left"] == 1 else w["bookn"])
                            bits = [w["out"] % ("%d %s" % (bs["out"], w["book1"] if bs["out"] == 1 else w["bookn"]))]
                            if bs["last"]:
                                bits.append(w["last"] % bs["last"])
                            bits.append(w["month"] % bs["month"])
                            r["sub"] = " · ".join([x for x in (r.get("sub") or "", " · ".join(bits), extra) if x])
                            continue
                    n, day = _last_came(db, r["id"])
                    if n:
                        src = ST._s1214_kind(meta, r["id"])[2]
                        b = n / float(ST._s1357_book(src, r.get("name") or ""))
                        bt = ("%d" % b) if abs(b - round(b)) < 1e-9 else ("%.1f" % b)
                        r["stock_text"] = w["came"] % (bt, w["book1"] if bt == "1" else w["bookn"], ST._dmy(day)[:5])
                        extra += " · " + w["inuse_no"]
                    r["sub"] = (r["sub"] + " · " + extra) if r.get("sub") else extra
        except Exception as ex:                                      # noqa: BLE001
            print("stk_numbers S1625: printed-up-to left out (%r)" % ex, file=sys.stderr)
        return reg, prn
    f._s1625 = True
    return f


def look(db_path):
    """Read-only: what would wait on the live database now (the installer's own look; nothing written)."""
    global ST
    if ST is None:
        import stationery as _st
        ST = _st
    con = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True)
    con.row_factory = sqlite3.Row
    try:
        try:
            done = {r[0] for r in con.execute("SELECT line_id FROM stk_numfor")}
        except sqlite3.Error:
            done = set()
        linked = _linked(con)
        return pending(con, (done, linked))
    finally:
        con.close()


def mount(st, ar):
    global ST, AR, MOUNTED
    if MOUNTED:
        return VERSION
    ST, AR = st, ar
    db = sqlite3.connect(ar.DB_PATH)
    try:
        ensure(db)
        db.commit()
    finally:
        db.close()
    ar.app.add_url_rule("/stationery/numbers/save", "s1625_save", ar.checker_required(save_view), methods=["POST"])
    ar.app.add_url_rule("/stationery/numbers/undo", "s1646_undo", ar.checker_required(undo_view), methods=["POST"])
    vf = ar.app.view_functions
    for ep in PAGES:
        if ep in vf and not getattr(vf[ep], "_s1625", False):
            vf[ep] = _inject(vf[ep])
    if not getattr(st.s1357_issue_rows, "_s1625", False):
        st.s1357_issue_rows = _issue_rows(st.s1357_issue_rows)
    try:                                                             # S1633: the item history panel (its own file)
        import stk_history as _stk_history_s1633
        _stk_history_s1633.mount(st, ar, sys.modules[__name__])
    except Exception as _ex_s1633:                                   # noqa: BLE001
        print("stk_numbers S1633: stk_history NOT mounted (%r)" % _ex_s1633, file=sys.stderr)
    try:                                                             # S1634: the NK receipt book given book by book (its own file)
        import stk_give as _stk_give_s1634
        _stk_give_s1634.mount(st, ar, sys.modules[__name__])
    except Exception as _ex_s1634:                                   # noqa: BLE001
        print("stk_numbers S1634: stk_give NOT mounted (%r)" % _ex_s1634, file=sys.stderr)
    MOUNTED = True
    return VERSION
