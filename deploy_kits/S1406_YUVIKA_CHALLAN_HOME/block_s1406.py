# ============================================================================================== S1406_YUVIKA_CHALLAN_HOME
# S1406 (Scan App S713, 16-Dec-2026). The owner's report 12:27 IST: "Yuvika's latest handwritten challan is in the pharmacy lane, and it
# did not land in the procedures page". Cause: Yuvika supplies two places -- the pharmacy on printed, numbered bills, the procedure room
# on handwritten slips with no number (his words, 11-Dec) -- and the Procedure room reads the clinic lane only, so a slip scanned with
# Pharmacy chosen was seen by nobody here (B-0402 on 04-12 the same, moved by hand). One block, appended; nothing above it is edited.
#  1 s1406_home: a live Yuvika paper on the pharmacy lane, read, with NO bill number, that is a challan / estimate (or a paper read as
#    handwritten), goes to the clinic lane, Procedure room, filed as her earlier slips are (an estimate, accepted: no bill follows it).
#    It then waits on "Yuvika challan to check" and on his console. Never: a numbered (printed) bill, a month summary, a credit note, a
#    stock voucher, a paper whose every line is an orthotic, one Sanjeevni has linked to a Marg bill, one a PERSON placed or moved.
#  2 When: after every reading of a scan, and when the Procedure room page, its console door or a check page is opened.
#  3 The check page: "Not the procedure room's -- send it to Pharmacy" (its way back; it is then left there for good), and the words the
#    reader saw on a line that matched no item.
#  4 His Switches card: procroom.challan_home (absent = ON).
K_S1406 = "S1406"
SWITCH_S1406 = "procroom.challan_home"                                # absent = ON
SINCE_S1406 = "2026-12-01"                                            # scanned on or after: the older papers are settled
WHO_S1406 = "system — Yuvika's handwritten challan (S1406)"
_S1406_PERSON = ("relane", "desk_saved", "doc_kind", "kind", "subgroup")


def s1406_on(db):
    return str(_setting(db, SWITCH_S1406, "on") or "on").strip().lower() in ("on", "1", "yes", "true")


def _s1406_person(db, bid):
    """A person (not the system, the server or a kit) has placed this paper."""
    for (w,) in db.execute("SELECT who FROM bill_audit WHERE bill_id=? AND action IN (%s)" % ",".join("?" * len(_S1406_PERSON)), (bid,) + _S1406_PERSON):
        w = (w or "").strip().lower()
        if w and not w.startswith(("server", "system")) and not re.match(r"s\d", w):
            return True
    return False


def _s1406_handwritten(db, bid):
    try:
        r = db.execute("SELECT data FROM claude_reading WHERE bill_id=? AND ok=1", (bid,)).fetchone()
        return (json.loads(r[0] or "{}") or {}).get("handwritten") is True if r else False
    except (sqlite3.Error, TypeError, ValueError, AttributeError):
        return False


def _s1406_is_slip(db, b):
    """Her handwritten slip for the procedure room, by what is on the paper."""
    k, dk = (b["kind"] or ""), (b["doc_kind"] or "")
    if k not in ("Pharmacy", "Challan", "Estimate") or dk not in ("", "bill", "challan", "estimate"):
        return False
    if (b["bill_no"] or "").strip() or (b["challan_state"] or "") not in ("", "awaiting"):
        return False
    hand = _s1406_handwritten(db, b["id"])
    if dk in ("challan", "estimate"):
        if b["total_amount"] and not hand:
            return False                                             # rates and a total, not handwritten: a printed paper
    elif not hand:
        return False
    names = [r[0] for r in db.execute("SELECT item_name FROM bill_items WHERE bill_id=?", (b["id"],)) if (r[0] or "").strip()]
    return not (names and all(is_orthotic(n) for n in names))        # braces only: the pharmacy's


def s1406_home(db, only=None):
    """Send her waiting handwritten slips home. Commits. -> the ids moved."""
    out = []
    if not s1406_on(db):
        return out
    rows = db.execute("SELECT * FROM bills WHERE lane='pharmacy' AND status='captured' AND dup_of IS NULL AND page_of IS NULL AND challan_of IS NULL "
                      "AND lower(COALESCE(vendor,'')) LIKE '%yuvika%' AND COALESCE(bill_no,'')='' AND COALESCE(ocr_status,'')<>'reading' "
                      "AND substr(COALESCE(created_at,''),1,10)>=?" + (" AND id=?" if only is not None else "") + " ORDER BY id",
                      (SINCE_S1406,) + ((only,) if only is not None else ())).fetchall()
    rows = [b for b in rows if _s1406_is_slip(db, b) and not _s1406_person(db, b["id"])]
    if not rows:
        return out
    linked = set()
    try:
        linked = AR._s1106_linked() or set()
    except Exception:                                                # noqa: BLE001
        pass
    cp = sys.modules.get("clinic_papers")
    n = db.execute("SELECT COUNT(*) FROM bills WHERE COALESCE(lane,'clinic')='clinic' AND subgroup='procedure' AND status<>'rejected' "
                   "AND dup_of IS NULL AND lower(COALESCE(vendor,'')) LIKE '%yuvika%'").fetchone()[0]
    for b in rows:
        if b["id"] in linked:
            continue
        kind, status = AR._lane_kind_status("clinic")
        cur = db.execute("UPDATE bills SET lane='clinic', kind=?, status=?, subgroup='procedure', doc_kind='estimate', challan_state=NULL "
                         "WHERE id=? AND lane='pharmacy' AND status='captured' AND COALESCE(bill_no,'')=''", (kind, status, b["id"]))
        if cur.rowcount != 1:
            continue
        db.execute("INSERT INTO bill_audit(bill_id, at, who, action, detail) VALUES(?,?,?,?,?)",
                   (b["id"], _now(), WHO_S1406, "auto_lane", json.dumps(
                       {"from": "pharmacy", "to": "clinic", "group": "procedure", "evidence": n, "kind_from": b["kind"], "doc_kind_from": b["doc_kind"],
                        "challan_state_from": b["challan_state"], "via": "S1406: Yuvika, no bill number, a handwritten slip"}, ensure_ascii=False)))
        if cp is not None and hasattr(cp, "_accept"):
            cp._accept(db, b["id"], WHO_S1406)                       # as her earlier slips: no bill follows it, it never sits on Bills awaited
        out.append(b["id"])
    db.commit()
    return out


def _s1406_try(db, only=None):
    try:
        return s1406_home(db, only)
    except Exception as ex:                                          # noqa: BLE001 -- the page or the reading goes on as before
        print("procroom S1406 home: %s" % ex, file=sys.stderr)
        try:
            db.rollback()
        except Exception:                                            # noqa: BLE001
            pass
        return []


_s1406_waiting_was = waiting_papers


def waiting_papers(db):                                              # noqa: F811 -- S1406: her slips come home first
    _s1406_try(db)
    return _s1406_waiting_was(db)


def s1406_can_back(bid):
    """The check page: this paper came by itself, no person has placed it since, and no line of it is saved."""
    try:
        db = AR.get_db()
        b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
        return bool(b is not None and (b["lane"] or "") == "clinic" and not saved_lines(db, b) and not _s1406_person(db, bid) and
                    db.execute("SELECT 1 FROM bill_audit WHERE bill_id=? AND action='auto_lane' AND who=?", (bid, WHO_S1406)).fetchone())
    except Exception:                                                # noqa: BLE001
        return False


def s1406_back_post():
    db = _s1362_gate()
    v = request.form.get("bid") or ""
    bid = int(v) if str(v).isdigit() else 0
    if not s1406_can_back(bid):
        flash("This paper stays here: its lines are saved, or someone has placed it.")
        return redirect(url_for("s1362_stock"))
    b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    db.execute("UPDATE bills SET lane='pharmacy', kind='Challan', status='captured', subgroup=NULL, doc_kind='challan', challan_state='awaiting', "
               "approved_by=NULL, approved_at=NULL WHERE id=?", (bid,))
    AR._audit_bill(db, bid, "relane", {"from": "clinic", "to": "pharmacy", "status_from": b["status"], "status": "captured",
                                       "via": "Procedure room: not ours (S1406)"})
    db.commit()
    flash("%s is sent to Pharmacy. It will not come back here by itself." % _stamp(b))
    return redirect(url_for("s1362_stock"))


_S1406_A = """<a class=lk href="{{paper}}">The paper on the desk ›</a></div>"""
_S1406_B = """<input name="r{{loop.index}}_name" value="{{l.name if l.item in ('ask', 'new') else ''}}" """
if S1362_CHECK_TPL.count(_S1406_A) == 1 and S1362_CHECK_TPL.count(_S1406_B) == 1:
    S1362_CHECK_TPL = S1362_CHECK_TPL.replace(_S1406_A, """<a class=lk href="{{paper}}">The paper on the desk ›</a>
{% if s1406_can_back is defined and s1406_can_back(b.id) %}<button class=b2 id=s1406back formaction="{{url_for('s1406_back')}}" formnovalidate>Not the procedure room's — send it to Pharmacy</button>{% endif %}</div>""")
    S1362_CHECK_TPL = S1362_CHECK_TPL.replace(_S1406_B, """{% if l.name and not l.item and not l.blank %}<div class=s data-read=1 style="margin-top:3px">read as “{{l.name}}” — choose the item</div>{% endif %}
""" + _S1406_B)

_s1406_init_was = init


def init(ar):                                                        # noqa: F811 -- S1406: after every reading; the way back; the switch
    v = _s1406_init_was(ar)
    try:
        if not getattr(ar, "_s1406_bg", False) and callable(getattr(ar, "_bg_extract", None)):
            was = ar._bg_extract

            def _bg_extract(bid, path, _reading=None):               # S1406: the reading as before, then her slip goes home
                res = was(bid, path, _reading=_reading)
                try:
                    d = sqlite3.connect(ar.DB_PATH, timeout=30)
                    d.row_factory = sqlite3.Row
                    try:
                        _s1406_try(d, bid)
                    finally:
                        d.close()
                except Exception as ex:                              # noqa: BLE001 -- never raises into a reading
                    print("procroom S1406 after the reading: %s" % ex, file=sys.stderr)
                return res
            ar._bg_extract, ar._s1406_bg = _bg_extract, True
        ar.app.jinja_env.globals["s1406_can_back"] = s1406_can_back
        ar.app.add_url_rule("/procroom/check/back", "s1406_back", ar.checker_required(s1406_back_post), methods=["POST"])
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register(SWITCH_S1406, "Yuvika's handwritten challans go to the Procedure room", "Stock & procedure room",
                        "Scanned under Pharmacy by mistake, they still come to your Procedure room page to be checked. Printed, numbered bills stay with Pharmacy.", "on")
    except Exception as ex:                                          # noqa: BLE001
        print("procroom S1406: not mounted -- %s" % ex, file=sys.stderr)
    return v
