"""walk_s1002 -- kit S1002_XRAY_NO_SLIP. Made-up X-ray photos, slips and film counts on FUTURE days of a COPY of the nightly
database, IDs made at run time; prints pass / fail and counts only (no patient data). Usage: walk_s1002.py <codedir> <db> <tag> [scratch]"""
import json, os, random, sqlite3, sys, tempfile
code, dbsrc, side = sys.argv[1], sys.argv[2], sys.argv[3]
tmpd = sys.argv[4] if len(sys.argv) > 4 else tempfile.mkdtemp()
D, Y = "2026-12-28", "2026-12-27"                          # a Monday, and the Sunday before it
os.environ.update(TZ="Asia/Kolkata", XNS_NOW=D + "T16:20:00", SLIP_NOW=D + "T16:20:00", EVCHK_NOW=D + "T16:20:00")
sys.path.insert(0, code)
os.chdir(code)
work = os.path.join(tmpd, "walk1002_%s.db" % side)
_s = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(dbsrc), uri=True)
con = sqlite3.connect(work)
_s.backup(con)
_s.close()
con.row_factory = sqlite3.Row
res = []


def ok(name, cond):
    res.append((name, bool(cond)))
    print("%s  %s" % ("PASS" if cond else "FAIL", name))


try:
    import xray_noslip as XN
    import check_screens as CS
    import xray_film as XF
    CS._rec()
except Exception as ex:                                   # noqa: BLE001
    ok("the module is here (%s)" % type(ex).__name__, False)
    print("RESULT %s 0/1" % side)
    sys.exit(0)
base = random.randint(900000, 989000)
seq = [0]


def nid():
    seq[0] += 1
    return str(base + seq[0])


sno = [9700]


def slip(day, series, cid, items=(), state="ok"):
    sno[0] += 1
    sid = con.execute("INSERT INTO slip (series, slip_no, day, clinic_id, no_id_name, is_new, name_seen, state, note, paid_mode, logged_by, "
                      "logged_at, updated_by, updated_at) VALUES (?,?,?,?,'',0,?,?,'','cash','walk',?,'walk',?)",
                      (series, sno[0], day, cid, "Walk %s" % cid[-2:], state, day + " 10:00:00", day + " 10:00:00")).lastrowid
    for k, (kind, price) in enumerate(items):
        con.execute("INSERT INTO slip_item (slip_id, kind, service_id, name, side, price_p, sort, discount_p) VALUES (?,?,NULL,?,?,?,?,0)",
                    (sid, kind, "Walk view %d" % k, "R", price, k))
    return sid


pn = [0]


def photo(day, cid, hm, state="done", action="file", study="Knee AP/Lat"):
    pn[0] += 1
    src = "walk1002src%d_%d" % (base, pn[0])
    fid = None
    if state == "done":
        fid = con.execute("INSERT INTO record_file (clinic_id, kind, day, drive_id, file_name, source, source_ref, state, added_by, added_at) "
                          "VALUES (?,?,?,?,?,?,?,'ok','walk',?)", (cid, "xray", day, "walkdrive%d" % pn[0], "walk · %s" % study,
                                                                   "xray_inbox", src, day + " " + hm + ":00")).lastrowid
    con.execute("INSERT INTO xray_filing (src_id, orig_name, file_time, action, clinic_id, day, file_id, state, verdict, planned_at) "
                "VALUES (?,?,?,?,?,?,?,?,'walk',?)", (src, "%s · %s.jpg" % (cid, study), day + " " + hm + ":00", action, cid, day, fid, state,
                                                      day + " " + hm + ":00"))
    return src


p1, p2, p3, p4, p5, p6, p7, p8, p9, p10, p11, q11, p12, p13, p14 = (nid() for _ in range(15))
slip(D, "opd", p1); photo(D, p1, "15:48")                                    # A, OPD today
slip(D, "xp", p2, [("xray", 40000)]); photo(D, p2, "11:10")                  # has its slip
slip("2026-12-01", "opd", p3); s3 = photo(D, p3, "12:05", state="check")     # waiting in the check folder, a known ID on it
photo(Y, p4, "19:40")                                                        # yesterday evening's photo
slip(Y, "xp", p5, [("xray", 40000)]); photo(D, p5, "00:30")                  # slip the day before
photo(D, p6, "13:00"); photo(D, p6, "13:01", study="Knee Lat")               # two photos, one card
photo(D, p7, "14:00")
CS._write(con, "nx:%s:%s" % (D, p7), "xray_noslip", p7, "charged_elsewhere", "walk", {"user": "manoj"})   # answered on his list
photo(D, p8, "14:30")
con.execute("INSERT INTO clinic_day_line (business_date, section, sn, patient, clinic_id, amount_p, mode, shift, gateway_ref) "
            "VALUES (?,?,?,?,?,?,?,?,?)", (D, "xray", 1, "Walk", p8, 40000, "Cash", "", ""))
photo(Y, p9, "18:00"); slip(D, "xp", p9, [("xray", 40000)])                 # yesterday's photo, its slip dated today
s10 = photo(D, p10, "10:00"); con.execute("UPDATE record_file SET state='void' WHERE source_ref=?", (s10,))   # filed, then voided
s11 = photo(D, p11, "10:30", state="check")                                  # its ID fixed on Check karein to q11
CS._write(con, "xf:" + s11, "xray_file", p11, "id_fixed", q11, {"user": "shavez"})
s12 = photo(D, p12, "10:40", state="check")
CS._write(con, "xf:" + s12, "xray_file", p12, "not_xray", "", {"user": "shavez"})
con.execute("INSERT INTO patient_ref (clinic_id, name) VALUES (?,?)", (p13, "Walk <i>")); photo(D, p13, "10:50")
s14 = photo(Y, p14, "19:50", state="check"); slip("2026-12-01", "opd", p14)  # yesterday's waiting photo (a free X-ray below)
photo(D, "", "15:00")                                                        # no ID: Check karein's own
photo(D, p1, "15:49", state="dup", action="dup")
con.commit()
U = {"user": "shavez", "roles": ["maker"]}
try:
    k = lambda d, c: "xn:%s:%s" % (d, c)
    n_tab = con.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0]
    h = XN.box_inner(con, False)
    ok("F-303: the box reads with no table of its own and creates none",
       con.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0] == n_tab and not XN._has(con, "xray_noslip_answer"))
    A = {c["key"]: c for c in XN.photo_cards(con, D)}
    WANT = {k(D, p1), k(D, p3), k(Y, p4), k(D, p6), k(D, p8), k(D, q11), k(D, p13), k(Y, p14)}
    ok("card A: the patients with a photo and no X-ray slip (%d)" % len(A), set(A) == WANT)
    ok("card A: a slip the day before, that day or the day after clears it", k(D, p2) not in A and k(D, p5) not in A and k(Y, p9) not in A)
    ok("card A: answered on his list, voided, not an X-ray -> not here", k(D, p7) not in A and k(D, p10) not in A and k(D, p12) not in A)
    ok("card A: Check karein's fixed ID is the card's patient", k(D, p11) not in A and k(D, q11) in A)
    ok("card A: two photos, one card", A.get(k(D, p6), {}).get("photos") == 2 and "Knee Lat" in A.get(k(D, p6), {}).get("study", ""))
    ok("card A: what Docterz shows", A.get(k(D, p1), {}).get("dz") == "opd" and A.get(k(D, p3), {}).get("dz") == "" and A.get(k(D, p8), {}).get("dz") == "xray")
    ok("card A: a waiting photo is marked so", A.get(k(D, p3), {}).get("parked") == [s3])
    ok("the box: heading, count, summary", "X-ray hua, parchi nahi" in h and ">8</span>" in h and "Aaj: X-ray photo" in h)
    ok("the box: the taps; no Free X-ray where Docterz billed it", h.count('data-act="slip"') == 8 and h.count('data-act="free"') == 7
       and h.count('data-act="other"') == 8)
    vis = __import__("re").sub(r"<[^>]*>", " ", h)
    ok("the box: yesterday's photo says Kal; the ID is masked; a name escaped", "Kal (27-12)" in h and ("ID …" + p1[-4:]) in h and p1 not in vis
       and "Walk &lt;i&gt;" in h and "Walk <i>" not in h)
    ok("the owner's English box", "X-ray taken, no slip" in XN.box_inner(con, True))
    m = XN.answer(con, U, k(D, p1), "other")
    rc = dict(con.execute("SELECT key, answer FROM record_check WHERE key IN (?,?)", ("nx:%s:%s" % (D, p1), "xb:%s:%s" % (D, p1))).fetchall())
    ok("'Kisi aur parchi ka hai': written here and on his lists", "band" in m and rc.get("nx:%s:%s" % (D, p1)) == "charged_elsewhere"
       and rc.get("xb:%s:%s" % (D, p1)) == "other_slip" and k(D, p1) not in {c["key"] for c in XN.photo_cards(con, D)})
    try:
        XN.answer(con, U, k(D, p1), "free")
        ok("a second answer is refused", False)
    except XN.AnswerError:
        ok("a second answer is refused", True)
    XN.answer(con, U, k(D, p3), "free")
    rc = {r[0]: (r[1], r[2]) for r in con.execute("SELECT key, answer, note FROM record_check WHERE key IN (?,?,?,?)",
                                                    ("xf:" + s3, "pg:" + s3, "nx:%s:%s" % (D, p3), "xb:%s:%s" % (D, p3)))}
    ok("'Free X-ray' on a waiting photo: filed under the patient, explained as free, his lists closed",
       rc.get("xf:" + s3) == ("id_fixed", p3) and (rc.get("pg:" + s3) or ("",))[0] == "explained"
       and (rc.get("nx:%s:%s" % (D, p3)) or ("",))[0] == "free_xray" and (rc.get("xb:%s:%s" % (D, p3)) or ("",))[0] == "free_xray")
    ok("his lists and Shavez's Check karein drop them", not [i for i in CS.nox_items(con) if i["key"] in ("nx:%s:%s" % (D, p1), "nx:%s:%s" % (D, p3))]
       and not [i for i in CS.xbill_items(con) if i["key"] in ("xb:%s:%s" % (D, p1), "xb:%s:%s" % (D, p3))])
    for bad in ((k(D, p6), "spoilt"), ("xn:2026-12-28:1", "free"), (k(D, p2), "free"), (k(D, p8), "free")):
        try:
            XN.answer(con, U, bad[0], bad[1])
            ok("a wrong answer is refused (%s %s)" % (bad[1], bad[0][-2:]), False)
        except XN.AnswerError:
            ok("a wrong answer is refused (%s %s)" % (bad[1], bad[0][-2:]), True)
    try:
        XN.answer(con, {}, k(D, p6), "free")
        ok("no login: refused", False)
    except XN.AnswerError:
        ok("no login: refused", True)
    _w0 = CS._write

    def _boom(*a, **kw):
        raise RuntimeError("walk")
    CS._write = _boom
    try:
        XN.answer(con, U, k(D, p13), "free")
        ok("a list that cannot be told: the answer is not written either", False)
    except XN.AnswerError:
        ok("a list that cannot be told: the answer is not written either",
           con.execute("SELECT COUNT(*) FROM xray_noslip_answer WHERE key=?", (k(D, p13),)).fetchone()[0] == 0)
    CS._write = _w0
    slip(D, "xp", p6, [("xray", 40000)])
    con.commit()
    ok("the slip written: the card goes by itself", k(D, p6) not in {c["key"] for c in XN.photo_cards(con, D)})
    # --- card B: the morning counts of Y and D
    sl = XF.slip_films(con, Y, Y)
    on = sum(sl.values())
    used = on + 3
    for day, a, b in ((Y, 120, 120), (D, 120 - used, 120)):
        sv = con.execute("INSERT INTO xf_save (day, kind, saved_at, saved_by) VALUES (?,?,?,?)", (day, "count", day + " 09:30:00", "walk")).lastrowid
        for size, v in (("8x10", a), ("11x14", b)):
            con.execute("INSERT INTO xf_count (save_id, day, size, remaining, saved_at, saved_by) VALUES (?,?,?,?,?,?)",
                        (sv, day, size, v, day + " 09:30:00", "walk"))
    con.commit()
    B = XN.film_card(con, D)
    ok("card B: more films than slips -> one card (%s)" % (B and B["extra"]), B is not None and B["extra"] == 3 and B["p"] == Y)
    XN.answer(con, U, k(Y, p14), "free")
    B = XN.film_card(con, D)
    ok("card B: a Free X-ray counts one film, once (here and on Check karein)", B is not None and B["extra"] == 2 and B["free"] == 1)
    XN.answer(con, U, k(Y, p4), "free")
    B = XN.film_card(con, D)
    ok("card B: a second Free X-ray, another film", B is not None and B["extra"] == 1 and B["free"] == 2)
    h = XN.box_inner(con, False)
    ok("card B words", "Kal (27-12): 1 film zyada lagi" in h and "Subah ki film ginti se: %d film lagi" % used in h)
    os.environ["XNS_NOW"] = "2026-12-29T09:00:00"
    hb = XN.box_inner(con, False)
    ok("card B the morning after: the day by its date, not 'Kal'", "27-12: 1 film zyada lagi" in hb and "Kal (27-12): 1 film" not in hb)
    os.environ["XNS_NOW"] = D + "T16:20:00"
    XN.answer(con, U, B["key"], "spoilt")
    ok("card B answered once: gone", XN.film_card(con, D) is None)
    os.environ["XNS_ON"] = "0"
    ok("XNS_ON=0: no box", XN.box_inner(con, False) == "")
    os.environ.pop("XNS_ON")
    # --- the desk itself: the page and the two doors, through Flask
    from flask import Flask
    import parchi_desk as PD
    app = Flask("walk1002")
    app.secret_key = "walk"
    PD.init(app, lambda: con, lambda *a, **kw: ({"user": "shavez", "roles": ["maker"]}, None), None, "slips")
    cl = app.test_client()
    pg = cl.get("/finance/slips/desk").get_data(as_text=True)
    ok("the desk page carries the box", 'id="xnsw"' in pg and "X-ray hua, parchi nahi" in pg and 'id="xnsm"' in pg)
    r = cl.get(XN.API).get_json()
    ok("the box's door answers, with today", r and r.get("ok") is True and "X-ray hua" in r.get("html", "") and r.get("today") == D)
    r = cl.post(XN.API + "/answer", json={"key": k(D, q11), "act": "other"}).get_json()
    ok("the answer door writes", r and r.get("ok") is True and r.get("msg"))
    r = cl.post(XN.API + "/answer", json={"key": "zz:1", "act": "free"}).get_json()
    ok("the answer door refuses a strange key", r and r.get("ok") is False)
except Exception as ex:                                   # noqa: BLE001
    import traceback
    traceback.print_exc()
    ok("the walk ran (%s: %s)" % (type(ex).__name__, str(ex)[:80]), False)
n = sum(1 for _n, v in res if v)
print("RESULT %s %d/%d" % (side, n, len(res)))
con.close()
os.remove(work)
