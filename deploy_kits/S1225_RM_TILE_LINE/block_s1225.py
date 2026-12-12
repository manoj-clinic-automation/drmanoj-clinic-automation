# ====================================================================================================== S1225_RM_TILE_LINE
# Part 3 of the R&M quick log -- mock-up v3 (FINAL, D1364) https://claude.ai/artifact/Tu2kt6KQKyGKAzZFkLEKgR, board 0 'the portal
# tile', his 'Build here if possible' 06:38 IST 12-Dec-2026. The portal's 'Repair & maintenance' tile (kit S1224, the parent's file)
# carries one small line under its name, e.g. '2 unpaid . upkeep due 14-Dec'. This is where it is read:
#   GET /rm/api/tile   {"ok": true, "line": "...", "unpaid": n, "due": "yyyy-mm-dd" or ""} -- the same jobs the R&M page counts for
#         this login (the owner whole; Shavez without the Dr MK personal entries): the unpaid jobs, and the next recurring upkeep when it
#         falls within 30 days ('upkeep overdue' when it is past). Nothing to say = an empty line.
# Who: the quick log's own door (the owner; Shavez while rm.quick_on is ON; nobody else). Shavez with R&M itself off (rm.on): an
# empty line. Read only: nothing is stored, no table, no column, no setting. Re-bound at load (F-2038): init only (the address added).
# Nothing above this line changes.
K16 = "S1225"


def tile_line(db, owner):
    """The tile's line for this login: 'N unpaid' . 'upkeep due dd-Mon' (within 30 days) / 'upkeep overdue'."""
    t = _today()
    rows = jobs(db, owner)
    unpaid = [v for v in rows if not v["paid"]]
    up = upkeep(db, owner, rows)
    bits = []
    if unpaid:
        bits.append("%d unpaid" % len(unpaid))
    due = up[0]["due"] if up else ""
    if due and due <= (t + datetime.timedelta(days=30)).isoformat():
        if due < t.isoformat():
            bits.append("upkeep overdue")
        else:
            try:
                bits.append("upkeep due " + datetime.date.fromisoformat(due).strftime("%d-%b"))
            except ValueError:
                bits.append("upkeep due")
    return {"ok": True, "line": " · ".join(bits), "unpaid": len(unpaid), "due": due}


def api_tile():
    db = AR.get_db()
    owner = _owner()
    if not owner and not may_see(db):
        return jsonify({"ok": True, "line": "", "unpaid": 0, "due": ""})
    try:
        return jsonify(tile_line(db, owner))
    except Exception as ex:                                          # noqa: BLE001 -- the tile without its line, and said
        print("S1225 tile line: %s" % ex, file=sys.stderr)
        return jsonify({"ok": False, "line": ""}), 500


_init_pre1225 = init


def init(ar):
    """Every earlier mount, then the tile's line (only when R&M mounted)."""
    v = _init_pre1225(ar)
    if not MOUNTED:
        return v
    try:
        ar.app.add_url_rule("/rm/api/tile", "s1225_tile", _quick_door(api_tile))
    except Exception as ex:                                          # noqa: BLE001
        print("S1225 tile line NOT mounted: %s" % ex, file=sys.stderr)
    return v
# ==================================================================================================== S1225 end


