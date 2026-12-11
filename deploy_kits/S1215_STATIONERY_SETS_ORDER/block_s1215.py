# ============================================================================================== S1215_STATIONERY_SETS_ORDER (K2)
# S1215_STATIONERY_SETS_ORDER -- K2 of the stationery build (S673, 11-Dec-2026). The owner's OK 15:30 IST 11-Dec on the mock-up
# https://claude.ai/artifact/XA5FWDLgtbYxWQ7YHMdMJK, boards Sets and Order (FINAL), his order of 16:08 (K1 -> K2 -> K4 -> K3) and his
# word 16:15 ("items can come without orders also; ad hoc issue of items might be needed, so system shd allow it").
#   /stationery/sets   the monthly sets: Reception, Sanjeevni (medical), X-ray room, DTH lab -- one 'Issue <month>'s set' tap issues
#                      exactly the listed items from the main stock (through issue(), one transaction); the DTH lab's set takes extra
#                      quantities that month; 'Ad hoc issue' (Stationery diya) for anything occasional; the Lab (NK, main) has no set:
#                      its issues this month, and its shelf counted monthly (used = last count + issued - this count). DTH lab is a place.
#   /stationery/order  the demand order: every item at or below its 'Order at' ticked with a suggested quantity (two months' use less
#                      what is there; blank when the use is not known); a numbered item gets its next numbers (printed up to + 1);
#                      '+ Add any item'; the message as the mock-up; Copy and Print keep the order first. 'Send from the reception phone'
#                      is the reception phone's queue -- the Sanjeevni chat's (asked; not touched): shown, switched off, until it joins.
#                      Kept orders: what is still to come, matched by item against what came after the order's day.
#   Also: the old 'Counts this month' card says 'used since the count before' for a printed item (not 'not accounted for'); the Lab
#   shelf's 'used last month' counts the issues to the Lab between the two counts (the Sets board's rule).
S1215 = "S1215"
S1215_ON = False
PLACES = PLACES + (("dth", "DTH lab"),)                               # noqa: F811  (S1215: re-bound -- the DTH lab is a place)
PLACE_WORD = dict(PLACES)                                             # noqa: F811
SETS_S1215 = (("reception", "Reception"), ("sanjeevni", "Sanjeevni (medical)"), ("xray", "X-ray room"), ("dth", "DTH lab"))
SET_WORD_S1215 = dict(SETS_S1215)
ORDER_HEAD_S1215 = "Dr Manoj Agarwal Clinic order"
DDL_S1215 = (
    "CREATE TABLE IF NOT EXISTS stk_set(id INTEGER PRIMARY KEY, place TEXT NOT NULL, item_id INTEGER NOT NULL, qty REAL NOT NULL, "
    "by_whom TEXT, at TEXT, removed_at TEXT NOT NULL DEFAULT '', removed_by TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS stk_set_issue(id INTEGER PRIMARY KEY, place TEXT NOT NULL, ym TEXT NOT NULL, day TEXT NOT NULL, "
    "moves TEXT NOT NULL DEFAULT '[]', by_whom TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS stk_order(id INTEGER PRIMARY KEY, day TEXT NOT NULL, supplier TEXT NOT NULL DEFAULT 'Variety Stationers', "
    "lines TEXT NOT NULL DEFAULT '[]', text TEXT NOT NULL DEFAULT '', how TEXT NOT NULL DEFAULT '', by_whom TEXT, at TEXT, "
    "closed_at TEXT NOT NULL DEFAULT '', closed_by TEXT NOT NULL DEFAULT '')",
)
_s1215_ensure_old = ensure


def ensure(db):                                                       # noqa: F811  (S1215: re-bound -- S1214's ensure, then the K2 tables)
    _s1215_ensure_old(db)
    for d in DDL_S1215:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise
    db.commit()


def _s1215_ts_of(day):
    return _s1214_ts(day, 0, 0, 0)


def _s1215_issued_lab(db, t0, t1):
    """{item id: qty} issued to the Lab with t0 < ts <= t1 (voided and Shavez's undated sheet lines left out)."""
    out = {}
    for r in _s1214_rows(db, "SELECT item_id, qty, ts FROM stationery_move WHERE place='lab' AND voided_at='' AND COALESCE(by_whom,'')<>?", (HISTORY_BY,)):
        if (t0 is None or r["ts"] > t0) and (t1 is None or r["ts"] <= t1):
            out[r["item_id"]] = out.get(r["item_id"], 0) + (r["qty"] or 0)
    return out


def s1215_lab_shelf(db):
    """The Sets board's Lab table: the shelf counts (the last three days), issued since the last count, used last month
    (= the count before + issued between - the last count)."""
    sc = _s1214_rows(db, "SELECT * FROM stk_shelf_count WHERE place='lab' ORDER BY ts, id")
    days = sorted({c["day"] for c in sc})[-3:]
    byid = {i["id"]: i for i in item_rows(db)}
    rows = []
    for s in _s1214_rows(db, "SELECT * FROM stk_shelf WHERE place='lab' ORDER BY rowid"):
        it = byid.get(s["item_id"])
        if it is None:
            continue
        cs = [c for c in sc if c["item_id"] == s["item_id"]]
        last = cs[-1] if cs else None
        prev = cs[-2] if len(cs) > 1 else None
        since = _s1215_issued_lab(db, last["ts"] if last else None, None).get(s["item_id"], 0)
        used = None
        if last and prev:
            u = prev["counted"] + _s1215_issued_lab(db, prev["ts"], last["ts"]).get(s["item_id"], 0) - last["counted"]
            used = u if u >= 0 else None
        cells = []
        for d in days:
            on = [c for c in cs if c["day"] == d]
            cells.append(on[-1]["counted"] if on else None)
        rows.append({"id": it["id"], "name": s["label"] or it["name"], "cells": cells, "since": since, "used": used,
                     "count": last["counted"] if last else None})
    return {"days": [_dmy(d)[:5] for d in days], "rows": rows}


_s1215_model_old = s1214_model


def s1214_model(db):                                                  # noqa: F811  (S1215: re-bound -- the shelf's 'used' counts the issues)
    m = _s1215_model_old(db)
    ls = {r["id"]: r for r in s1215_lab_shelf(db)["rows"]}
    for r in m["shelf"]:
        if r["id"] in ls:
            r["used"] = ls[r["id"]]["used"]
    return m


# ---------------------------------------------------------------- the old counts card: a printed item's drop is use
_s1215_inventory_old = inventory


def inventory(db, ym):                                                # noqa: F811  (S1215: re-bound -- each count knows its item's kind)
    inv = _s1215_inventory_old(db, ym)
    meta = s1214_meta(db)
    kinds = {i["name"]: _s1214_kind(meta, i["id"])[0] for i in item_rows(db)}
    for x in inv["counts"]:
        x["printed"] = kinds.get(x["item"]) in ("counted", "numbered")
    return inv


_C_OLD_S1215 = "{% elif x.diff and (x.diff|abs) > 0.0001 %}not accounted for: {{q(x.diff)}} {{x.unit}}"
_C_NEW_S1215 = ("{% elif x.printed and x.diff and x.diff < 0 %}used since the count before: {{q(-x.diff)}} {{x.unit}}"
                "{% elif x.printed and x.diff and x.diff > 0 %}up by {{q(x.diff)}} {{x.unit}} — a new print came"
                "{% elif x.diff and (x.diff|abs) > 0.0001 %}not accounted for: {{q(x.diff)}} {{x.unit}}")
if S1214_STOCK_TPL is not None and S1214_STOCK_TPL.count(_C_OLD_S1215) == 1:
    S1214_STOCK_TPL = S1214_STOCK_TPL.replace(_C_OLD_S1215, _C_NEW_S1215, 1)
else:
    print("stationery S1215: the counts card's line was not found -- left as it was", file=sys.stderr)


# ---------------------------------------------------------------- the sets
def s1215_sets(db, ym=None):
    ym = ym or _ym()
    byid = {i["id"]: i for i in item_rows(db)}
    lines = _s1214_rows(db, "SELECT * FROM stk_set WHERE removed_at='' ORDER BY id")
    done = {r["place"]: r for r in _s1214_rows(db, "SELECT * FROM stk_set_issue WHERE ym=? AND voided_at='' ORDER BY id", (ym,))}
    book = stock_book(db)
    out = []
    for k, w in SETS_S1215:
        ls = []
        for l in lines:
            it = byid.get(l["item_id"])
            if l["place"] != k or it is None:
                continue
            ls.append({"id": l["id"], "item_id": it["id"], "name": it["name"], "unit": it["unit"], "qty": l["qty"], "active": bool(it["active"]),
                       "stock": book.get(it["id"], {"stock": 0.0})["stock"]})
        d = done.get(k)
        out.append({"key": k, "word": w, "lines": ls, "issued": _dmy(d["day"]) if d else "", "issue_id": d["id"] if d else 0,
                    "short": [l["name"] for l in ls if l["active"] and l["qty"] > l["stock"] + 1e-9]})
    lab = [{"name": (byid.get(r["item_id"]) or {}).get("name", "?"), "unit": (byid.get(r["item_id"]) or {}).get("unit", ""), "qty": r["q"]}
           for r in _s1214_rows(db, "SELECT item_id, SUM(qty) AS q FROM stationery_move WHERE place='lab' AND voided_at='' AND substr(day,1,7)=? "
                                    "AND COALESCE(by_whom,'')<>? GROUP BY item_id", (ym, HISTORY_BY))]
    return {"sets": out, "lab": lab, "month": datetime.date(int(ym[:4]), int(ym[5:7]), 1).strftime("%B"), "ym": ym,
            "regular": [{"id": i["id"], "name": i["name"], "unit": i["unit"]} for i in item_rows(db, active_only=True)
                        if _s1214_kind(s1214_meta(db), i["id"])[0] != "numbered"],
            "shelf": s1215_lab_shelf(db)}


SETS_TPL_S1215 = """<style>
#s1215{font-size:15px;color:#1E1E1C}
#s1215 h1{margin:0 0 4px;font-size:26px}
#s1215 th{text-align:left;font-weight:600;color:#4A4A45;padding:5px 8px;border-bottom:1px solid #D9DCE1;background:none}
#s1215 td{padding:5px 8px;border-bottom:1px solid #ECEEF1}
#s1215 td.n{text-align:right}
#s1215 .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:14px}
#s1215 .box{background:#FFFFFF;border:1px solid #D9DCE1;border-radius:10px;padding:12px 14px}
#s1215 .go{height:40px;padding:0 14px;background:#1F3A68;color:#FFFFFF;border:0;border-radius:6px;font-weight:600}
#s1215 .go:disabled{background:#9aa6b2}
#s1215 details.add{font-size:14px}
#s1215 details.add summary{cursor:pointer;color:#1F3A68;display:inline}
#s1215 details.add form{display:flex;flex-wrap:wrap;gap:6px;align-items:flex-end;margin:6px 0;padding:6px 8px;background:#F7F8FA;border-radius:8px}
#s1215 details.add label{margin:0;font-size:13px}
#s1215 .x{border:0;background:none;color:#8a97a5;padding:0 4px;cursor:pointer;font-size:15px;min-height:0}
</style>
<div id=s1215>
<p style="margin:0 0 4px"><a href="{{url_for('s568_stock')}}">‹ Stationery</a></p>
<h1>The monthly sets</h1>
<p style="margin:0 0 16px;color:#5A5A55;font-size:14px">Reception, Sanjeevni and the X-ray room get a fixed set every month: one Issue tap issues exactly the listed items from the main stock. Anything occasional is issued ad hoc. The DTH lab's set can take extra quantities that month. The Lab (NK, main) has no set: ad hoc issues, and its shelf is counted monthly.</p>
<div class=grid>
{% for s in v.sets %}<div class=box id="s1215set_{{s.key}}">
<div style="display:flex;justify-content:space-between;align-items:baseline"><b style="font-size:17px;color:#1F3A68">{{s.word}}</b><span style="font-size:13px;color:{{'#2b6e4f' if s.issued else '#8a4b00'}}">{{v.month}} · {{('issued ' ~ s.issued) if s.issued else 'not issued'}}</span></div>
<form method=post action="{{url_for('s1215_issue')}}"><input type=hidden name=place value="{{s.key}}">
<table style="width:100%;border-collapse:collapse;font-size:14px;margin:8px 0"><tr><th>Item</th><th>Qty</th>{% if s.key == 'dth' %}<th>This month +</th>{% endif %}{% if owner %}<th></th>{% endif %}</tr>
{% for l in s.lines %}<tr data-line="{{l.id}}"><td>{{l.name}}{% if not l.active %} <span style="color:#8a4b00;font-size:12px">(retired)</span>{% elif l.qty > l.stock + 0.000001 %} <span style="color:#8a4b00;font-size:12px">(shelf has {{q(l.stock)}})</span>{% endif %}</td><td class=n>{{q(l.qty)}}</td>
{% if s.key == 'dth' %}<td class=n><input name="x{{l.item_id}}" inputmode=numeric aria-label="extra" style="width:52px;height:32px;text-align:center"{% if s.issued %} disabled{% endif %}></td>{% endif %}
{% if owner %}<td class=n><button class=x formaction="{{url_for('s1215_remove')}}" name=id value="{{l.id}}" title="take off the set">×</button></td>{% endif %}</tr>
{% endfor %}{% if not s.lines %}<tr><td colspan=3 style="color:#8A8A85">No item in the set yet.</td></tr>{% endif %}</table>
{% if s.key == 'dth' %}<div style="font-size:13px;color:#5A5A55;margin-bottom:8px">Add quantities this month when the DTH lab needs more; the set itself stays.</div>{% endif %}
<div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center">{% if s.issued %}<button class=go disabled>Issued {{s.issued}}</button>{% if owner %}<button class=x formaction="{{url_for('s1215_unissue')}}" name=sid value="{{s.issue_id}}" style="font-size:13px;color:#1F3A68">Void this month's issue</button>{% endif %}
{% else %}<button class=go{% if not s.lines %} disabled{% endif %}>Issue {{v.month}}'s set</button>{% endif %}</div>
</form>
<div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:8px">{% if owner %}<details class=add><summary>+ Add item to the set</summary><form method=post action="{{url_for('s1215_add')}}"><input type=hidden name=place value="{{s.key}}"><label>Item<select name=item required><option value="">— pick —</option>{% for r in v.regular %}<option value="{{r.id}}">{{r.name}} ({{r.unit}})</option>{% endfor %}</select></label><label>Qty<input name=qty inputmode=decimal required style="max-width:70px"></label><button class="btn small">Add</button></form></details>{% endif %}
<a href="{{url_for('s568_issue')}}" style="font-size:14px">Ad hoc issue ›</a></div></div>
{% endfor %}
<div class=box id=s1215lab>
<div style="display:flex;justify-content:space-between;align-items:baseline"><b style="font-size:17px;color:#1F3A68">Lab (NK, main)</b><span style="font-size:13px;color:#5A5A55">no fixed set · counted monthly</span></div>
<table style="width:100%;border-collapse:collapse;font-size:14px;margin:8px 0"><tr><th>Issued this month</th><th>Qty</th></tr>
{% for l in v.lab %}<tr><td>{{l.name}}</td><td class=n>{{q(l.qty)}} {{l.unit}}</td></tr>{% endfor %}{% if not v.lab %}<tr><td colspan=2 style="color:#8A8A85">None yet.</td></tr>{% endif %}</table>
<div style="display:flex;gap:10px;align-items:center"><a href="{{url_for('s568_issue')}}" style="font-size:14px">Ad hoc issue ›</a></div></div>
</div>
<section class=box style="margin-top:16px;padding:14px 16px" id=s1215shelf>
<h2 style="margin:0 0 4px;font-size:18px;color:#1F3A68">Lab — regular stationery, counted every month (Sukhveer)</h2>
<p style="margin:0 0 10px;font-size:13px;color:#5A5A55">Issued to the Lab from the main stock as needed (ad hoc); the Lab's own shelf is counted with the printed items. Used = last count + issued − this count.</p>
<table style="width:100%;border-collapse:collapse;font-size:14px"><tr><th>Item</th>{% for d in v.shelf.days %}<th>{{d}}</th>{% endfor %}<th>Issued since</th><th>Used last month</th></tr>
{% for r in v.shelf.rows %}<tr data-item="{{r.id}}"><td>{{r.name}}</td>{% for c in r.cells %}<td class=n>{{q(c) if c is not none else '—'}}</td>{% endfor %}<td class=n>{{q(r.since)}}</td><td class=n>{{q(r.used) if r.used is not none else '—'}}</td></tr>
{% endfor %}{% if not v.shelf.rows %}<tr><td colspan=4 style="color:#8A8A85">No item on the Lab's shelf yet.</td></tr>{% endif %}</table>
</section>
</div>"""


def _s1215_may_issue():
    return may_issue(AR.get_db())


def s1215_sets_page():
    db = AR.get_db()
    if not may_issue(db):
        return AR.page("<h2>The monthly sets</h2><p class=muted>" + OFF_LINE + "</p>", flow=AR._flow("Stationery sets"))
    return AR.page(SETS_TPL_S1215, v=s1215_sets(db), owner=_role() == "owner", q=lambda x: _s1214_n(x) if x is not None else "—",
                   flow=AR._flow("Stationery sets", url_for("s568_stock") if _role() == "owner" else url_for("dashboard")))


def _s1215_back():
    return redirect(url_for("stationery_sets"))


def s1215_add_post():
    db = AR.get_db()
    place = (request.form.get("place") or "").strip()
    try:
        iid = int(request.form.get("item") or 0)
    except ValueError:
        iid = 0
    q = _num(request.form.get("qty"))
    it = next((i for i in item_rows(db, active_only=True) if i["id"] == iid), None)
    if place not in SET_WORD_S1215 or it is None or q is None or q <= 0:
        flash("Pick the section, the item and a quantity above 0. Nothing was saved.")
        return _s1215_back()
    old = db.execute("SELECT id, qty FROM stk_set WHERE place=? AND item_id=? AND removed_at=''", (place, iid)).fetchone()
    if old:
        db.execute("UPDATE stk_set SET qty=?, by_whom=?, at=? WHERE id=?", (q, _who(), _now(), old["id"]))
    else:
        db.execute("INSERT INTO stk_set(place, item_id, qty, by_whom, at) VALUES(?,?,?,?,?)", (place, iid, q, _who(), _now()))
    _audit(db, "stationery_set_line", {"place": place, "item": iid, "qty": q, "was": old["qty"] if old else None})
    db.commit()
    flash("%s's set: %s %s %s." % (SET_WORD_S1215[place], it["name"], _plain(q), it["unit"] or ""))
    return _s1215_back()


def s1215_remove_post():
    db = AR.get_db()
    try:
        lid = int(request.form.get("id") or 0)
    except ValueError:
        lid = 0
    n = db.execute("UPDATE stk_set SET removed_at=?, removed_by=? WHERE id=? AND removed_at=''", (_now(), _who(), lid)).rowcount
    if n:
        _audit(db, "stationery_set_line_removed", {"id": lid})
        db.commit()
        flash("Taken off the set (kept in the history).")
    return _s1215_back()


def s1215_issue_post():
    """One tap: the section's set issued this month -- one issue per line (+ the DTH lab's extras), ONE transaction, all or none.
    A second tap in the same month is refused (the owner can void the month's issue first)."""
    db = AR.get_db()
    if not may_issue(db):
        return OFF_LINE, 403
    place = (request.form.get("place") or "").strip()
    ym = _ym()
    if place not in SET_WORD_S1215:
        abort(400)
    d = db.execute("SELECT day FROM stk_set_issue WHERE place=? AND ym=? AND voided_at=''", (place, ym)).fetchone()
    if d:
        flash("%s's set was already issued on %s. Nothing was issued again." % (SET_WORD_S1215[place], _dmy(d["day"])))
        return _s1215_back()
    lines = [l for l in s1215_sets(db, ym)["sets"] if l["key"] == place][0]["lines"]
    extra, bad = {}, []
    for k, v in request.form.items():
        if k.startswith("x") and k[1:].isdigit() and str(v).strip():
            n = _num(v)
            if n is None or n < 0:
                bad.append(v)
            else:
                extra[int(k[1:])] = n
    if bad or (extra and place != "dth"):
        flash("“%s” is not a number. Nothing was issued." % str((bad or ["?"])[0])[:20])
        return _s1215_back()
    live = [l for l in lines if l["active"]]
    if not live:
        flash("%s's set has no item to issue." % SET_WORD_S1215[place])
        return _s1215_back()
    done, ids = [], []
    try:
        for l in live:
            q = l["qty"] + extra.get(l["item_id"], 0)
            if q <= 0:
                continue
            it, qq, _b = issue(db, l["item_id"], q, place)
            ids.append(db.execute("SELECT MAX(id) FROM stationery_move").fetchone()[0])     # the issue just made (one writer, this transaction)
            done.append((it, qq))
        db.execute("INSERT INTO stk_set_issue(place, ym, day, moves, by_whom, at) VALUES(?,?,?,?,?,?)",
                   (place, ym, _today().isoformat(), json.dumps(ids), _who(), _now()))
        _audit(db, "stationery_set_issued", {"place": place, "ym": ym, "moves": ids})
        db.commit()
    except (ValueError, sqlite3.Error) as e:
        db.rollback()
        flash("%s Nothing was issued." % (str(e) if isinstance(e, ValueError) else "The database refused."))
        return _s1215_back()
    flash("Issued — %s's set for %s: %s." % (SET_WORD_S1215[place], _ym_word(ym), ", ".join("%s %s %s" % (it["name"], _plain(q), it["unit"] or "") for it, q in done)))
    return _s1215_back()


def _ym_word(ym):
    return datetime.date(int(ym[:4]), int(ym[5:7]), 1).strftime("%B")


def s1215_unissue_post():
    """The owner voids a month's set issue: every issue line of it voided (kept, struck through on the Stationery page)."""
    db = AR.get_db()
    try:
        sid = int(request.form.get("sid") or 0)
    except ValueError:
        sid = 0
    r = db.execute("SELECT * FROM stk_set_issue WHERE id=? AND voided_at=''", (sid,)).fetchone()
    if r is None:
        flash("That issue is not there or was already voided.")
        return _s1215_back()
    ids = json.loads(r["moves"] or "[]")
    for m in ids:
        db.execute("UPDATE stationery_move SET voided_at=?, voided_by=? WHERE id=? AND voided_at=''", (_now(), _who(), m))
    db.execute("UPDATE stk_set_issue SET voided_at=?, voided_by=? WHERE id=?", (_now(), _who(), sid))
    _audit(db, "stationery_set_issue_voided", {"id": sid, "moves": ids})
    db.commit()
    flash("Voided — %s's set for %s (%d line%s back on the shelf)." % (SET_WORD_S1215.get(r["place"], r["place"]), _ym_word(r["ym"]), len(ids), "" if len(ids) == 1 else "s"))
    return _s1215_back()


# ---------------------------------------------------------------- the demand order
def _s1215_use30(db, iid):
    since = (_today() - datetime.timedelta(days=30)).isoformat()
    return sum(r["qty"] or 0 for r in _s1214_rows(db, "SELECT qty FROM stationery_move WHERE item_id=? AND voided_at='' AND day>? AND COALESCE(by_whom,'')<>?",
                                                    (iid, since, HISTORY_BY)))


def s1215_order_rows(db):
    m = s1214_model(db)
    prints = _s1214_rows(db, "SELECT * FROM stk_print WHERE voided_at='' ORDER BY day, id")
    rows = []
    for r in m["num"]:
        last = [p for p in prints if p["item_id"] == r["id"]]
        size = (last[-1]["to_no"] - last[-1]["from_no"] + 1) if last else None
        nx = (r["up"] + 1) if r["up"] is not None else None
        sug = ("%d–%d" % (nx, nx + size - 1)) if (nx and size) else (("%d–" % nx) if nx else "")
        rows.append({"id": r["id"], "name": r["name"], "where": r["where"], "lab": r["lab"], "num": True,
                     "now": ("%s left" % _s1214_n(r["rem"])) if r["rem"] is not None else "—", "low": r["low"], "is_low": r["is_low"], "sug": sug})
    for r in m["cnt"]:
        use = r["used"]
        sug = max(0, 2 * use - (r["now"] or 0)) if use else None
        rows.append({"id": r["id"], "name": r["name"], "where": r["where"], "lab": r["lab"], "num": False,
                     "now": _s1214_n(r["now"]) if r["now"] is not None else "—", "low": r["low"], "is_low": r["is_low"],
                     "sug": _s1214_n(math.ceil(sug)) if sug else ""})
    for r in m["reg"]:
        use = _s1215_use30(db, r["id"])
        sug = max(0, 2 * use - (r["stock"] or 0)) if use else None
        rows.append({"id": r["id"], "name": r["name"], "where": "Main stock", "lab": False, "num": False,
                     "now": _s1214_n(r["stock"]) if r["stock"] is not None else "—", "low": r["low"], "is_low": r["is_low"],
                     "sug": _s1214_n(math.ceil(sug)) if sug else ""})
    return rows


def s1215_kept(db):
    """The kept orders not closed: each line's ordered quantity, what came for that item after the order's day (papers' lines,
    received without a paper, a numbered item's prints by count of numbers), and what is still to come."""
    out = []
    paper = received_rows(db)
    extra = _s1214_rows(db, "SELECT * FROM stk_recv WHERE voided_at=''")
    prints = _s1214_rows(db, "SELECT * FROM stk_print WHERE voided_at=''")
    for o in _s1214_rows(db, "SELECT * FROM stk_order WHERE closed_at='' ORDER BY id DESC LIMIT 20"):
        t0 = _s1215_ts_of(o["day"])
        ls = []
        for l in json.loads(o["lines"] or "[]"):
            i = l.get("item_id")
            if l.get("num"):
                came = sum(p["to_no"] - p["from_no"] + 1 for p in prints if p["item_id"] == i and p["day"] >= o["day"])
                want = l.get("count")
            else:
                came = sum(x["qty"] or 0 for x in paper if x["item_id"] == i and x["ts"] >= t0) + \
                    sum(x["qty"] or 0 for x in extra if x["item_id"] == i and x["ts"] >= t0)
                want = l.get("qty")
            ls.append({"name": l.get("name", "?"), "want": l.get("text") or (_s1214_n(want) if want is not None else ""), "came": came,
                       "left": (want - came) if (want is not None and want - came > 0) else (None if want is None else 0)})
        out.append({"id": o["id"], "day": _dmy(o["day"]), "how": o["how"], "who": o["by_whom"] or "", "lines": ls,
                    "open": any(l["left"] for l in ls)})
    return out


ORDER_TPL_S1215 = """<style>
#s1215o{font-size:15px;color:#1E1E1C}
#s1215o h1{margin:0 0 4px;font-size:26px}
#s1215o th{text-align:left;font-weight:600;color:#4A4A45;padding:6px 8px;border-bottom:1px solid #D9DCE1;background:none}
#s1215o td{padding:6px 8px;border-bottom:1px solid #ECEEF1;vertical-align:middle}
#s1215o td.n{text-align:right}
#s1215o section{background:#FFFFFF;border:1px solid #D9DCE1;border-radius:10px;padding:14px 16px}
#s1215o .b1{height:46px;background:#1F3A68;color:#FFFFFF;border:0;border-radius:8px;font-weight:700;font-size:15px}
#s1215o .b1:disabled{background:#9aa6b2}
#s1215o .b2{height:40px;background:#FFFFFF;color:#1F3A68;border:1px solid #1F3A68;border-radius:8px;font-weight:600}
@media print{body *{visibility:hidden}#s1215msgbox,#s1215msgbox *{visibility:visible}#s1215msgbox{position:absolute;left:0;top:0;width:100%}}
</style>
<div id=s1215o>
<p style="margin:0 0 4px"><a href="{{url_for('s568_stock')}}">‹ Stationery</a></p>
<h1>Demand order — Variety Stationers</h1>
<p style="margin:0 0 16px;color:#5A5A55;font-size:14px">Made from today's stock: every item at or below its 'Order at' is ticked with a suggested quantity; a numbered book gets its next numbers (printed up to + 1), editable. Add, untick or change anything, then send.</p>
<form id=s1215form method=post action="{{url_for('s1215_keep')}}">
<div style="display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start">
<section style="flex:999 1 560px;min-width:0">
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:14px" id=s1215rows>
<tr><th></th><th>Item</th><th>Where</th><th>Now</th><th>Order at</th><th>Order qty / numbers</th></tr>
{% for r in rows if r.is_low %}{{row(r, True)}}{% endfor %}
{% if not low_n %}<tr><td colspan=6 style="color:#8A8A85">Nothing is at or below its 'Order at' today.</td></tr>{% endif %}
</table></div>
<details style="margin:10px 0 0;font-size:14px" id=s1215more><summary style="cursor:pointer;color:#1F3A68">+ Add any item</summary>
<table style="width:100%;border-collapse:collapse;font-size:14px;margin-top:6px">{% for r in rows if not r.is_low %}{{row(r, False)}}{% endfor %}</table></details>
</section>
<section style="flex:1 1 330px" id=s1215side>
<div style="font-weight:700;color:#1F3A68;margin-bottom:8px">WhatsApp from the reception phone</div>
<div id=s1215msgbox style="background:#E6F2EE;border-radius:10px;padding:10px 12px;font-size:14px;white-space:pre-line"></div>
<textarea name=text id=s1215text hidden></textarea><input type=hidden name=how id=s1215how value="">
<div style="display:flex;flex-direction:column;gap:8px;margin-top:12px">
<button type=button class=b1 disabled title="joins the reception phone's queue next (the Sanjeevni chat's)">Send from the reception phone</button>
<div style="font-size:12px;color:#5A5A55;margin-top:-4px">Joins the reception phone's queue next — until then, Copy and send it.</div>
<button type=button class=b2 id=s1215copy>Copy the message</button>
<button type=button class=b2 id=s1215print>Print / save as PDF</button>
</div>
<p style="font-size:13px;color:#5A5A55;margin:10px 0 0" id=s1215kept>The order is kept; when Variety's challan is scanned, its lines are matched to this order and anything still to come shows here.</p>
</section>
</div></form>
{% if kept %}<section style="margin-top:16px" id=s1215orders><b>Orders kept</b>
{% for o in kept %}<div style="margin-top:8px;font-size:14px" data-order="{{o.id}}"><b>{{o.day}}</b> <span style="color:#5A5A55">· {{o.how or 'kept'}} · {{o.who}}</span>{% if not o.open %} <span style="color:#2b6e4f">· everything came</span>{% endif %}
<table style="font-size:13px;margin-top:4px"><tr><th>Item</th><th>Ordered</th><th>Came since</th><th>Still to come</th></tr>{% for l in o.lines %}<tr><td>{{l.name}}</td><td class=n>{{l.want}}</td><td class=n>{{n(l.came)}}</td><td class=n{% if l.left %} style="color:#8a4b00"{% endif %}>{{n(l.left) if l.left is not none else '—'}}</td></tr>{% endfor %}</table>
<form method=post action="{{url_for('s1215_close')}}" style="margin:4px 0 0"><input type=hidden name=id value="{{o.id}}"><button class="btn small">Close this order</button></form></div>{% endfor %}</section>{% endif %}
<p style="font-size:13px;color:#5A5A55;margin-top:14px">Reorder cycle: not set yet — yours to decide (for example, a demand order on the 6th, after the monthly count).</p>
</div>
<script>(function(){var f=document.getElementById('s1215form');if(!f)return;var box=document.getElementById('s1215msgbox'),ta=document.getElementById('s1215text');
var HEAD={{head|tojson}},DAY={{day|tojson}};
function msg(){var out=[],n=0;Array.prototype.forEach.call(f.querySelectorAll('tr[data-item]'),function(r){var t=r.querySelector('input[type=checkbox]'),q=r.querySelector('input[type=text]');
if(!t||!t.checked)return;var v=(q.value||'').trim();n++;var nm=r.getAttribute('data-name')+(r.getAttribute('data-lab')==='1'?' (Lab)':'');
if(r.getAttribute('data-num')==='1'){var p=v.split(/[–-]/);out.push(n+'. '+nm+' — numbers '+(p[0]||'').trim()+' to '+(p[1]||'').trim());}else{out.push(n+'. '+nm+' — '+v);}});
var s=HEAD+'\\nDate - '+DAY+'\\n\\n'+out.join('\\n');box.textContent=s;ta.value=s;return n;}
f.addEventListener('input',msg);f.addEventListener('change',msg);msg();
function keep(how,then){if(!msg()){alert('Tick at least one item.');return;}document.getElementById('s1215how').value=how;
var fd=new FormData(f);fetch(f.action,{method:'POST',body:fd,credentials:'same-origin',headers:{'X-Requested-With':'fetch'}}).then(function(r){return r.json();}).then(function(j){
document.getElementById('s1215kept').textContent=j.ok?('Kept — order of '+DAY+' ('+j.lines+' line'+(j.lines==1?'':'s')+'). '+j.word):('Not kept: '+(j.error||'?'));then();}).catch(function(){then();});}
document.getElementById('s1215copy').addEventListener('click',function(){var s=ta.value;if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(s);}
else{var t=document.createElement('textarea');t.value=s;document.body.appendChild(t);t.select();document.execCommand('copy');document.body.removeChild(t);}keep('copied',function(){});});
document.getElementById('s1215print').addEventListener('click',function(){keep('printed',function(){window.print();});});})();</script>"""

ORDER_ROW_S1215 = """{% macro row(r, on) %}<tr data-item="{{r.id}}" data-name="{{r.name}}" data-lab="{{'1' if r.lab else '0'}}" data-num="{{'1' if r.num else '0'}}"><td><input type=checkbox name="t{{r.id}}" value=1 aria-label="order"{% if on %} checked{% endif %}></td><td>{{r.name}}{% if r.num %} (numbered){% endif %}</td><td>{{r.where}}</td>
<td class=n{% if r.is_low %} style="color:#8a4b00"{% endif %}>{{r.now}}</td><td class=n>{{n(r.low) if r.low is not none else '—'}}</td>
<td><input type=text name="q{{r.id}}" value="{{r.sug}}" style="width:120px;height:34px;text-align:center" aria-label="{{'numbers' if r.num else 'qty'}}">{% if r.num %}<div style="font-size:12px;color:#5A5A55">suggested: printed up to + 1 · editable</div>{% endif %}</td></tr>{% endmacro %}"""


def s1215_order_page():
    db = AR.get_db()
    rows = s1215_order_rows(db)
    return AR.page(ORDER_ROW_S1215 + ORDER_TPL_S1215, rows=rows, low_n=len([r for r in rows if r["is_low"]]), kept=s1215_kept(db),
                   head=ORDER_HEAD_S1215, day=_today().strftime("%d-%m-%Y"), n=lambda x: _s1214_n(x) if x is not None else "—",
                   flow=AR._flow("Demand order", url_for("s568_stock")))


def s1215_keep_post():
    """Copy / Print keep the order first (one row in stk_order; the same order twice in a day is kept once)."""
    db = AR.get_db()
    f = request.form
    byid = {r["id"]: r for r in s1215_order_rows(db)}
    lines = []
    for k, v in f.items():
        if k.startswith("t") and k[1:].isdigit() and int(k[1:]) in byid:
            r = byid[int(k[1:])]
            t = re.sub(r"\s+", " ", f.get("q%d" % r["id"]) or "").strip()[:40]
            if r["num"]:
                mm = re.fullmatch(r"(\d{1,9})\s*[–-]\s*(\d{1,9})", t)
                lines.append({"item_id": r["id"], "name": r["name"], "num": True, "text": t,
                              "count": (int(mm.group(2)) - int(mm.group(1)) + 1) if (mm and int(mm.group(2)) >= int(mm.group(1))) else None})
            else:
                lines.append({"item_id": r["id"], "name": r["name"], "num": False, "text": t, "qty": _num(t)})
    if not lines:
        return {"ok": False, "error": "no item ticked"}
    text = (f.get("text") or "")[:4000]
    how = (f.get("how") or "")[:20]
    day = _today().isoformat()
    same = db.execute("SELECT id FROM stk_order WHERE day=? AND lines=? AND closed_at=''", (day, json.dumps(lines, ensure_ascii=False))).fetchone()
    if same:
        db.execute("UPDATE stk_order SET how=? WHERE id=?", (how, same["id"]))
        oid = same["id"]
    else:
        oid = db.execute("INSERT INTO stk_order(day, lines, text, how, by_whom, at) VALUES(?,?,?,?,?,?)",
                         (day, json.dumps(lines, ensure_ascii=False), text, how, _who(), _now())).lastrowid
        _audit(db, "stationery_order_kept", {"id": oid, "lines": len(lines), "how": how})
    db.commit()
    return {"ok": True, "id": oid, "lines": len(lines), "word": "Copied." if how == "copied" else ("Printing." if how == "printed" else "")}


def s1215_close_post():
    db = AR.get_db()
    try:
        oid = int(request.form.get("id") or 0)
    except ValueError:
        oid = 0
    if db.execute("UPDATE stk_order SET closed_at=?, closed_by=? WHERE id=? AND closed_at=''", (_now(), _who(), oid)).rowcount:
        _audit(db, "stationery_order_closed", {"id": oid})
        db.commit()
        flash("Order closed (kept in the history).")
    return redirect(url_for("stationery_order") + "#s1215orders")


_s1215_init_old = init


def init(ar):                                                         # noqa: F811  (S1215: re-bound -- S1214's mount, then the K2 pages)
    global S1215_ON
    v = _s1215_init_old(ar)
    app = ar.app
    app.add_url_rule("/stationery/sets", "stationery_sets", ar.checker_required(s1215_sets_page))
    app.add_url_rule("/stationery/sets/issue", "s1215_issue", ar.checker_required(s1215_issue_post), methods=["POST"])
    for rule, ep, fn in (("/stationery/sets/add", "s1215_add", s1215_add_post), ("/stationery/sets/remove", "s1215_remove", s1215_remove_post),
                         ("/stationery/sets/void", "s1215_unissue", s1215_unissue_post), ("/stationery/order/keep", "s1215_keep", s1215_keep_post),
                         ("/stationery/order/close", "s1215_close", s1215_close_post)):
        app.add_url_rule(rule, ep, ar.owner_required(fn), methods=["POST"])
    app.add_url_rule("/stationery/order", "stationery_order", ar.owner_required(s1215_order_page))
    S1215_ON = True
    return v


