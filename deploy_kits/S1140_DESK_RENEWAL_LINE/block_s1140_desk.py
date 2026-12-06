

# ---- S1140 (06-Dec-2026, the Scan App chat's session 637, kit S1140_DESK_RENEWAL_LINE; V4b-2 of S624_VEHICLES_RENEWALS_PLAN) ------------
#  The card's "This looks like the X renewal" line (mock-up v2 FINAL, board 4). renewals_one.desk_offer decides it from the paper's READ
#  text -- the reader's supplier, number and lines (with make / model / serial / expiry) and the scan's own lines -- against the open
#  rows of the renewals list this person may mark done. Yes is a link to that row's Done ✓ form with this paper picked (nothing saved
#  until that Save, A-D234); Not this is renewals_one's own POST. Nothing for a paper not read (A-D226), a pharmacy paper, a patient's
#  paper, a set-aside or joined page. Without renewals_one the desk runs exactly as before. Never raises into the desk.
KIT_S1140 = "S1140_DESK_RENEWAL_LINE"


def _s1140_ro():
    m = sys.modules.get("renewals_one")
    return m if (m is not None and getattr(m, "MOUNTED", False) and hasattr(m, "desk_offer")) else None


def _s1140_text(db, b, rd):
    bits = [_s560_text(db, b, rd)]
    for i in (rd or {}).get("items") or []:
        bits += [str(i.get(k) or "") for k in ("make", "model", "serial", "expiry")]
    return " ; ".join(x for x in bits if x.strip())


def _s1140_paper(db, b, owner):
    ro = _s1140_ro()
    if ro is None or _lane(b) == "pharmacy" or (b["subgroup"] or "") == PATIENT:
        return {}
    if b["status"] == "rejected" or b["dup_of"] or b["page_of"]:
        return {}
    if nothing_read(db, b) or s1106_notread(db, b):
        return {}
    off = ro.desk_offer(db, b, _s1140_text(db, b, reading(db, b["id"])))
    return {"ren": off} if off else {}


_s1140_paper_before = paper_json


def paper_json(db, b, owner, today=None):                            # noqa: F811 -- S1140: the renewal line
    j = _s1140_paper_before(db, b, owner, today)
    try:
        if j.get("ok"):
            j.update(_s1140_paper(db, b, owner))
    except Exception as ex:                                          # noqa: BLE001
        print("S1140 offer: %s" % ex, file=sys.stderr)
    return j
# ---- S1140 end --------------------------------------------------------------------------------------------------------------------------
