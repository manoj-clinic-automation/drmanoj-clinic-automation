# ============================================================================================== S1137_MONTH_SLIPS
# S1137 (F-2029; the owner's "final", 14:15 IST 06-Dec-2026, on mock-up v2 https://claude.ai/artifact/NJhiayKGWox6Q3VQiD1f6i, "The month
# bill"; built in the Scan App chat, session 635). HIS MONTH END ONLY (/procroom/month) -- no staff screen, no desk screen changes:
#   * Yuvika's month photo is read SLIP BY SLIP: a photo shows two or three handwritten estimate slips, each with its own date and lines.
#     read_slips() uses the scan app's own reader pieces (claude_reader: the key, its on/off state, the day's cap, the models, the
#     retries -- read_summary's pattern; claude_reader.py itself is not edited) with a prompt for one or more slips. The reading keeps
#     "slips" AND the old flat keys (items = every slip's lines, bill_date = the first slip's, total_amount = the sum), so every old
#     reader of a photo still works. read_photos is re-bound to it; a photo read before this kit keeps its old one-slip screen.
#   * a PART per slip (proc_photo_part): each slip joined to its scan by its date (the same day first, then a day either side) and its
#     lines -- never one scan to two slips of a photo. One row per slip on the month table; "On the desk, not in these photos" only for
#     scans no slip took; the month's total = the slips.
#   * the check screen: one block per slip (date, its scan or "not scanned", the lines with quantity and rate) and ONE Save for the
#     photo -- per slip, his rates onto its scan's lines (the same lines), or its lines replace the scan's (he changed them; the old
#     kept), or a photo slip of that date (not scanned). The photo's earlier one-slip result is voided at that Save (kept), never before.
#     "Read the photo again" and "+ a slip the reader missed".
#   * the data step (--s1137-reread, guarded per photo): each live photo read before this kit is read again slip by slip (a paid call
#     each, printed); nothing is saved for him -- he presses Save once per month. The old reading is kept (proc_photo_reread).
K_S1137 = "S1137"
S1137_MAX_SLIPS = 12
S1137_MAX_LINES = 30
S1137_DDL = (
    "CREATE TABLE IF NOT EXISTS proc_photo_part(id INTEGER PRIMARY KEY, photo_id INTEGER NOT NULL, n INTEGER NOT NULL, day TEXT NOT NULL DEFAULT '', "
    "bill_id INTEGER, bill_created_at TEXT NOT NULL DEFAULT '', slip_id INTEGER, diffs TEXT NOT NULL DEFAULT '', checked_at TEXT NOT NULL DEFAULT '', "
    "checked_by TEXT NOT NULL DEFAULT '', voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE INDEX IF NOT EXISTS proc_photo_part_photo ON proc_photo_part(photo_id)",
    "CREATE TABLE IF NOT EXISTS proc_photo_reread(id INTEGER PRIMARY KEY, photo_id INTEGER NOT NULL, at TEXT, by_whom TEXT NOT NULL DEFAULT '', old_json TEXT)",
)
S1137_PROMPT = """You are reading ONE photo sent on WhatsApp by a surgical supplier to a small orthopaedic clinic in Bareilly, India: the
supplier's bill for the month. The photo shows ONE OR MORE handwritten ESTIMATE SLIPS -- often two or three side by side, or one below
another -- each with its OWN date and its own numbered lines ("1) item -- amount"). Read EACH SLIP SEPARATELY, including handwriting.
Return ONLY one JSON object, no prose, exactly these keys:

{"vendor": the supplier's business name if printed or written on the photo (string or null),
 "slips": [{"date": the slip's own date as YYYY-MM-DD (Indian slips write day first: 06/10 is 6 October; when the year is not written,
            take it from the other dates on the photo; null if unreadable),
            "items": [{"name": string, "qty": number or null, "unit": string or null, "rate": number or null, "amount": number or null}],
            "total": the slip's own total in rupees as a number, or null}]}

Rules: one entry in "slips" for each slip, in the order they appear (left to right, then top to bottom). NEVER merge two slips into one,
even when they list the same item or the same date; NEVER split one slip into two. Never guess -- use null for anything you cannot read.
Numbers without commas or currency signs. One item per numbered line; do not invent items. Where only the quantity and the amount are
written, give them and leave the rate null. NEVER write any person's name anywhere in the answer."""


def _s1137_ensure(con):
    for q in S1137_DDL:
        con.execute(q)
    con.commit()


def _s1137_day(v, ym=""):
    """A slip's day: the reader's YYYY-MM-DD; else a day-first date with or without its year (the year then from the photo's month)."""
    s = str(v or "").strip()
    d = _iso_day(s)
    if d:
        return d
    m = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})(?:[-/.](\d{2,4}))?", s)
    if not m:
        return None
    y = m.group(3)
    try:
        y = int(y) + (2000 if len(y) == 2 else 0) if y else int((ym or _ym())[:4])
        return datetime.date(y, int(m.group(2)), int(m.group(1))).isoformat()
    except ValueError:
        return None


def s1137_clean(data, ym=""):
    """The reader's answer -> the photo's reading: "slips" (each: day, its lines as the reader's clean() gives them, a rate worked out
    from amount / quantity where only those were written, total) and the old flat keys. None when no slip with a line was read."""
    cr = _reader()
    if not isinstance(data, dict) or cr is None:
        return None
    slips = []
    for s in (data.get("slips") if isinstance(data.get("slips"), list) else [])[:S1137_MAX_SLIPS]:
        if not isinstance(s, dict):
            continue
        c = cr.clean({"doc_kind": "estimate", "items": s.get("items") if isinstance(s.get("items"), list) else []}) or {"items": []}
        items = []
        for it in (c.get("items") or [])[:S1137_MAX_LINES]:
            it = {"name": it.get("name"), "qty": it.get("qty"), "unit": it.get("unit"), "rate": it.get("rate"), "amount": it.get("amount")}
            if it["rate"] is None and it["qty"] and it["amount"] is not None:
                it["rate"] = round(it["amount"] / it["qty"], 2)
            if it["amount"] is None and it["qty"] is not None and it["rate"] is not None:
                it["amount"] = round(it["qty"] * it["rate"], 2)
            items.append(it)
        if not items:
            continue
        tot = cr._num(s.get("total"))
        slips.append({"day": _s1137_day(s.get("date"), ym), "date_as_read": cr._txt(s.get("date"), 20), "items": items,
                      "total": tot if tot is not None else (sum(i["amount"] for i in items if i["amount"] is not None) or None)})
    if not slips:
        return None
    tots = [s["total"] for s in slips if s["total"] is not None]
    return {"doc_kind": "estimate", "vendor": cr._txt(data.get("vendor")), "vendor_phone": None, "vendor_email": None, "bill_no": None,
            "bill_date": slips[0]["day"], "date_as_read": slips[0]["date_as_read"], "total_amount": sum(tots) if tots else None,
            "made_out_to": None, "handwritten": True, "items": [dict(i) for s in slips for i in s["items"]], "slips": slips, "s1137": 1}


def read_slips(path, db_path, ym=""):
    """One photo read slip by slip, by the scan app's reader's own pieces (read_summary's pattern: its key, state, cap, models, retries;
    no paper's reading touched). Returns (reading, None) or (None, the words why). Never raises."""
    cr = _reader()
    if cr is None:
        return None, "the reader is not on this server"
    try:
        con = cr._db(db_path)
    except Exception:                                                # noqa: BLE001
        return None, "the database could not be opened"
    try:
        cr.ensure(con)
        st = cr.state(con)
        if st != "on":
            return None, ("the reader has no key on this server" if st == "no key" else
                          "the reader is " + ("off" if st == "off" else st.replace("stopped:", "stopped — ")))
        blk, why = cr._block(path)
        if blk is None:
            return None, why or "the photo could not be sent"
        key = cr._key()
        first = cr.setting(con, "read.claude_model")
        models = ([first] if first in cr.MODELS else []) + [m for m in cr.MODELS if m != first]
        last_err, unavailable = "", 0
        for i, model in enumerate(models):
            body = {"model": model, "max_tokens": 8000, "messages": [{"role": "user", "content": [blk, {"type": "text", "text": S1137_PROMPT}]}]}
            for attempt in range(3):
                if cr.calls_today(con) >= cr.cap(con):
                    return None, "the day's limit of readings is reached"
                cr._count_call(con)
                code, js, text = cr._post(body, key)
                if code == 200 and js:
                    if js.get("stop_reason") == "max_tokens":
                        return None, "the photo is too long to read in one answer"
                    out = "".join(c.get("text", "") for c in (js.get("content") or []) if isinstance(c, dict))
                    data = s1137_clean(cr._json_from(out), ym)
                    if data is None:
                        last_err = "no slip could be read"
                        break                                        # the next model
                    if unavailable == i and first != model:
                        cr.set_setting(con, "read.claude_model", model)
                    return data, None
                err = js.get("error") if isinstance(js, dict) and isinstance(js.get("error"), dict) else {}
                low = ((err.get("message") or "") + " " + (err.get("type") or "")).lower()
                if code in (401, 403) or "authentication" in low or "permission" in low:
                    cr.set_setting(con, "read.claude", "stopped:" + cr._refused_words(low))
                    return None, "the reader's key was refused"
                if code == 402 or "credit" in low or "billing" in low or "balance" in low or "usage limit" in low:
                    cr.set_setting(con, "read.claude", "stopped:the credit has run out")
                    return None, "the reader's credit has run out"
                if code == 404 or (code == 400 and "model" in low):
                    last_err = "model %s not available" % model
                    unavailable += 1
                    break
                if code in (429, 500, 502, 503, 529, 0):
                    last_err = "busy (%s)" % (code or text or "no answer")
                    time.sleep(3 * (attempt + 1))
                    continue
                return None, "the photo was refused (HTTP %s)" % code
        return None, last_err or "no answer"
    except Exception as e:                                           # noqa: BLE001
        return None, type(e).__name__
    finally:
        con.close()


def _s1137_keep_old(con, pid, old_json, who):
    """The reading a photo had before it is read again, kept (never lost); once per distinct reading."""
    if not old_json:
        return
    if con.execute("SELECT 1 FROM proc_photo_reread WHERE photo_id=? AND old_json=?", (pid, old_json)).fetchone():
        return
    con.execute("INSERT INTO proc_photo_reread(photo_id, at, by_whom, old_json) VALUES(?,?,?,?)", (pid, _now(), who or "", old_json))


def _s1137_read_photos(db_path, upload_dir, ids):
    """read_photos, slip by slip (re-bound below; start_reading and Read again call it). The reading, or the words why not, onto its
    row; a checked photo's earlier reading is kept and its checked result stands until his Save. In the background. Never raises."""
    for pid in ids:
        con = None
        try:
            con = sqlite3.connect(db_path, timeout=30)
            con.row_factory = sqlite3.Row
            _s1137_ensure(con)
            r = con.execute("SELECT * FROM proc_photo WHERE id=?", (pid,)).fetchone()
            if r is None or r["voided_at"]:
                continue
            con.execute("UPDATE proc_photo SET read_state='reading', read_at=? WHERE id=?", (_now(), pid))
            con.commit()
            data, why = read_slips(os.path.join(upload_dir, r["stored"]), db_path, r["ym"])
            if data:
                _s1137_keep_old(con, pid, r["read_json"], "")
                con.execute("UPDATE proc_photo SET read_state='read', read_json=?, read_error='', read_at=? WHERE id=?",
                            (json.dumps(data, ensure_ascii=False), _now(), pid))
            else:
                con.execute("UPDATE proc_photo SET read_state='failed', read_error=?, read_at=? WHERE id=?",
                            ((why or "it could not be read") + " — type its lines", _now(), pid))
            con.commit()
        except Exception as ex:                                      # noqa: BLE001
            print("procroom S1137 read_photos: %s" % ex, file=sys.stderr)
        finally:
            if con is not None:
                con.close()


def _s1137_slips(p):
    """A photo's slips as read slip by slip, or None (a photo read before S1137, or not read)."""
    rd = _reading(p) if p else None
    s = (rd or {}).get("slips")
    return s if (isinstance(s, list) and s) else None


def _s1137_md5(p):
    return hashlib.md5((p["read_json"] or "").encode("utf-8")).hexdigest()


def s1137_parts(db, pid):
    try:
        return [dict(r) for r in db.execute("SELECT * FROM proc_photo_part WHERE photo_id=? AND voided_at='' ORDER BY n", (pid,))]
    except sqlite3.Error:
        return []


def _s1137_saved(db, p):
    """His Save stands for THIS reading: parts saved, and the photo not read again since."""
    if not p or not p["checked_at"]:
        return False
    try:
        d = json.loads(p["diffs"] or "{}")
    except ValueError:
        d = {}
    return bool(isinstance(d, dict) and d.get("s1137") and d.get("read_md5") == _s1137_md5(p) and s1137_parts(db, p["id"]))


def _s1137_unsaved(db, p):
    """Read slip by slip and not yet saved by him for this reading -- 'waiting for your rates' on his page."""
    return bool(p and p["read_state"] == "read" and _s1137_slips(p) and not _s1137_saved(db, p))


_s1137_taken_scans_before = taken_scans


def _s1137_taken_scans(db):
    """{scan id: photo id} -- the scans a live photo was checked onto, the old way or slip by slip."""
    out = _s1137_taken_scans_before(db)
    try:
        for r in db.execute("SELECT t.bill_id, t.photo_id FROM proc_photo_part t JOIN proc_photo p ON p.id=t.photo_id "
                            "WHERE t.voided_at='' AND p.voided_at='' AND t.bill_id IS NOT NULL"):
            out.setdefault(r[0], r[1])
    except sqlite3.Error:
        pass
    return out


def _s1137_rd(s):
    return {"items": s.get("items") or [], "bill_date": s.get("day")}


def s1137_match(db, p, slips, cands, byid, taken=None, sel=None):
    """The scan each slip shows: his choice where he made one; else the same day first, then a day either side -- the most products in
    common, a scan with lines needing at least one in common off its day; never one scan to two slips; a scan another photo was
    checked onto only when the slip fits inside it. A list, one scan (or None) per slip."""
    items = list(byid.values())
    taken = _s1137_taken_scans(db) if taken is None else taken
    sel = sel or {}
    byc = {c["id"]: c for c in cands}
    out, used = [None] * len(slips), set()
    fixed = set()
    for k in range(len(slips)):
        v = str(sel.get(k + 1) or "")
        if v == "none":
            fixed.add(k)
        elif v.isdigit() and int(v) in byc and int(v) not in used:
            out[k] = byc[int(v)]
            used.add(int(v))
            fixed.add(k)
    sl_cache = {}

    def sl(c):
        if c["id"] not in sl_cache:
            sl_cache[c["id"]] = saved_lines(db, c)
        return sl_cache[c["id"]]

    def common(rdk, c):
        return len({_qkey(l) for l in photo_lines_for(rdk, items, sl(c))} & {_qkey(l) for l in sl(c)})

    for off in (0, 1):
        for k, s in enumerate(slips):
            if k in fixed or out[k] is not None or not s.get("day"):
                continue
            rdk = _s1137_rd(s)
            pool = [c for c in cands if c["id"] not in used and _days(c["pday"], s["day"]) is not None and abs(_days(c["pday"], s["day"])) == off]
            pool = [c for c in pool if taken.get(c["id"]) in (None, p["id"]) or fits(photo_lines_for(rdk, items, sl(c)), sl(c))]
            if off:
                pool = [c for c in pool if not sl(c) or common(rdk, c) > 0]
            if pool:
                best = max(pool, key=lambda c: (common(rdk, c), -c["id"]))
                out[k] = best
                used.add(best["id"])
    return out


def _s1137_part_lines(db, t):
    """A saved part's live lines (its scan's, or its photo slip's), as the editor shows them."""
    if t.get("bill_id"):
        q, a = "SELECT * FROM proc_line WHERE bill_id=? AND bill_created_at=? AND voided_at='' ORDER BY line_no", (t["bill_id"], t["bill_created_at"] or "")
    elif t.get("slip_id"):
        q, a = "SELECT l.* FROM proc_line l JOIN proc_slip s ON s.id=l.slip_id WHERE l.slip_id=? AND l.voided_at='' AND s.voided_at='' ORDER BY l.line_no", (t["slip_id"],)
    else:
        return []
    return [{"item": l["item_id"] or ("ask" if l["ask"] else None), "name": l["name"], "brand": l["brand"], "qty": l["qty"], "unit": l["unit"],
             "place": l["place"], "rate": l["rate"] if l["rate"] is not None else l["rate_read"], "hint": ""} for l in db.execute(q, a)]


def _s1137_slip_rows(db, p, old, items, byid, usable, allrows, cands, live_o, floor, taken):
    """The month table's rows for one photo read slip by slip: one row per slip -- his saved parts, or the slips as read joined to their
    scans (not yet saved)."""
    rows = []
    saved = _s1137_saved(db, p)
    state = old["state"] if old else p["read_state"]
    if saved:
        for t in s1137_parts(db, p["id"]):
            c = None
            if t["bill_id"]:
                b = db.execute("SELECT * FROM bills WHERE id=?", (t["bill_id"],)).fetchone()
                c = dict(b, pday=_pday(b)) if b is not None else None
            key = ("p%d" % c["id"]) if c else (("s%d" % t["slip_id"]) if t["slip_id"] else "")
            now_lines = [d for d in allrows if key and _slip_key(d) == key]
            later = None
            if not c and t["day"]:
                near = [x for x in cands if _days(x["pday"], t["day"]) is not None and abs(_days(x["pday"], t["day"])) <= 1
                        and taken.get(x["id"]) is None]
                later = near[0] if near else None
            try:
                qw = (json.loads(t["diffs"] or "{}") or {}).get("qty") or []
            except ValueError:
                qw = []
            r = role_of(db, c) if c else None
            o = live_o.get(r["order_bill_id"]) if (r and r["role"] == "slip") else None
            rows.append({"id": p["id"], "day": t["day"], "name": p["orig_name"], "state": state, "error": p["read_error"], "part": t["n"],
                         "scan": ({"id": c["id"], "stamp": _stamp(c)} if c else None),
                         "later": ({"id": later["id"], "stamp": _stamp(later)} if later else None),
                         "order": ({"id": o["id"], "stamp": _stamp(o)} if o else None),
                         "noorder": bool(c and not o and floor and (c.get("created_at") or "") >= floor),
                         "qty": qw, "rates": rate_words(allrows, [{"item_id": d["item_id"], "rate": d["eff"], "brand": d["brand"], "place": d["place"],
                                                                  "name": d["name"]} for d in now_lines], t["day"], key, byid),
                         "amt": sum(d["amt"] or 0 for d in now_lines if d["amt"] is not None), "checked": True, "slip": t["slip_id"],
                         "nlines": len(now_lines), "count": True, "same_as": "", "fits": True})
        return rows
    slips = _s1137_slips(p)
    match = s1137_match(db, p, slips, cands, byid, taken)
    for k, s in enumerate(slips):
        c = match[k]
        rdk = _s1137_rd(s)
        pl = photo_lines(rdk, usable)
        sl_ = saved_lines(db, c) if c else []
        plc = photo_lines_for(rdk, items, sl_) if c else pl
        r = role_of(db, c) if c else None
        o = live_o.get(r["order_bill_id"]) if (r and r["role"] == "slip") else None
        key = ("p%d" % c["id"]) if c else ""
        got = [l["qty"] * l["rate"] for l in pl if l["qty"] is not None and l["rate"] is not None]
        rows.append({"id": p["id"], "day": s.get("day") or "", "name": p["orig_name"], "state": state, "error": p["read_error"], "part": k + 1,
                     "scan": ({"id": c["id"], "stamp": _stamp(c)} if c else None), "later": None,
                     "order": ({"id": o["id"], "stamp": _stamp(o)} if o else None),
                     "noorder": bool(c and not o and floor and (c.get("created_at") or "") >= floor),
                     "qty": qty_diffs(plc, sl_, byid) if c else [], "rates": rate_words(allrows, plc, s.get("day"), key, byid),
                     "amt": sum(got) if got else s.get("total"), "checked": False, "slip": None, "nlines": len(pl), "count": True,
                     "same_as": "", "fits": bool(c and fits(plc, sl_))})
    return rows


_s1137_month_view_before = month_view


def _s1137_month_view(db, ym):
    """month_view, with every photo read slip by slip shown as one row per slip; the total and 'on the desk, not in these photos' from
    the slips (B1 kept: a scan counted once across photos)."""
    v = _s1137_month_view_before(db, ym)
    mine = [p for p in photo_rows(db, ym) if _s1137_slips(p)]
    if not mine:
        return v
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    usable = [i for i in items if i["state"] in ("active", "rare")]
    allrows = counted_rows(db)
    cands = delivery_papers(db)
    live_o = {o["id"]: o for o in order_rows(db)}
    floor = _setting(db, ORDERS_FROM_KEY, None)
    taken = _s1137_taken_scans(db)
    oldrow = {r["id"]: r for r in v["rows"]}
    ids = {p["id"] for p in mine}
    rows = [r for r in v["rows"] if r["id"] not in ids]
    for p in mine:
        rows += _s1137_slip_rows(db, p, oldrow.get(p["id"]), items, byid, usable, allrows, cands, live_o, floor, taken)
    rows.sort(key=lambda x: (x["day"] or "9999", x["id"], x.get("part") or 0))
    for r in rows:
        r["count"], r["same_as"] = True, ""
    byscan = {}
    for r in rows:
        if r["scan"]:
            byscan.setdefault(r["scan"]["id"], []).append(r)
    for rs_ in byscan.values():
        if len(rs_) < 2:
            continue
        chk = [r for r in rs_ if r["checked"]]
        first = chk[0] if chk else rs_[0]
        for r in rs_:
            if r is first:
                continue
            r["same_as"] = dmy_short(first["day"]) or "another photo"
            if chk and (r["checked"] or r["fits"]):
                r["count"] = False
    used = {r["scan"]["id"] for r in rows if r["scan"]} | {r["later"]["id"] for r in rows if r["later"]}
    desk_only = sorted([{"id": c["id"], "stamp": _stamp(c), "day": c["pday"]} for c in cands
                        if (c["pday"] or "")[:7] == ym and c["id"] not in used], key=lambda x: (x["day"], x["id"]))
    return dict(v, rows=rows, total=sum((r["amt"] or 0) for r in rows if r["count"]), desk_only=desk_only, n=len(photo_rows(db, ym)))


def s1137_editor(db, p, sel=None):
    """One photo read slip by slip, opened: a block per slip -- its date, the scans near it to choose from, its lines (his saved lines;
    or, not yet saved, the chosen scan's own lines with the slip's rates beside them and the slip's own lines it lacks, or the lines
    as read) -- and one spare block for a slip the reader missed."""
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    usable = [i for i in items if i["state"] in ("active", "rare")]
    cands = delivery_papers(db)
    rd = _reading(p) or {}
    saved = _s1137_saved(db, p)
    parts = s1137_parts(db, p["id"])
    blocks = []
    if saved:
        for t in parts:
            c = None
            if t["bill_id"]:
                b = db.execute("SELECT * FROM bills WHERE id=?", (t["bill_id"],)).fetchone()
                c = dict(b, pday=_pday(b)) if b is not None else None
            if sel and str(sel.get(t["n"]) or "") and str(sel.get(t["n"])) != str(c["id"] if c else "none"):
                v_ = str(sel.get(t["n"]))
                c = next((x for x in cands if str(x["id"]) == v_), None) if v_ != "none" else None
            blocks.append({"day": t["day"], "scan": c, "lines": _s1137_part_lines(db, t), "total": None, "status": "saved"})
    else:
        slips = _s1137_slips(p) or []
        match = s1137_match(db, p, slips, cands, byid, None, sel)
        for k, s in enumerate(slips):
            c = match[k]
            rdk = _s1137_rd(s)
            lines = []
            sl_ = saved_lines(db, c) if c else []
            if c is not None and sl_:
                pl = photo_lines_for(rdk, items, sl_)
                prate, pqty = {}, {}
                for l in pl:
                    prate.setdefault(_qkey(l), l["rate"])
                    pqty[_qkey(l)] = pqty.get(_qkey(l), 0) + (l["qty"] or 0)
                for l in sl_:
                    kq = _qkey(l)
                    rate = l["rate"] if l["rate"] is not None else prate.get(kq, l["rate_read"])
                    hint = ("bill %s" % _plain(pqty[kq])) if (kq in pqty and round(pqty[kq], 3) != round(l["qty"] or 0, 3)) else ("not on the bill" if (pl and kq not in pqty) else "")
                    lines.append({"item": l["item_id"] or ("ask" if l["ask"] else None), "name": l["name"], "brand": l["brand"], "qty": l["qty"],
                                  "unit": l["unit"], "place": l["place"], "rate": rate, "hint": hint})
                have = {_qkey(x) for x in sl_}
                for l in pl:
                    if _qkey(l) not in have:
                        lines.append({"item": l["item_id"], "name": l["name"], "brand": l["brand"], "qty": l["qty"], "unit": l["unit"],
                                      "place": l["place"], "rate": l["rate"], "hint": "on the bill, not on the scan"})
                qd = qty_diffs(pl, sl_, byid)
                status = "lines match the scan" if not qd else "differs from the scan"
            else:
                for l in photo_lines(rdk, usable):
                    lines.append({"item": l["item_id"], "name": l["name"], "brand": l["brand"], "qty": l["qty"], "unit": l["unit"],
                                  "place": l["place"], "rate": l["rate"], "hint": ""})
                status = "scan has no lines yet — these become its lines" if c is not None else "not scanned — counts from the bill"
            blocks.append({"day": s.get("day") or "", "scan": c, "lines": lines, "total": s.get("total"), "status": status})
    for k, b in enumerate(blocks, 1):
        b["k"] = k
        day = b["day"]
        near = [x for x in cands if (day and _days(x["pday"], day) is not None and abs(_days(x["pday"], day)) <= 7) or (x["pday"] or "")[:7] == p["ym"]]
        if b["scan"] is not None and all(x["id"] != b["scan"]["id"] for x in near):
            near.append(b["scan"])
        b["near"] = sorted(near, key=lambda x: (x["pday"], x["id"]))
        b["amt"] = sum((l["qty"] or 0) * l["rate"] for l in b["lines"] if l["rate"] is not None and l["qty"] is not None)
        b["spare"] = list(range(len(b["lines"]) + 1, min(len(b["lines"]) + 2, S1137_MAX_LINES) + 1))
    spare = {"k": len(blocks) + 1, "day": "", "scan": None, "lines": [], "near": sorted([x for x in cands if (x["pday"] or "")[:7] == p["ym"]],
             key=lambda x: (x["pday"], x["id"])), "spare": [1, 2, 3], "status": "", "total": None, "amt": 0}
    note = ""
    if not saved and p["checked_at"]:
        note = ("Read again since your Save" if parts else "Checked before as one slip") + \
               " — what you saved then stands until you press Save the month bill."
    shown = {l["item"] for b in blocks for l in b["lines"]}
    return {"p": p, "blocks": blocks, "spare": spare, "saved": saved, "note": note, "photo_total": rd.get("total_amount"),
            "lines_total": sum(b["amt"] for b in blocks), "nk": len(blocks) + 1, "md5": _s1137_md5(p),
            "products": [i for i in items if i["state"] != "retired" or i["id"] in shown]}


def _s1137_key(x):
    sel = str(x.get("item") or "").strip()
    iid = ("i%s" % sel) if sel.isdigit() else ("ask:" + norm(x.get("name")))
    q = _num(x.get("qty"))
    return (iid, norm(x.get("brand")), round(q, 3) if q is not None else None, str(x.get("place") or "proc"))


def _s1137_line_key(l):
    iid = ("i%d" % l["item_id"]) if l["item_id"] else ("ask:" + norm(l["name"]))
    return (iid, norm(l["brand"]), round(l["qty"], 3) if l["qty"] is not None else None, l["place"] or "proc")


def s1137_save(db, pid, slips, who=None, read_md5=None):
    """His ONE Save of a photo read slip by slip. Per slip with lines: a scan chosen -- his rates onto its lines when his lines are its
    lines, else his lines replace the scan's (the old voided, kept); not scanned -- a photo slip of that date. One scan for one slip.
    The photo's earlier result (its one-slip photo slip, his earlier parts' photo slips) is voided now. No commit. Returns the words;
    a refusal raises ValueError (nothing is saved)."""
    who = _who() if who is None else who
    p = _photo(db, pid)
    if p is None or p["voided_at"]:
        raise ValueError("That photo is not on this month's list.")
    if not _s1137_slips(p):
        raise ValueError("That photo was not read slip by slip — open it again.")
    if read_md5 is not None and read_md5 != _s1137_md5(p):
        raise ValueError("The photo was read again while you had it open — open it again and check its slips.")
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    now = _now()
    made, words, seen = [], [], {}
    taken = _s1137_taken_scans(db)
    for s in slips:
        rows = [x for x in s["lines"] if str(x.get("item") or "").strip() or _clean(x.get("name"), 120) or _num(x.get("qty")) is not None]
        if not rows:
            continue
        k = s["k"]
        d = _iso_day(s.get("day"))
        if not d:
            raise ValueError("Slip %d: type its date (dd-mm-yyyy)." % k)
        sc = str(s.get("scan") or "none").strip()
        if sc != "none":
            b = db.execute("SELECT * FROM bills WHERE id=?", (int(sc) if sc.isdigit() else 0,)).fetchone()
            if b is None:
                raise ValueError("Slip %d: that scan is not on the desk." % k)
            if b["id"] in seen:
                raise ValueError("Slip %d: %s is already slip %d's scan — one scan, one slip." % (k, _stamp(b), seen[b["id"]]))
            ok, why = paper_counts(db, b)
            if not ok:
                raise ValueError("Slip %d: %s is not counted in Procedure room now (%s) — sort it on the desk first, or choose “not scanned”." % (k, _stamp(b), why))
            if not (b["stamp_no"] or "").strip():
                raise ValueError("Slip %d: that scan has no stamp number — open it on the desk first." % k)
            seen[b["id"]] = k
            old = saved_lines(db, b)
            plines = [{"item_id": int(str(x.get("item")).strip()) if str(x.get("item") or "").strip().isdigit() else None,
                       "qty": _num(x.get("qty")), "name": _clean(x.get("name"), 120)} for x in rows]
            if taken.get(b["id"]) not in (None, pid) and not fits(plines, old):
                o = _photo(db, taken[b["id"]]) or {}
                raise ValueError("Slip %d: %s is already on the photo %s, and this slip's lines are not on it — choose another scan or “not scanned”."
                                 % (k, _stamp(b), o.get("orig_name") or ""))
            qd = qty_diffs(plines, old, byid) if old else []
            pool = {}
            for l in old:
                pool.setdefault(_s1137_line_key(l), []).append(l)
            same = bool(old) and len(rows) == len(old) and sorted(_s1137_key(x) for x in rows) == sorted(_s1137_line_key(l) for l in old)
            if same:
                rates = {}
                for x in rows:
                    v = _num(x.get("rate"))
                    if v is not None and v < 0:
                        raise ValueError("Slip %d: a rate cannot be below zero." % k)
                    rates[pool[_s1137_key(x)].pop(0)["id"]] = v
                n = set_rates(db, rates, who)
                words.append("%s: %s" % (_stamp(b), ("rates on %d line%s" % (n, "" if n == 1 else "s")) if n else "rates unchanged"))
            else:
                add_slip(db, d, SUPPLIER, "", rows, b["stamp_no"] or "", who)
                words.append("%s: %d line%s saved" % (_stamp(b), len(rows), "" if len(rows) == 1 else "s"))
            made.append((k, d, b["id"], b["created_at"] or "", None, qd))
        else:
            out = {}
            add_slip(db, d, SUPPLIER, "from the WhatsApp photos of %s" % _mlabel(p["ym"]), rows, "", who, out)
            words.append("%s: a slip from the bill" % _dmy(d)[:5])
            made.append((k, d, None, "", out.get("sid"), []))
    if not made:
        raise ValueError("Type at least one slip's lines.")
    for t in s1137_parts(db, pid):                                  # his earlier Save of this photo, voided now (kept)
        if t["slip_id"]:
            void_slip(db, t["slip_id"], who)
    db.execute("UPDATE proc_photo_part SET voided_at=?, voided_by=? WHERE photo_id=? AND voided_at=''", (now, who, pid))
    extra = ""
    if p["slip_id"]:                                                 # the one photo slip of its earlier check
        if void_slip(db, p["slip_id"], who):
            extra = " The earlier one-slip result is voided (kept)."
    for n_, (k, d, bid, bca, sid, qd) in enumerate(made, 1):
        db.execute("INSERT INTO proc_photo_part(photo_id, n, day, bill_id, bill_created_at, slip_id, diffs, checked_at, checked_by) VALUES(?,?,?,?,?,?,?,?,?)",
                   (pid, n_, d, bid, bca, sid, json.dumps({"qty": qd}, ensure_ascii=False), now, who))
    db.execute("UPDATE proc_photo SET slip_day=?, bill_id=NULL, bill_created_at='', slip_id=NULL, checked_at=?, checked_by=?, diffs=? WHERE id=?",
               (made[0][1], now, who, json.dumps({"s1137": len(made), "read_md5": _s1137_md5(p), "qty": []}), pid))
    _audit(db, "proc_photo_slips_saved", {"photo": pid, "slips": len(made)})
    return "The month bill saved — %d slip%s: %s.%s" % (len(made), "" if len(made) == 1 else "s", " · ".join(words), extra)


def _s1137_count(v, cap=200):
    try:
        return min(max(int(v or 0), 0), cap)
    except ValueError:
        return 0


def _s1137_form_slips(f):
    try:
        nk = min(max(int(f.get("nk") or 0), 0), 4 * S1137_MAX_SLIPS)
    except ValueError:
        nk = 0
    out = []
    for k in range(1, nk + 1):
        out.append({"k": k, "day": f.get("d%d" % k), "scan": f.get("s%d" % k),
                    "lines": [{"item": f.get("s%di%d" % (k, j)), "name": f.get("s%dn%d" % (k, j)), "brand": f.get("s%db%d" % (k, j)),
                               "qty": f.get("s%dq%d" % (k, j)), "unit": f.get("s%du%d" % (k, j)), "rate": f.get("s%dr%d" % (k, j)),
                               "place": f.get("s%dp%d" % (k, j))} for j in range(1, _s1137_count(f.get("c%d" % k)) + 1)]})
    return out


def _s1137_save_post():
    db = AR.get_db()
    f = request.form
    ym = _ym_arg(f.get("ym"))
    try:
        pid = int(f.get("photo") or 0)
    except ValueError:
        pid = 0
    try:
        msg = s1137_save(db, pid, _s1137_form_slips(f), read_md5=f.get("md5") or "")
        db.commit()
    except ValueError as e:
        db.rollback()
        flash(str(e) + " Nothing was saved.")
        return _to_month(ym, pid, None, "#s635edit")
    flash(msg)
    return _to_month(ym, anchor="#s635tab")


_s1137_remove_photo_before = remove_photo


def _s1137_remove_photo(db, pid, who=None):
    """remove_photo, and the photo slips his slip-by-slip Save made voided with it (kept)."""
    msg = _s1137_remove_photo_before(db, pid, who)
    who = _who() if who is None else who
    n = 0
    for t in s1137_parts(db, pid):
        if t["slip_id"] and void_slip(db, t["slip_id"], who):
            n += 1
    try:
        db.execute("UPDATE proc_photo_part SET voided_at=?, voided_by=? WHERE photo_id=? AND voided_at=''", (_now(), who, pid))
    except sqlite3.Error:
        pass
    return msg + ((" Its %d slip%s from the bill voided." % (n, "" if n == 1 else "s")) if n else "")


_s1137_month_page_before = month_page


def _s1137_month_page():
    """The month end: a photo read slip by slip opens as one block per slip (S1137); any other photo as before."""
    db = AR.get_db()
    ym = _ym_arg(request.args.get("ym"))
    pid = request.args.get("photo") or ""
    p = _photo(db, int(pid)) if pid.isdigit() else None
    if not (p and not p["voided_at"] and p["ym"] == ym and _s1137_slips(p)):
        return _s1137_month_page_before()
    sel = {k: request.args.get("s%d" % k) for k in range(1, S1137_MAX_SLIPS + 1) if request.args.get("s%d" % k)}
    v = dict(month_view(db, ym), reading=False)
    es = s1137_editor(db, p, sel)
    return AR.page(MONTH_TPL + S1137_TPL, v=v, e=None, es=es, rs=rs, plain=_plain, dmy=_dmy, href=_href, places_list=PLACES,
                   flow=AR._flow("Month end", url_for("s634_page")))


S1137_TPL = """<style>#s1137 .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:12px}
#s1137 .slip{border:1px solid #e3e6ea;border-radius:8px;padding:10px}#s1137 .slip input,#s1137 .slip select{font-size:14px}
#s1137 .okw{color:#0e5a45}#s1137 .warn{color:#8a4f00;font-weight:600}#s1137 table{border-collapse:collapse;width:100%}
#s1137 td,#s1137 th{padding:4px;text-align:left;vertical-align:top}#s1137 input.rt{max-width:84px}</style>
<div id=s1137 data-base="{{url_for('s635_month', ym=v.ym, photo=es.p.id)}}"><details class=card open id=s635edit style="margin-top:12px"><summary>The month bill — {{v.label}} · {{es.p.orig_name}} · read slip by slip</summary>
<p class=muted style="margin:6px 0"><a href="{{url_for('s635_photo', pid=es.p.id)}}" target=_blank rel=noopener>Open the photo</a> · The photo is read slip by slip. Each slip is joined to its scan by its date and lines. One Save puts the rates on every scan. A slip with no scan counts from the bill.{% if es.saved %} <span class=okw>Saved ✓</span>{% endif %}</p>
{% if es.note %}<p class=warn style="margin:4px 0" id=s1137note>{{es.note}}</p>{% endif %}
<form method=post action="{{url_for('s1137_save')}}" id=s1137form><input type=hidden name=ym value="{{v.ym}}"><input type=hidden name=photo value="{{es.p.id}}"><input type=hidden name=nk value="{{es.nk}}"><input type=hidden name=md5 value="{{es.md5}}">
<div class=grid>{% for b in es.blocks + [es.spare] %}{% set k = b.k %}{% set is_spare = (k == es.nk) %}
{% if is_spare %}<details class=slip id=s1137spare><summary>+ a slip the reader missed</summary>{% else %}<div class=slip data-s1137slip="{{k}}">{% endif %}
<p style="margin:0 0 6px;font-weight:600">{% if not is_spare %}Slip {{k}} · {% endif %}<input name="d{{k}}" value="{{dmy(b.day) if b.day else ''}}" placeholder="dd-mm-yyyy" aria-label="Slip {{k}} date" style="max-width:120px">
<select name="s{{k}}" class=s1137scan data-k="{{k}}" aria-label="Slip {{k}} scan">{% for c in b.near %}<option value="{{c.id}}"{{' selected' if b.scan and b.scan.id==c.id}}>{{c.stamp_no or c.id}} · {{dmy(c.pday)[:5]}}</option>{% endfor %}<option value=none{{' selected' if not b.scan}}>not scanned</option></select>
{% if b.scan %} <a href="{{href(b.scan.id)}}" style="font-weight:400">see the scan</a>{% endif %}
{% if b.status %} <span style="font-weight:400" class="{{'okw' if b.status in ('lines match the scan', 'saved') else 'warn'}}">· {{b.status}}</span>{% endif %}</p>
<input type=hidden name="c{{k}}" value="{{b.lines|length + b.spare|length}}"><table><tr><th>Product</th><th>or what it is</th><th>Brand</th><th>Qty</th><th>Rate ₹</th><th>Place</th></tr>
{% for l in b.lines %}{% set j = loop.index %}<tr data-s1137line="{{k}}-{{j}}"><td><select name="s{{k}}i{{j}}" style="max-width:190px"><option value="">—</option>{% for i in es.products %}<option value="{{i.id}}"{{' selected' if l.item==i.id}}>{{i.name}}</option>{% endfor %}<option value=ask{{' selected' if l.item=='ask'}}>Not on your list yet</option></select></td>
<td><input name="s{{k}}n{{j}}" value="{{l.name or ''}}" style="max-width:150px"><input type=hidden name="s{{k}}u{{j}}" value="{{l.unit or ''}}"></td><td><input name="s{{k}}b{{j}}" value="{{l.brand or ''}}" style="max-width:90px"></td>
<td><input name="s{{k}}q{{j}}" value="{{plain(l.qty) if l.qty is not none else ''}}" inputmode=decimal style="max-width:60px">{% if l.hint %}<div class=warn style="font-size:12px">{{l.hint}}</div>{% endif %}</td>
<td><input class=rt name="s{{k}}r{{j}}" value="{{plain(l.rate) if l.rate is not none else ''}}" inputmode=decimal aria-label="Rate"></td>
<td><select name="s{{k}}p{{j}}">{% for pk, pw in places_list %}<option value="{{pk}}"{{' selected' if l.place==pk}}>{{pw}}</option>{% endfor %}</select></td></tr>{% endfor %}
{% for j in b.spare %}<tr data-s1137line="{{k}}-{{j}}"><td><select name="s{{k}}i{{j}}" style="max-width:190px"><option value="">—</option>{% for i in es.products %}<option value="{{i.id}}">{{i.name}}</option>{% endfor %}<option value=ask>Not on your list yet</option></select></td>
<td><input name="s{{k}}n{{j}}" placeholder="a line the reader missed" style="max-width:150px"></td><td><input name="s{{k}}b{{j}}" style="max-width:90px"></td><td><input name="s{{k}}q{{j}}" inputmode=decimal style="max-width:60px"></td>
<td><input class=rt name="s{{k}}r{{j}}" inputmode=decimal aria-label="Rate"></td><td><select name="s{{k}}p{{j}}">{% for pk, pw in places_list %}<option value="{{pk}}">{{pw}}</option>{% endfor %}</select></td></tr>{% endfor %}
</table>{% if not is_spare %}<p class=muted style="margin:4px 0 0;font-size:13px">Lines ₹{{rs(b.amt).replace('₹','')}}{% if b.total is not none %} · the slip's own total ₹{{rs(b.total).replace('₹','')}}{% endif %}</p>{% endif %}
{% if is_spare %}</details>{% else %}</div>{% endif %}{% endfor %}</div>
<div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-top:10px"><button class=btn>Save the month bill</button>
<span class=muted id=s1137tot>{% if es.photo_total is not none %}Photo total {{rs(es.photo_total)}} · {% endif %}slips total {{rs(es.lines_total)}}{% if es.photo_total is not none %}{{' ✓' if (es.photo_total - es.lines_total)|abs < 0.5 else ' — they differ'}}{% endif %}</span></div>
<p class=muted style="margin:6px 0 0;font-size:13px">Choose each slip's scan first — the page opens again with that scan's lines. A slip whose lines are its scan's gets your rates; changed lines replace the scan's (the old kept). A slip left empty is not saved.</p></form>
<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px"><form method=post action="{{url_for('s635_read')}}" style="margin:0"><input type=hidden name=ym value="{{v.ym}}"><input type=hidden name=photo value="{{es.p.id}}"><button class="btn small">Read the photo again</button></form>
<form method=post action="{{url_for('s635_remove')}}" style="margin:0" onsubmit="return confirm('Take this photo off the month? It stays on the server, struck through.')"><input type=hidden name=ym value="{{v.ym}}"><input type=hidden name=photo value="{{es.p.id}}"><button class="btn small danger">Take this photo off the month</button></form></div>
</details></div>
<script>(function(){var w=document.getElementById('s1137');if(!w){return;}var base=w.getAttribute('data-base');document.querySelectorAll('#s1137 select.s1137scan').forEach(function(s){s.addEventListener('change',function(){
var u=base;document.querySelectorAll('#s1137 select.s1137scan').forEach(function(x){if(x.getAttribute('data-k')!=='{{es.nk}}'){u+='&s'+x.getAttribute('data-k')+'='+encodeURIComponent(x.value);}});location.href=u+'#s635edit';});});})();</script>"""


def s1137_reread(db_path, upload_dir, out=print, dry=False):
    """The installer's data step: each live photo read before S1137 (no slips in its reading) read again slip by slip -- a paid call each,
    printed; the old reading kept; nothing saved for him (his earlier check stands until his Save). Guarded per photo: a photo already
    read slip by slip is never read again by this step."""
    con = sqlite3.connect(db_path, timeout=30)
    con.row_factory = sqlite3.Row
    try:
        _s1137_ensure(con)
        todo = [dict(r) for r in con.execute("SELECT * FROM proc_photo WHERE voided_at='' ORDER BY id") if not _s1137_slips(dict(r))]
        if not todo:
            out("S1137 data: already done -- every live photo is read slip by slip; nothing read, nothing changed.")
            return 0
        cr = _reader()
        st = "absent" if cr is None else cr.state(con)
        sw = {"on": "on", "off": "switched off", "no key": "without its key here", "absent": "not on this server"}.get(st, st.replace("stopped:", "stopped — "))
        out("S1137 data: %d photo%s to read slip by slip; the reader is %s%s." % (len(todo), "" if len(todo) == 1 else "s", sw,
                                                                            " (a dry run: nothing is read)" if dry else ""))
        if st != "on" or dry:
            for p in todo:
                out("  photo %d (%s, %s) -- %s" % (p["id"], p["ym"], p["orig_name"], "would be read" if dry else "NOT read (the reader is %s)" % sw))
            if not dry:
                out("S1137 data: nothing read -- Read the photo again on his month end, once the reader is on.")
            return 0
        n_ok = 0
        for p in todo:
            if not os.path.isfile(os.path.join(upload_dir, p["stored"])):
                out("  photo %d (%s, %s) -- not read: its file is not in %s (nothing changed)" % (p["id"], p["ym"], p["orig_name"], upload_dir))
                continue
            data, why = read_slips(os.path.join(upload_dir, p["stored"]), db_path, p["ym"])
            if not data:
                out("  photo %d (%s, %s) -- not read: %s (its old reading kept, nothing changed)" % (p["id"], p["ym"], p["orig_name"], why))
                continue
            _s1137_keep_old(con, p["id"], p["read_json"], "installer S1137")
            con.execute("UPDATE proc_photo SET read_state='read', read_json=?, read_error='', read_at=? WHERE id=?",
                        (json.dumps(data, ensure_ascii=False), _now(), p["id"]))
            con.commit()
            n_ok += 1
            out("  photo %d (%s, %s) -- %d slip%s:" % (p["id"], p["ym"], p["orig_name"], len(data["slips"]), "" if len(data["slips"]) == 1 else "s"))
            for k, s in enumerate(data["slips"], 1):
                amt = sum(i["amount"] or 0 for i in s["items"] if i["amount"] is not None)
                out("     slip %d · %s · %d line%s · Rs %s" % (k, _dmy(s["day"]) if s["day"] else "date not read", len(s["items"]),
                                                            "" if len(s["items"]) == 1 else "s", _plain(round(amt, 2))))
        out("S1137 data: done -- %d of %d read slip by slip; nothing saved for him (he presses Save the month bill once per month)." % (n_ok, len(todo)))
        return 0
    finally:
        con.close()


def _s1137_mount(app, ar):
    try:
        con = sqlite3.connect(ar.DB_PATH, timeout=10)
        try:
            _s1137_ensure(con)
        finally:
            con.close()
    except sqlite3.Error as ex:
        print("procroom S1137: tables not made at mount (%s)" % ex, file=sys.stderr)
    app.add_url_rule("/procroom/month/s1137/save", "s1137_save", ar.owner_required(_s1137_save_post), methods=["POST"])


read_photos = _s1137_read_photos
taken_scans = _s1137_taken_scans
month_view = _s1137_month_view
remove_photo = _s1137_remove_photo
month_page = _s1137_month_page


