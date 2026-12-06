# ====================================================================================================== S1130_RENEWAL_DONE
# V4a of S624_VEHICLES_RENEWALS_PLAN (his word "final" 10:52 IST 06-Dec-2026 on mock-up v2, board 4; "go" 13:02 IST).
# A plain Done ✓ on every row of "Licences, documents and subscriptions": renewed (the new expiry pre-filled one cycle on) /
# renewed, paper to come / not renewing -- close it; Paid (optional); the paper scanned now, chosen from a file or a photo, or
# picked from a paper already scanned (its stamp number). Save closes the old row (history kept) and opens the next through
# renew_item, as "Mark renewed" did (its door stays); "Not renewing" closes the row with nothing after it -- refused on a row a
# repeating R&M job keeps (the repeat comes off the job card). A renewal whose paper has not come keeps one quiet line on the page
# until the paper is scanned, chosen or picked. New tables only: renewal_done (each Done) and renewal_paper (a paper kept with a
# row: a file of its own, or a scanned paper's id + its created_at). Nothing of a scanned paper changes; no lane, desk or pack
# reads these tables. The desk's "this looks like the X renewal" line and the vehicle pages' paper link are V4b.
K_DONE = "S1130"
DONE_HOW = (("renewed", "Renewed — new expiry"), ("paper_to_come", "Renewed — paper to come"), ("not_renewing", "Not renewing — close it"))
PAPER_HOW = (("scan", "Scan it now"), ("file", "Choose a file / photo"), ("pick", "Already scanned — pick it"), ("later", "Paper to come"))
PAPER_EXT = (".pdf", ".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif")
PAPER_MAX = 20 * 1024 * 1024
PICK_N = 200
_STAMP = re.compile(r"^\s*([A-Za-z]?)\s*-?\s*0*(\d{1,6})\b")


def done_item(db, item_id, how, new_expiry=None, paid=None, who=""):
    """One Done on an open row. Returns (done id, the row its paper belongs to). No commit (the caller's transaction)."""
    r = db.execute("SELECT * FROM renewal_item WHERE id=? AND closed=0", (item_id,)).fetchone()
    if r is None:
        raise ValueError("this row is no longer open -- it was done already")
    if how not in dict(DONE_HOW):
        raise ValueError("choose how it is done")
    p = None
    if paid not in (None, ""):
        try:
            p = round(float(str(paid).replace(",", "").replace("Rs", "").replace("₹", "").strip()), 2)
        except ValueError:
            raise ValueError("Paid is not an amount")
        if p < 0 or p > 10000000:
            raise ValueError("Paid is not an amount")
    if how == "not_renewing":
        if (r["source"] or "") == "rm":
            raise ValueError("a repeating repair & maintenance job keeps this row -- take the repeat off its job card in R&M")
        cur = db.execute("UPDATE renewal_item SET closed=1, closed_at=? WHERE id=? AND closed=0", (now_s(), item_id))
        if cur.rowcount != 1:
            raise ValueError("already done")
        db.execute("DELETE FROM renewal_nag WHERE item_id=?", (item_id,))
        target, nexp, want, new_id = item_id, None, 0, None
    else:
        if not iso_ok(new_expiry or ""):
            raise ValueError("the new expiry is not a date")
        if new_expiry <= r["expires_on"]:
            raise ValueError("the new expiry must be after the old one (%s)" % dmy(r["expires_on"]))
        new_id = renew_item(db, item_id, new_expiry, who=who, source="done")
        target, nexp, want = new_id, new_expiry, 1
    cur = db.execute("INSERT INTO renewal_done(item_id, how, new_item_id, new_expiry, paid, paper_wanted, by_whom, at) VALUES(?,?,?,?,?,?,?,?)",
                     (item_id, how, new_id, nexp, p, want, who or "", now_s()))
    return cur.lastrowid, target


def find_paper(db, text):
    """A scanned paper by its stamp number as typed or picked ('B-0412', 'B-0412 · DEALER · date', '412'). None when nothing typed."""
    t = str(text or "").strip()
    if not t:
        return None
    m = _STAMP.match(t)
    if not m:
        raise ValueError("type the paper's number as on its stamp, e.g. B-0412")
    stamp = "%s-%04d" % ((m.group(1) or "B").upper(), int(m.group(2)))
    b = db.execute("SELECT * FROM bills WHERE stamp_no=? AND status<>'rejected' ORDER BY id DESC LIMIT 1", (stamp,)).fetchone()
    if b is None:
        raise ValueError("no scanned paper %s" % stamp)
    return b


def _save_file(f):
    import uuid
    if f is None or not (f.filename or "").strip():
        return ""
    ext = os.path.splitext(f.filename.lower())[1]
    if ext not in PAPER_EXT:
        raise ValueError("that file is not a PDF or a photo")
    data = f.read(PAPER_MAX + 1)
    if not data:
        return ""
    if len(data) > PAPER_MAX:
        raise ValueError("that file is larger than 20 MB")
    os.makedirs(os.path.join(AR.UPLOAD_DIR, "renewals"), exist_ok=True)
    name = "renewals/%s%s" % (uuid.uuid4().hex, ext)
    with open(os.path.join(AR.UPLOAD_DIR, name), "wb") as fh:
        fh.write(data)
    return name


def _drop(name):
    try:
        if name and ".." not in name:
            os.remove(os.path.join(AR.UPLOAD_DIR, name))
    except OSError:
        pass


def add_paper(db, item_id, file="", bill=None, who=""):
    """A paper kept with a row (open or closed). Returns its id, or None when there was nothing to keep. No commit."""
    if not file and bill is None:
        return None
    if db.execute("SELECT 1 FROM renewal_item WHERE id=?", (item_id,)).fetchone() is None:
        raise ValueError("no such row")
    if bill is not None and not file and db.execute("SELECT 1 FROM renewal_paper WHERE item_id=? AND bill_id=? AND voided_at=''",
                                                    (item_id, bill["id"])).fetchone():
        return None
    cur = db.execute("INSERT INTO renewal_paper(item_id, file, bill_id, bill_created_at, added_by, added_at) VALUES(?,?,?,?,?,?)",
                     (item_id, file or "", bill["id"] if bill is not None else None,
                      (bill["created_at"] or "") if bill is not None else "", who or "", now_s()))
    return cur.lastrowid


def paper_of(db, item_id):
    return db.execute("SELECT * FROM renewal_paper WHERE item_id=? AND voided_at='' ORDER BY id DESC LIMIT 1", (item_id,)).fetchone()


def papers_to_come(db, role="owner"):
    """Renewals done whose paper has not come: the open row a Done made, no paper kept with it yet."""
    gs = groups_for(role)
    rows = db.execute("SELECT d.id did, d.at, d.new_item_id, i.what, i.grp, i.expires_on FROM renewal_done d "
                      "JOIN renewal_item i ON i.id=d.new_item_id WHERE d.paper_wanted=1 AND i.closed=0 AND NOT EXISTS "
                      "(SELECT 1 FROM renewal_paper p WHERE p.item_id=i.id AND p.voided_at='') ORDER BY d.at, d.id").fetchall()
    return [r for r in rows if r["grp"] in gs]


def _picklist(db):
    try:
        rows = db.execute("SELECT id, stamp_no, vendor, kind, created_at FROM bills WHERE status<>'rejected' AND COALESCE(stamp_no,'')<>'' "
                          "ORDER BY id DESC LIMIT %d" % PICK_N).fetchall()
    except sqlite3.Error:
        return ""
    return "<datalist id=s1130bills>%s</datalist>" % "".join(
        '<option value="%s">' % esc("%s · %s · %s" % (r["stamp_no"], mask(r["vendor"] or r["kind"] or "")[:40], dmy((r["created_at"] or "")[:10])))
        for r in rows)


CSS1130 = """<style>
.s1130b{white-space:nowrap}.s1130b.s1130hot{background:#1f3864;color:#fff;border-color:#1f3864}
.s1130x>td{background:#f3f6fa;border-top:0}.s1130f{display:flex;flex-direction:column;gap:10px;padding:6px 4px;font-size:14px}
.s1130rs,.s1130in{display:flex;gap:18px;flex-wrap:wrap;align-items:flex-end}.s1130rs label{display:flex;gap:6px;align-items:center}
.s1130in label{display:flex;flex-direction:column;gap:4px;font-size:13px;color:#4a5563}.s1130in input,.s1130in select{min-height:38px}
.s1130come{background:#fffaf0;border:1px solid #ecd9b0;border-radius:8px;padding:8px 12px;margin:0 0 10px;font-size:14px}
.s1130come>div{padding:4px 0}.s1130come details{display:inline}.s1130come summary{display:inline;cursor:pointer;color:#1f3864}
</style><script>
function s1130t(i){var e=document.getElementById('s1130x'+i);if(!e){return;}e.hidden=!e.hidden;}
function s1130p(s){var f=s.form;f.querySelector('.s1130file').hidden=(s.value!=='file');f.querySelector('.s1130pick').hidden=(s.value!=='pick');}
</script>"""


def _done_form(r, base):
    nxt = next_expiry(r)
    if nxt <= r["expires_on"]:
        nxt = ""                                                     # 'Once': nothing to pre-fill -- the person types the date
    rm_row = (r["source"] or "") == "rm"
    hows = "".join('<label><input type=radio name=how value="%s"%s%s> %s</label>' % (
        k, " checked" if k == "renewed" else "", " disabled" if (k == "not_renewing" and rm_row) else "", w) for k, w in DONE_HOW)
    return ('<form method=post enctype="multipart/form-data" action="%s" class=s1130f><b style="font-size:15px">%s — done</b>'
            '<div class=s1130rs>%s</div><div class=s1130in>'
            '<label>New expiry <input type=date name=new_expiry value="%s"></label>'
            '<label>Paid (optional) <input name=paid inputmode=decimal placeholder="Rs" style="width:9em"></label>'
            '<label>The paper <select name=paper onchange="s1130p(this)">%s</select></label>'
            '<label class=s1130file hidden>File or photo <input type=file name=file accept="application/pdf,image/*"></label>'
            '<label class=s1130pick hidden>Scanned paper <input name=pick list=s1130bills placeholder="B-0412" style="width:18em"></label>'
            '<button class="btn small" type=submit>Save</button></div>'
            '<div class=muted>One cycle on is filled in for you. Save closes the old row (kept as history), opens the next one, and the '
            'morning mail stops naming it. “Paper to come” keeps a quiet line until the paper is scanned.%s</div></form>'
            % (esc("%s/one/done/%d" % (base, r["id"])), esc(r["what"]), hows, esc(nxt),
               "".join('<option value="%s">%s</option>' % (k, w) for k, w in PAPER_HOW),
               " This row is kept by a repeating R&amp;M job: to stop it, take the repeat off the job card." if rm_row else ""))


def _s1130_row(db, r, d, base, role):
    rd = int(r["remind_days"])
    pap = paper_of(db, r["id"])
    plink = (' · <a href="%s" target=_blank rel=noopener>paper</a>' % esc(AR.url_for("s1130_paper_file", pid=pap["id"]))) if pap else ""
    edit = may_edit(role, r["grp"])
    btn = ('<button type=button class="btn small s1130b%s" onclick="s1130t(%d)">Done ✓</button>' % (" s1130hot" if d < 0 else "", r["id"])
           if edit else "")
    row = ('<tr class="%s"><td>%s</td><td>%s%s%s</td><td class=muted>%s</td><td>%s</td><td class=muted>%s</td><td>%s</td></tr>'
           % (_row_class(d, rd), _badge(d, rd), esc(r["what"]), (' <span class=muted>· …%s</span>' % esc(r["last4"])) if r["last4"] else "",
              plink, esc(r["grp"]), esc(dmy(r["expires_on"])), esc(every_word(r["every_months"])), btn))
    if edit:
        row += '<tr class=s1130x id="s1130x%d" hidden><td colspan=6>%s</td></tr>' % (r["id"], _done_form(r, base))
    return row


def _s1130_come(db, role, base):
    out = [CSS1130]
    rows = papers_to_come(db, role)
    if rows:
        out.append('<div class=s1130come id=s1130come><b>Paper to come (%d)</b>' % len(rows))
        for x in rows:
            out.append('<div>%s — renewed %s, new expiry %s · <a href="%s">Scan it now</a> · <details><summary>Choose a file / pick</summary> '
                       '<form method=post enctype="multipart/form-data" action="%s" style="display:inline-flex;gap:8px;flex-wrap:wrap;align-items:center">'
                       '<input type=file name=file accept="application/pdf,image/*"> or <input name=pick list=s1130bills placeholder="B-0412" '
                       'style="width:14em"> <button class="btn small" type=submit>Keep it</button></form></details></div>'
                       % (esc(x["what"]), esc(dmy((x["at"] or "")[:10])), esc(dmy(x["expires_on"])),
                          esc(AR.url_for("s1130_scan", item_id=x["new_item_id"])), esc(AR.url_for("s1130_paper_add", item_id=x["new_item_id"]))))
        out.append("</div>")
    if role in ("owner", "manager"):
        out.append(_picklist(db))
    return "".join(out)


def post_done(item_id):
    from flask import abort, redirect, request
    db = AR.get_db()
    r = db.execute("SELECT grp FROM renewal_item WHERE id=? AND closed=0", (item_id,)).fetchone()
    if r is None:
        abort(404)
    if not may_edit(_role(), r["grp"]):
        abort(403)
    f = request.form
    paper = f.get("paper") if f.get("paper") in dict(PAPER_HOW) else "later"
    name, target = "", item_id
    try:
        bill = find_paper(db, f.get("pick")) if paper == "pick" else None
        name = _save_file(request.files.get("file")) if paper == "file" else ""
        try:
            _did, target = done_item(db, item_id, f.get("how"), f.get("new_expiry"), f.get("paid"), who=_who())
            add_paper(db, target, file=name, bill=bill, who=_who())
            db.commit()
        except Exception:
            db.rollback()
            _drop(name)
            raise
    except ValueError as ex:
        return "Not saved: %s" % esc(ex), 400
    _state_quiet(db)
    if paper == "scan":
        return redirect(AR.url_for("s1130_scan", item_id=target))
    return redirect(AR.url_for("renewals") + "#s890list")


def post_paper_add(item_id):
    from flask import abort, redirect, request
    db = AR.get_db()
    r = db.execute("SELECT grp FROM renewal_item WHERE id=?", (item_id,)).fetchone()
    if r is None:
        abort(404)
    if not may_edit(_role(), r["grp"]):
        abort(403)
    name = ""
    try:
        bill = find_paper(db, request.form.get("pick"))
        name = _save_file(request.files.get("file"))
        if not name and bill is None:
            raise ValueError("choose a file or a photo, or type the scanned paper's number")
        try:
            add_paper(db, item_id, file=name, bill=bill, who=_who())
            db.commit()
        except Exception:
            db.rollback()
            _drop(name)
            raise
    except ValueError as ex:
        return "Not saved: %s" % esc(ex), 400
    return redirect(AR.url_for("renewals") + "#s890list")


def get_scan(item_id):
    from flask import abort
    db = AR.get_db()
    r = db.execute("SELECT * FROM renewal_item WHERE id=?", (item_id,)).fetchone()
    if r is None:
        abort(404)
    if not may_edit(_role(), r["grp"]):
        abort(403)
    cfg = {"title": "Renewal paper — %s" % r["what"], "uploadUrl": AR.url_for("s1130_paper_add", item_id=item_id), "fileField": "file",
           "uploadFields": {}, "nameBase": "Renewal_%d" % item_id, "backUrl": AR.url_for("renewals") + "#s890list",
           "allowIdCard": False, "allowBatch": False}
    widget_url = AR.url_for("scanner_widget_js") + "?v=" + str(AR._widget_version())
    return AR.page(AR.SCAN_TPL, config=cfg, widget_url=widget_url)


def get_paper_file(pid):
    from flask import abort, redirect, send_file
    db = AR.get_db()
    p = db.execute("SELECT p.*, i.grp FROM renewal_paper p JOIN renewal_item i ON i.id=p.item_id WHERE p.id=? AND p.voided_at=''",
                   (pid,)).fetchone()
    if p is None:
        abort(404)
    if p["grp"] not in groups_for(_role()):
        abort(403)
    if p["file"]:
        fp = os.path.join(AR.UPLOAD_DIR, p["file"])
        if ".." in p["file"] or not os.path.isfile(fp):
            abort(404)
        return send_file(fp)
    b = db.execute("SELECT id, created_at FROM bills WHERE id=?", (p["bill_id"] or 0,)).fetchone()
    if b is None or (b["created_at"] or "") != (p["bill_created_at"] or ""):
        abort(404)                                                   # the scanned paper is gone or its id was reused (S557's rule)
    return redirect(AR.url_for("bill_view", bid=b["id"]))


def _s1130_mount(app, lr):
    app.add_url_rule("/renewals/one/done/<int:item_id>", "s1130_done", lr(post_done), methods=["POST"])
    app.add_url_rule("/renewals/one/paper/<int:item_id>/scan", "s1130_scan", lr(get_scan))
    app.add_url_rule("/renewals/one/paper/<int:item_id>/add", "s1130_paper_add", lr(post_paper_add), methods=["POST"])
    app.add_url_rule("/renewals/one/paperfile/<int:pid>", "s1130_paper_file", lr(get_paper_file))


