# ====================================================================================================== S1126_TRACKER_DOOR
# V3 of S624_VEHICLES_RENEWALS_PLAN: the tracker door. The tracker company mails a daily report to the owner's Gmail; the owner's own
# Apps Script (the Janitor, Tracker_Feed.gs) reads its Summary.csv and posts each day's km here, one row per device:
#     POST /rm/vehicles/api/tracker   {"rows": [{"dev": "<last 4 of the device name>", "day": "YYYY-MM-DD", "km": 14.6}, ...]}
# The token is the renewals door's own (renewals_one._tok_ok: header X-Finance-Renewals or X-Renewals-Token) -- no second secret.
# A device is the vehicle whose tracker_dev is its last four (or, while tracker_dev is empty, whose own last four it is) AND whose km
# come from the tracker; any other device (the bike's tracker while its km come from the meter) is counted 'not tracked', never saved.
# One live row per vehicle, day and source: the same km again changes nothing; a different km replaces it (the old kept, voided).
# Days before 01-12-2026, days in the future and km outside 0..1500 are refused per row. The last call is kept in rm.tracker_last.
# Idempotent: the script may post the same days every run. Read by the vehicle page's day rows (S1120): a day with no row after the
# first one reads 'no tracker mail that day' -- a quiet amber word.
from flask import jsonify                                              # noqa: E402

K7 = "S1126"
TRACKER_LAST = "rm.tracker_last"
TRACKER_MAX_KM = 1500.0
TRACKER_MAX_ROWS = 400


def _dev4(s):
    t = re.sub(r"[^A-Za-z0-9]", "", str(s or ""))
    return t[-4:].upper() if len(t) >= 4 else ""


def tracker_vehicle(db, dev):
    """The vehicle a device's last four belongs to, or (None, why)."""
    d = _dev4(dev)
    if not d:
        return None, "no device"
    for v in db.execute("SELECT * FROM rm_vehicle ORDER BY sort, id").fetchall():
        mine = (v["tracker_dev"] or "").upper() == d or (not (v["tracker_dev"] or "") and (v["last4"] or "").upper() == d)
        if mine:
            return (v, "") if v["km_source"] == "tracker" else (None, "not tracked")
    return None, "unknown device"


def tracker_take(db, rows, who="tracker"):
    """Save the rows; returns the counts. Never raises on one bad row -- that row is counted and skipped."""
    n = {"saved": 0, "same": 0, "replaced": 0, "not_tracked": 0, "unknown": 0, "refused": 0}
    today = _today().isoformat()
    for r in (rows or [])[:TRACKER_MAX_ROWS]:
        try:
            day = str((r or {}).get("day") or "")[:10]
            datetime.date.fromisoformat(day)
            km = float(str(r.get("km")).replace(",", ""))
        except Exception:                                            # noqa: BLE001
            n["refused"] += 1
            continue
        if day < VEH_FROM or day > today or not (0 <= km <= TRACKER_MAX_KM):
            n["refused"] += 1
            continue
        v, why = tracker_vehicle(db, r.get("dev"))
        if v is None:
            n["not_tracked" if why == "not tracked" else "unknown"] += 1
            continue
        old = db.execute("SELECT * FROM rm_vreading WHERE vehicle_id=? AND day=? AND source='tracker' AND voided_at=''", (v["id"], day)).fetchone()
        if old is not None and old["km"] is not None and abs(float(old["km"]) - km) < 0.05:
            n["same"] += 1
            continue
        if old is not None:
            db.execute("UPDATE rm_vreading SET voided_at=?, voided_by=? WHERE id=?", (_now(), who, old["id"]))
        rid = db.execute("INSERT INTO rm_vreading(vehicle_id, day, km, source, by_whom, by_role, at) VALUES(?,?,?,'tracker',?,'system',?)",
                         (v["id"], day, km, who, _now())).lastrowid
        _audit(db, None, "vtracker_added", {"reading": rid, "vehicle": v["vkey"], "day": day, "km": km,
                                            "replaced": old["id"] if old is not None else None})
        n["replaced" if old is not None else "saved"] += 1
    line = "%s rows %d . saved %d . same %d . replaced %d . not tracked %d . unknown %d . refused %d" % (
        _now(), min(len(rows or []), TRACKER_MAX_ROWS), n["saved"], n["same"], n["replaced"], n["not_tracked"], n["unknown"], n["refused"])
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (TRACKER_LAST, line))
    db.commit()
    return n


def api_tracker():
    ro = sys.modules.get("renewals_one")
    if ro is None or not hasattr(ro, "_tok_ok") or not ro._token():
        return jsonify(ok=False, error="not_enabled"), 503
    if not ro._tok_ok(request.headers.get("X-Finance-Renewals") or request.headers.get("X-Renewals-Token")):
        return jsonify(ok=False, error="bad_token"), 401
    body = request.get_json(silent=True) or {}
    rows = body.get("rows")
    if not isinstance(rows, list):
        return jsonify(ok=False, error="no_rows"), 400
    db = AR.get_db()
    ensure(db)
    n = tracker_take(db, rows)
    return jsonify(ok=True, kit=K7, **n)


_init_s1124 = init


def init(ar):
    """S1124's mount, then the tracker door (only when R&M mounted). The door carries no login: the token is its gate."""
    v = _init_s1124(ar)
    if not MOUNTED:
        return v
    try:
        ar.app.add_url_rule("/rm/vehicles/api/tracker", "s1126_tracker", api_tracker, methods=["POST"])
    except Exception as ex:                                          # noqa: BLE001
        print("S1126 tracker door NOT mounted: %s" % ex, file=sys.stderr)
    return v
# ==================================================================================================== S1126 end


