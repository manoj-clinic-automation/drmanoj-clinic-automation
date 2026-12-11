# ============================================================================================== S1214_STATIONERY_STOCK (K1)
# S1214_STATIONERY_STOCK -- K1 of the stationery build (S673, 11-Dec-2026). The owner's OK 15:30 IST 11-Dec on the mock-up
# https://claude.ai/artifact/XA5FWDLgtbYxWQ7YHMdMJK, board Main (FINAL: the specification, line by line), and his word 16:15 IST
# ("items can come without orders also; ad hoc issue ... shd allow it").
# What it adds -- every item on the list gets a KIND and a WHERE (table stk_meta; an item without a row is Regular, Clinic):
#   1  Numbered (slips, receipt books): each print entered once with its number range (stk_print); 'In use now' read READ ONLY
#      from the slip book in finance.db (OPD 'opd', X-ray / procedure 'xp'); the lab's booking slip and NK receipt book wait for
#      the lab's reader (NK's data); Remaining = printed up to - in use; used a month = slips of the last 30 days.
#   2  Printed, counted monthly (pads, envelopes, bags, cards): the counts (stationery_count, as before) by day; used last month
#      = the previous count + what came in between - the last count (a count that goes up is a new print, not use); the X-ray
#      envelopes 'Expected' from the X-ray records (finance.db READ ONLY: one envelope per X-ray study, by its film size).
#   3  Regular -- the main stock (the stock book as before); the owner's opening stock on a date (a count at that day's end).
#   4  The Lab's own shelf (stk_shelf, stk_shelf_count): regular items issued to the Lab, counted with the printed items.
#   +  Received without an order or a challan (stk_recv): dated, with a note; it adds to the stock exactly as a paper's line
#      does; a paper that comes later for the same goods: the owner voids this line (kept, struck through), never counted twice.
# Nothing of S568 / S585 / S674 is edited in place: stock_book, stock_page, item_post, ensure and init are RE-BOUND below at load
# (the S1213 shape). If the new page cannot be built, the old page is served exactly as before.
S1214 = "S1214"
S1214_ON = False
import os as _os1214                                                  # noqa: E402
FIN_DB_S1214 = _os1214.environ.get("FINANCE_DB_FOR_STOCK", "/root/finance/finance.db")
KINDS_S1214 = (("numbered", "Numbered"), ("counted", "Counted monthly"), ("regular", "Regular"))
KIND_WORD_S1214 = dict(KINDS_S1214)
WHERES_S1214 = (("clinic", "Clinic"), ("xray", "X-ray"), ("lab", "Lab"))
WHERE_WORD_S1214 = dict(WHERES_S1214)
SLIP_SRC_S1214 = {"opd": "opd", "xp": "xp"}                       # the slip book's own series (finance.db slip.series)
LAB_SRC_S1214 = ("lab_booking", "nk_receipt")                      # NK's data: waits for the lab's reader
ENV_SRC_S1214 = {"env_large": ("11x14", "large"), "env_small": ("8x10", "small")}
SEED_KEY_S1214 = "stationery.s1214_seed"
SEED_BY_S1214 = "history (staff sheet S1214)"
_IST_S1214 = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
DDL_S1214 = (
    "CREATE TABLE IF NOT EXISTS stk_meta(item_id INTEGER PRIMARY KEY, kind TEXT NOT NULL DEFAULT 'regular', "
    "place TEXT NOT NULL DEFAULT 'clinic', src TEXT NOT NULL DEFAULT '', seq INTEGER NOT NULL DEFAULT 0, set_by TEXT, set_at TEXT)",
    "CREATE TABLE IF NOT EXISTS stk_print(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, from_no INTEGER NOT NULL, "
    "to_no INTEGER NOT NULL, day TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', by_whom TEXT, at TEXT, "
    "voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS stk_recv(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, qty REAL NOT NULL, day TEXT NOT NULL, "
    "ts REAL NOT NULL, note TEXT NOT NULL DEFAULT '', by_whom TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', "
    "voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS stk_shelf(item_id INTEGER NOT NULL, place TEXT NOT NULL DEFAULT 'lab', label TEXT NOT NULL DEFAULT '', "
    "from_day TEXT NOT NULL DEFAULT '', by_whom TEXT, at TEXT, PRIMARY KEY(item_id, place))",
    "CREATE TABLE IF NOT EXISTS stk_shelf_count(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, place TEXT NOT NULL DEFAULT 'lab', "
    "counted REAL NOT NULL, day TEXT NOT NULL, ts REAL NOT NULL, by_whom TEXT, at TEXT)",
    "CREATE TABLE IF NOT EXISTS stk_hist(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, day TEXT NOT NULL, text TEXT NOT NULL, "
    "why TEXT NOT NULL DEFAULT '')",
)


def _s1214_tables(db):
    for d in DDL_S1214:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise


_s1214_ensure_old = ensure


def ensure(db):                                                       # noqa: F811  (S1214: re-bound -- S568's ensure, then the new tables)
    _s1214_ensure_old(db)
    _s1214_tables(db)
    db.commit()


def _s1214_ts(day, hh=12, mm=0, ss=0):
    """The moment of a day in IST, as time.time() would give it then (a count at noon; the opening stock at the day's end)."""
    d = datetime.date.fromisoformat(str(day)[:10])
    return datetime.datetime(d.year, d.month, d.day, hh, mm, ss, tzinfo=_IST_S1214).timestamp()


def _s1214_day(v):
    try:
        return datetime.date.fromisoformat(str(v or "").strip()[:10]).isoformat()
    except ValueError:
        return None


def _s1214_rows(db, sql, args=()):
    try:
        return [dict(r) for r in db.execute(sql, args)]
    except sqlite3.Error:
        return []


def _s1214_extra(db):
    """Received without a paper: (item id, qty, ts, day) of every live stk_recv line."""
    return [(r["item_id"], r["qty"], r["ts"], r["day"]) for r in _s1214_rows(db, "SELECT * FROM stk_recv WHERE voided_at='' ORDER BY ts, id")]


_s1214_stock_book_old = stock_book


def stock_book(db):                                                   # noqa: F811  (S1214: re-bound -- the old book + stk_recv)
    out = _s1214_stock_book_old(db)
    extra = _s1214_extra(db)
    if not extra:
        return out
    last = {r["item_id"]: r["t"] for r in _s1214_rows(db, "SELECT item_id, MAX(ts) AS t FROM stationery_count GROUP BY item_id")}
    for i, q, t, _d in extra:
        if i in out and (last.get(i) is None or t > last[i]):
            out[i]["stock"] += q
    return out


def s1214_meta(db):
    return {r["item_id"]: r for r in _s1214_rows(db, "SELECT * FROM stk_meta")}


def _s1214_kind(meta, iid):
    m = meta.get(iid) or {}
    return (m.get("kind") or "regular", m.get("place") or "clinic", m.get("src") or "", m.get("seq") or 0)


def _s1214_set_meta(db, iid, kind, place, src=None, seq=None, who=None):
    """One item's kind and where (src and seq kept unless given). Audited when it changes. No commit."""
    if kind not in KIND_WORD_S1214 or place not in WHERE_WORD_S1214:
        return False
    old = s1214_meta(db).get(iid)
    if old and old["kind"] == kind and old["place"] == place and (src is None or old["src"] == src) and (seq is None or old["seq"] == seq):
        return False
    src = (old or {}).get("src", "") if src is None else src
    seq = (old or {}).get("seq", 0) if seq is None else seq
    db.execute("INSERT OR REPLACE INTO stk_meta(item_id, kind, place, src, seq, set_by, set_at) VALUES(?,?,?,?,?,?,?)",
               (iid, kind, place, src or "", seq or 0, _who() if who is None else who, _now()))
    _audit(db, "stationery_kind", {"id": iid, "from": [old["kind"], old["place"]] if old else None, "to": [kind, place]})
    return True


# ---------------------------------------------------------------- the readers (finance.db, READ ONLY)
def _s1214_fin():
    if not _os1214.path.exists(FIN_DB_S1214):
        return None
    try:
        c = sqlite3.connect("file:%s?mode=ro" % FIN_DB_S1214, uri=True, timeout=2)
        c.execute("SELECT 1 FROM slip LIMIT 1")
        return c
    except sqlite3.Error:
        return None


def s1214_slips(today):
    """{series: (the highest slip number used, the slips of the last 30 days)} -- the parent's slip book, read only."""
    out = {}
    c = _s1214_fin()
    if c is None:
        return out
    try:
        since = (today - datetime.timedelta(days=30)).isoformat()
        for s in SLIP_SRC_S1214.values():
            n = c.execute("SELECT MAX(slip_no) FROM slip WHERE series=?", (s,)).fetchone()[0]
            m = c.execute("SELECT COUNT(DISTINCT slip_no) FROM slip WHERE series=? AND day>?", (s, since)).fetchone()[0]
            if n is not None:
                out[s] = (int(n), int(m or 0))
    except sqlite3.Error:
        pass
    finally:
        c.close()
    return out


def s1214_xrays(after, upto=None):
    """{'11x14': n, '8x10': n, '': n} -- X-ray studies on slips in use (state ok) after the day `after` (up to `upto`, inclusive):
    one envelope per study, large when its study takes an 11x14 film, else small when 8x10, else '' (size not set)."""
    out = {"11x14": 0, "8x10": 0, "": 0}
    c = _s1214_fin()
    if c is None:
        return None
    try:
        sizes = {}
        for sid, sz in c.execute("SELECT service_id, size FROM xf_study"):
            sizes.setdefault(sid, set()).add((sz or "").strip())
        q = ("SELECT i.service_id FROM slip_item i JOIN slip s ON s.id=i.slip_id WHERE i.kind='xray' AND s.state='ok' AND s.day>?" +
             (" AND s.day<=?" if upto else ""))
        for (sid,) in c.execute(q, (after, upto) if upto else (after,)):
            z = sizes.get(sid, set())
            out["11x14" if "11x14" in z else ("8x10" if "8x10" in z else "")] += 1
    except sqlite3.Error:
        return None
    finally:
        c.close()
    return out


# ---------------------------------------------------------------- the page's model
def _s1214_n(x):
    return None if x is None else (_plain(x) if abs(x - round(x)) > 1e-9 else _grp(int(round(x))) if x >= 0 else "-" + _grp(int(round(-x))))


def s1214_model(db):
    today = _today()
    ym = today.strftime("%Y-%m")
    items = [i for i in item_rows(db, active_only=True)]
    meta = s1214_meta(db)
    book = stock_book(db)
    counts = _s1214_rows(db, "SELECT * FROM stationery_count ORDER BY ts, id")
    extra = _s1214_rows(db, "SELECT * FROM stk_recv ORDER BY ts, id")
    paper = received_rows(db)
    moves = _s1214_rows(db, "SELECT * FROM stationery_move WHERE voided_at='' AND COALESCE(by_whom,'')<>? ORDER BY ts, id", (HISTORY_BY,))
    prints = _s1214_rows(db, "SELECT * FROM stk_print ORDER BY day, from_no, id")
    hist = _s1214_rows(db, "SELECT * FROM stk_hist ORDER BY day, id")
    byi = {}
    for c in counts:
        byi.setdefault(c["item_id"], []).append(c)
    live_x = [x for x in extra if not x["voided_at"]]

    def came(i, t0, t1):                                             # what came in (papers + no-paper) with t0 < ts <= t1
        a = sum(x["qty"] or 0 for x in paper if x["item_id"] == i and (t0 is None or x["ts"] > t0) and x["ts"] <= t1)
        return a + sum(x["qty"] or 0 for x in live_x if x["item_id"] == i and (t0 is None or x["ts"] > t0) and x["ts"] <= t1)

    def touched(i):
        return bool(byi.get(i)) or any(x["item_id"] == i for x in paper) or any(x["item_id"] == i for x in live_x) or \
            any(x["item_id"] == i for x in moves)

    kinds = {i["id"]: _s1214_kind(meta, i["id"]) for i in items}
    order = sorted(items, key=lambda i: ({"clinic": 0, "xray": 1, "lab": 2}.get(kinds[i["id"]][1], 3), kinds[i["id"]][3] or 9999, i["name"].lower()))
    # 1 -- numbered
    slips = s1214_slips(today)
    num = []
    for it in order:
        k, w, src, _s = kinds[it["id"]]
        if k != "numbered":
            continue
        pr = [p for p in prints if p["item_id"] == it["id"] and not p["voided_at"]]
        up = max([p["to_no"] for p in pr]) if pr else None
        now, used, note = None, None, ""
        if src in SLIP_SRC_S1214 and SLIP_SRC_S1214[src] in slips:
            now, used = slips[SLIP_SRC_S1214[src]]
        elif src in SLIP_SRC_S1214:
            note = "the slip book could not be read"
        elif src in LAB_SRC_S1214:
            note = "waits for the lab's reader"
        else:
            note = "no reader yet"
        rem = (up - now) if (up is not None and now is not None) else None
        lasts = (rem / used) if (rem is not None and used) else None
        num.append({"id": it["id"], "name": it["name"], "where": WHERE_WORD_S1214.get(w, w), "lab": w == "lab", "up": up, "now": now,
                    "rem": rem, "used": used, "lasts": lasts, "note": note, "low": it["low_level"],
                    "is_low": (it["low_level"] is not None and rem is not None and rem <= it["low_level"]), "next": (up + 1) if up is not None else ""})
    # 2 -- printed, counted monthly
    cnt_ids = [it["id"] for it in order if kinds[it["id"]][0] == "counted"]
    days = sorted({c["day"] for i in cnt_ids for c in byi.get(i, [])})[-6:]
    cnt = []
    for it in order:
        k, w, src, _s = kinds[it["id"]]
        if k != "counted":
            continue
        cs = byi.get(it["id"], [])
        cells = []
        for d in days:
            on = [c for c in cs if c["day"] == d]
            h = [x for x in hist if x["item_id"] == it["id"] and x["day"] == d]
            cells.append(_s1214_n(on[-1]["counted"]) if on else (h[-1]["text"] if h else "—"))
        last = cs[-1] if cs else None
        prev = cs[-2] if len(cs) > 1 else None
        used = None
        if last and prev:
            u = prev["counted"] + came(it["id"], prev["ts"], last["ts"]) - last["counted"]
            used = u if u >= 0 else None
        stock = book.get(it["id"], {"stock": 0.0})["stock"] if touched(it["id"]) else None
        rx = [x for x in live_x if x["item_id"] == it["id"] and (last is None or x["ts"] > last["ts"])]
        exp = None
        if src in ENV_SRC_S1214 and last:
            size, word = ENV_SRC_S1214[src]
            xs = s1214_xrays(last["day"])
            if xs is not None:
                n_since = xs[size]
                exp = {"n": n_since, "word": word, "since": _dmy(last["day"])[:5], "val": stock - n_since if stock is not None else None,
                       "off": None}
                if prev:
                    xb = s1214_xrays(prev["day"], last["day"])
                    if xb is not None:
                        want = prev["counted"] + came(it["id"], prev["ts"], last["ts"]) - xb[size]
                        exp["off"] = last["counted"] - want
        cnt.append({"id": it["id"], "name": it["name"], "where": WHERE_WORD_S1214.get(w, w), "lab": w == "lab", "unit": it["unit"],
                    "cells": cells, "never": not cs, "used": used, "now": stock, "exp": exp, "low": it["low_level"],
                    "recv_only": [{"qty": x["qty"], "day": _dmy(x["day"]), "note": x["note"]} for x in rx] if not cs else [],
                    "is_low": (it["low_level"] is not None and stock is not None and stock <= it["low_level"])})
    # 3 -- regular, the main stock
    reg = []
    for it in order:
        k, w, src, _s = kinds[it["id"]]
        if k != "regular":
            continue
        rm = sum(x["qty"] or 0 for x in paper if x["item_id"] == it["id"] and (x["day"] or "")[:7] == ym)
        rm += sum(x["qty"] or 0 for x in live_x if x["item_id"] == it["id"] and (x["day"] or "")[:7] == ym)
        im = sum(x["qty"] or 0 for x in moves if x["item_id"] == it["id"] and (x["day"] or "")[:7] == ym)
        stock = book.get(it["id"], {"stock": 0.0})["stock"] if touched(it["id"]) else None
        reg.append({"id": it["id"], "name": it["name"], "unit": it["unit"], "stock": stock, "recv": rm, "iss": im, "low": it["low_level"],
                    "is_low": (it["low_level"] is not None and stock is not None and stock <= it["low_level"])})
    reg_days = sorted({c["day"] for r in reg for c in byi.get(r["id"], [])})
    # 4 -- the Lab's shelf
    shelf = []
    sc = _s1214_rows(db, "SELECT * FROM stk_shelf_count WHERE place='lab' ORDER BY ts, id")
    sdays = sorted({c["day"] for c in sc})
    byid = {i["id"]: i for i in item_rows(db)}
    for s in _s1214_rows(db, "SELECT * FROM stk_shelf WHERE place='lab' ORDER BY rowid"):
        it = byid.get(s["item_id"])
        if it is None:
            continue
        cs = [c for c in sc if c["item_id"] == s["item_id"]]
        last = cs[-1] if cs else None
        prev = cs[-2] if len(cs) > 1 else None
        u = (prev["counted"] - last["counted"]) if (last and prev) else None
        shelf.append({"id": it["id"], "name": s["label"] or it["name"], "unit": it["unit"],
                      "count": last["counted"] if (last and sdays and last["day"] == sdays[-1]) else None, "used": u if (u is not None and u >= 0) else None})
    cday = sorted({c["day"] for i in cnt_ids for c in byi.get(i, [])} | set(sdays))
    nxt = (today.replace(day=1) + datetime.timedelta(days=32)).replace(day=1)
    low_n = len([r for r in num + cnt + reg if r["is_low"]])
    return {"num": num, "cnt": cnt, "days": [_dmy(d)[:5] for d in days], "reg": reg,
            "opening_day": _dmy(reg_days[-1]) if reg_days else "", "shelf": shelf, "shelf_day": _dmy(sdays[-1])[:5] if sdays else "",
            "last_count": _dmy(cday[-1]) if cday else "", "next_count": "1–5 " + nxt.strftime("%b"), "low_n": low_n,
            "today": today.isoformat(),
            "numbered": [{"id": r["id"], "name": r["name"], "next": r["next"]} for r in num],
            "nonnum": [{"id": it["id"], "name": it["name"], "unit": it["unit"]} for it in order if kinds[it["id"]][0] != "numbered"],
            "regular": [{"id": r["id"], "name": r["name"]} for r in reg],
            "recvs": [{"id": x["id"], "day": _dmy(x["day"]), "item": (byid.get(x["item_id"]) or {}).get("name", "?"),
                       "unit": (byid.get(x["item_id"]) or {}).get("unit", ""), "qty": _s1214_n(x["qty"]), "note": x["note"], "who": x["by_whom"] or "",
                       "voided": bool(x["voided_at"]), "vby": x["voided_by"] or ""} for x in reversed(extra)][:30],
            "prints": [{"id": p["id"], "day": _dmy(p["day"]), "item": (byid.get(p["item_id"]) or {}).get("name", "?"), "from": p["from_no"],
                        "to": p["to_no"], "who": p["by_whom"] or "", "voided": bool(p["voided_at"])} for p in reversed(prints)][:30],
            "order_url": (url_for("stationery_order") if "stationery_order" in AR.app.view_functions else "")}


# ---------------------------------------------------------------- the page: the owner's mock-up, board Main, line by line
S1214_TOP_TPL = """<style>
#s1214{font-size:15px;color:#1E1E1C}
#s1214 h1{margin:0 0 4px;font-size:26px}
#s1214 .lead{margin:0 0 16px;color:#5A5A55;font-size:14px}
#s1214 th{text-align:left;font-weight:600;color:#4A4A45;padding:6px 8px;border-bottom:1px solid #D9DCE1;white-space:nowrap;background:none}
#s1214 td{padding:6px 8px;border-bottom:1px solid #ECEEF1;vertical-align:top}
#s1214 td.n{text-align:right;font-variant-numeric:tabular-nums}
#s1214 .vl{position:relative;display:inline-flex;align-items:center;height:44px;padding:0 16px;border:1px solid #1F3A68;color:#1F3A68;background:#FFFFFF;font-weight:600;cursor:pointer;margin:0}
#s1214 .vl:has(input:checked){background:#1F3A68;color:#FFFFFF}
#s1214 .vl:has(input:focus-visible){outline:2px solid #1F3A68;outline-offset:2px}
#s1214 .vt{position:absolute;opacity:0;width:1px;height:1px;margin:0}
#s1214:has(#s1214vlab:checked) .nl{display:none}
#s1214 section{background:#FFFFFF;border:1px solid #D9DCE1;border-radius:10px;padding:14px 16px;margin-bottom:16px}
#s1214 section.first{border:2px solid #1F3A68}
#s1214 section h2{margin:0 0 4px;font-size:19px;color:#1F3A68}
#s1214 .sub{margin:0 0 10px;font-size:13px;color:#5A5A55}
#s1214 .note{margin:8px 0 0;font-size:13px;color:#5A5A55}
#s1214 .amb{color:#8a4b00}
#s1214 .grey{color:#8A8A85}
#s1214 details.add{margin:6px 0 0;font-size:13px}
#s1214 details.add summary{cursor:pointer;color:#1F3A68;display:inline}
#s1214 details.add form{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:flex-end;margin:8px 0;padding:8px 10px;background:#F7F8FA;border-radius:8px}
#s1214 details.add label{margin:0;font-size:13px}
#s1214 details.add input,#s1214 details.add select{max-width:200px}
#s1214 .ob{display:none}
#s1214 form.open:has(details[open]) .ob{display:table-cell}
#s1214 .strike td{text-decoration:line-through;color:#8a97a5}
</style>
<div id=s1214>
<h1>Stationery</h1>
<p class=lead>Numbered slips and books are tracked by their numbers · printed pads, envelopes and bags by the monthly count · regular stationery is one main stock, issued by you or Shavez.</p>
<div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-bottom:14px;font-size:14px"><span style="color:#5A5A55">Show</span><span style="display:inline-flex"><label class=vl style="border-radius:6px 0 0 6px"><input class=vt type=radio name=s1214view id=s1214vall checked>Whole stock</label><label class=vl style="border-radius:0 6px 6px 0;border-left:0"><input class=vt type=radio name=s1214view id=s1214vlab>Lab (NK) only</label></span></div>
<div style="background:#FFFFFF;border:1px solid #D9DCE1;border-radius:8px;padding:10px 14px;margin-bottom:16px;display:flex;flex-wrap:wrap;gap:8px 24px;font-size:14px;align-items:center">
<div><b>Monthly count</b> · last {{m.last_count or 'not yet'}} · next: Sukhveer, {{m.next_count}}</div>
<div class=amb id=s1214low><b>To order</b> · {{m.low_n}} item{{'' if m.low_n == 1 else 's'}} at or below their level</div>
{% if m.order_url %}<a href="{{m.order_url}}" style="background:#1F3A68;color:#FFFFFF;text-decoration:none;padding:8px 14px;border-radius:6px;font-weight:600">Make a demand order ›</a>{% endif %}
</div>

<section class=first id=s1214num>
<h2>1 · Tracked by number — slips and receipt books</h2>
<p class=sub>Each new print is entered once with its number range. Remaining = the last printed number less the number in use today (read from the slip book / the lab's booking). No counting.</p>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:14px">
<tr><th>Item</th><th>Where</th><th>Printed up to</th><th>In use now</th><th>Remaining</th><th>Used a month</th><th>Lasts about</th><th>Order at</th></tr>
{% for r in m.num %}<tr{% if not r.lab %} class=nl{% endif %} data-item="{{r.id}}"><td>{{r.name}}</td><td>{{r.where}}</td><td class=n>{{n(r.up) if r.up is not none else '—'}}</td><td class=n>{% if r.now is not none %}{{r.now}}{% else %}—<div class=grey style="font-size:12px">{{r.note}}</div>{% endif %}</td><td class=n{% if r.is_low %} style="color:#8a4b00"{% endif %}><b>{{n(r.rem) if r.rem is not none else '—'}}</b></td><td class=n>{{n(r.used) if r.used is not none else '—'}}</td><td>{{('%.1f'|format(r.lasts)).replace('.0', '') ~ ' months' if r.lasts is not none else '—'}}</td><td class=n>{{n(r.low) if r.low is not none else '—'}}</td></tr>
{% endfor %}{% if not m.num %}<tr><td colspan=8 class=grey>No numbered item yet.</td></tr>{% endif %}
</table></div>
<div style="margin:8px 0 0;font-size:13px"><details class=add id=s1214printf><summary>+ A new print came</summary> <span style="color:#5A5A55">— item · from no. (suggested: printed up to + 1, editable) · to no. · date</span>
<form method=post action="{{url_for('s1214_print')}}"><label>Item<select name=item id=s1214pitem required><option value="">— pick —</option>{% for r in m.numbered %}<option value="{{r.id}}" data-next="{{r.next}}">{{r.name}}</option>{% endfor %}</select></label>
<label>From no.<input name=from_no id=s1214pfrom inputmode=numeric required style="max-width:110px"></label><label>To no.<input name=to_no inputmode=numeric required style="max-width:110px"></label>
<label>Date<input type=date name=day value="{{m.today}}" required></label><button class="btn small">Save the print</button></form></details>
 · <details class=add><summary>+ Add a numbered item</summary><form method=post action="{{url_for('s1214_add')}}"><input type=hidden name=kind value=numbered>
<label>Name<input name=name required></label><label>Where<select name=place>{% for k, w in wheres %}<option value="{{k}}">{{w}}</option>{% endfor %}</select></label><button class="btn small">Add</button></form></details></div>
</section>

<section id=s1214cnt>
<h2>2 · Printed — counted every month</h2>
<p class=sub>Pads, envelopes, bags and cards: Sukhveer's count each month. At or below 'Order at' it goes on the demand order. A count that goes up = a new print came, not use.</p>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:14px">
<tr><th>Item</th><th>Where</th><th>Unit</th>{% for d in m.days %}<th>{{d}}</th>{% endfor %}<th>Used last month</th><th>Now</th><th>Expected</th><th>Order at</th></tr>
{% for r in m.cnt %}<tr{% if not r.lab %} class=nl{% endif %} data-item="{{r.id}}"><td>{{r.name}}</td><td>{{r.where}}</td><td>{{r.unit}}</td>
{% if r.never %}<td colspan="{{m.days|length or 1}}"{% if not r.recv_only %} class=amb{% endif %}>{% if r.recv_only %}{% for x in r.recv_only %}received <b>{{n(x.qty)}} on {{x.day}}</b>{% if x.note %} ({{x.note}}){% endif %}{{'; ' if not loop.last}}{% endfor %}{% else %}not counted yet — the first count is the opening stock{% endif %}</td>
{% else %}{% for c in r.cells %}<td class=n>{{c}}</td>{% endfor %}{% endif %}
<td class=n>{{n(r.used) if r.used is not none else '—'}}</td><td class=n{% if r.exp and r.exp.off %} style="color:#8a4b00"{% endif %}>{% if r.now is not none %}<b>{{n(r.now)}}</b>{% else %}—{% endif %}</td>
{% if r.exp %}<td class=n{% if r.exp.off %} style="background:#FFF4E5;color:#8a4b00"{% endif %}><b>{{n(r.exp.val) if r.exp.val is not none else '—'}}</b><div style="font-size:12px{% if not r.exp.off %};color:#5A5A55{% endif %}">from the X-ray records: {{r.exp.n}} {{r.exp.word}} X-ray{{'' if r.exp.n == 1 else 's'}} since {{r.exp.since}}{% if r.exp.off is not none %} · {{'off by ' ~ n(r.exp.off) if r.exp.off else 'matches'}}{% endif %}</div></td>{% else %}<td class="n grey">—</td>{% endif %}
<td class=n>{{n(r.low) if r.low is not none else '—'}}</td></tr>
{% endfor %}{% if not m.cnt %}<tr><td colspan=7 class=grey>No printed item yet.</td></tr>{% endif %}
</table></div>
<p class=note>X-ray envelopes: use is tracked from the X-ray records (one envelope per X-ray, by film size); 'Expected' = the last count less that use, and a count that differs is flagged amber. 'Order at' and the reorder cycle are yours to decide (shown as [n]). Lab items stay out of the clinic's stock and spend.</p>
<div style="margin:6px 0 0;font-size:13px"><details class=add><summary>+ Add a printed item</summary> <span style="color:#5A5A55">— name · where · unit · counted monthly</span>
<form method=post action="{{url_for('s1214_add')}}"><input type=hidden name=kind value=counted><label>Name<input name=name required></label>
<label>Where<select name=place>{% for k, w in wheres %}<option value="{{k}}">{{w}}</option>{% endfor %}</select></label><label>Unit<input name=unit list=s568units value=piece style="max-width:100px"></label><button class="btn small">Add</button></form></details></div>
</section>

<section class=nl id=s1214reg>
<h2>3 · Regular stationery — the main stock</h2>
<p class=sub>Bought by you or Shavez; issued from here to every section. Every size its own item.</p>
<form method=post action="{{url_for('s1214_open')}}" class=open>
<details style="margin:0 0 10px;background:#F7F8FA;border-radius:8px;padding:8px 12px;font-size:14px"><summary style="cursor:pointer"><b>Opening stock</b> — {{('as counted ' ~ m.opening_day) if m.opening_day else 'not typed yet'}} · <span style="color:#1F3A68">change it (yours only)</span></summary>
<p style="margin:8px 0;font-size:13px;color:#5A5A55">Type the actual stock on a date; everything received and issued after that date is counted on top. The old figures are kept as history, and the change is recorded with your name.</p>
<div style="display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center"><label style="margin:0">As on <input type=date name=day value="{{m.today}}" style="height:36px"></label><span style="color:#5A5A55">then a box beside each item in the table below</span><button style="height:38px;padding:0 14px;background:#1F3A68;color:#FFFFFF;border:0;border-radius:6px;font-weight:600">Save the opening stock</button></div>
</details>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:14px">
<tr><th>Item</th><th>Unit</th><th>In stock</th><th>Received this month</th><th>Issued this month</th><th>Order at</th><th class=ob>Opening stock</th></tr>
{% for r in m.reg %}<tr data-item="{{r.id}}"><td>{{r.name}}</td><td>{{r.unit}}</td><td class=n{% if r.is_low %} style="color:#8a4b00"{% endif %}>{{n(r.stock) if r.stock is not none else '—'}}</td><td class=n>{{n(r.recv)}}</td><td class=n>{{n(r.iss)}}</td><td class=n>{{n(r.low) if r.low is not none else '—'}}</td><td class=ob><input name="o{{r.id}}" inputmode=decimal style="max-width:90px"></td></tr>
{% endfor %}{% if not m.reg %}<tr><td colspan=6 class=grey>No regular item yet.</td></tr>{% endif %}
</table></div></form>
<div style="margin:8px 0 0;font-size:13px"><details class=add><summary>+ Add a regular item</summary> <span style="color:#5A5A55">— each size its own item · unit</span>
<form method=post action="{{url_for('s1214_add')}}"><input type=hidden name=kind value=regular><input type=hidden name=place value=clinic><label>Name<input name=name required></label>
<label>Unit<input name=unit list=s568units value=piece style="max-width:100px"></label><button class="btn small">Add</button></form></details></div>
<p style="margin:8px 0 0;font-size:14px">{% if sets_url %}<a href="{{sets_url}}">The monthly sets — Reception · Medical · X-ray room · DTH lab ›</a>{% else %}The monthly sets — Reception · Medical · X-ray room · DTH lab{% endif %} <span style="color:#5A5A55;font-size:13px">· the Lab counts its own regular stationery each month (Sukhveer)</span></p>
</section>

<section id=s1214shelf>
<h2>4 · The Lab's own shelf — regular stationery</h2>
<p class=sub>Issued to the Lab from the main stock; Sukhveer counts this shelf with the printed items each month.</p>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:14px">
<tr><th>Item</th><th>Unit</th><th>Count{{' ' ~ m.shelf_day if m.shelf_day}}</th><th>Used last month</th></tr>
{% for r in m.shelf %}<tr data-item="{{r.id}}"><td>{{r.name}}</td><td>{{r.unit}}</td><td class=n><b>{{n(r.count) if r.count is not none else '—'}}</b></td><td class=n>{{n(r.used) if r.used is not none else '—'}}</td></tr>
{% endfor %}{% if not m.shelf %}<tr><td colspan=4 class=grey>No item on the Lab's shelf yet.</td></tr>{% endif %}
</table></div>
<div style="margin:8px 0 0;font-size:13px"><details class=add><summary>+ Add an item to the Lab shelf</summary> <span style="color:#5A5A55">— pick any item from the main stock list; it joins Sukhveer's count from the next month</span>
<form method=post action="{{url_for('s1214_shelf')}}"><label>Item<select name=item required><option value="">— pick —</option>{% for r in m.regular %}<option value="{{r.id}}">{{r.name}}</option>{% endfor %}</select></label>
<label>Name on the shelf (if different)<input name=label></label><button class="btn small">Add</button></form></details></div>
</section>

<section id=s1214recv>
<h2 style="font-size:17px">Received without an order or a challan</h2>
<p class=sub>Items can come without an order. Type what came: it adds to the stock now. If a challan or bill for the same goods comes later, Void this line so it is not counted twice. A new print of a numbered item is entered above, by its numbers.</p>
<details class=add id=s1214recvf><summary>+ Received (no order / no challan)</summary>
<form method=post action="{{url_for('s1214_recv')}}"><label>Item<select name=item required><option value="">— pick —</option>{% for r in m.nonnum %}<option value="{{r.id}}">{{r.name}} ({{r.unit}})</option>{% endfor %}</select></label>
<label>Quantity<input name=qty inputmode=decimal required style="max-width:100px"></label><label>Date<input type=date name=day value="{{m.today}}" required></label>
<label>Note<input name=note placeholder="from whom, why"></label><button class="btn small">Save</button></form></details>
{% if m.recvs or m.prints %}<details style="margin-top:8px;font-size:13px"><summary style="cursor:pointer">Lines entered here — received {{m.recvs|length}} · prints {{m.prints|length}}</summary>
<table style="font-size:13px;margin-top:6px">{% for x in m.recvs %}<tr{% if x.voided %} class=strike{% endif %}><td>{{x.day}}</td><td>{{x.item}}</td><td class=n>{{x.qty}} {{x.unit}}</td><td>{{x.note}}</td><td class=grey>{{x.who}}</td>
<td>{% if x.voided %}<span class=grey>voided{{' by ' ~ x.vby if x.vby}}</span>{% else %}<form method=post action="{{url_for('s1214_void')}}" style="margin:0"><input type=hidden name=what value=recv><input type=hidden name=id value="{{x.id}}"><button class="btn small danger">Void</button></form>{% endif %}</td></tr>{% endfor %}
{% for x in m.prints %}<tr{% if x.voided %} class=strike{% endif %}><td>{{x.day}}</td><td>{{x.item}}</td><td class=n>{{x['from']}}–{{x.to}}</td><td>print</td><td class=grey>{{x.who}}</td>
<td>{% if x.voided %}<span class=grey>voided</span>{% else %}<form method=post action="{{url_for('s1214_void')}}" style="margin:0"><input type=hidden name=what value=print><input type=hidden name=id value="{{x.id}}"><button class="btn small danger">Void</button></form>{% endif %}</td></tr>{% endfor %}</table></details>{% endif %}
</section>

<div style="background:#FFFFFF;border:1px solid #D9DCE1;border-radius:8px;padding:12px 14px;opacity:0.6;font-size:14px;margin-bottom:16px">
<b>Below, unchanged:</b> suppliers · to sort · Variety's account and monthly statement · the issues · the item list (with a 'Kind': numbered · counted · regular, and 'Where').
</div>
</div>
<script>(function(){var s=document.getElementById('s1214pitem'),f=document.getElementById('s1214pfrom');if(!s||!f)return;
s.addEventListener('change',function(){var o=s.options[s.selectedIndex];var v=o?o.getAttribute('data-next'):'';if(v)f.value=v;});})();</script>"""

S1214_KINDSEL_TPL = """<select name=kind title="Kind" style="max-width:150px">{% for k, w in kinds %}<option value="{{k}}"{% if k == kind %} selected{% endif %}>{{w}}</option>{% endfor %}</select><select name=place title="Where" style="max-width:100px">{% for k, w in wheres %}<option value="{{k}}"{% if k == place %} selected{% endif %}>{{w}}</option>{% endfor %}</select>"""


def s1214_top(db):
    m = s1214_model(db)
    return Markup(render_template_string(S1214_TOP_TPL, m=m, n=lambda x: _s1214_n(x) if x is not None else "—", wheres=WHERES_S1214,
                                         sets_url=(url_for("stationery_sets") if "stationery_sets" in AR.app.view_functions else "")))


def _s1214_kindsel(meta):
    def f(iid):
        k, w, _src, _seq = _s1214_kind(meta, iid) if iid else ("regular", "clinic", "", 0)
        return Markup(render_template_string(S1214_KINDSEL_TPL, kinds=KINDS_S1214, wheres=WHERES_S1214, kind=k, place=w))
    return f


def _s1214_stock_tpl(t):
    """STOCK_TPL with the K1 page on top: the old title and line shown only when the new page is absent; the old stock table
    left out when it is there (the four sections carry it); Kind and Where in the item list. Every cut found exactly once."""
    a = t.index('\n<div class=card id=s585switch>')
    if t.count('\n<div class=card id=s585switch>') != 1:
        raise ValueError("switch")
    t = "{% if k1 %}{{k1}}{% else %}" + t[:a] + "{% endif %}" + t[a:]
    i0, i1 = '<div class=card style="overflow:auto"><table id=s568inv>', '\n<div class=card><b>Count</b>'
    if t.count(i0) != 1 or t.count(i1) != 1 or t.index(i0) > t.index(i1):
        raise ValueError("inv")
    t = t.replace(i0, "{% if not k1 %}" + i0, 1).replace(i1, "{% endif %}" + i1, 1)
    e0, e1 = '<button class="btn small" name=do value=edit>Save</button>', '<button class="btn small">+ Add item</button></form>'
    if t.count(e0) != 1 or t.count(e1) != 1:
        raise ValueError("items")
    t = t.replace(e0, "{% if kindsel %}{{kindsel(r.id)}}{% endif %}" + e0, 1).replace(e1, "{% if kindsel %}{{kindsel(0)}}{% endif %}" + e1, 1)
    return t


try:
    S1214_STOCK_TPL = _s1214_stock_tpl(STOCK_TPL)
except (ValueError, AttributeError) as _ex1214:
    S1214_STOCK_TPL = None
    print("stationery S1214: the page's template could not be cut (%s) -- the old page is served" % _ex1214, file=sys.stderr)

_s1214_stock_page_old = stock_page


def stock_page():                                                     # noqa: F811  (S1214: re-bound -- the K1 page on top)
    if S1214_STOCK_TPL is None:
        return _s1214_stock_page_old()
    db = AR.get_db()
    try:
        k1 = s1214_top(db)
        ks = _s1214_kindsel(s1214_meta(db))
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1214: the K1 page failed (%r) -- the old page is served" % ex, file=sys.stderr)
        return _s1214_stock_page_old()
    ym = _ym()
    inv = inventory(db, ym)
    ctx = flow_ctx(db, ym)
    return AR.page(S1214_STOCK_TPL, inv=inv, label=AR._month_label(ym), places=PLACES, units=UNITS, q=lambda x: _plain(x) if x is not None else "—",
                   rs=rs, plain=_plain, href=_href, dmy=_dmy, active_n=len([r for r in inv["rows"] if r["active"]]), many=many_on(db),
                   flow_top=flow_top(db, ym, ctx), flow_bottom=flow_bottom(db, ym, ctx), k1=k1, kindsel=ks,
                   flow=AR._flow("Stationery", url_for("s551_desk") if "s551_desk" in AR.app.view_functions else url_for("bills_list")))


_s1214_item_post_old = item_post


def item_post():                                                      # noqa: F811  (S1214: re-bound -- the old Save, then Kind and Where)
    resp = _s1214_item_post_old()
    f = request.form
    k, w = (f.get("kind") or "").strip(), (f.get("place") or "").strip()
    if k not in KIND_WORD_S1214 or w not in WHERE_WORD_S1214:
        return resp
    db = AR.get_db()
    try:
        do = (f.get("do") or "").strip()
        iid = 0
        if do == "edit":
            iid = int(f.get("id") or 0)
        elif do == "add":
            nm = norm(re.sub(r"\s+", " ", f.get("name") or "").strip()[:120])
            iid = next((i["id"] for i in item_rows(db, active_only=True) if norm(i["name"]) == nm), 0)
        if iid and _s1214_set_meta(db, iid, k, w):
            db.commit()
    except (ValueError, sqlite3.Error):
        db.rollback()
    return resp


# ---------------------------------------------------------------- the K1 posts (the owner)
def _s1214_back(anchor):
    return redirect(url_for("s568_stock") + "#" + anchor)


def _s1214_int(v):
    try:
        s = str(v or "").replace(",", "").strip()
        return int(s) if re.fullmatch(r"\d{1,9}", s) else None
    except ValueError:
        return None


def s1214_print_post():
    db = AR.get_db()
    f = request.form
    try:
        iid = int(f.get("item") or 0)
    except ValueError:
        iid = 0
    it = next((i for i in item_rows(db, active_only=True) if i["id"] == iid), None)
    a, b, day = _s1214_int(f.get("from_no")), _s1214_int(f.get("to_no")), _s1214_day(f.get("day"))
    if it is None or _s1214_kind(s1214_meta(db), iid)[0] != "numbered":
        flash("Pick a numbered item. Nothing was saved.")
    elif a is None or b is None or b < a:
        flash("Type the first and the last number of the print (the last not below the first). Nothing was saved.")
    elif day is None:
        flash("Type the date the print came. Nothing was saved.")
    else:
        clash = db.execute("SELECT from_no, to_no FROM stk_print WHERE item_id=? AND voided_at='' AND NOT (to_no<? OR from_no>?) LIMIT 1",
                           (iid, a, b)).fetchone()
        if clash:
            flash("%s %d–%d is already entered (%d–%d). Nothing was saved." % (it["name"], a, b, clash[0], clash[1]))
        else:
            cur = db.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?,?,?,?,?,?)", (iid, a, b, day, _who(), _now()))
            _audit(db, "stationery_print", {"id": cur.lastrowid, "item": iid, "from": a, "to": b, "day": day})
            db.commit()
            flash("Saved: %s %d–%d (%s slips), came %s." % (it["name"], a, b, _grp(b - a + 1), _dmy(day)))
    return _s1214_back("s1214num")


def s1214_add_post():
    db = AR.get_db()
    f = request.form
    k, w = (f.get("kind") or "").strip(), (f.get("place") or "clinic").strip()
    if k not in KIND_WORD_S1214 or w not in WHERE_WORD_S1214:
        abort(400)
    unit = re.sub(r"\s+", " ", f.get("unit") or "").strip()[:30] or ("book" if k == "numbered" else "piece")
    try:
        iid, made = add_item(db, f.get("name"), unit, None, None)
        _s1214_set_meta(db, iid, k, w)
        db.commit()
        nm = re.sub(r"\s+", " ", f.get("name") or "").strip()[:120]
        flash(("Added: %s — %s, %s." if made else "%s is already on the list — now %s, %s.") % (nm, KIND_WORD_S1214[k].lower(), WHERE_WORD_S1214[w]))
    except ValueError as e:
        db.rollback()
        flash(str(e))
    return _s1214_back({"numbered": "s1214num", "counted": "s1214cnt"}.get(k, "s1214reg"))


def s1214_shelf_post():
    db = AR.get_db()
    try:
        iid = int(request.form.get("item") or 0)
    except ValueError:
        iid = 0
    it = next((i for i in item_rows(db, active_only=True) if i["id"] == iid), None)
    if it is None:
        flash("Pick an item from the main stock. Nothing was saved.")
        return _s1214_back("s1214shelf")
    label = re.sub(r"\s+", " ", request.form.get("label") or "").strip()[:120]
    if db.execute("SELECT 1 FROM stk_shelf WHERE item_id=? AND place='lab'", (iid,)).fetchone():
        flash("%s is already on the Lab's shelf." % it["name"])
        return _s1214_back("s1214shelf")
    db.execute("INSERT INTO stk_shelf(item_id, place, label, from_day, by_whom, at) VALUES(?,?,?,?,?,?)",
               (iid, "lab", label, _today().isoformat(), _who(), _now()))
    _audit(db, "stationery_shelf", {"item": iid, "label": label})
    db.commit()
    flash("On the Lab's shelf: %s — Sukhveer counts it from the next month." % (label or it["name"]))
    return _s1214_back("s1214shelf")


def s1214_open_post():
    """The owner's opening stock on a date: one count per typed box, at that day's end (23:59:59 IST) -- what came in and went out
    after that day is counted on top (the stock book's own rule). The old counts stay as history; audited with his name."""
    db = AR.get_db()
    f = request.form
    day = _s1214_day(f.get("day"))
    if day is None or day > _today().isoformat():
        flash("Type the date of the opening stock (not a future day). Nothing was saved.")
        return _s1214_back("s1214reg")
    got, bad = {}, []
    regs = {i["id"] for i in item_rows(db, active_only=True) if _s1214_kind(s1214_meta(db), i["id"])[0] == "regular"}
    for k, v in f.items():
        if k.startswith("o") and k[1:].isdigit() and str(v).strip():
            n = _num(v)
            if n is None or n < 0:
                bad.append(v)
            elif int(k[1:]) in regs:
                got[int(k[1:])] = n
    if bad:
        flash("“%s” is not a number. Nothing was saved." % str(bad[0])[:20])
        return _s1214_back("s1214reg")
    if not got:
        flash("Nothing typed — nothing saved.")
        return _s1214_back("s1214reg")
    ts = _s1214_ts(day, 23, 59, 59)
    book = stock_book(db)
    for iid, n in sorted(got.items()):
        had = db.execute("SELECT 1 FROM stationery_count WHERE item_id=? LIMIT 1", (iid,)).fetchone() is not None
        before = book.get(iid, {"stock": 0.0})["stock"]
        db.execute("INSERT INTO stationery_count(item_id, counted, stock_before, diff, opening, day, ts, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?)",
                   (iid, n, before, n - before, 0 if had else 1, day, ts, _who(), _now()))
        _audit(db, "stationery_opening", {"item": iid, "counted": n, "before": before, "day": day})
    db.commit()
    flash("Opening stock saved as on %s for %d item%s." % (_dmy(day), len(got), "" if len(got) == 1 else "s"))
    return _s1214_back("s1214reg")


def s1214_recv_post():
    """His word 16:15 IST 11-Dec: items can come without an order -- one line, dated, added to the stock as a paper's line is."""
    db = AR.get_db()
    f = request.form
    try:
        iid = int(f.get("item") or 0)
    except ValueError:
        iid = 0
    it = next((i for i in item_rows(db, active_only=True) if i["id"] == iid), None)
    q, day = _num(f.get("qty")), _s1214_day(f.get("day"))
    if it is None:
        flash("Pick the item that came. Nothing was saved.")
    elif _s1214_kind(s1214_meta(db), iid)[0] == "numbered":
        flash("%s is numbered — enter the print by its numbers (A new print came). Nothing was saved." % it["name"])
    elif q is None or q <= 0:
        flash("Type how many came. Nothing was saved.")
    elif day is None or day > _today().isoformat():
        flash("Type the day it came (not a future day). Nothing was saved.")
    else:
        ts = time.time() if day == _today().isoformat() else _s1214_ts(day)
        note = re.sub(r"\s+", " ", f.get("note") or "").strip()[:160]
        cur = db.execute("INSERT INTO stk_recv(item_id, qty, day, ts, note, by_whom, at) VALUES(?,?,?,?,?,?,?)", (iid, q, day, ts, note, _who(), _now()))
        _audit(db, "stationery_recv_nopaper", {"id": cur.lastrowid, "item": iid, "qty": q, "day": day})
        db.commit()
        flash("Saved: %s %s %s received %s (no order / no challan). In stock now: %s." % (it["name"], _plain(q), it["unit"] or "", _dmy(day),
                                                                                       _plain(stock_of(db, iid))))
    return _s1214_back("s1214recv")


def s1214_void_post():
    db = AR.get_db()
    what = request.form.get("what") or ""
    t = {"recv": "stk_recv", "print": "stk_print"}.get(what)
    try:
        lid = int(request.form.get("id") or 0)
    except ValueError:
        lid = 0
    if t is None:
        abort(400)
    n = db.execute("UPDATE %s SET voided_at=?, voided_by=? WHERE id=? AND voided_at=''" % t, (_now(), _who(), lid)).rowcount
    if n:
        _audit(db, "stationery_%s_voided" % what, {"id": lid})
        db.commit()
        flash("Voided — the line stays, struck through, and no longer counts.")
    else:
        flash("That line is not there or was already voided — nothing changed.")
    return _s1214_back("s1214recv")


_s1214_init_old = init


def init(ar):                                                         # noqa: F811  (S1214: re-bound -- S568's mount, then the K1 posts)
    global S1214_ON
    v = _s1214_init_old(ar)
    app = ar.app
    for rule, ep, fn in (("/stationery/print", "s1214_print", s1214_print_post), ("/stationery/kind-add", "s1214_add", s1214_add_post),
                         ("/stationery/shelf", "s1214_shelf", s1214_shelf_post), ("/stationery/opening", "s1214_open", s1214_open_post),
                         ("/stationery/received", "s1214_recv", s1214_recv_post), ("/stationery/k1-void", "s1214_void", s1214_void_post)):
        app.add_url_rule(rule, ep, ar.owner_required(fn), methods=["POST"])
    S1214_ON = S1214_STOCK_TPL is not None
    return v


# ---------------------------------------------------------------- the installer's data step: the staff sheet, once
# (old exact name, new name or None, kind, where, src, seq) -- the items already on the list
S1214_EXISTING = (("OPD slip book", "OPD slip", "numbered", "clinic", "opd", 1),
                  ("xray slip book", "X-ray / procedure slip", "numbered", "clinic", "xp", 3),
                  ("X-ray envelope 8.5 x 10.5", "X-ray envelope small (8x10)", "counted", "xray", "env_small", 26),
                  ("NK AYUSHMAN PAD", "NK Ayushman pad", "counted", "lab", "", 29),
                  ("A4 paper (75 gsm)", None, "regular", "clinic", "", 41), ("Register 192 pages", None, "regular", "clinic", "", 42),
                  ("Register 104 pages", None, "regular", "clinic", "", 43), ("Register 72 pages", None, "regular", "clinic", "", 44),
                  ("Copy — Classmate 72 pages (24 x 18 cm)", None, "regular", "clinic", "", 46),
                  ("Small copy — Anmol 96 pages (24 x 18 cm)", None, "regular", "clinic", "", 47),
                  ("File folder DC-217", None, "regular", "clinic", "", 48), ("Ring file RBU-400", None, "regular", "clinic", "", 49),
                  ("Clear bag (premium)", None, "regular", "clinic", "", 50), ("Clear bag (economy)", None, "regular", "clinic", "", 51),
                  ("Cheque book folder (small clear bag)", None, "regular", "clinic", "", 52), ("Token, plain", None, "regular", "clinic", "", 53))
# (name, unit, kind, where, src, seq) -- the new items of the mock-up
S1214_NEW = (("Receipt book — Clinic", "book", "numbered", "clinic", "", 2), ("Booking slip", "book", "numbered", "lab", "lab_booking", 4),
             ("Receipt book — NK", "book", "numbered", "lab", "nk_receipt", 5), ("Carry bags", "bundle", "counted", "clinic", "", 21),
             ("Address card (Hindi) — Dr. MK", "piece", "counted", "clinic", "", 22), ("Visiting card — Dr. MK", "piece", "counted", "clinic", "", 23),
             ("Visiting card — Dr Bhawna", "piece", "counted", "clinic", "", 24),
             ("X-ray envelope large (11x14)", "piece", "counted", "xray", "env_large", 25),
             ("NK report pad", "sheet", "counted", "lab", "", 27), ("NK report envelope", "piece", "counted", "lab", "", 28),
             ("Expense copy", "piece", "regular", "clinic", "", 45))
S1214_DAYS = ("2026-06-30", "2026-07-30", "2026-08-30", "2026-10-01", "2026-11-01", "2026-12-06")
# the staff sheet MONTHLY_STATIONARY_RECORD (Dr. Bhawna's and Dr. M K's pages), column by column; a text is kept as written
S1214_COUNTS = (("X-ray envelope large (11x14)", (400, 250, 200, 30, 350, 100)),          # INV X-RAY 11X14
                ("X-ray envelope small (8x10)", (350, 300, 250, 230, 180, 160)),           # INV X-RAY 8X10
                ("NK report pad", (3600, 2800, 1500, 500, 3800, 2500)),                    # REPORT PED SUGAR VALE
                ("NK report envelope", (200, 1000, 800, 500, 300, 200)),                    # ENV
                ("Carry bags", (None, None, None, "30 kg", 3, 2)))                          # BEG ('3 BANDAL', '2 BANDAL')
S1214_SHELF = (("Register 104 pages", "Register 104 page (CA register)", (None, None, None, 7, 5, 4)),     # CA REGISTER
               ("Expense copy", "", (None, None, None, 2, 1, 1)))                                         # EX COPY ('2 COPY')
S1214_RECV = (("NK Ayushman pad", 1000, "2026-12-07", "no challan yet"),)                                 # the mock-up, his word S671


def s1214_seed(db_path, out=print):
    """ONE transaction (BEGIN IMMEDIATE), once (SEED_KEY_S1214): kinds and where, the renames, the new items, the staff sheet's
    counts (only for an item with no count yet), the Lab shelf, the NK Ayushman pad's 1000. The stock of every item the plan does not
    name is read before and after -- any difference rolls everything back. Returns 0 / 1."""
    con = sqlite3.connect(db_path, timeout=30)
    con.row_factory = sqlite3.Row
    con.isolation_level = None
    try:
        ensure(con)
        con.execute("BEGIN IMMEDIATE")
        if _setting(con, SEED_KEY_S1214, None) is not None:
            out("seed: already done (%s is set) -- nothing written" % SEED_KEY_S1214)
            con.execute("ROLLBACK")
            return 0
        at = _now()
        named = set()
        before = stock_book(con)
        act = {i["name"]: i for i in item_rows(con, active_only=True)}
        w = {"meta": 0, "renamed": 0, "new": 0, "counts": 0, "texts": 0, "shelf": 0, "shelfc": 0, "recv": 0}
        for old, new, k, pl, src, seq in S1214_EXISTING:
            it = act.get(old) or (act.get(new) if new else None)
            if it is None:
                out("seed: skipped -- no active item named '%s'" % old)
                continue
            if new and it["name"] == old:
                if new in act:
                    out("seed: '%s' not renamed -- '%s' is already on the list" % (old, new))
                else:
                    con.execute("UPDATE stationery_item SET name=? WHERE id=?", (new, it["id"]))
                    con.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)",
                                (at, SEED_BY_S1214, "stationery_item_changed", json.dumps({"id": it["id"], "from": {"name": old}, "to": {"name": new}}, ensure_ascii=False)))
                    act[new] = dict(it, name=new)
                    w["renamed"] += 1
            if _s1214_set_meta(con, it["id"], k, pl, src, seq, who=SEED_BY_S1214):
                w["meta"] += 1
        for name, unit, k, pl, src, seq in S1214_NEW:
            it = act.get(name)
            if it is None:
                cur = con.execute("INSERT INTO stationery_item(name, unit, active, made_by, made_at) VALUES(?,?,1,?,?)", (name, unit, SEED_BY_S1214, at))
                it = {"id": cur.lastrowid, "name": name, "unit": unit}
                act[name] = it
                w["new"] += 1
            named.add(it["id"])
            if _s1214_set_meta(con, it["id"], k, pl, src, seq, who=SEED_BY_S1214):
                w["meta"] += 1
        for name, vals in S1214_COUNTS:
            it = act.get(name)
            if it is None:
                out("seed: counts skipped -- no item '%s'" % name)
                continue
            if con.execute("SELECT 1 FROM stationery_count WHERE item_id=? LIMIT 1", (it["id"],)).fetchone():
                out("seed: counts skipped -- '%s' is counted already (its counts stand)" % name)
                continue
            named.add(it["id"])
            prev = None
            for d, v in zip(S1214_DAYS, vals):
                if v is None:
                    continue
                if isinstance(v, str):
                    con.execute("INSERT INTO stk_hist(item_id, day, text, why) VALUES(?,?,?,?)", (it["id"], d, v, "the staff sheet"))
                    w["texts"] += 1
                    continue
                con.execute("INSERT INTO stationery_count(item_id, counted, stock_before, diff, opening, day, ts, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?)",
                            (it["id"], float(v), prev, (float(v) - prev) if prev is not None else None, 1 if prev is None else 0, d, _s1214_ts(d),
                             SEED_BY_S1214, at))
                prev = float(v)
                w["counts"] += 1
        for name, label, vals in S1214_SHELF:
            it = act.get(name)
            if it is None:
                out("seed: shelf skipped -- no item '%s'" % name)
                continue
            if not con.execute("SELECT 1 FROM stk_shelf WHERE item_id=? AND place='lab'", (it["id"],)).fetchone():
                con.execute("INSERT INTO stk_shelf(item_id, place, label, from_day, by_whom, at) VALUES(?,?,?,?,?,?)",
                            (it["id"], "lab", label, S1214_DAYS[3], SEED_BY_S1214, at))
                w["shelf"] += 1
            if con.execute("SELECT 1 FROM stk_shelf_count WHERE item_id=? AND place='lab' LIMIT 1", (it["id"],)).fetchone():
                continue
            for d, v in zip(S1214_DAYS, vals):
                if v is not None:
                    con.execute("INSERT INTO stk_shelf_count(item_id, place, counted, day, ts, by_whom, at) VALUES(?,?,?,?,?,?,?)",
                                (it["id"], "lab", float(v), d, _s1214_ts(d), SEED_BY_S1214, at))
                    w["shelfc"] += 1
        for name, q, d, note in S1214_RECV:
            it = act.get(name)
            if it is None:
                out("seed: received skipped -- no item '%s'" % name)
                continue
            named.add(it["id"])
            if not con.execute("SELECT 1 FROM stk_recv WHERE item_id=? AND day=? AND qty=?", (it["id"], d, float(q))).fetchone():
                con.execute("INSERT INTO stk_recv(item_id, qty, day, ts, note, by_whom, at) VALUES(?,?,?,?,?,?,?)",
                            (it["id"], float(q), d, _s1214_ts(d), note, SEED_BY_S1214, at))
                w["recv"] += 1
        after = stock_book(con)
        moved = sorted(i for i in before if i not in named and abs(before[i]["stock"] - after.get(i, {"stock": 0.0})["stock"]) > 1e-9)
        if moved:
            con.execute("ROLLBACK")
            out("seed: REFUSED -- the stock of an item the plan does not name changed (%s); rolled back, nothing written" % moved)
            return 1
        con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (SEED_KEY_S1214, json.dumps(w) + " " + at))
        con.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)", (at, SEED_BY_S1214, "stationery_s1214_seed", json.dumps(w)))
        con.execute("COMMIT")
        out("seed: kinds %(meta)d . renamed %(renamed)d . new items %(new)d . counts %(counts)d (+%(texts)d as written) . "
            "Lab shelf %(shelf)d items, %(shelfc)d counts . received without a paper %(recv)d" % w)
        out("seed: the stock of every other item before = after (%d items)" % len([i for i in before if i not in named]))
        return 0
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def s1214_unseed(db_path, out=print):
    """The undo's data step: the renames put back (from the seed's own audit lines); the items it made retired (kept, never deleted).
    The counts, the shelf and the received line stay as history (the old page reads the counts as before)."""
    con = sqlite3.connect(db_path, timeout=30)
    try:
        n = 0
        for (d,) in con.execute("SELECT detail FROM desk_audit WHERE who=? AND action='stationery_item_changed'", (SEED_BY_S1214,)).fetchall():
            x = json.loads(d)
            n += con.execute("UPDATE stationery_item SET name=? WHERE id=? AND name=?", (x["from"]["name"], x["id"], x["to"]["name"])).rowcount
        r = con.execute("UPDATE stationery_item SET active=0 WHERE made_by=? AND active=1", (SEED_BY_S1214,)).rowcount
        con.commit()
    finally:
        con.close()
    out("unseed: %d name(s) put back . %d item(s) the seed made retired (kept)" % (n, r))
    return 0


S1214_ON = S1214_STOCK_TPL is not None


