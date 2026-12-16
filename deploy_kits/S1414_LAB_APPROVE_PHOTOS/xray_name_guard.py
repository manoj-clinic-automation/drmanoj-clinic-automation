"""xray_name_guard.py -- S1412_XRAY_NAME_GUARD (the parent, S723, 16-Dec-2026; the owner's 14:19 and his 'proceed' 14:22). An X-ray photo carries a name and a clinic ID
typed by hand at the X-ray PC. When the ID is mistyped into that of ANOTHER patient who had an X-ray, the photo was filed in that patient's record: the filing rule read the ID
and never the name. Here the two are compared.
  stranger(R, con, name, cid)        True when the name on the photo is nothing like any name the clinic has for that ID. Any likeness at all -- one word, its spelling, its
                                     consonants, the words run together, the initials -- and it is False; also with no name on the photo, a child's picture, an ID with no name yet.
      records.xray_plan    such a photo goes to the check folder (Check karein), not into the ID's record; the name then decides where it can (S788), else a person does
      check_screens._s791_decide   rule B no longer takes the ID because the film prints it too, when the name is a stranger's (the film is typed by the same hand)
  owner_of(R, con, row)              the ONE X-ray patient of that day (a day either side) the photo belongs to: his name carries every word on the photo, nobody else who came
                                     has such a name, and his ID is one keystroke off the one typed, or the names agree in full. '' when it is not certain.
  python3 xray_name_guard.py --list [--from YYYY-MM-DD] [--to YYYY-MM-DD]     what is filed under a stranger (IDs and the photo's number only); nothing is changed
  python3 xray_name_guard.py --move --from YYYY-MM-DD [--to ...]       moves what is certain, by records.s1042_move (audited, the doctors' own Move), its day and shown name put right
  python3 xray_name_guard.py --back [--from D] [--to D]     moves everything this tool moved back (from the audit log); the days are the photos' before the move
Off: /root/finance/_off/S1412 (the two hooks: the rules as they were)."""
import datetime as dt
import difflib
import json
import os
import re
import sqlite3
import sys

KIT = "S1412_XRAY_NAME_GUARD"
OFF = os.environ.get("S1412_OFF", "/root/finance/_off/S1412")
DB = os.environ.get("FINANCE_DB", "/root/finance/finance.db")
VIA = "S1412: the name on the photo"
NOISE = {"mr", "mrs", "smt", "shri", "sri", "ms", "miss", "dr", "km", "md", "jpg", "jpeg", "png", "img", "xray", "ray", "left", "right", "lat", "ap", "pa", "and", "both", "the"}


def words(s):
    return [w for w in re.findall(r"[a-z]+", str(s or "").lower()) if w not in NOISE]


def _near(a, b):
    return a == b or (len(a) >= 4 and len(b) >= 4 and a[:4] == b[:4]) or (min(len(a), len(b)) >= 3 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.7)


def _like(C, R, stem, name):
    """Any likeness at all between the photo's words and one name."""
    a, b = words(stem), words(name)
    if not a or not b:
        return True
    if any(_near(x, y) for x in a for y in b if len(x) >= 3 and len(y) >= 3):
        return True
    if difflib.SequenceMatcher(None, "".join(a), "".join(b)).ratio() >= 0.7:
        return True
    for x, y in ((a, b), (b, a)):                                   # 'P R SURNAME' and 'PNAME RNAME': the single letters are the other's initials
        one = [w for w in x if len(w) == 1]
        if len(one) >= 2 and [w[0] for w in y[:len(one)]] == one:
            return True
    t = R._s752_tokens(stem)
    return bool(C._s791_name(t, R._s752_strict_tokens(stem), stem, name) or C._s791_first(t, name) or C._s791_cons_all(t, name))


def _c(R):
    import check_screens as C                                       # noqa: PLC0415
    if getattr(C, "R", None) is None:
        C.attach(R)
    return C


def stranger(R, con, photo, cid):
    try:
        if os.path.exists(OFF) or not cid:
            return False
        stem = R.xray_stem(photo)
        if not [w for w in words(stem) if len(w) >= 3] or R._s752_child(stem):
            return False
        names = R._s772_names(con, cid)
        C = _c(R)
        return bool(names) and not any(_like(C, R, stem, n) for n in names)
    except Exception:                                               # noqa: BLE001 -- the rule as it was
        return False


def owner_of(R, con, row):
    """(clinic ID, his X-ray day) or ('', '')."""
    C = _c(R)
    stem, day, frm = R.xray_stem(row["orig_name"]), row["day"], str(row["clinic_id"])
    w = [x for x in words(stem) if len(x) >= 2]
    if not [x for x in w if len(x) >= 3] or R._s752_child(stem):
        return "", ""
    shot = str(row["file_time"] or "")[:10]
    mid = dt.date.fromisoformat(shot if re.fullmatch(r"\d{4}-\d\d-\d\d", shot) else day)
    d0, d1 = (mid - dt.timedelta(days=1)).isoformat(), (mid + dt.timedelta(days=1)).isoformat()
    ppl = C._people(con, d0, d1, {})

    def has(n):                                                     # every word on the photo is a word of this name
        b = words(n)
        return all(any(x == y or (min(len(x), len(y)) >= 4 and difflib.SequenceMatcher(None, x, y).ratio() >= 0.85) for y in b) for x in w)
    hit = [c for c, p in ppl.items() if str(c) != frm and any(has(n) for n in p["names"])]
    if not hit:                                                     # S1414: a letter of a short word wrong, another word exact, and the ID one keystroke off
        t0 = R.xray_id(row["orig_name"])[0] or frm
        hit = [c for c, p in ppl.items() if str(c) != frm and C._s791_near(t0, str(c)) and any(
            len(words(n)) == len(w) >= 2 and any(x == y and len(x) >= 4 for x, y in zip(w, words(n))) and
            all(difflib.SequenceMatcher(None, x, y).ratio() >= 0.7 for x, y in zip(w, words(n))) for n in p["names"])]
    if len(hit) != 1 or not ppl[hit[0]]["xdays"]:
        return "", ""
    c = str(hit[0])
    typed = R.xray_id(row["orig_name"])[0] or frm
    full = any(len(words(n)) == len(w) and has(n) for n in ppl[hit[0]]["names"])
    if not (full or C._s791_near(typed, c) or C._s791_near(frm, c)):
        return "", ""
    xd = sorted(ppl[hit[0]]["xdays"], key=lambda d: (abs((dt.date.fromisoformat(d) - mid).days), d))
    return c, xd[0]


def found(R, con, since, to="9999-12-31"):
    out = []
    for r in con.execute("SELECT f.id, f.clinic_id, f.day, f.file_name, x.orig_name, x.file_time FROM record_file f JOIN xray_filing x ON x.file_id=f.id "
                         "WHERE f.kind='xray' AND f.state='ok' AND f.clinic_id<>'' AND f.day>=? AND f.day<=? ORDER BY f.day, f.id", (since, to)).fetchall():
        if stranger(R, con, r["orig_name"], r["clinic_id"]):
            to, day = owner_of(R, con, r)
            out.append((r, to, day))
    return out


def _records(con):
    import records as R                                             # noqa: PLC0415
    R._db = lambda: con
    return R


def main(a):
    con = sqlite3.connect(DB, timeout=30)
    con.row_factory = sqlite3.Row
    R = _records(con)
    since = a[a.index("--from") + 1] if "--from" in a else "2026-09-01"
    until = a[a.index("--to") + 1] if "--to" in a else "9999-12-31"
    if not all(re.fullmatch(r"\d{4}-\d\d-\d\d", x) for x in (since, until)):
        print("--from and --to need a date like 2026-12-14"); return 2
    if "--back" in a:
        n = 0
        for r in con.execute("SELECT row_id, before_json, after_json FROM audit_log WHERE action='s1412_xray_shown' ORDER BY rowid DESC").fetchall():
            b, z = json.loads(r["before_json"]), json.loads(r["after_json"])
            if not ("--from" not in a or b["day"] >= since) or b["day"] > until:
                continue
            if R.s1042_move(con, r["row_id"], z["clinic_id"], b["clinic_id"], "system", "S1412 --back"):
                con.execute("UPDATE record_file SET day=?, file_name=? WHERE id=?", (b["day"], b["file_name"], r["row_id"])); n += 1
        con.commit(); print("moved back: %d" % n); return 0
    if "--move" in a and "--from" not in a:
        print("--move needs --from"); return 2
    rows, moved = found(R, con, since, until), 0
    for r, to, day in rows:
        say = "photo %d . %s . filed under %s . belongs to %s" % (r["id"], r["day"], r["clinic_id"], to or "NOT CERTAIN - a person decides")
        if "--move" in a and to:
            if R.s1042_move(con, r["id"], r["clinic_id"], to, "system", VIA):
                nm = R._safe((R.person(con, to) or {}).get("name") or "")
                k = con.execute("SELECT COUNT(*) FROM record_file WHERE kind='xray' AND state='ok' AND clinic_id=? AND day=? AND id<>?", (to, day, r["id"])).fetchone()[0]
                new = " · ".join(x for x in (day, to, nm, "X-ray %d" % (k + 1)) if x) + R._xray_ext(r["orig_name"])
                con.execute("UPDATE record_file SET day=?, file_name=? WHERE id=?", (day, new, r["id"]))
                con.execute("INSERT INTO audit_log(table_name, row_id, action, before_json, after_json, by_whom, at) VALUES (?,?,?,?,?,?,?)",
                            ("record_file", r["id"], "s1412_xray_shown", json.dumps({"clinic_id": str(r["clinic_id"]), "day": r["day"], "file_name": r["file_name"]}),
                             json.dumps({"clinic_id": to, "day": day, "file_name": new}), "system", R._stamp()))
                moved += 1; say += " . MOVED"
            else:
                say += " . not moved (it changed meanwhile)"
        print(say)
    con.commit()
    print("%s %d under another patient's ID from %s%s . certain %d . moved %d" % (KIT, len(rows), since, (" to " + until) if "--to" in a else "", sum(1 for x in rows if x[1]), moved))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main(sys.argv[1:]))
