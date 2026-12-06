#!/usr/bin/env python3
"""walk_s1128.py -- S1128_FILM_ADD_SAFE on a COPY of the finance database through a test Flask app (xray_film.init mounts xray_place).
The scene (the 06-Dec nightly copy): the last count Fri 04-Dec (8x10 17, 11x14 110); 27 films of 8x10 on the slips since; Sun 06-Dec
09:00, no count today. The staff morning count page and his carry one amber line for 8x10 and its new-box tick set; 11x14 untouched;
his film log's correction form ignores Enter; 'no count' names the Add button; after the count is saved the hint is gone.
Usage: walk_s1128.py <new root> <ref root> <database copy> <scratch>     Prints one line per check and RESULT S1128 n/m."""
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import html

CLOCK = {"A": "2026-12-06T09:00:00"}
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
    app = Flask("walk_s1128")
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
    WARN = re.compile(r"<div class='warn'>[^<]*(?:<b>\d+</b>[^<]*)?</div>")

    def card(h, k):
        m = re.search(r"<div class='card'><div class='ch'><b class='sz'>%s film</b>.*?</div>(?=<div class='card'>|<form id='cf')" % k, h, re.S)
        return m.group(0) if m else ""

    with app.test_request_context("/"):
        con = getdb()
        XF._ensure(con)
        e = XF.s1123_estimate(con, "8x10", XF._today()) if hasattr(XF, "s1123_estimate") else None
        res["exp"] = {k: e[k] for k in ("count_left", "billed", "wasted", "est", "boxes")} if e else None
    code, h = get("shavez", "/finance/slips/film/subah")
    res["st_code"] = code
    res["st8"], res["st11"] = card(h, "8×10"), card(h, "11×14")
    res["st_rest"] = H(WARN.sub("", h).replace(" form='cf' checked>", " form='cf'>"))
    code, h = get("manoj", "/finance/slips/film/subah")
    res["ow_code"] = code
    res["ow8"] = card(h, "8×10")
    code, h = get("manoj", "/finance/slips/film/log")
    res["log_code"], res["log_enter"] = code, "event.key==='Enter'" in h
    code, h = get("manoj", "/finance/slips/xray?tab=film")
    res["tab_code"], res["tab_enter"] = code, "event.key==='Enter'" in h
    res["tab_btn"] = "Add as a missing morning" in h
    res["why_opt"] = "<option value='newbox'>first film of a new box</option>" in h
    res["waste_nb"] = post("manoj", "/finance/slips/film/owner/waste", {"op": "add", "day": "2026-12-05", "size": "8x10", "films": "1",
                                                                        "why": "newbox"})
    code, h = get("manoj", "/finance/slips/xray?tab=film&msg=nocount")
    res["nocount_add"] = "no count on that day to correct -- for a morning nobody counted" in h
    code, h = get("shavez", "/finance/slips/film/log")
    res["st_log_enter"] = "event.key==='Enter'" in h
    code, h = get("shavez", "/finance/slips/film/subah?msg=boxlow&what=8x10&v_8x10=10&v_11x14=110")
    res["boxlow8"] = card(h, "8×10")
    res["save"] = post("shavez", "/finance/slips/film/subah", {"c_8x10": str((res.get("exp") or {}).get("est", 140)), "c_11x14": "110",
                                                               "newbox_8x10": "1"})
    code, h = get("shavez", "/finance/slips/film/subah")
    res["after8"] = card(h, "8×10")
    res["errs"] = [l for l in sys.stderr.getvalue().splitlines() if ("Traceback" in l or "NOT drawn" in l or "NOT mounted" in l or "Error" in l) and "proc_place" not in l][:5]
    res["mounted"] = "xray_film mounted S1128" in sys.stderr.getvalue()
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
    for x in (dn, dr):                         # hold the scene still: the last count Fri 04-Dec; later counts and wastage off (copy only)
        c = sqlite3.connect(x)
        c.execute("DELETE FROM xf_count WHERE day>='2026-12-05'")
        c.execute("DELETE FROM xf_save WHERE day>='2026-12-05'")
        try:
            c.execute("UPDATE xf_waste SET void=1 WHERE day>='2026-12-05'")
        except sqlite3.Error:
            pass
        c.commit()
        c.close()
    A, RA = run(new, dn, "A"), run(ref, dr, "A")
    ok = tot = 0

    def chk(name, cond, why=""):
        nonlocal ok, tot
        tot += 1
        ok += 1 if cond else 0
        print("%s %s%s" % ("PASS" if cond else "FAIL", name, ("  -- " + str(why)[:300]) if (why and not cond) else ""))

    for nm, x in (("A", A), ("ref A", RA)):
        if x.get("fail"):
            print("HALF %s failed: %s" % (nm, x["fail"][:700]))
    s8, s11 = A.get("st8", ""), A.get("st11", "")
    ex = A.get("exp") or {}
    chk("W00 the scene: last count Fri 04-Dec 17 left, the slips since run past it (a box taken as fitted)",
        ex.get("count_left") == 17 and (ex.get("boxes") or 0) >= 1, ex)
    chk("W01 staff page 200; 8x10: one amber line (17 left, the slips since, the worked-out figure) and the new-box tick set",
        A.get("st_code") == 200 and s8.count("class='warn'") == 1 and ("17 bachi thi, %s film parchi par" % ex.get("billed")) in s8
        and ("<b>%s</b>" % ex.get("est")) in s8 and "name='newbox_8x10' value='1' form='cf' checked>" in s8, s8[:600])
    chk("W02 11x14: no line, the tick not set", "class='warn'" not in s11 and " checked" not in s11, s11[:400])
    chk("W03 the page apart from the line and the tick byte-equal to the live code", A.get("st_rest") == RA.get("st_rest"), "")
    chk("W04 the control: the live page has no line and no tick", "class='warn'" not in RA.get("st8", "x") and " checked" not in RA.get("st8", "x"),
        RA.get("st8", "")[:300])
    chk("W05 his morning count page: the line in English", A.get("ow_code") == 200 and "By the slips a new box has gone in (17 were left, %s films" % ex.get("billed")
        in A.get("ow8", "") and " checked>" in A.get("ow8", ""), A.get("ow8", "")[:500])
    chk("W06 his film log (the X-rays tab; its own address sends him there): Enter ignored on the correction form, the Add button there",
        A.get("log_code") in (200, 302) and A.get("tab_code") == 200 and A.get("tab_enter") and A.get("tab_btn") and not RA.get("tab_enter"),
        "%s %s %s %s %s" % (A.get("log_code"), A.get("log_enter"), A.get("tab_code"), A.get("tab_enter"), A.get("tab_btn")))
    chk("W07 'no count on that day' names Add as a missing morning; the control's does not", A.get("nocount_add") and not RA.get("nocount_add"),
        "%s %s" % (A.get("nocount_add"), RA.get("nocount_add")))
    chk("W08 staff film log carries no Enter guard", not A.get("st_log_enter"), "")
    chk("W09 once today's count is saved (140 with the tick) the line is gone",
        "msg=saved" in (A.get("save") or [0, ""])[1] and "class='warn'" not in A.get("after8", "x") and "Order" not in "", A.get("save"))
    chk("W11 a refusal page (boxlow) as S980 drew it: no line, the tick not set again", "class='warn'" not in A.get("boxlow8", "x")
        and " checked>" not in A.get("boxlow8", "x") and "value='10'" in A.get("boxlow8", ""), A.get("boxlow8", "")[:400])
    chk("W12 wastage reason 'first film of a new box' offered and saved; the control refuses it",
        A.get("why_opt") and "msg=saved" in (A.get("waste_nb") or [0, ""])[1] and "msg=bad" in (RA.get("waste_nb") or [0, ""])[1],
        "%s %s %s" % (A.get("why_opt"), A.get("waste_nb"), RA.get("waste_nb")))
    chk("W10 mounted S1128, no error", A.get("mounted") and not A.get("errs"), "%s %s" % (A.get("mounted"), A.get("errs")))
    print("RESULT S1128 %d/%d" % (ok, tot))


if __name__ == "__main__":
    main()
