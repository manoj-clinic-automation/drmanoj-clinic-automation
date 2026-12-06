#!/usr/bin/env python3
"""walk_s1123.py -- S1123_FILM_ESTIMATE on a COPY of the finance database through a test Flask app (xray_film.init mounts
xray_place; clinic_lists beside). The scene: the last morning count Fri 04-Dec (8x10 17, 11x14 110), 9 + 18 films of 8x10 on the slips
Fri + Sat, a new 8x10 box fitted on Saturday, nobody counted Saturday.
  A  Sun 06-Dec 12:00 -- Today worked out; his 'Add as a missing morning' for Sat 05-Dec (8 / 109); its refusals; the film log card.
  B  Mon 07-Dec 09:30 on A's database -- Shavez's morning count with the new-box tick (140 / 109): the count is the record again.
Usage: walk_s1123.py <new root> <ref root> <database copy> <scratch>     (a root holds finance/)
Each (root, stage) runs in its own process. Prints one line per check and RESULT S1123 n/m."""
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import html

CLOCK = {"A": "2026-12-06T12:00:00", "B": "2026-12-07T09:30:00"}
CARD = re.compile(r"<section class='xp-card' aria-label='(8×10|11×14) film'>.*?</section>", re.S)
MONTH = re.compile(r"<section class='xp-card xp-span2' aria-label='The month from the 1st'>.*?</section>", re.S)
H = lambda s: hashlib.md5((s or "").encode("utf-8")).hexdigest()  # noqa: E731


def text(h):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h or ""))).strip()


def half(root, db, stage, now):
    os.environ.update({"TZ": "Asia/Kolkata", "XRAYFILM_NOW": now, "CLINICLISTS_NOW": now, "SLIP_NOW": now})
    sys.path.insert(0, os.path.join(root, "finance"))
    import io
    sys.stderr = io.StringIO()
    from flask import Flask, g, jsonify, request  # noqa: PLC0415
    app = Flask("walk_s1123")
    app.testing = True

    def getdb():
        if "db" not in g:
            g.db = sqlite3.connect(db, timeout=30)
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def _close(_e):
        c = g.pop("db", None)
        if c is not None:
            c.close()

    def require(*roles, unit="slips"):
        u = request.headers.get("X-User", "")
        have = {r["role"] for r in getdb().execute("SELECT role FROM unit_role WHERE unit=? AND username=? AND active=1", (unit, u))}
        if not have.intersection(roles):
            return None, (jsonify(ok=False, error="not_permitted"), 403)
        return {"user": u, "role": "doctor" if u in ("manoj", "bhawna") else "staff", "roles": sorted(have)}, None

    def audit(*_a, **_k):
        return None

    import xray_film as XF  # noqa: PLC0415
    import clinic_lists  # noqa: PLC0415
    XF.init(app, getdb, require, audit, unit="slips")
    clinic_lists.init(app, getdb, require, audit, unit="slips")
    c = app.test_client()

    def get(u, p):
        r = c.get(p, headers={"X-User": u})
        return r.status_code, r.get_data(as_text=True)

    def post(u, p, data):
        r = c.post(p, data=data, headers={"X-User": u})
        return r.status_code, r.headers.get("Location", "")

    def nsave(day):
        con = sqlite3.connect(db)
        n = con.execute("SELECT COUNT(*) FROM xf_save WHERE day=?", (day,)).fetchone()[0]
        con.close()
        return n

    def cards(h):
        return {m.group(1): text(m.group(0)) for m in CARD.finditer(h)}

    def rest(h):
        return H(MONTH.sub("", CARD.sub("", h)))

    res = {"stage": stage}
    if stage == "A":
        code, h = get("manoj", "/finance/slips/xray?tab=today")
        res.update(today_code=code, cards0=cards(h), rest0=rest(h))
        res["staff_today"] = get("shavez", "/finance/slips/xray?tab=today")[0]
        with app.test_request_context("/"):
            con = getdb()
            XF._ensure(con)
            res["exp8"] = {k: v for k, v in (XF.s1123_estimate(con, "8x10", XF._today()) or {}).items() if k != "avg"} if hasattr(XF, "s1123_estimate") else None
            res["sl"] = {k: int(XF.slip_films(con, "2026-12-04", "2026-12-06").get(k) or 0) for k in XF.SIZE_KEYS}
            res["last"] = {k: dict(XF.readings(con, k, XF._today())[-1]) for k in XF.SIZE_KEYS}
        n0 = nsave("2026-12-05")
        res["add_staff"] = post("shavez", "/finance/slips/film/owner/countadd", {"day": "2026-12-05", "c_8x10": "8", "c_11x14": "109"})
        res["n_after_staff"] = nsave("2026-12-05")
        res["add_today"] = post("manoj", "/finance/slips/film/owner/countadd", {"day": "2026-12-06", "c_8x10": "8", "c_11x14": "109"})
        res["n_today"] = nsave("2026-12-06")
        res["add"] = post("manoj", "/finance/slips/film/owner/countadd", {"day": "2026-12-05", "c_8x10": "8", "c_11x14": "109"})
        res["n_after_add"] = nsave("2026-12-05")
        res["add_again"] = post("manoj", "/finance/slips/film/owner/countadd", {"day": "2026-12-05", "c_8x10": "9", "c_11x14": "109"})
        res["n_after_again"] = nsave("2026-12-05")
        res["n0"] = n0
        code, h = get("manoj", "/finance/slips/xray?tab=today")
        res.update(today_code2=code, cards1=cards(h), rest1=rest(h))
        code, h = get("manoj", "/finance/slips/xray?tab=film")
        res["film_code"] = code
        res["film_btn"] = "Add as a missing morning" in h
        res["film_added"] = "added (a missing morning)" in h
        code, h = get("manoj", "/finance/slips/xray?tab=film&msg=s1123exists")
        res["msg_exists"] = "already has a count" in h
        with app.test_request_context("/"):
            con = getdb()
            res["spans_after"] = [{"p": x["p"], "q": x["q"], "gap": x["gap"]} for x in XF.log_spans(con, XF._today())[0] if x["p"] >= "2026-12-03"]
        # review (S1123 cold review): the refusals that guard the log, then the amber line on a raised order.days
        import datetime as _dt  # noqa: PLC0415
        with app.test_request_context("/"):
            con = getdb()
            cf = XF.setting(con, "count.from")
            have = {r[0] for r in con.execute("SELECT DISTINCT day FROM xf_count")}
        free = [d for d in ((_dt.date(2026, 12, 4) - _dt.timedelta(days=i)).isoformat() for i in range(1, 40)) if d >= cf and d not in have]
        res["free"] = free[:2]
        res["bad_date"] = post("manoj", "/finance/slips/film/owner/countadd", {"day": "2026-11-31", "c_8x10": "8", "c_11x14": "109"})
        res["n_bad"] = nsave("2026-11-31")
        res["early"] = post("manoj", "/finance/slips/film/owner/countadd", {"day": "2025-01-01", "c_8x10": "8", "c_11x14": "109"})
        res["n_early"] = nsave("2025-01-01")
        if len(free) >= 2:
            res["low"] = post("manoj", "/finance/slips/film/owner/countadd", {"day": free[0], "c_8x10": "1", "c_11x14": "1"})
            res["n_low"] = nsave(free[0])
            cw = sqlite3.connect(db)
            sid = cw.execute("INSERT INTO xf_save (day, saved_at, saved_by, kind) VALUES (?, 'walk', 'walk', 'count')", (free[1],)).lastrowid
            for k in ("8x10", "11x14"):
                cw.execute("INSERT INTO xf_count (save_id, day, size, remaining, saved_at, saved_by, void) VALUES (?,?,?,?,'walk','walk',1)",
                           (sid, free[1], k, 50))
            cw.commit()
            cw.close()
            res["void"] = post("manoj", "/finance/slips/film/owner/countadd", {"day": free[1], "c_8x10": "50", "c_11x14": "50"})
            res["n_void"] = nsave(free[1])
        cw = sqlite3.connect(db)
        rid = cw.execute("INSERT INTO xf_setting (key, value, set_at, set_by) VALUES ('order.days', '200', 'walk', 'walk')").lastrowid
        cw.commit()
        code, h = get("manoj", "/finance/slips/xray?tab=today")
        res["cards_due"] = cards(h)
        res["due_raw"] = "<span class='xp-chip bad'>" in (CARD.search(h).group(0) if CARD.search(h) else "") and "<div class='xp-bar bad'" in h
        cw.execute("DELETE FROM xf_setting WHERE id=?", (rid,))
        cw.commit()
        cw.close()
        code, h = get("manoj", "/finance/slips/xray?tab=film&msg=s1123void")
        res["msg_void"] = "Un-void" in h
    else:
        res["subah"] = post("shavez", "/finance/slips/film/subah", {"c_8x10": "140", "c_11x14": "109", "newbox_8x10": "1"})
        code, h = get("manoj", "/finance/slips/xray?tab=today")
        res.update(today_code=code, cards=cards(h))
        with app.test_request_context("/"):
            con = getdb()
            st = XF.size_state(con, "8x10", XF._today())
            res["spare8"] = st["spare"]
            res["loads8"] = st["loads"][-2:]
            res["spans"] = [{"p": x["p"], "q": x["q"], "gap": x["gap"], "machine": x["machine"]} for x in XF.log_spans(con, XF._today())[0]
                            if x["p"] >= "2026-12-03"]
            res["est8"] = XF.s1123_estimate(con, "8x10", XF._today()) if hasattr(XF, "s1123_estimate") else "none"
    res["errs"] = [l for l in sys.stderr.getvalue().splitlines() if "Traceback" in l or "NOT drawn" in l or "Error" in l][:5]
    return res


def run(root, db, stage):
    p = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--half", root, db, stage, CLOCK[stage]],
                       capture_output=True, text=True, timeout=600)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        return {"fail": (p.stdout[-400:] + p.stderr[-900:])}


def copy(src, dst):
    if os.path.exists(dst):
        os.remove(dst)
    s, d = sqlite3.connect("file:%s?mode=ro" % src, uri=True), sqlite3.connect(dst)
    s.backup(d)
    s.close()
    d.close()


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "--half":
        print(json.dumps(half(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]), default=str))
        return
    new, ref, db, scr = [os.path.abspath(a) for a in sys.argv[1:5]]
    os.makedirs(scr, exist_ok=True)
    dn, dr = os.path.join(scr, "new.db"), os.path.join(scr, "ref.db")
    copy(db, dn)
    copy(db, dr)
    A, RA = run(new, dn, "A"), run(ref, dr, "A")
    B = run(new, dn, "B")
    ok = tot = 0

    def chk(name, cond, why=""):
        nonlocal ok, tot
        tot += 1
        ok += 1 if cond else 0
        print("%s %s%s" % ("PASS" if cond else "FAIL", name, ("  -- " + str(why)[:300]) if (why and not cond) else ""))

    for nm, x in (("A", A), ("ref A", RA), ("B", B)):
        if x.get("fail"):
            print("HALF %s failed: %s" % (nm, x["fail"][:700]))
    sc = A.get("cards0") or {}
    c8, c11 = sc.get("8×10", ""), sc.get("11×14", "")
    last = A.get("last") or {}
    sl = A.get("sl") or {}
    chk("W01 the scene: last count Fri 04-Dec 17 / 110; slips since 27 / 1",
        last.get("8x10", {}).get("day") == "2026-12-04" and last.get("8x10", {}).get("left") == 17 and last.get("11x14", {}).get("left") == 110
        and sl.get("8x10") == 27 and sl.get("11x14") == 1, "%s %s" % (last, sl))
    chk("W02 Today 200 for him; staff refused", A.get("today_code") == 200 and A.get("staff_today") == 403, "%s %s" % (A.get("today_code"), A.get("staff_today")))
    chk("W03 8x10 card: about 140 left now, a new box likely, no spare box", "about 140 films left now" in c8 and
        "A new box has likely gone in" in c8 and "no spare box" in c8 and "Worked out from the count of Fri 04-Dec (17 left) and 27 films on the slips since" in c8, c8)
    chk("W04 11x14 card: about 109 left now, no new-box line", "about 109 films left now" in c11 and "new box" not in c11.lower().replace(
        "write wasted films", ""), c11)
    chk("W05 the page outside the size cards and month card byte-equal to the live code", A.get("rest0") == RA.get("rest0"), "")
    chk("W06 the old cards were the count's (control shape: 17 / 110 in the machine)",
        "17 films left in the machine" in (RA.get("cards0") or {}).get("8×10", "") and
        "110 films left in the machine" in (RA.get("cards0") or {}).get("11×14", ""), RA.get("cards0"))
    chk("W07 staff cannot add a count", A.get("n_after_staff") == A.get("n0") == 0, "%s %s" % (A.get("add_staff"), A.get("n_after_staff")))
    chk("W08 today's morning refused (s1123today), nothing written", (A.get("add_today") or [0, ""])[1].endswith("msg=s1123today")
        and A.get("n_today") == 0, A.get("add_today"))
    chk("W09 Sat 05-Dec added: one save, sent back to the log", A.get("n_after_add") == 1 and (A.get("add") or [0, ""])[0] == 302
        and "msg=saved" in (A.get("add") or [0, ""])[1], A.get("add"))
    chk("W10 a second add for the same day refused (s1123exists), nothing written", A.get("n_after_again") == 1 and
        (A.get("add_again") or [0, ""])[1].endswith("msg=s1123exists"), A.get("add_again"))
    s1 = A.get("cards1") or {}
    chk("W11 after the add: 8x10 worked from Saturday's count (8 - 18 -> a new box, about 140)",
        "Worked out from the count of Sat 05-Dec (8 left) and 18 films on the slips since" in s1.get("8×10", "") and "about 140" in s1.get("8×10", ""), s1.get("8×10"))
    chk("W12 the film log card has the button; the added morning reads 'added'; the refusal reads plainly",
        A.get("film_code") == 200 and A.get("film_btn") and A.get("film_added") and A.get("msg_exists"),
        "%s %s %s %s" % (A.get("film_code"), A.get("film_btn"), A.get("film_added"), A.get("msg_exists")))
    sp = A.get("spans_after") or []
    chk("W13 Fri 04 -> Sat 05 span: used 9 = billed 9 (8x10), gap 0", any(x["p"] == "2026-12-04" and x["q"] == "2026-12-05" and
                                                                          x["gap"].get("8x10") == 0 for x in sp), sp)
    bc = (B.get("cards") or {}).get("8×10", "")
    chk("W14 Monday's count with the tick: the card is the count again (140 in the machine, no estimate)",
        (B.get("subah") or [0, ""])[1].find("msg=saved") >= 0 and "140 films left in the machine" in bc and "Worked out" not in bc
        and B.get("est8") is None, "%s | %s" % (B.get("subah"), bc))
    sb = B.get("spans") or []
    chk("W15 Monday: the box load on Mon 07-Dec, spare 0, Sat->Mon used 18 = billed 18 (gap 0)",
        "2026-12-07" in (B.get("loads8") or []) and B.get("spare8") == 0 and
        any(x["p"] == "2026-12-05" and x["q"] == "2026-12-07" and x["machine"].get("8x10") == 18 and x["gap"].get("8x10") == 0 for x in sb),
        "%s %s %s" % (B.get("loads8"), B.get("spare8"), sb))
    lo = A.get("low") or [0, ""]
    chk("W17 an impossible date (31-Nov) and a day before the counts began refused, nothing written",
        (A.get("bad_date") or [0, ""])[1].endswith("msg=bad") and A.get("n_bad") == 0 and
        (A.get("early") or [0, ""])[1].endswith("msg=s1123early") and A.get("n_early") == 0, "%s %s" % (A.get("bad_date"), A.get("early")))
    chk("W18 a figure below the next count refused (s1123next); a voided morning refused (s1123void, Un-void named)",
        len(A.get("free") or []) == 2 and lo[1].endswith("msg=s1123next") and A.get("n_low") == 0 and
        (A.get("void") or [0, ""])[1].endswith("msg=s1123void") and A.get("n_void") == 1 and A.get("msg_void"),
        "%s %s %s %s" % (A.get("free"), lo, A.get("void"), A.get("msg_void")))
    cd = (A.get("cards_due") or {}).get("8×10", "")
    chk("W19 worked-out figure due, the count not: chip 'Order may be due', the bar red, the amber line",
        "Order may be due" in cd and "An order may be due" in cd and "No order needed" not in cd and A.get("due_raw"), cd)
    chk("W16 no error at any stage", not (A.get("errs") or B.get("errs")), "%s %s" % (A.get("errs"), B.get("errs")))
    print("RESULT S1123 %d/%d" % (ok, tot))


if __name__ == "__main__":
    main()
