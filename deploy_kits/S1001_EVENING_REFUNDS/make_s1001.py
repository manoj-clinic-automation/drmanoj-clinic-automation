"""make_s1001 -- kit S1001_EVENING_REFUNDS (the parent, S562, 29-Nov-2026; D1109 screen 3 of the six, FINAL).
Remakes /root/finance/evening_check.py from its live bytes (FROM 530a23b4, S999's TO): every anchor must be found exactly once,
or nothing is written. Usage: make_s1001.py <FROM file> <TO file>"""
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, "rb").read()
if not hashlib.md5(raw).hexdigest().startswith("530a23b4"):
    sys.exit("!! FROM is not 530a23b4 -- nothing written")
t = raw.decode("utf-8")
R = []

R.append(('VERSION = "S972 1"', 'VERSION = "S1001 1"'))

R.append(("EVCHK_SHAPES=0 turns the four shapes off (the S960 check as it was). The table gains one additive column, shapes (keys, no names).\n",
"EVCHK_SHAPES=0 turns the four shapes off (the S960 check as it was). The table gains one additive column, shapes (keys, no names).\n"
"S1001_EVENING_REFUNDS (session S562, 29-Nov-2026; D1109 screen 3 of the six, his \"ok\" 13:42 28-Nov, FINAL): the evening also\n"
"names the day's refunds -- the register's own list (clinic_register.desk_refunds: every whole refund and every part given back\n"
"in cash, written at the desk today), each with the slip, how much, Cash / UPI, who wrote it, when, and how it was approved. A\n"
"whole refund of TODAY's slip that the export still bills is the evening's one job for reception (\"Docterz mein bill radd\n"
"karein, phir export dobara\"): it makes the push \"<day>: N kaam baaki -- N refund ka radd Docterz mein\", and the desk box shows\n"
"\"Aaj wapas diye\" with one tap, \"Docterz mein radd kar diya\" (recorded against that export; the next export judges afresh).\n"
"The all-clear push also states the refunds (\"sab theek -- aaj N refund Rs X\"), and a refund written after an all-clear is told\n"
"once at the next export. A part refund (Docterz keeps the bill) and a refund of an earlier day's slip ask nothing of Docterz\n"
"tonight; a patient with a radd today raises no money line of his own (one fault, one line). EVCHK_REFUNDS=0 turns it off (the S999 evening as it was). One additive column (evening_check_push.refunds: adj_id:what,\n"
"no names) and one table of its own (evening_refund_ack), both created on first write.\n"))

R.append(('CREATE INDEX IF NOT EXISTS ix_evening_check_push_day ON evening_check_push(day);\n"""',
'CREATE INDEX IF NOT EXISTS ix_evening_check_push_day ON evening_check_push(day);\n'
'CREATE TABLE IF NOT EXISTS evening_refund_ack (\n'
'  adj_id     INTEGER NOT NULL,\n'
'  export_id  INTEGER NOT NULL,\n'
'  who        TEXT NOT NULL,\n'
'  at         TEXT NOT NULL,\n'
'  PRIMARY KEY (adj_id, export_id)\n'
');\n"""'))

R.append(("""            con.execute("ALTER TABLE evening_check_push ADD COLUMN shapes TEXT NOT NULL DEFAULT ''")
""", """            con.execute("ALTER TABLE evening_check_push ADD COLUMN shapes TEXT NOT NULL DEFAULT ''")
        if "refunds" not in cols:                         # S1001: what each push told of the day's refunds (adj_id:what, no names)
            con.execute("ALTER TABLE evening_check_push ADD COLUMN refunds TEXT NOT NULL DEFAULT ''")
"""))

R.append(("""    return cfg("EVCHK_SHAPES", "1").lower() not in ("0", "off", "no", "false")
""", """    return cfg("EVCHK_SHAPES", "1").lower() not in ("0", "off", "no", "false")


def refunds_on():
    \"\"\"S1001: the day's refunds named on the push and the desk box (EVCHK_REFUNDS=0 -> the S999 evening as it was).\"\"\"
    return cfg("EVCHK_REFUNDS", "1").lower() not in ("0", "off", "no", "false")
"""))

R.append(("""road="direct" if str(e.get("drive_id") or "").startswith("reception:") else "drive", err="", rows=[], shapes=[])""",
          """road="direct" if str(e.get("drive_id") or "").startswith("reception:") else "drive", err="", rows=[], shapes=[], refunds=[])"""))

R.append(("""        out["rows"], out["shapes"] = merge_lines(out["rows"], out["shapes"])
    return out
""", """        out["rows"], out["shapes"] = merge_lines(out["rows"], out["shapes"])
    try:                                                  # S1001: the day's refunds, read beside the same export
        out["refunds"] = day_refunds(con, day, carried, read_amounts(raw, day), e["id"], consult_rows(raw, day))
    except Exception as ex:                               # noqa: BLE001 -- the evening stands without it
        sys.stderr.write("evening_check S1001: the refunds were not read (%s)\\n" % type(ex).__name__)
        out["refunds"] = []
    return out
"""))

NEW_FUNCS = '''

# ---------------------------------------------------------------------------------------------------------------- S1001: refunds
REFUND_WORD = {"cash": "Cash", "upi": "UPI", "card": "Card"}


def _cr():
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import clinic_register as cr                          # noqa: PLC0415 -- the register's own list, read the register's way
    return cr


def consult_rows(raw, day):
    """S1001: {clinic_id: the export's rows of `day` with consultation money left (amount - discount > 0)} -- the rows
    read_export counts (a UID-shaped row of the day). {} if not readable."""
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = raw.decode("cp1252")
        except UnicodeDecodeError:
            return {}
    try:
        rows = list(csv.reader(io.StringIO(text)))
    except csv.Error:
        return {}
    if not rows:
        return {}
    idx = {h.strip(): i for i, h in enumerate(rows[0])}
    if "Consultation Date" not in idx or "Clinic Specific Id" not in idx:
        return {}

    def get(r, k):
        i = idx.get(k)
        return r[i] if i is not None and len(r) > i else ""

    out = {}
    for r in rows[1:]:
        d = _parse_date(get(r, "Consultation Date"))
        if d is None or d.isoformat() != day:
            continue
        c = _cid(get(r, "Clinic Specific Id"))
        if not c or not UID_OK.fullmatch(str(get(r, "Patient UID") or "").strip()):
            continue
        if _num(get(r, "Consultation Amount")) - _num(get(r, "Consultation Discount")) > 0:
            out[c] = out.get(c, 0) + 1
    return out


def day_refunds(con, day, carried=None, amounts=None, export_id=None, crows=None):
    """S1001 (D1109 screen 3): the money given back at the desk on `day` -- clinic_register.desk_refunds (every whole refund and
    every part given back in cash, written that day), each with who wrote it, when, how it was approved, and what Docterz shows:
    docterz = 'todo' (a whole refund of today's slip the export still bills -- reception's one evening job), 'ok' (the export no
    longer bills it), 'old' (a slip of an earlier day: nothing in tonight's export), 'part' (part given back: nothing to change
    in Docterz), 'noid' (a name-only slip: found by name in Docterz), '' (no export read). [] when it cannot be read. Read only."""
    if not refunds_on() or not _has(con, "slip_adjust") or not _has(con, "slip"):
        return []
    try:
        base = _cr().desk_refunds(con, day)
    except Exception as ex:                               # noqa: BLE001
        sys.stderr.write("evening_check S1001: the register's refunds were not read (%s)\\n" % type(ex).__name__)
        return []
    acks = {}
    if export_id is not None and _has(con, "evening_refund_ack"):
        try:
            acks = {int(r[0]): (r[1], r[2]) for r in con.execute("SELECT adj_id, who, at FROM evening_refund_ack WHERE export_id=?",
                                                                  (int(export_id),))}
        except sqlite3.Error:
            acks = {}
    out, judge = [], []
    for r in base:
        try:
            a = con.execute("SELECT a.*, s.day AS sday, s.clinic_id AS scid FROM slip_adjust a JOIN slip s ON s.id=a.slip_id WHERE a.id=?",
                            (int(r["id"]),)).fetchone()
        except sqlite3.Error:
            a = None
        if a is None:
            continue
        a = dict(a)
        cid = str(a.get("scid") or a.get("clinic_id") or "").strip()
        if not re.fullmatch(r"\\d{1,12}", cid):
            cid = ""
        made = str(a.get("made_by") or "")
        tender = "cash" if not r.get("whole") else (a.get("refund_t") or "").strip().lower()
        ln = dict(adj_id=int(r["id"]), slip_id=int(r["slip_id"]), slip_no=r.get("slip_no"), series=r.get("series") or "",
                  sday=str(a.get("sday") or ""), cid=cid, name=(r.get("name") or "").strip(), amount_p=int(r.get("amount_p") or 0),
                  whole=bool(r.get("whole")), tender=tender, made_by=made, made_hm=str(a.get("made_at") or "")[11:16],
                  state=str(a.get("state") or ""), checker=str(a.get("checked_by") or ""),
                  own=(a.get("state") == "approved" and (a.get("checked_by") or "").lower() == made.lower()),
                  docterz="", ack=None, key="ev:radd:%d" % int(r["id"]), export_id=export_id)
        if not ln["whole"]:
            ln["docterz"] = "part"
        elif ln["sday"] != day:
            ln["docterz"] = "old"
        elif not cid:
            ln["docterz"] = "noid"
        elif carried is not None and amounts is not None:
            judge.append(ln)
        if not ln["name"] and cid:
            ln["name"] = _name_of(con, cid)
        out.append(ln)
    if judge:
        _judge(con, day, judge, carried, amounts, crows or {})
    for ln in out:
        if ln["docterz"] == "todo" and ln["adj_id"] in acks:
            ln["ack"] = acks[ln["adj_id"]]
    return out


def _xp_expect(con, slip_ids):
    """S1001: what Docterz should bill for these X-ray / procedure slips -- shape_lines' rule: rate - chhoot (the newest entry not
    replaced; a rejected one puts the full rate back), plus what went back in cash (Docterz keeps the full bill for it)."""
    tot = 0
    for sid in slip_ids:
        for it in con.execute("SELECT id, price_p, discount_p FROM slip_item WHERE slip_id=? AND kind IN ('xray','proc')", (sid,)).fetchall():
            a = con.execute("SELECT * FROM slip_adjust WHERE item_id=? AND state<>'replaced' ORDER BY id DESC LIMIT 1", (it[0],)).fetchone()
            a = dict(a) if a is not None else None
            disc = 0 if (a and a.get("state") == "rejected") else int(it[2] or 0)
            rf = (min(disc, int(a.get("amount_p") or 0)) if (a and a.get("kind") == "discount" and a.get("state") in ("pending", "approved")
                  and (a.get("refund_t") or "").strip().lower() == "cash") else 0)
            tot += max(0, int(it[1] or 0) - disc + rf)
    return tot


def _judge(con, day, lines, carried, amounts, crows):
    """S1001: today's whole refunds, judged patient by patient and head by head against the export. The bill Docterz still
    carries beyond what the patient's other live slips of today account for is shared out over the refunds in the order they
    were written: each one it covers is 'todo', the rest 'ok'. OPD by the count of consultation rows with money (each other live
    OPD slip accounts for one); X-ray and procedure as ONE head (an X-ray billed as a procedure is still billed)."""
    try:
        radd = {r[0] for r in con.execute("SELECT a.slip_id FROM slip_adjust a JOIN slip s ON s.id=a.slip_id WHERE s.day=? "
                                          "AND a.kind='cancel' AND a.state IN ('pending','approved')", (day,))}
    except sqlite3.Error:
        radd = set()
    groups = {}
    for ln in lines:
        groups.setdefault((ln["cid"], "opd" if ln["series"] == "opd" else "xp"), []).append(ln)
    for (c, g), lns in groups.items():
        lns.sort(key=lambda x: x["adj_id"])
        if c not in carried:
            for x in lns:
                x["docterz"] = "ok"
            continue
        others = [r for r in con.execute("SELECT id, series FROM slip WHERE state='ok' AND day=? AND clinic_id=?", (day, c)).fetchall()
                  if r[0] not in radd]
        if g == "opd":
            left = int(crows.get(c, 0)) - sum(1 for r in others if r[1] == "opd")
            for x in lns:
                x["docterz"] = "todo" if left > 0 else "ok"
                left -= 1
            continue
        money = amounts.get(c, {})
        left = (money.get("xray", [0, 0, 0])[0] + money.get("proc", [0, 0, 0])[0]
                - _xp_expect(con, [r[0] for r in others if r[1] != "opd"]))
        for x in lns:
            x["docterz"] = "todo" if left > 0 else "ok"
            left -= max(1, _xp_expect(con, [x["slip_id"]]) or x["amount_p"])


def _refund_sum(rfs):
    """S1001: the all-clear push's few words on the day's refunds -- '' when there were none."""
    if not rfs:
        return ""
    tail = " (Docterz mein radd)" if all(x["docterz"] == "ok" for x in rfs) else ""
    return " · aaj %d refund %s%s" % (len(rfs), _rs(sum(x["amount_p"] for x in rfs)), tail)


def _new_refunds(con, day, export_id, rfs):
    """S1001: a refund no earlier push of the day has told (so money going back is never silent)."""
    told = set()
    try:
        for (v,) in con.execute("SELECT refunds FROM evening_check_push WHERE day=? AND export_id<>? AND outcome IN ('missing','clean','cleared')",
                                (day, export_id)):
            told.update(x.split(":")[0] for x in str(v or "").split(",") if x)
    except sqlite3.Error:
        return False
    return any(str(x["adj_id"]) not in told for x in rfs)


def merge_lines(rows, shapes):
'''
R.append(("\n\ndef merge_lines(rows, shapes):\n", NEW_FUNCS))

R.append(("""    radd, marks, adj, its = set(), set(), {}, {}
    if _has(con, "slip_adjust"):
        radd = {r[0] for r in con.execute("SELECT slip_id FROM slip_adjust WHERE kind='cancel' AND state IN ('pending','approved')")}
""", """    radd, marks, adj, its = set(), set(), {}, {}
    if _has(con, "slip_adjust"):
        radd = {r[0] for r in con.execute("SELECT slip_id FROM slip_adjust WHERE kind='cancel' AND state IN ('pending','approved')")}
    rcid = set()                                          # S1001 (cold review M1): an approved radd turns its slip 'cancelled', so
    if radd and refunds_on():                             # the patient is found here too -- one fault, one line (the refund's)
        try:
            rcid = {str(r[0] or "").strip() for r in con.execute(
                "SELECT DISTINCT s.clinic_id FROM slip s JOIN slip_adjust a ON a.slip_id=s.id WHERE s.day=? AND a.kind='cancel' "
                "AND a.state IN ('pending','approved')", (day,))}
        except sqlite3.Error:
            rcid = set()
"""))

R.append(("""        b["radd"] = b["radd"] or s["id"] in radd
""", """        b["radd"] = b["radd"] or s["id"] in radd or c in rcid
"""))

R.append(("""    shp = chk.get("shapes") or []                         # S972
""", """    shp = chk.get("shapes") or []                         # S972
    rfs = chk.get("refunds") or []                        # S1001
    todo = [x for x in rfs if x["docterz"] == "todo"]
"""))

R.append(("""    if rows or shp:
        outcome = "missing"
""", """    if rows or shp or todo:
        outcome = "missing"
"""))

R.append(("""        if rows and not shp:
            title = "%d parchi Docterz mein nahi" % len(rows)""",
"""        if not rows and not shp:                          # S1001: a refund's radd is the evening's one job
            title = "%s: %d kaam baaki — %d refund ka radd Docterz mein" % (dm(day), len(todo), len(todo))
            body = "Baaki sab theek. Tap karke dekhein."
        elif rows and not shp:
            title = "%d parchi Docterz mein nahi" % len(rows)"""))

R.append(("""            body = "%s — Docterz mein daalein · farq: %s — phir dobara export" % (_names(rows), sl)
    elif prev is None:
        outcome = "clean"
        title = ("✓ %s: Docterz aur parchi sab mile" if shapes_on() else "✓ %s: sab parchi Docterz mein") % dm(day)
        body = "Kuch nahi karna — PC band kar sakte hain" if at.time() >= closing(day) else "Kuch nahi karna"
    elif prev == "missing":
        outcome = "cleared"
        title = "✓ Docterz aur parchi sab mile" if shapes_on() else "✓ Sab parchi Docterz mein"
        body = ("Dobara export %s — kaam poora, PC band kar sakte hain" if at.time() >= closing(day) else "Dobara export %s — kaam poora") % t_at
    else:
        outcome = "quiet"
""", """            body = "%s — Docterz mein daalein · farq: %s — phir dobara export" % (_names(rows), sl)
        if todo and (rows or shp):                        # S1001
            title += " · %d refund radd" % len(todo)
            body += " · Docterz mein %d refund ka bill radd karein" % len(todo)
    elif prev is None:
        outcome = "clean"
        title = ("✓ %s: Docterz aur parchi sab mile" if shapes_on() else "✓ %s: sab parchi Docterz mein") % dm(day)
        if rfs:                                           # S1001: the all-clear states the day's refunds
            title = "%s: sab theek ✓%s" % (dm(day), _refund_sum(rfs))
        body = "Kuch nahi karna — PC band kar sakte hain" if at.time() >= closing(day) else "Kuch nahi karna"
    elif prev == "missing":
        outcome = "cleared"
        title = "✓ Docterz aur parchi sab mile" if shapes_on() else "✓ Sab parchi Docterz mein"
        if rfs:                                           # S1001
            title = "%s: sab theek ✓%s" % (dm(day), _refund_sum(rfs))
        body = ("Dobara export %s — kaam poora, PC band kar sakte hain" if at.time() >= closing(day) else "Dobara export %s — kaam poora") % t_at
    elif rfs and _new_refunds(con, day, e["id"], rfs):    # S1001: a refund written after the last all-clear is told once
        outcome = "clean"
        title = "%s: sab theek ✓%s" % (dm(day), _refund_sum(rfs))
        body = "Kuch nahi karna — PC band kar sakte hain" if at.time() >= closing(day) else "Kuch nahi karna"
    else:
        outcome = "quiet"
"""))

R.append(("""    con.execute("UPDATE evening_check_push SET outcome=?, missing=?, slips=?, sent=?, shapes=? WHERE export_id=?",
                (outcome, len(rows), ",".join("%d:%s" % (r["slip_id"], r["kind"]) for r in rows), sent,
                 ",".join("%s:%d:%s" % (x["shape"], x["slip_id"], x["kind"]) for x in shp), e["id"]))""",
"""    con.execute("UPDATE evening_check_push SET outcome=?, missing=?, slips=?, sent=?, shapes=?, refunds=? WHERE export_id=?",
                (outcome, len(rows), ",".join("%d:%s" % (r["slip_id"], r["kind"]) for r in rows), sent,
                 ",".join("%s:%d:%s" % (x["shape"], x["slip_id"], x["kind"]) for x in shp),
                 ",".join("%d:%s" % (x["adj_id"], x["docterz"] or "-") for x in rfs), e["id"]))"""))

R.append(("""    chk = check(con, day, e)
    if chk is None:
        return ""
    E = _h.escape
""", """    chk = check(con, day, e)
    if chk is None:
        return ""
    E = _h.escape
    rfs = chk.get("refunds") or []                        # S1001
"""))

R.append(("""        body = '<p style="margin:4px 0">%s</p>' % ("Nothing to do — the PC can be switched off." if eng else
                                                  "Kuch nahi karna — PC band kar sakte hain.")
""", """        body = '<p style="margin:4px 0">%s</p>' % ("Nothing to do — the PC can be switched off." if eng else
                                                  "Kuch nahi karna — PC band kar sakte hain.")
        _n = sum(1 for x in rfs if x["docterz"] == "todo")
        if _n:                                            # S1001: a refund's radd still waits -- not 'nothing to do'
            body = '<p style="margin:4px 0;color:#1f6b3a;font-weight:600">%s</p>' % E(head)
            head, color = ((("Evening check: %d job left — cancel the refund's bill in Docterz" if eng else
                             "Shaam ki jaanch: %d kaam baaki — refund ka radd Docterz mein") % _n), "#8A5200")
"""))

R.append(("""    return ('<section id="s960" class="box" """, """    if not chk["err"] and rfs:                            # S1001 -- the box stands without it
        try:
            body += _refunds_html(rfs, eng)
        except Exception:                                 # noqa: BLE001
            pass
    return ('<section id="s960" class="box" """))

REF_HTML = '''

def _refunds_html(rfs, eng=False):
    """S1001 (D1109 screen 3): 'Aaj wapas diye' -- every refund the desk wrote today: the slip, the name, the ID, how much,
    Cash / UPI, who wrote it and when, how it was approved, and what Docterz shows; a whole refund the export still bills
    carries reception's one tap, 'Docterz mein radd kar diya'."""
    E = _h.escape
    out = ['<div style="font-size:17px;font-weight:700;color:#6B3F00;margin-top:12px">%s</div>'
           % E("↩ Given back today" if eng else "↩ Aaj wapas diye")]
    wait = False
    for x in rfs:
        tw = REFUND_WORD.get(x["tender"], "")
        top = "%s %s · %s%s" % ("Slip" if eng else "Parchi", x["slip_no"] if x["slip_no"] is not None else "?", x["name"] or "—",
                                (" · ID %s" % x["cid"]) if x["cid"] else "")
        amt = _rs(x["amount_p"]) + ((" " + tw) if tw else "")
        if x["own"]:
            appr = "within the limit, approved by self" if eng else "limit mein, khud manzoor"
        elif x["state"] == "approved":
            appr = ("approved by %s" if eng else "%s ne manzoor kiya") % (x["checker"].title() or "?")
        else:
            appr = "waiting for Sir's approval" if eng else "Sir ki manzoori baaki"
        who = ("%s wrote it at %s · %s" if eng else "%s ne %s par likha · %s") % (x["made_by"].title() or "?", x["made_hm"] or "?", appr)
        head = "OPD" if x["series"] == "opd" else "X-ray / procedure"
        d, btn = x["docterz"], ""
        if d == "todo" and x["ack"]:
            act = (("✓ %s at %s: cancelled in Docterz — now export the consultation report again." if eng else
                    "✓ %s ne %s par likha: Docterz mein radd kar diya — ab consultation report dobara export karein.")
                   % (str(x["ack"][0] or "?").title(), str(x["ack"][1] or "")[11:16]))
        elif d == "todo":
            wait = True
            act = (("Docterz still has the bill → cancel the %s bill, then export again." if eng else
                    "Docterz mein abhi bhi bill hai → %s bill radd karein, phir export dobara.") % head)
            btn = ('<button type="button" class="s972a" data-key="%s" data-items="e%s" data-act="raddone" style="min-height:44px;padding:0 14px;'
                   'border:1px solid #8A5200;border-radius:10px;background:#fff;color:#6B3F00;font-size:15px;margin-top:6px">%s</button>'
                   % (E(x["key"]), E(str(x.get("export_id") or "")), E("Cancelled in Docterz" if eng else "Docterz mein radd kar diya")))
        elif d == "ok":
            act = "✓ Cancelled in Docterz too." if eng else "✓ Docterz mein bhi radd ho chuka."
        elif d == "old":
            act = (("An earlier slip (%s) — nothing to change in Docterz tonight." if eng else
                    "Purani parchi (%s) — aaj Docterz mein kuch nahi.") % dm(x["sday"]))
        elif d == "noid":
            act = ("No clinic ID on the slip — find the bill by name in Docterz and cancel it." if eng else
                   "Parchi par ID nahi — Docterz mein naam se dekh kar bill radd karein.")
        elif d == "part":
            act = "Part given back — nothing to change in Docterz." if eng else "Hissa wapas — Docterz mein kuch badalna nahi."
        else:
            act = ""
        out.append('<div style="border:1px solid #E0B266;background:#FFF8EC;border-radius:10px;padding:8px 10px;margin-top:6px">'
                   '<div style="display:flex;justify-content:space-between;gap:8px;font-weight:600"><span>%s</span><span>%s</span></div>'
                   '<div style="font-size:14px;color:#3b4a55;margin-top:2px">%s</div>%s%s</div>'
                   % (E(top), E(amt), E(who), ('<div style="margin-top:4px">%s</div>' % E(act)) if act else "", btn))
    if wait:
        out.append('<p style="margin:8px 0 0;font-size:14px;color:#3b4a55">%s</p>'
                   % E("The line clears by itself when the next export no longer bills it." if eng else
                       "Agla export aate hi yeh line apne aap hat jaayegi."))
    return "".join(out)


SHAPE_JS = ('''
R.append(("\n\nSHAPE_JS = (", REF_HTML))

R.append(("""    con.commit()
    con.execute("BEGIN IMMEDIATE")
    try:
        return _answer(con, who, key, act, at, items)
""", """    con.commit()
    if act == "raddone":                                  # S1001: its table first -- executescript would end the transaction
        ensure(con)
    con.execute("BEGIN IMMEDIATE")
    try:
        if act == "raddone":
            return _radd_done(con, who, key, at, items)
        return _answer(con, who, key, act, at, items)
"""))

RADD = '''

def _radd_done(con, who, key, at=None, items=None):
    """S1001: reception's 'Docterz mein radd kar diya' on one refund line of TODAY's evening box -- recorded against the export the
    box was judged on (the next export judges the line afresh). Audited. Returns the words to show."""
    at = at or now_ist()
    day = at.date().isoformat()
    e = evening_export(con, day, at)
    chk = check(con, day, e) if e is not None else None
    ln = next((x for x in (chk or {}).get("refunds", []) if x["key"] == key), None)
    if ln is None or ln["docterz"] != "todo":
        raise FreeError("Yeh line ab list mein nahi — page taaza hai.")
    if items is not None and str(items) != "e%d" % int(e["id"]):
        raise FreeError("Naya export aa gaya — page taaza hai.")
    if ln["ack"]:
        raise FreeError("Pehle hi likha ja chuka hai.")
    cur = con.execute("INSERT OR IGNORE INTO evening_refund_ack (adj_id, export_id, who, at) VALUES (?,?,?,?)",
                      (ln["adj_id"], int(e["id"]), who, _stamp(at)))
    if cur.rowcount == 0:
        raise FreeError("Pehle hi likha ja chuka hai.")
    _audit_w(con, "evening_refund_ack", ln["adj_id"], "evening_refund_radd_done_s1001", None,
             json.dumps({"adj": ln["adj_id"], "export": int(e["id"]), "by": "evening desk"}), who)
    con.commit()
    return "Likh liya — ab consultation report dobara export karein."


def _answer(con, who'''
R.append(("\n\ndef _answer(con, who", RADD))

R.append(("""if not key.startswith("ev:") or act not in ("addline", "dropdup"):""",
          """if not key.startswith("ev:") or act not in ("addline", "dropdup", "raddone"):"""))

R.append(("""        print("EVENING %s %s: export %s (%s) taken %s; missing %d; shapes %d%s; pushes %d" % (
            VERSION, day, chk["export_at"], chk["road"], chk["taken_at"], len(chk["rows"]), len(chk.get("shapes") or []),""",
"""        _rf = chk.get("refunds") or []                    # S1001: counts only
        print("EVENING %s %s: export %s (%s) taken %s; missing %d; shapes %d; refunds %d (radd %d)%s; pushes %d" % (
            VERSION, day, chk["export_at"], chk["road"], chk["taken_at"], len(chk["rows"]), len(chk.get("shapes") or []),
            len(_rf), sum(1 for x in _rf if x["docterz"] == "todo"),"""))

for old, new in R:
    n = t.count(old)
    if n != 1:
        sys.exit("!! anchor found %d times (want 1): %r -- nothing written" % (n, old[:90]))
    t = t.replace(old, new)
if hashlib.md5(t.encode("utf-8")).hexdigest() != "1b6c79b57356c10d7d097cd59deff337":
    sys.exit("!! the remade TO is not the kit's (1b6c79b5) -- nothing written")
open(dst, "wb").write(t.encode("utf-8"))
print("TO written", hashlib.md5(t.encode("utf-8")).hexdigest()[:8], len(R), "anchors")
