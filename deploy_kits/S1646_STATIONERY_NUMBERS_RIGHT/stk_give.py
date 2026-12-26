#!/usr/bin/env python3
"""stk_give.py -- S1634_NK_RECEIPT_ISSUE, S1635_NK_RECEIPT_FROM (the Scan App, session 778, 25-Dec-2026).

S1635 (F-2442): giving begins at the first book of the prints that came on a challan (stk_numfor / stk_numfor_part);
every book printed before it is counted as used (the NK receipt book: 9201 - 10300, since April). The number is kept in the
setting stationery.give_from.<item id> = "<first number> <day>", written once at mount when absent; the history shows it.

His word 21:46 ('issued') on F-2439, and 'Ok final build' 22:26 on the mock-up (https://claude.ai/artifact/LD8NphGgkXp6KxqeV9ywJW,
the board 'NK receipt book -- give a book'): the NK receipt book is given out book by book from Stationery diya.

    In the Numbered books part, the 'Receipt book — NK' row gets ONE button: 'Give next book to NK: 10301 – 10400'. One tap
    saves it (no second confirm; the server checks behind it): the next unused book of the printed ranges, lowest number
    first, to NK Pathology. 'Saved.' with an Undo shows until the page is left; the owner can void a book from his
    Stationery page later. The row's line says 'Old book still in use at NK' until the first new book is given, then
    'With NK now: <range> (given dd-mm)'; its count is the books left. Every book given shows in the item's history
    (stk_history).

    POST /stationery/books/give  {item, from}  -- who may issue stationery (stationery.may_issue) while the switch is ON;
                                                  'from' must be the book the screen offered, else 409 (a second tap or
                                                  another phone gave it already: the screen redraws)
    POST /stationery/books/undo  {id}          -- the owner at any time; the giver on the same day

The switch stationery.give_books (absent = OFF) is on his Switches card (switches.register at mount). OFF: the page is
exactly as before and both doors answer 403. Table stk_book_issue in assets.db, made at mount. Mounted from
stk_numbers.mount (one guarded line); stationery.py is not touched.

S1646 (S780's review, kit 2): B3 a print marked 'used' gives no book . B4 the books counted as used before giving began are the
books of the prints NOT tied to any challan line that lie below the lowest tied print -- the tie, not the setting (a book printed
lower that comes later, the skipped 10801 - 10900, is offered); the setting is read only when no print is tied . B13 one live
book per first number (a unique index): two phones cannot both give the same book -- the second gets 'already given'.
"""
import datetime
import json
import sqlite3
import sys
import time

VERSION = "S1646"
ST = None
AR = None
SN = None
MOUNTED = False
SWITCH = "stationery.give_books"
FROM_KEY = "stationery.give_from.%d"
SRCS = ("nk_receipt",)
PLACE = "lab"
PLACE_WORD = "NK Pathology"
PAGES = ("s568_stock", "s568_issue")
DDL = ("CREATE TABLE IF NOT EXISTS stk_book_issue(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, print_id INTEGER, from_no INTEGER NOT NULL, "
       "to_no INTEGER NOT NULL, place TEXT NOT NULL DEFAULT 'lab', day TEXT NOT NULL, ts REAL NOT NULL, by_whom TEXT, at TEXT, "
       "voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')")
W = {"btn": "Give next book to NK: %s", "saved": "Saved.", "given": "Book %s given to %s by %s, %s. %s left.", "undo": "Undo",
     "undone": "Undone. Book %s is back on the shelf. %s left.", "left": "%d book%s left", "old": "Old book still in use at NK",
     "with": "With NK now: %s (given %s)", "up": "printed up to %s", "none": "No book left to give: enter the next print first.",
     "last": "Last given: %s (%s, %s)", "void": "Void", "voided": "Voided. Book %s is back on the shelf.", "busy": "Please wait…",
     "off": "Giving books is switched off.", "deny": "Only who gives out stationery can do this.", "moved": "That book was already given. The screen is updated.",
     "fail": "Not saved. Press again.", "gone": "No such book given.", "late": "Only Dr Manoj can undo a book given on an earlier day."}


def _rows(db, sql, args=()):
    try:
        cur = db.execute(sql, args)
        names = [d[0] for d in cur.description]
        return [dict(zip(names, r)) for r in cur.fetchall()]
    except sqlite3.Error:
        return []


UNIQUE_DDL = "CREATE UNIQUE INDEX IF NOT EXISTS s1646_give_once ON stk_book_issue(item_id, from_no) WHERE voided_at=''"


def ensure(db):
    db.execute(DDL)
    try:
        db.execute(UNIQUE_DDL)                                       # B13 (made when the live rows allow it)
    except sqlite3.IntegrityError as ex:
        print("stk_give S1646: one-book guard not made (%r)" % ex, file=sys.stderr)


def on(db):
    try:
        return (ST._setting(db, SWITCH, "off") or "").strip().lower() == "on"
    except Exception:                                                # noqa: BLE001
        return False


def _role():
    try:
        return ST._role()
    except Exception:                                                # noqa: BLE001
        return ""


def may(db):
    try:
        return bool(ST.may_issue(db))
    except Exception:                                                # noqa: BLE001
        return False


def items(db):
    """{item id: (name, book size)} -- the active numbered items given book by book."""
    meta = ST.s1214_meta(db)
    out = {}
    for it in ST.item_rows(db, active_only=True):
        kind, _w, src, _s = ST._s1214_kind(meta, it["id"])
        if kind == "numbered" and src in SRCS:
            out[it["id"]] = (it["name"], ST._s1357_book(src, it["name"]))
    return out


def _rng(a, b):
    return "%d – %d" % (a, b)


def _dm(day):
    try:
        return ST._dmy((day or "")[:10])[:5]
    except Exception:                                                # noqa: BLE001
        return (day or "")[:10]


def books(db, iid, size):
    """Every printed book in number order: [(first, last, print id)]."""
    out = []
    for p in _prints(db, iid):
        k = p["from_no"]
        while k <= p["to_no"]:
            e = min(k + size - 1, p["to_no"])
            out.append((k, e, p["id"]))
            k = e + 1
    return out


def _prints(db, iid):
    """B3: the item's prints that hold books (not voided, not marked 'used')."""
    w = "COALESCE(voided_at,'')=''"
    try:
        if "state" in {r[1] for r in db.execute("PRAGMA table_info(stk_print)")}:
            w += " AND COALESCE(state,'')<>'used'"
    except sqlite3.Error:
        pass
    return _rows(db, "SELECT id, from_no, to_no FROM stk_print WHERE item_id=? AND %s ORDER BY from_no, id" % w, (iid,))


def tied_prints(db, iid):
    """{print id} of the item's live prints tied to a challan line (S1625 / S1628)."""
    out = set()
    for t in ("stk_numfor", "stk_numfor_part"):
        for r in _rows(db, "SELECT x.print_id AS pid FROM %s x JOIN stk_print p ON p.id=x.print_id WHERE p.item_id=? AND COALESCE(p.voided_at,'')=''" % t, (iid,)):
            if r["pid"] is not None:
                out.add(r["pid"])
    return out


def old_books(db, iid, bks):
    """B4: the books counted as used before giving began -- the untied prints' books below the lowest tied print."""
    tied = tied_prints(db, iid)
    if tied:
        low = min(b[0] for b in bks if b[2] in tied) if any(b[2] in tied for b in bks) else None
        if low is None:
            return []
        return [b for b in bks if b[2] not in tied and b[1] < low]
    gf = give_from(db, iid)
    return [b for b in bks if gf and b[0] < gf[0]]


def suggest_from(db, iid):
    """The first number of the lowest live print tied to a challan line (S1625/S1628), or None."""
    best = None
    for t in ("stk_numfor", "stk_numfor_part"):
        for r in _rows(db, "SELECT p.from_no AS a FROM %s x JOIN stk_print p ON p.id=x.print_id WHERE p.item_id=? AND COALESCE(p.voided_at,'')=''" % t, (iid,)):
            if r["a"] is not None and (best is None or r["a"] < best):
                best = r["a"]
    return best


def give_from(db, iid):
    """(first number given, day it was set) or None: books printed before it count as used."""
    try:
        v = (ST._setting(db, FROM_KEY % iid, "") or "").split()
        return (int(v[0]), v[1] if len(v) > 1 else "") if v else None
    except (ValueError, TypeError, AttributeError):
        return None


def set_from(db):
    """At mount: for each item given by the book with no start number yet, its suggested one (written once, never moved)."""
    n = 0
    for iid in items(db):
        if give_from(db, iid) is None:
            a = suggest_from(db, iid)
            if a is not None:
                db.execute("INSERT OR IGNORE INTO settings(key, value) VALUES(?,?)", (FROM_KEY % iid, "%d %s" % (a, ST._today().isoformat())))
                n += 1
    return n


def given(db, iid):
    return _rows(db, "SELECT * FROM stk_book_issue WHERE item_id=? AND voided_at='' ORDER BY ts, id", (iid,))


def state(db, iid, size):
    bks = books(db, iid, size)
    gf = give_from(db, iid)
    old = old_books(db, iid, bks)
    bks = [b for b in bks if b not in old]
    g = given(db, iid)
    free = [b for b in bks if not any(not (x["to_no"] < b[0] or x["from_no"] > b[1]) for x in g)]
    since = (ST._today() - datetime.timedelta(days=30)).isoformat()
    up = max((b[1] for b in bks), default=None)
    last = g[-1] if g else None
    return {"left": len(free), "next": free[0] if free else None, "last": last, "n30": sum(1 for x in g if x["day"] >= since), "up": up,
            "old": len(old), "old_range": ((old[0][0], old[-1][1]) if old else None), "from": gf}


def line(st):
    bits = [(W["with"] % (_rng(st["last"]["from_no"], st["last"]["to_no"]), _dm(st["last"]["day"]))) if st["last"] else W["old"]]
    if st["up"]:
        bits.append(W["up"] % format(st["up"], ","))
    return " · ".join(bits)


def left_text(n):
    return W["left"] % (n, "" if n == 1 else "s")


def _who_word(s):
    s = (s or "").strip()
    return (s[:1].upper() + s[1:]) if s else ""


def give(db, iid, want_from, who, now_s):
    """Give the next free book. ValueError -> 400, LookupError -> 409 (the screen offered another book)."""
    its = items(db)
    if iid not in its:
        raise ValueError(W["gone"])
    size = its[iid][1]
    st = state(db, iid, size)
    if st["next"] is None:
        raise LookupError(W["none"])
    a, b, pid = st["next"]
    if want_from is not None and int(want_from) != a:
        raise LookupError(W["moved"])
    day = ST._today().isoformat()
    try:
        cur = db.execute("INSERT INTO stk_book_issue(item_id, print_id, from_no, to_no, place, day, ts, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?)",
                         (iid, pid, a, b, PLACE, day, time.time(), who, now_s))
    except sqlite3.IntegrityError:                                   # B13: another phone gave this book a moment ago
        raise LookupError(W["moved"])
    try:
        ST._audit(db, "stationery_book_given", {"id": cur.lastrowid, "item": iid, "from": a, "to": b, "place": PLACE})
    except Exception:                                                # noqa: BLE001
        pass
    st2 = state(db, iid, size)
    return {"ok": True, "id": cur.lastrowid, "range": _rng(a, b),
            "text": W["given"] % (_rng(a, b), PLACE_WORD, _who_word(who) or "—", _dm(day), left_text(st2["left"])),
            "stock_text": left_text(st2["left"]), "sub": line(st2), "next": _rng(*st2["next"][:2]) if st2["next"] else "",
            "next_from": st2["next"][0] if st2["next"] else None}


def undo(db, bid, who, role, now_s):
    r = _rows(db, "SELECT * FROM stk_book_issue WHERE id=? AND voided_at=''", (bid,))
    if not r:
        raise LookupError(W["gone"])
    r = r[0]
    if role != "owner" and not ((r["by_whom"] or "") == who and r["day"] == ST._today().isoformat()):
        raise PermissionError(W["late"])
    db.execute("UPDATE stk_book_issue SET voided_at=?, voided_by=? WHERE id=?", (now_s, who, bid))
    try:
        ST._audit(db, "stationery_book_given_void", {"id": bid, "item": r["item_id"]})
    except Exception:                                                # noqa: BLE001
        pass
    its = items(db)
    st2 = state(db, r["item_id"], its[r["item_id"]][1]) if r["item_id"] in its else {"left": 0, "next": None, "last": None, "up": None}
    rg = _rng(r["from_no"], r["to_no"])
    return {"ok": True, "text": W["undone"] % (rg, left_text(st2["left"])), "stock_text": left_text(st2["left"]), "sub": line(st2),
            "next": _rng(*st2["next"][:2]) if st2["next"] else "", "next_from": st2["next"][0] if st2["next"] else None}


# ---------------------------------------------------------------------------------------------------------------- the doors
def _json():
    from flask import request
    return request.get_json(silent=True) or {}


def give_view():
    from flask import jsonify
    db = AR.get_db()
    if not on(db):
        return jsonify(ok=False, error=W["off"]), 403
    if not may(db):
        return jsonify(ok=False, error=W["deny"]), 403
    b = _json()
    try:
        ensure(db)
        iid = int(b.get("item") or 0)
        wf = b.get("from")
        out = give(db, iid, int(wf) if wf not in (None, "") else None, ST._who(), ST._now())
        db.commit()
        return jsonify(out)
    except LookupError as e:
        db.rollback()
        return jsonify(ok=False, error=str(e).strip("'\""), moved=True), 409
    except (ValueError, TypeError) as e:
        db.rollback()
        return jsonify(ok=False, error=str(e)), 400


def undo_view():
    from flask import jsonify
    db = AR.get_db()
    if not on(db):
        return jsonify(ok=False, error=W["off"]), 403
    if not may(db):
        return jsonify(ok=False, error=W["deny"]), 403
    try:
        ensure(db)
        out = undo(db, int(_json().get("id") or 0), ST._who(), _role(), ST._now())
        db.commit()
        return jsonify(out)
    except PermissionError as e:
        db.rollback()
        return jsonify(ok=False, error=str(e)), 403
    except LookupError as e:
        db.rollback()
        return jsonify(ok=False, error=str(e).strip("'\"")), 404
    except (ValueError, TypeError) as e:
        db.rollback()
        return jsonify(ok=False, error=str(e)), 400


# ---------------------------------------------------------------------------------------------------------------- the page
def _issue_rows(old):
    def f(db, ok):
        reg, prn = old(db, ok)
        try:
            if not on(db):
                return reg, prn
            its = items(db)
            for r in prn:
                if r["id"] in its:
                    st = state(db, r["id"], its[r["id"]][1])
                    r["stock_text"] = left_text(st["left"])
                    r["sub"] = line(st)
        except Exception as ex:                                      # noqa: BLE001
            print("stk_give S1634: the receipt book's line left as it was (%r)" % ex, file=sys.stderr)
        return reg, prn
    f._s1634 = True
    return f


JS = r"""<script id=s1634js>(function(){var R=document.getElementById('s1371');if(!R||window.__s1634)return;window.__s1634=1;
var D=%(d)s,S={};D.items.forEach(function(x){S[x.id]={next:x.next,from:x.from,last:x.last,msg:null,busy:false};});
var el=function(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined&&x!==null)e.textContent=x;return e;};
function post(u,b){return fetch(u,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json().then(function(j){return [r.status,j];});});}
function cell(tr,sel,t){var c=tr.querySelector(sel);if(c&&t!==undefined&&t!==null)c.textContent=t;}
function paint(id){var tr=R.querySelector('#s1371numb tr[data-item="'+id+'"]');if(!tr)return;var s=S[id],td=tr.querySelector('td'),box=td.querySelector('.s1634');
if(!box){box=el('div','s1634');td.appendChild(box);}box.textContent='';
if(s.msg){var m=el('div','s1634m'+(s.msg.bad?' bad':''));m.appendChild(el('span','',s.msg.t));if(s.msg.undo){var u=el('button','s1634u',D.w.undo);u.type='button';
u.addEventListener('click',function(){act(id,D.undo,{id:s.msg.undo});});m.appendChild(u);}box.appendChild(m);}
if(s.next){var b=el('button','s1634b',s.busy?D.w.busy:D.w.btn.replace('%%s',s.next));b.type='button';b.disabled=s.busy;
b.addEventListener('click',function(){act(id,D.give,{item:Number(id),from:s.from});});box.appendChild(b);}
else if(!s.msg){box.appendChild(el('div','s1634m',D.w.none));}
if(D.own&&s.last&&!(s.msg&&s.msg.undo)){var l=el('div','s1634l',s.last.text+' ');var v=el('button','s1634u',D.w['void']);v.type='button';
v.addEventListener('click',function(){act(id,D.undo,{id:s.last.id},true);});l.appendChild(v);box.appendChild(l);}}
function act(id,u,b,isvoid){var s=S[id];if(s.busy)return;s.busy=true;paint(id);post(u,b).then(function(a){var j=a[1]||{};s.busy=false;
var tr=R.querySelector('#s1371numb tr[data-item="'+id+'"]');
if(j.ok){if(tr){cell(tr,'td.r div',j.stock_text);cell(tr,'td .sub',j.sub);}s.next=j.next||'';s.from=j.next_from;
if(b.item){s.msg={t:D.w.saved+' '+j.text,undo:j.id};s.last=null;}else{s.msg={t:isvoid?D.w.voided.replace('%%s',(j.text.match(/\d+ \u2013 \d+/)||[''])[0]):j.text};if(isvoid)s.last=null;}}
else{s.msg={t:j.error||D.w.fail,bad:true};if(j.moved){(window.__s1634reload||function(){location.reload();})();return;}}paint(id);}).catch(function(){s.busy=false;s.msg={t:D.w.fail,bad:true};paint(id);});}
function all(){Object.keys(S).forEach(function(id){var tr=R.querySelector('#s1371numb tr[data-item="'+id+'"]');if(tr&&!tr.querySelector('.s1634'))paint(id);});}
all();try{new MutationObserver(all).observe(R,{childList:true,subtree:true});}catch(e){}
})();</script>"""
CSS = ("<style id=s1634css>#s1371 .s1634{margin-top:8px;display:flex;flex-direction:column;gap:6px;align-items:flex-start}"
       "#s1371 .s1634b{min-height:48px;padding:0 18px;border-radius:10px;border:1px solid #0F5F5F;background:#0F5F5F;color:#FFFFFF;font-size:15px;font-weight:700;cursor:pointer}"
       "#s1371 .s1634b:disabled{opacity:.6;cursor:wait}"
       "#s1371 .s1634m{padding:10px 12px;border-radius:10px;background:#E7F3EA;border:1px solid #B9DCC2;font-size:14px;display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center}"
       "#s1371 .s1634m.bad{background:#FBEDE6;border-color:#E9C2AE}#s1371 .s1634l{font-size:13px;color:#5C5C57}"
       "#s1371 .s1634u{min-height:44px;padding:0 14px;border-radius:10px;border:1px solid #CFCFC8;background:#FFFFFF;font-size:14px;cursor:pointer;margin-left:6px}</style>")


def panel(db):
    if not on(db) or not may(db):
        return ""
    from flask import url_for
    its = items(db)
    if not its:
        return ""
    own = _role() == "owner"
    out = []
    for iid, (_name, size) in its.items():
        st = state(db, iid, size)
        last = None
        if own and st["last"]:
            x = st["last"]
            last = {"id": x["id"], "text": W["last"] % (_rng(x["from_no"], x["to_no"]), _dm(x["day"]), _who_word(x["by_whom"]) or "—")}
        out.append({"id": iid, "next": _rng(*st["next"][:2]) if st["next"] else "", "from": st["next"][0] if st["next"] else None, "last": last})
    d = {"items": out, "own": own, "give": url_for("s1634_give"), "undo": url_for("s1634_undo"),
         "w": {k: W[k] for k in ("btn", "saved", "undo", "none", "void", "voided", "busy", "fail")}}
    return CSS + JS % {"d": json.dumps(d)}


def _inject(orig):
    def w(*a, **kw):
        rv = orig(*a, **kw)
        try:
            if isinstance(rv, str):
                t = rv
            elif hasattr(rv, "get_data") and (getattr(rv, "mimetype", "") or "") == "text/html" and getattr(rv, "status_code", 200) == 200:
                t = rv.get_data(as_text=True)
            else:
                return rv
            if "id=s1371" not in t:
                return rv
            p = panel(AR.get_db())
            if not p:
                return rv
            i = t.rfind("</body>")
            t = (t[:i] + p + t[i:]) if i >= 0 else (t + p)
            if isinstance(rv, str):
                return t
            rv.set_data(t)
            return rv
        except Exception as ex:                                      # noqa: BLE001
            print("stk_give S1634: the button left out (%r)" % ex, file=sys.stderr)
            return rv
    w.__name__ = getattr(orig, "__name__", "s1634_wrapped")
    w._s1634 = True
    return w


def mount_db(path):
    """At mount (every restart): the table, then each start number not yet set (S1635)."""
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    try:
        ensure(db)
        db.commit()
        try:
            set_from(db)                                             # S1635: written once; stationery's own readers need ST set
            db.commit()
        except Exception as ex:                                      # noqa: BLE001
            db.rollback()
            print("stk_give S1635: the start number not set (%r)" % ex, file=sys.stderr)
    finally:
        db.close()


def mount(st, ar, sn=None):
    global ST, AR, SN, MOUNTED
    if MOUNTED:
        return VERSION
    ST, AR, SN = st, ar, sn
    mount_db(ar.DB_PATH)
    ar.app.add_url_rule("/stationery/books/give", "s1634_give", ar.checker_required(give_view), methods=["POST"])
    ar.app.add_url_rule("/stationery/books/undo", "s1634_undo", ar.checker_required(undo_view), methods=["POST"])
    vf = ar.app.view_functions
    for ep in PAGES:
        if ep in vf and not getattr(vf[ep], "_s1634", False):
            vf[ep] = _inject(vf[ep])
    if not getattr(st.s1357_issue_rows, "_s1634", False):
        st.s1357_issue_rows = _issue_rows(st.s1357_issue_rows)
    try:
        import switches as _sw
        _sw.register(SWITCH, "Stationery: give NK receipt books one by one", "Stock & procedure room",
                     "Stationery diya shows 'Give next book to NK' on the NK receipt book; each book given is saved.", "off")
    except Exception as ex:                                          # noqa: BLE001
        print("stk_give S1634: not on the Switches card (%r)" % ex, file=sys.stderr)
    MOUNTED = True
    return VERSION


def look(db_path):
    """Read only, for the installer: each such item's books left and the next book (no Flask needed)."""
    global ST
    if ST is None:
        import stationery as _st
        ST = _st
    con = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True)
    con.row_factory = sqlite3.Row
    try:
        have = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='stk_book_issue'").fetchone() is not None
        out = []
        for iid, (name, size) in items(con).items():
            st = state(con, iid, size)
            out.append((name, st["left"], _rng(*st["next"][:2]) if st["next"] else "", have, give_from(con, iid), st["old"]))
        return out
    finally:
        con.close()
