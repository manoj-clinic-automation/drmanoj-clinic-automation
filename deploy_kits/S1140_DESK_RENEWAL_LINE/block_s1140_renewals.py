

# ====================================================================================================== S1140_DESK_RENEWAL_LINE
# V4b-2 of S624_VEHICLES_RENEWALS_PLAN (mock-up v2 FINAL, board 4: "The scan finds the renewal by itself"). The sorting desk asks
# desk_offer() for ONE line: "This looks like the X renewal" -- when the paper's READ text (the reader's and the scan's own lines,
# handed in by the desk) speaks like a renewal and names one open row of this list: its last 4, or its name's words, as match_item
# scores a mail -- but only on its last 4 or on two words of its name at least (one shared word is never enough), the clinic's own
# words left out. Only rows this person may mark done (may_edit: a Personal / Vehicle row to the owner alone); a tie names nothing; a
# paper already kept with a row, or answered "Not this" once, gets nothing more. "Yes, mark it done" is a link to that row's
# Done ✓ form on /renewals with this paper picked by its stamp (and a new expiry read on the paper, when one was) -- nothing is saved
# until that form's Save (A-D234). "Not this" is its own POST, kept in renewal_desk_no; nothing of the paper changes.
K_DESK = "S1140"
DDL = DDL + (
    """CREATE TABLE IF NOT EXISTS renewal_desk_no(
         id INTEGER PRIMARY KEY, bill_id INTEGER NOT NULL, bill_created_at TEXT NOT NULL DEFAULT '', item_id INTEGER NOT NULL,
         by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS renewal_desk_no_bill ON renewal_desk_no(bill_id)",
)
TABLES = TABLES + ("renewal_desk_no",)
DESK_WORDS = re.compile(r"\b(?:renew\w*|polic(?:y|ies)|insurance|insured|premium|puc|pollution under control|licen[cs]e\w*|subscription"
                        r"|amc|annual maintenance|membership|valid\s+(?:till|upto|up\s+to)|validity|domain|registration certificate"
                        r"|fitness certificate)\b")
DESK_SKIP = ("renewal", "insurance", "licence", "license", "the", "and", "for", "annual", "membership", "x2",      # as match_item
             "clinic", "hospital", "centre", "center", "advanced", "orthopaedic", "orthopedic", "surgery", "manoj", "agarwal", "bareilly",
             "bhawna", "pathology", "renew", "renewed", "policy", "certificate", "agreement")      # the clinic's own words; a paper's kind
DESK_MIN = 2


def desk_speaks(text):
    """Does the paper's read text speak like a renewal (a policy, a PUC, a licence, an AMC, a subscription ...)?"""
    return bool(DESK_WORDS.search(str(text or "").lower()))


def desk_score(r, text):
    """match_item's scoring on whole words: the row's last 4 at the end of a run of digits read (5), each word of its name (2 when
    longer than 5 letters, else 1). 0 unless the last 4 was read or two words of the name at least."""
    t = str(text or "").lower()
    s, words = 0, 0
    l4 = (r["last4"] or "").strip()
    hit4 = bool(l4 and any(run.endswith(l4) for run in re.findall(r"\d{4,}", t)))
    if hit4:
        s += 5
    for w in set(re.findall(r"[a-z][a-z0-9.\-]{2,}", (r["what"] or "").lower())):
        w = w.rstrip(".-")
        if len(w) < 3 or w in DESK_SKIP:
            continue
        if re.search(r"(?<![a-z0-9])" + re.escape(w) + r"(?![a-z0-9])", t):
            s += 2 if len(w) > 5 else 1
            words += 1
    return s if (hit4 or words >= 2) else 0


def desk_expiry(r, text):
    """A new expiry read on the paper: the latest date written in the text after the row's expiry and within one cycle (+3 months)."""
    try:
        old = datetime.date.fromisoformat(r["expires_on"])
    except (TypeError, ValueError):
        return ""
    cap = add_months(old, max(int(r["every_months"] or 0), 12) + 3).isoformat()
    ds = [d for d in dates_in(text) if r["expires_on"] < d <= cap]
    return max(ds) if ds else ""


def _desk_kept(db, b):
    return db.execute("SELECT 1 FROM renewal_paper WHERE bill_id=? AND bill_created_at=? AND voided_at='' LIMIT 1",
                      (b["id"], b["created_at"] or "")).fetchone() is not None


def _desk_no(db, b):
    return {r[0] for r in db.execute("SELECT item_id FROM renewal_desk_no WHERE bill_id=? AND bill_created_at=?",
                                     (b["id"], b["created_at"] or ""))}


def desk_match(db, b, text, role):
    """The one open row the paper names, for this role -> (row, score, new expiry) or None. Never a guess between two."""
    if not desk_speaks(text) or _desk_kept(db, b) or _desk_no(db, b):
        return None
    scored = []
    for r in db.execute("SELECT * FROM renewal_item WHERE closed=0 ORDER BY id"):
        if not may_edit(role, r["grp"]):
            continue
        s = desk_score(r, text)
        if s >= DESK_MIN:
            scored.append((s, r))
    if not scored:
        return None
    scored.sort(key=lambda x: -x[0])
    if len(scored) > 1 and scored[1][0] == scored[0][0]:
        return None
    r = scored[0][1]
    return r, scored[0][0], desk_expiry(r, text)


def desk_offer(db, b, text, role=None):
    """For the desk's paper_json: {'what','item','exp','href','no'} or {}. The caller has already refused a paper not read."""
    role = _role() if role is None else role
    m = desk_match(db, b, text, role)
    if not m:
        return {}
    r, _s, exp = m
    from urllib.parse import urlencode
    q = {"all": 1}
    if (b["stamp_no"] or "").strip():
        q["pick"] = b["stamp_no"].strip()
    if exp:
        q["exp"] = exp
    href = "%s?%s#s1130x%d" % (AR.url_for("renewals"), urlencode(q), r["id"])
    return {"item": r["id"], "what": mask(r["what"]), "exp": dmy(exp) if exp else "", "href": href, "no": AR.url_for("s1140_desk_no")}


def post_desk_no():
    """The desk's "Not this": the line is hidden for this paper and this row. JSON {paper: bill id, item: row id}."""
    from flask import jsonify, request
    db = AR.get_db()
    p = request.get_json(silent=True) or {}
    try:
        bid, iid = int(p.get("paper")), int(p.get("item"))
    except (TypeError, ValueError):
        return jsonify(ok=False, error="Not understood — nothing saved."), 400
    b = db.execute("SELECT id, created_at FROM bills WHERE id=?", (bid,)).fetchone()
    r = db.execute("SELECT id, grp, what FROM renewal_item WHERE id=?", (iid,)).fetchone()
    if b is None or r is None:
        return jsonify(ok=False, error="No such paper or row — nothing saved."), 404
    if not may_edit(_role(), r["grp"]):
        return jsonify(ok=False, error="Not yours to answer."), 403
    if not db.execute("SELECT 1 FROM renewal_desk_no WHERE bill_id=? AND bill_created_at=? AND item_id=?",
                      (bid, b["created_at"] or "", iid)).fetchone():
        db.execute("INSERT INTO renewal_desk_no(bill_id, bill_created_at, item_id, by_whom, at) VALUES(?,?,?,?,?)",
                   (bid, b["created_at"] or "", iid, _who(), now_s()))
        db.commit()
    return jsonify(ok=True, message="Noted — this paper is not the %s renewal." % mask(r["what"]))


def _s1140_mount(app, lr):
    app.add_url_rule("/renewals/one/desk/no", "s1140_desk_no", lr(post_desk_no), methods=["POST"])


