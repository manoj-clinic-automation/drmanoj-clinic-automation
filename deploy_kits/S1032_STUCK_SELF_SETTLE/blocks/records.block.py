

# ================================================================ S1032 (S584, 01-Dec-2026; his words 08:33-08:37 "a flow like clinic-doctor ... it finds,
# settles, and if some intervention is needed then that flow is triggered"; D1196): A STUCK X-RAY FILING SETTLES ITSELF FIRST.
# xray_settle.py (cron, every 30 minutes 07:00-22:30 IST) looks in Drive for every stuck filing (xray_match.filing_rows) before any
# person is asked, and writes what it found in xray_settle (one row per picture):
#   filed        the copy is in the patient's X-ray day folder -> marked filed through xray_done (nobody told; the item goes)
#   inbox        the picture is still in X-ray inbox / X-ray test -> the filing run is not running: the owner only (never Shavez);
#                the health page's leg "x-ray filing run (mailbox)" watches the run's last plan call (xray_mailbox.stamp)
#   check        parked in X-ray check with its ID given (the filing run is handed it every run already) -> the owner only
#   filed_nocopy the picture is in "_filed" but no copy in the day folder -> the owner only
#   elsewhere    the picture is in Drive in another folder -> the owner only
#   error        Drive could not be read -> the owner only (looked at again on the next run)
#   ambiguous    the picture is gone but two or more unrecorded files carry its name in the day folder -> the owner only
#   nowhere      the picture is gone (deleted, or not in Drive) -> ONLY THEN Shavez's red item, with step 4 alone: make it again
#                from the X-ray PC with the clinic ID in its name
# Not yet looked at in this stuck spell (an outcome older than the picture's last re-plan is not used): the owner only ("being checked"). Shavez's "Dekh liya" and the doctors' view as before. Nothing in Drive is
# written (the helper is read-only); nothing deleted. A fault reading the outcomes: the item as S1031 left it (its words); Shavez
# still sees only a 'nowhere' item, so an item not yet looked at stays the owner's.
S1032_OWNER_ONLY = ("", "inbox", "check", "filed_nocopy", "elsewhere", "error", "ambiguous", "filed")
S1032_HI = {
    "": "Filing ruki hui hai — system Drive mein dekh raha hai: %s",
    "inbox": "Filing ruki hui hai — photo abhi X-ray upload mein hai, filing run nahi chal raha: %s",
    "check": "Filing ruki hui hai — ID wali photo X-ray check mein hai, har run ko di jaati hai par file nahi hui: %s",
    "filed_nocopy": "Filing ruki hui hai — photo _filed mein hai par din ke folder mein copy nahi mili: %s",
    "elsewhere": "Filing ruki hui hai — photo Drive mein kisi aur folder mein hai: %s",
    "error": "Filing ruki hui hai — Drive padh nahi paaye, agli baar phir dekhenge: %s",
    "ambiguous": "Filing ruki hui hai — asli photo nahi hai, din ke folder mein is naam ki kai files hain: %s",
    "filed": "Filing ho gayi (Drive mein mili): %s",
    "nowhere": "Photo kahin nahi mili — X-ray PC se dobara daaliye: %s",
}
S1032_EN = {
    "": "X-ray filing stuck — the system is looking in Drive (%s)",
    "inbox": "X-ray filing stuck — the photo is still in X-ray upload: the filing run is not running (%s)",
    "check": "X-ray filing stuck — parked in X-ray check with its ID; handed to the filing run every run, still not filed (%s)",
    "filed_nocopy": "X-ray filing stuck — the photo is in _filed but no copy is in the day's folder (%s)",
    "elsewhere": "X-ray filing stuck — the photo is in Drive, in another folder (%s)",
    "error": "X-ray filing stuck — Drive could not be read; it is looked at again on the next run (%s)",
    "ambiguous": "X-ray filing stuck — the photo is gone and several files of its name are in the day's folder (%s)",
    "filed": "X-ray filed — found in Drive (%s)",
    "nowhere": "X-ray photo not found anywhere — make it again from the X-ray PC (%s)",
}
S1032_STEP4 = ('<div class="sm" style="margin:6px 0 2px;line-height:1.5"><b>Kya karein:</b><br>'
               'System ne Drive mein har jagah dekh liya — yeh photo kahin nahi hai.<br>'
               'X-ray PC se yeh photo dobara nikaaliye, naam mein mareez ki clinic ID likhiye aur <b>X-ray upload</b> mein '
               'daaliye &mdash; photo apne aap file ho jayegi.<br>Daalne ke baad <b>Dekh liya</b> dabaiye.</div>')
S1032_OWNER_LINE = ('<div class="sm" style="margin:6px 0 2px;line-height:1.5">%s — not shown to Shavez; the system looked in '
                    'Drive itself.</div>')
S1032_STAMP = os.environ.get("XRAY_MAILBOX_STAMP", "/root/finance/xray_mailbox.stamp")
S1032_DDL = ("CREATE TABLE IF NOT EXISTS xray_settle (src_id TEXT PRIMARY KEY, outcome TEXT NOT NULL DEFAULT '', "
             "detail TEXT NOT NULL DEFAULT '', checked_at TEXT NOT NULL DEFAULT '')")


def drive_folders(folder_id):
    """(folders [{id, name}], None) -- the sub-folders of one Drive folder -- or (None, reason). Stub: <dir>/folders_<id>.json."""
    if not re.fullmatch(r"[A-Za-z0-9_\-]{10,200}", folder_id or ""):
        return None, "folder not set up yet"
    stub = os.environ.get("RECORDS_DRIVE_STUB", "")
    if stub:
        p = os.path.join(stub, "folders_%s.json" % folder_id)
        return (json.load(open(p)), None) if os.path.exists(p) else ([], None)
    data, why = _helper("folders", folder_id)
    if data is None:
        return None, why
    try:
        return json.loads(data.decode("utf-8")), None
    except ValueError:
        return None, "Drive helper gave no list"


def drive_meta(file_id):
    """({id, name, parents, trashed}, None) for one Drive file, or (None, reason) -- 'Drive said 404' when it is not there.
    Stub: <dir>/meta_<id>.json (absent = 404)."""
    if not re.fullmatch(r"[A-Za-z0-9_\-]{10,200}", file_id or ""):
        return None, "bad id"
    stub = os.environ.get("RECORDS_DRIVE_STUB", "")
    if stub:
        p = os.path.join(stub, "meta_%s.json" % file_id)
        return (json.load(open(p)), None) if os.path.exists(p) else (None, "Drive said 404")
    data, why = _helper("meta", file_id)
    if data is None:
        return None, why
    try:
        return json.loads(data.decode("utf-8")), None
    except ValueError:
        return None, "Drive helper gave no answer"


def s1032_outcomes(con):
    """{src_id: (outcome, checked_at)} -- empty when xray_settle is not there yet."""
    if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='xray_settle'").fetchone():
        return {}
    return {str(r["src_id"]): (str(r["outcome"] or ""), str(r["checked_at"] or ""))
            for r in _rows(con, "SELECT src_id, outcome, checked_at FROM xray_settle")}


_s1032_stuck_items_before = _s1025_stuck_items


def _s1025_stuck_items(con):                              # noqa: F811 -- S1032: what the system found, on each item
    items = _s1032_stuck_items_before(con)
    if not items:
        return items
    try:
        import xray_match as _xm                         # noqa: PLC0415
        oc = s1032_outcomes(con)
        rp = _xm.replan_rows(con)
    except Exception:                                    # noqa: BLE001 -- as S1031 left it
        return items
    for i in items:
        sid = str(i.get("key") or "")[3:]
        o, at = oc.get(sid, ("", ""))
        if o not in S1032_HI or at < str(rp.get(sid) or ""):
            o = ""                                       # cold review: only what was found in THIS stuck spell
        tail = str(i.get("hi") or "").split(": ", 1)[-1]
        i["s1032"] = o
        i["hi"] = S1032_HI[o] % tail
        i["en"] = S1032_EN[o] % tail
    return items


_s1032_floor_before = _floor_items


def _floor_items(con, u, items):                         # noqa: F811 -- S1032: Shavez sees a stuck filing only when it is nowhere
    items = _s1032_floor_before(con, u, items)
    if _s757 is None:
        return items
    try:
        lab = bool(_s757._lab_ok(con, u))
        doc = bool(lab and _s757._doctor(u))
    except Exception:                                    # noqa: BLE001 -- the list as it was
        return items
    if doc or not lab:
        return items
    return [i for i in items if not (i.get("kind") == "xray_stuck" and i.get("s1032", "") in S1032_OWNER_ONLY)]


_s1032_old_item_html_before = _old_item_html


def _old_item_html(i):                                   # noqa: F811 -- S1032: step 4 alone when nowhere; the owner's one line else
    h = _s1032_old_item_html_before(i)
    try:
        if i.get("kind") == "xray_stuck" and "s1032" in i and S1031_STEPS in h:
            o = i.get("s1032") or ""
            h = h.replace(S1031_STEPS, S1032_STEP4 if o == "nowhere" else S1032_OWNER_LINE % _esc(i.get("en") or ""), 1)
    except Exception:                                    # noqa: BLE001
        pass
    return h


_s1032_xray_actions_before = xray_actions


def xray_actions(con):                                   # noqa: F811 -- S1032: the filing run asked for its plan (the health leg)
    out = _s1032_xray_actions_before(con)
    try:
        with open(S1032_STAMP, "w") as fh:
            fh.write(_stamp() + "\n")
    except Exception:                                    # noqa: BLE001 -- the run stands without it
        pass
    return out
