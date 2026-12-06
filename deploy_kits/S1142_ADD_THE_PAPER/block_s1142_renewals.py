

# ====================================================================================================== S1142_ADD_THE_PAPER
# His words 17:21-17:32 IST 06-Dec-2026 and mock-up v2 (https://claude.ai/artifact/Hz1qWfDE6WDdjhTwH9ThB6, his "address this gap and
# then build it" 17:47): a paper he already holds (the current RC, insurance, PUC -- not a renewal) is kept with its Renewals row
# WITHOUT closing it -- "Add the paper" on every row of the Renewals list and on each vehicle page's paper row; its "Valid till" is
# shown filled from the row and may be corrected to what the paper says (each correction kept in renewal_fix: old date, new date,
# who, when; the row's reminder cadence starts afresh). A vehicle paper with no row on the list ("not on the Renewals list") is added
# right there from the vehicle's page: the vehicle (its own record) and the kind filled in, he types the date; the paper with it or
# later. Done ✓ is untouched (a renewal). Nothing of a scanned paper changes; papers kept here are S1130's renewal_paper rows.
K_KEEP = "S1142"
DDL = DDL + (
    """CREATE TABLE IF NOT EXISTS renewal_fix(
         id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, old_expiry TEXT NOT NULL, new_expiry TEXT NOT NULL,
         by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL)""",
)
TABLES = TABLES + ("renewal_fix",)
KEEP_HOW = ("scan", "file", "pick")
VPAPER = (("rc", "RC", r"\b(rc|registration)\b", 180), ("ins", "Insurance", r"\binsurance\b", 12),
          ("puc", "PUC certificate", r"\b(puc|pollution)\b", 12))          # as rm.PAPER_KINDS; RC repeats in 15 years, the rest yearly
VREMIND = (("", "by rule (PUC 7 · insurance 30 · RC 45 days)"), ("7", "7 days"), ("15", "15 days"), ("30", "30 days"), ("45", "45 days"))


def fix_expiry(db, item_id, valid_till, who=""):
    """The row's date corrected to the paper's. None when nothing changes. No commit."""
    r = db.execute("SELECT * FROM renewal_item WHERE id=? AND closed=0", (item_id,)).fetchone()
    if r is None:
        raise ValueError("this row is no longer open")
    v = str(valid_till or "").strip()
    if not v or v == r["expires_on"]:
        return None
    if not iso_ok(v):
        raise ValueError("Valid till is not a date")
    cur = db.execute("UPDATE renewal_item SET expires_on=? WHERE id=? AND closed=0", (v, item_id))
    if cur.rowcount != 1:
        raise ValueError("this row is no longer open")
    db.execute("DELETE FROM renewal_nag WHERE item_id=?", (item_id,))
    cur = db.execute("INSERT INTO renewal_fix(item_id, old_expiry, new_expiry, by_whom, at) VALUES(?,?,?,?,?)",
                     (item_id, r["expires_on"], v, who or "", now_s()))
    return cur.lastrowid


def keep_paper(db, item_id, valid_till, how, file="", bill=None, who=""):
    """Add the paper: the date corrected if the paper says another; the paper kept (scan: kept by the scanner after). No commit."""
    if how not in KEEP_HOW:
        raise ValueError("choose how the paper comes")
    if how == "file" and not file:
        raise ValueError("choose a file or a photo")
    if how == "pick" and bill is None:
        raise ValueError("type or pick the scanned paper's number, e.g. B-0412")
    fid = fix_expiry(db, item_id, valid_till, who=who)
    pid = add_paper(db, item_id, file=file, bill=bill, who=who) if how != "scan" else None
    return fid, pid


def _vehicle(db, vkey):
    try:
        return db.execute("SELECT * FROM rm_vehicle WHERE vkey=? AND active=1", (str(vkey or ""),)).fetchone()
    except sqlite3.Error:
        return None


def vehicle_rows(db, v, kind):
    """The open rows of the list that name this vehicle's paper of this kind -- as the vehicle page reads them."""
    rx = dict((k, x) for k, _w, x, _e in VPAPER)[kind]
    out = []
    for r in db.execute("SELECT * FROM renewal_item WHERE closed=0 ORDER BY expires_on, id"):
        if re.search(v["words"] or r"(?!)", (r["what"] or "") + " " + (r["note"] or ""), re.I) and re.search(rx, r["what"] or "", re.I):
            out.append(r)
    return out


def add_vehicle_row(db, vkey, kind, valid_till, remind_days=None, who=""):
    """Add it here: the vehicle's paper put on the list (group Vehicle). Refused when the list already names it. No commit."""
    v = _vehicle(db, vkey)
    if v is None:
        raise ValueError("no such vehicle")
    if kind not in dict((k, w) for k, w, _x, _e in VPAPER):
        raise ValueError("no such paper")
    if vehicle_rows(db, v, kind):
        raise ValueError("the Renewals list already has this paper -- use Add the paper on its row")
    if not iso_ok(str(valid_till or "")):
        raise ValueError("type the Valid till date from the paper")
    word, every = [(w, e) for k, w, _x, e in VPAPER if k == kind][0]
    rd = remind_days if str(remind_days or "") in [k for k, _w in VREMIND if k] else None
    nid = add_item(db, "%s %s" % (v["name"], word), "Vehicle", valid_till, rd, every, who=who)
    if not vehicle_rows(db, v, kind):                                # the row must read as this vehicle's paper on its page
        raise ValueError("the new row would not show on the vehicle's page")
    return nid


def _safe_back(b, dflt):
    b = str(b or "")
    if b.startswith("/") and not b.startswith("//") and "\\" not in b and len(b) < 300 and not re.search(r"[\s<>\"']", b):
        return b
    return dflt


def _list_back():
    return AR.url_for("renewals") + "#s890list"


CSS1142 = """<style>
.s1142x>td{background:#f3f6fa;border-top:0}
.s1142f{display:flex;flex-direction:column;gap:8px;padding:6px 4px;font-size:14px}
.s1142f .s1142d{display:flex;flex-direction:column;gap:3px;max-width:320px;font-size:13px}
.s1142f input[type=date],.s1142f input[name=pick],.s1142f select{min-height:38px;font:inherit;padding:4px 8px;border:1px solid #9bb3c9;border-radius:6px}
.s1142bs{display:flex;gap:8px;flex-wrap:wrap;align-items:center}.s1142bs .btn{min-height:38px;cursor:pointer}
.s1142bs label.btn input{display:none}.s1142hot{background:#0B5F5F!important;color:#fff!important;border-color:#0B5F5F!important}
.s1142g{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px 16px;max-width:640px}
.s1142g label{display:flex;flex-direction:column;gap:3px;font-size:13px}.s1142g input[readonly]{background:#f2f2ee;min-height:38px;padding:4px 8px;border:1px solid #DEDED8;border-radius:6px}
.s1142on{outline:2px solid #0B5F5F}
</style><script>
function s1142t(i){var e=document.getElementById('s1142x'+i);if(!e){return;}e.hidden=!e.hidden;}
function s1142go(el,h){var f=el.form;if(!f){return;}f.querySelector('input[name=how]').value=h;if(f.reportValidity&&!f.reportValidity()){return;}f.submit();}
function s1142pk(el){var d=el.form.querySelector('.s1142pk');d.hidden=false;var i=d.querySelector('input');if(i){i.focus();}}
function s1142h(el,h){var f=el.form;f.querySelector('input[name=how]').value=h;var b=f.querySelectorAll('.s1142bs .btn');for(var k=0;k<b.length;k++){b[k].classList.remove('s1142on');}var l=el.closest('.btn');if(l){l.classList.add('s1142on');}var p=f.querySelector('.s1142pk');if(p){p.hidden=(h!=='pick');}}
</script>"""


def _keep_form(r, back):
    """The Add the paper panel of one open row: Valid till (filled from the row) + Scan it now / a file / a scanned paper."""
    return ('<form method=post enctype="multipart/form-data" action="%s" class=s1142f>'
            '<input type=hidden name=how value=""><input type=hidden name=back value="%s">'
            '<b style="font-size:15px">The current paper — kept with %s</b>'
            '<div class=muted>The row stays open. Nothing is renewed or closed.</div>'
            '<label class=s1142d>Valid till (as on the paper) <input type=date name=valid_till value="%s" required>'
            '<span class=muted>Filled from the row. Change it only if the paper says another date.</span></label>'
            '<div class=s1142bs><button type=button class="btn s1142hot" onclick="s1142go(this,\'scan\')">Scan it now</button>'
            '<label class=btn>Choose a file / photo<input type=file name=file accept="application/pdf,image/*" onchange="s1142go(this,\'file\')"></label>'
            '<button type=button class=btn onclick="s1142pk(this)">Already scanned — pick it</button></div>'
            '<div class="s1142bs s1142pk" hidden><input name=pick list=s1130bills placeholder="B-0412" style="width:18em">'
            '<button type=button class="btn small" onclick="s1142go(this,\'pick\')">Keep it</button></div>'
            '<div class=muted>Once kept, the paper opens from this row. A newer paper is shown in its place; the older stays on record.</div></form>'
            % (esc(AR.url_for("s1142_keep", item_id=r["id"])), esc(back), esc(r["what"]), esc(r["expires_on"])))


def _vrow_form(v, kind, word, back):
    """Add it here: the vehicle's paper put on the list from its own page."""
    return ('<form method=post enctype="multipart/form-data" action="%s" class=s1142f>'
            '<input type=hidden name=how value="later"><input type=hidden name=back value="%s"><input type=hidden name=kind value="%s">'
            '<b style="font-size:15px">Put the %s’s %s on the Renewals list</b><div class=s1142g>'
            '<label>Vehicle<input value="%s" readonly></label><label>Paper<input value="%s" readonly></label>'
            '<label>Valid till (from the paper)<input type=date name=valid_till required></label>'
            '<label>Remind me before<select name=remind_days>%s</select></label></div>'
            '<div>The paper</div><div class=s1142bs>'
            '<label class=btn><input type=radio name=paperhow value=scan onchange="s1142h(this,\'scan\')">Scan it now</label>'
            '<label class=btn>Choose a file / photo<input type=file name=file accept="application/pdf,image/*" onchange="s1142h(this,\'file\')"></label>'
            '<label class=btn><input type=radio name=paperhow value=pick onchange="s1142h(this,\'pick\')">Already scanned — pick it</label>'
            '<label class="btn s1142on"><input type=radio name=paperhow value=later checked onchange="s1142h(this,\'later\')">Paper later</label></div>'
            '<div class="s1142bs s1142pk" hidden><input name=pick list=s1130bills placeholder="B-0412" style="width:18em"></div>'
            '<div class=s1142bs><button type=submit class="btn s1142hot" style="font-weight:600">Save</button>'
            '<span class=muted>The row appears on the Renewals list (Vehicle) and here, and the 08:42 mail counts it from now.</span></div></form>'
            % (esc(AR.url_for("s1142_vrow", vkey=v["vkey"])), esc(back), esc(kind), esc(v["name"]), esc(word), esc(v["name"]), esc(word),
               "".join('<option value="%s">%s</option>' % (k, w) for k, w in VREMIND)))


_s1142_row_was = _s1130_row
_s1142_come_was = _s1130_come


def _s1130_row(db, r, d, base, role):                                  # noqa: F811 -- S1142: Add the paper beside Done ✓
    row = _s1142_row_was(db, r, d, base, role)
    try:
        if not may_edit(role, r["grp"]):
            return row
        mark = '<button type=button class="btn small s1130b'
        if row.count(mark) != 1:
            return row
        btn = '<button type=button class="btn small s1142b" onclick="s1142t(\'%d\')">Add the paper</button> ' % r["id"]
        row = row.replace(mark, btn + mark, 1)
        row += '<tr class=s1142x id="s1142x%d" hidden><td colspan=6>%s</td></tr>' % (r["id"], _keep_form(r, _list_back()))
    except Exception as ex:                                          # noqa: BLE001
        print("renewals_one S1142 row: %s" % ex, file=sys.stderr)
    return row


def _s1130_come(db, role, base):                                       # noqa: F811 -- S1142: its style and script, once
    return _s1142_come_was(db, role, base) + CSS1142


def _vback(v):
    try:
        return AR.url_for("s1120_vehicle", vkey=v["vkey"])
    except Exception:                                                # noqa: BLE001
        return _list_back()


def _pid(p):
    return p.get("row")["id"] if p.get("row") is not None else None


def vcell(p, v):
    """The vehicle page's last cell: Add the paper + Done ✓ (as S1131 drew it) on a row; Add it here when the list has none."""
    if not may_edit(_role(), "Vehicle"):
        return ""
    if p.get("row") is not None:
        return ('<button type=button class=btn onclick="s1142t(\'%d\')" style="margin:0 8px 4px 0">Add the paper</button>'
                '<a href="%s#s1130x%d" style="font-weight:600">Done ✓</a>' % (_pid(p), esc(AR.url_for("renewals", all=1)), _pid(p)))
    return ('<button type=button class=btn onclick="s1142t(\'n%s\')" style="margin:0 8px 4px 0">Add it here</button>'
            '<a href="%s" class=sub>Renewals ›</a>' % (esc(p.get("key")), esc(AR.url_for("renewals"))))


def vrow(p, v):
    """The folded row under a vehicle paper: the keep panel, or the Add it here form."""
    if not may_edit(_role(), "Vehicle"):
        return ""
    word = dict((k, w) for k, w, _x, _e in VPAPER).get(p.get("key"))
    if word is None:
        return ""
    if p.get("row") is not None:
        inner, rid = _keep_form(p["row"], _vback(v)), str(_pid(p))
    else:
        inner, rid = _vrow_form(v, p["key"], word, _vback(v)), "n" + p["key"]
    return '<tr class=s1142x id="s1142x%s" hidden><td colspan=4>%s</td></tr>' % (esc(rid), inner)


def vfoot():
    """Once under the vehicle page's papers: the style, the script and the pick list of scanned papers."""
    if not may_edit(_role(), "Vehicle"):
        return ""
    return CSS1142 + _picklist(AR.get_db())


def _keep_scan_page(item_id, back):
    db = AR.get_db()
    r = db.execute("SELECT * FROM renewal_item WHERE id=?", (item_id,)).fetchone()
    cfg = {"title": "Renewal paper — %s" % r["what"], "uploadUrl": AR.url_for("s1130_paper_add", item_id=item_id), "fileField": "file",
           "uploadFields": {}, "nameBase": "Renewal_%d" % item_id, "backUrl": back, "allowIdCard": False, "allowBatch": False}
    widget_url = AR.url_for("scanner_widget_js") + "?v=" + str(AR._widget_version())
    return AR.page(AR.SCAN_TPL, config=cfg, widget_url=widget_url)


def post_keep(item_id):
    from flask import abort, redirect, request
    db = AR.get_db()
    r = db.execute("SELECT grp FROM renewal_item WHERE id=? AND closed=0", (item_id,)).fetchone()
    if r is None:
        abort(404)
    if not may_edit(_role(), r["grp"]):
        abort(403)
    f = request.form
    back = _safe_back(f.get("back"), _list_back())
    how = f.get("how") or ""
    name = ""
    try:
        bill = find_paper(db, f.get("pick")) if how == "pick" else None
        name = _save_file(request.files.get("file")) if how == "file" else ""
        try:
            keep_paper(db, item_id, f.get("valid_till"), how, file=name, bill=bill, who=_who())
            db.commit()
        except Exception:
            db.rollback()
            _drop(name)
            raise
    except ValueError as ex:
        return "Not saved: %s" % esc(ex), 400
    _state_quiet(db)
    if how == "scan":
        return redirect(AR.url_for("s1142_scan", item_id=item_id, back=back))
    return redirect(back)


def get_keep_scan(item_id):
    from flask import abort, request
    db = AR.get_db()
    r = db.execute("SELECT grp FROM renewal_item WHERE id=?", (item_id,)).fetchone()
    if r is None:
        abort(404)
    if not may_edit(_role(), r["grp"]):
        abort(403)
    return _keep_scan_page(item_id, _safe_back(request.args.get("back"), _list_back()))


def post_vrow(vkey):
    from flask import abort, redirect, request
    db = AR.get_db()
    if not may_edit(_role(), "Vehicle"):
        abort(403)
    f = request.form
    v = _vehicle(db, vkey)
    if v is None:
        abort(404)
    back = _safe_back(f.get("back"), _vback(v))
    how = f.get("how") if f.get("how") in KEEP_HOW else "later"
    name = ""
    try:
        bill = find_paper(db, f.get("pick")) if how == "pick" else None
        name = _save_file(request.files.get("file")) if how == "file" else ""
        if how == "file" and not name:
            raise ValueError("choose a file or a photo, or choose Paper later")
        try:
            nid = add_vehicle_row(db, vkey, f.get("kind"), f.get("valid_till"), f.get("remind_days"), who=_who())
            add_paper(db, nid, file=name, bill=bill, who=_who())
            db.commit()
        except Exception:
            db.rollback()
            _drop(name)
            raise
    except ValueError as ex:
        return "Not saved: %s" % esc(ex), 400
    _state_quiet(db)
    if how == "scan":
        return redirect(AR.url_for("s1142_scan", item_id=nid, back=back))
    return redirect(back)


def _s1142_mount(app, lr):
    app.add_url_rule("/renewals/one/keep/<int:item_id>", "s1142_keep", lr(post_keep), methods=["POST"])
    app.add_url_rule("/renewals/one/keep/<int:item_id>/scan", "s1142_scan", lr(get_keep_scan))
    app.add_url_rule("/renewals/one/vrow/<vkey>", "s1142_vrow", lr(post_vrow), methods=["POST"])
    app.jinja_env.globals.update(s1142_vcell=_wrap(vcell), s1142_vrow=_wrap(vrow), s1142_vfoot=_wrap(vfoot))
