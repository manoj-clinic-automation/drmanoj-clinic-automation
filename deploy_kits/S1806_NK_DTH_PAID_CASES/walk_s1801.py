#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1801.py <to> <live> -- S1801. Made-up data (walk_s1643's own), the real pages by the real lab_door.py, as each login: the DTH staff's discharge entry, the lab's check,
the switch, the refusals, the photos' keeping. With <to> = the old files: red."""
import base64
import os

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "walk_s1643.py"), encoding="utf-8").read()
exec(compile(src[:src.index("\ndef u01():")], "walk_s1643_setup", "exec"))  # noqa: S102 -- the made-up lab and the real pages
P, LAB = "/finance/lab/dth/discharge", "/finance/lab/subah/discharge"
sett("lab.staff.logins", "ranjit,sukhveer,sandeep,surendra")
sett("lab.dth.logins", "sandeep,surendra,ranjit,vikky")
bill(3, "10:00", 31, "MADE UP CASHMAN", (CBC,), "DTH IPD", 300, "6130")
bill(3, "10:10", 32, "MADE UP MIXED", (CBC,), "DTH AYUSHMAN", 500, "6131")
bill(3, "10:20", 34, "MADE UP TWODAYS", (CBC,), "DTH AYUSHMAN", 100, "6132")
bill(1, "10:20", 35, "MADE UP TWODAYS", (CRE,), "DTH AYUSHMAN", 100, "6132")
bill(2, "10:10", 33, "MADE UP MIXED", (CRE,), "DTH IPD", 1000, "6131")
JPG = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff" + b"x" * 5000).decode()
if os.environ.get("JPG"):
    JPG = "data:image/jpeg;base64," + base64.b64encode(open(os.environ["JPG"], "rb").read()).decode()


def d(u, **j):
    WHO["user"] = u
    r = cl.post(P + "/do", json=j)
    return r.status_code, (r.get_json(silent=True) or {})


def save(u, ipd, slip, k=0, **j):
    return d(u, a="save", ipd=ipd, dod=iso(k), slip=slip, **dict({"img": JPG}, **j))


def dis(ipd):
    return q("SELECT scheme, dod, who, bills, total FROM lab_discharge WHERE ipd=? AND cancelled_at IS NULL", ipd)


def slip(ipd):
    return q("SELECT id, did, dod, slip_no, fname, checked_by FROM lab_dis_slip WHERE ipd=? AND gone_at IS NULL", ipd)


def photos():
    p = os.path.join(TMP, "dis_slips")
    return sorted(os.listdir(p)) if os.path.isdir(p) else []


def keep(n, h):
    if os.environ.get("KEEP_HTML"):
        open(os.path.join(os.environ["KEEP_HTML"], n + ".html"), "w", encoding="utf-8").write(h)


def p01():
    """off: no tab, no page, no save for the staff; the old screen stands for them; he sees all of it"""
    a = raw("sandeep", "/finance/lab/dth")
    b, e, o = raw("sandeep", P), save("sandeep", "6101", "7901"), raw("sukhveer", LAB)
    m, m2, m3 = raw("manoj", P), raw("manoj", "/finance/lab/dth"), raw("manoj", LAB + "?new=1")
    return (lab_door.S1801_FAILED is None and a[0] == 200 and "डिस्चार्ज</a>" not in a[1] and b[0] == 403 and e[0] == 403 and o[0] == 200 and "IPD चुनिए" in o[1]
            and m[0] == 200 and "Preview" in m[1] and P in m2[1] and "स्लिप जाँचनी है" in m3[1]), (a[0], b[0], e, o[0], m[0], m3[0])


def p02():
    """on: the third tab and the page for sandeep, surendra, ranjit, vikky; not for reception, Dr Bhawna or sukhveer"""
    sett("lab.dthdis.on", "1")
    out = {}
    for u in ("sandeep", "surendra", "ranjit", "vikky"):
        a, b = raw(u, "/finance/lab/dth"), raw(u, P)
        out[u] = a[0] == 200 and "href='%s'" % P in a[1] and b[0] == 200 and "Booking slip और फाइल के बैक कवर की एक साथ फोटो लें" in b[1] and " on' data-g='dd'" not in b[1]
    for u in ("shivani", "bhawna", "sukhveer", ""):
        out[u or "-"] = raw(u, P)[0] == 403 and save(u, "6101", "7901")[0] in (400, 403) and not dis("6101")
    return all(out.values()), out


def p03():
    """the DTH logins are taken from the old screens to their tab; its old save is refused to them; sukhveer and ranjit have the checking list"""
    r = [raw(u, x) for u in ("sandeep", "surendra") for x in (LAB, LAB + "/ipd?ipd=6101&fy=" + fy(iso(0)))]
    WHO["user"] = "surendra"
    s = cl.post("/finance/lab/subah/api", json={"a": "discharge", "ipd": "6101", "fy": fy(iso(0)), "dod": iso(0)}).status_code
    l = [raw(u, LAB) for u in ("sukhveer", "ranjit")]
    return all(x[0] == 302 for x in r) and s == 403 and not dis("6101") and all(x[0] == 200 and "स्लिप जाँचनी है" in x[1] for x in l), ([x[0] for x in r], s, [x[0] for x in l])


def p04():
    """the IPD brings the patient; a cash patient and an unknown IPD are said at once"""
    a, b, c_ = d("sandeep", a="find", ipd="6104")[1], d("sandeep", a="find", ipd="6130")[1], d("sandeep", a="find", ipd="9999")[1]
    return "PHOOLMATI" in a.get("t", "") and not a["no"] and "cash" in b.get("no", "") and c_.get("none") == 1, (a, b, c_)


def p05():
    """a save files the discharge as his own: date, patient, class, slip, photo (600); the page shows the slip to hand over"""
    s, j = save("sandeep", "6104", "7901", 1)
    x, y, ph = dis("6104"), slip("6104"), photos()
    h = raw("sandeep", P)[1]
    mode = oct(os.stat(os.path.join(TMP, "dis_slips", ph[0])).st_mode & 0o777) if ph else ""
    return s == 200 and j.get("ok") and len(x) == 1 and x[0][:3] == ("tpa", iso(1), "sandeep") and len(ph) == 1 and mode == "0o600" and y[0][3] == "7901" and "स्लिप लैब को देनी है · 1" in h, (s, j, x, y, mode)


def p06():
    """refused: twice, a used slip number, a date to come, a date before the first test, no date, no slip, a cash patient, a picture that is none"""
    t = {"twice": save("surendra", "6104", "7999"), "slip": save("surendra", "6101", "7901"), "future": save("surendra", "6101", "7902", -1), "before": save("surendra", "6101", "7902", 9),
         "nodate": d("surendra", a="save", ipd="6101", dod="", slip="7902", img=JPG), "noslip": save("surendra", "6101", ""), "cash": save("surendra", "6130", "7902"),
         "pic": save("surendra", "6101", "7902", img="data:image/jpeg;base64,AAAA")}
    return all(v[0] == 400 and v[1].get("error") for v in t.values()) and not dis("6101") and not slip("6101") and len(photos()) == 1, t


def p07():
    """asked once, then saved: no photo; a date before the last test"""
    a = save("surendra", "6101", "7902", img="")
    b = save("surendra", "6101", "7902", img="", sure=1)
    e = save("surendra", "6132", "7903", 2)
    return "फोटो नहीं" in a[1].get("warn", "") and b[1].get("ok") and dis("6101")[0][2] == "surendra" and "बाद भी जाँच" in e[1].get("warn", "") and save("surendra", "6132", "7903", 2, sure=1)[1].get("ok"), (a, b, e)


def p08():
    """a cash bill on an Ayushman admission is not counted in its amount"""
    s, j = save("vikky", "6131", "7904")
    return j.get("ok") and dis("6131")[0][0] == "ayushman" and dis("6131")[0][3:] == (1, 500.0), (j, dis("6131"))


def p09():
    """an IPD Labmate does not have: asked, kept, shown red at the lab and not to be checked; filed by itself when its bill comes"""
    a, b = save("sandeep", "6140", "7905"), save("sandeep", "6140", "7905", sure=1)
    i = slip("6140")[0][0]
    h, n = raw("sukhveer", LAB)[1], d("sukhveer", a="check", id=i)
    bill(0, "10:30", 40, "MADE UP LATE", (CBC,), "DTH AYUSHMAN", 300, "6140")
    raw("sukhveer", LAB)
    return a[1].get("warn") and b[1].get("ok") and "Labmate में नहीं है" in h and n[0] == 400 and dis("6140") and dis("6140")[0][2] == "sandeep", (a, b, n, dis("6140"))


def p10():
    """the lab's list: every slip with its patient and amount; the photo opens for the lab, him, Dr Bhawna and who took it, not for reception or another DTH login"""
    h = raw("sukhveer", LAB)[1]
    keep("lab", h)
    keep("dth", raw("sandeep", P)[1])
    i = slip("6104")[0][0]
    g_ = {u: raw(u, P + "/img?id=%d" % i)[0] if u not in ("sukhveer",) else cl_img(u, i) for u in ("sukhveer", "manoj", "bhawna", "sandeep", "shivani", "vikky")}
    return "स्लिप जाँचनी है · 5" in h and "PHOOLMATI" in h and list(g_.values()) == [200, 200, 200, 200, 403, 403], (text(h)[:300], g_)


def cl_img(u, i):
    WHO["user"] = u
    return cl.get(P + "/img?id=%d" % i).status_code


raw_, raw = raw, lambda u, p, method="get", **kw: (cl_img(u, int(p.split("=")[1])), "") if "/img?" in p else raw_(u, p, method, **kw)


def p11():
    """one tap: checked, off both lists; the amount is read again then; a DTH login cannot check"""
    i = slip("6104")[0][0]
    bill(0, "08:40", 41, "MADE UP PHOOLMATI", (CRE,), "DTH CASHLESS TPA", 200, "6104")
    n = d("sandeep", a="check", id=i)
    y = d("sukhveer", a="check", id=i)
    return n[0] == 400 and y[1].get("ok") and slip("6104")[0][5] == "sukhveer" and dis("6104")[0][3:] == (2, 200.0) and "IPD 6104" not in raw("sandeep", P)[1] and "जाँची हुई, 7 दिन · 1" in raw("sukhveer", LAB)[1], (n, y, dis("6104"))


def p12():
    """the lab corrects date, slip and a wrong IPD: the discharge moves with it, the photo stays; another's slip number is refused"""
    i = slip("6132")[0][0]
    bad = d("sukhveer", a="fix", id=i, ipd="6132", dod=iso(0), slip="7904")
    a = d("sukhveer", a="fix", id=i, ipd="6110", dod=iso(1), slip="7906")
    s = slip("6110")
    return bad[0] == 400 and a[1].get("ok") and not dis("6132") and dis("6110")[0][1] == iso(1) and s[0][3] == "7906" and s[0][4] in photos(), (bad, a, dis("6132"), dis("6110"), s)


def p13():
    """removed: by who entered it while not checked, never by another DTH login, not after the check; the discharge and the photo go, the slip number is free again"""
    i, k = slip("6131")[0][0], slip("6104")[0][0]
    a, b, e = d("sandeep", a="cancel", id=i), d("sandeep", a="cancel", id=k), d("vikky", a="cancel", id=i)
    return a[0] == 400 and b[0] == 400 and e[1].get("ok") and not dis("6131") and len(photos()) == 3 and save("vikky", "6131", "7904")[1].get("ok"), (a, b, e, photos())


def p14():
    """the app's own readers have the entry as any discharge, with its date"""
    c = LS.con_rw()
    try:
        o = LS.discharged(c)
    finally:
        c.close()
    k = LS.akey("6104", fy(iso(1)))
    return k in o and o[k]["dod"] == iso(1) and LS.akey("6105", fy(iso(1))) not in o, o


def purge_now():
    e = dict(os.environ, PYTHONPATH=os.pathsep.join((TO, LIVE)), PYTHONDONTWRITEBYTECODE="1")
    f_ = os.path.join(TO if os.path.exists(os.path.join(TO, "lab_slip.py")) else LIVE, "lab_slip.py")
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", f_, "purge"], env=e, capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def p15():
    """the nightly deletion, as the crontab runs it: kept unpaid; kept when DTH paid short; gone once he accepts the difference, and only that one"""
    import lab_dthpay as DP                                                # noqa: PLC0415
    c = LS.con_rw()
    DP.ensure(c)
    c.commit()
    n0, r0 = len(photos()), purge_now()
    n1 = len(photos())
    c.execute("INSERT INTO dthpay_line (stmt, key, state, month, paid, ours, ipd, fy, scheme, name, who, at) VALUES (NULL,'x','paid',?,50,200,'6104',?,'tpa','MADE UP','manoj',?)", (iso(0)[:7], fy(iso(1)), iso(0) + " 10:00:00"))
    c.commit()
    r1, n2 = purge_now(), len(photos())
    c.execute("UPDATE dthpay_line SET decided='ok' WHERE ipd='6104'")
    c.commit()
    r2, n3 = purge_now(), len(photos())
    c.close()
    gone = raw("manoj", P + "/img?id=%d" % slip("6104")[0][0])[0]
    return r0[0] == 0 and n0 == n1 == n2 == 4 and n3 == 3 and gone == 404, (r0, r1, r2, n0, n1, n2, n3, gone)


def p16():
    """Labmate's own tables are not written; the names are escaped; the switch off again: the staff's pages as before, the entries kept"""
    m = lm_md5()
    save("sandeep", "6105", "7920", 0)
    a = lm_md5() == m
    sett("lab.dthdis.on", "0")
    h = raw("sukhveer", LAB)[1]
    return a and "<script>x" not in raw("manoj", P)[1] and "IPD चुनिए" in h and raw("sandeep", P)[0] == 403 and dis("6105"), (a, text(h)[:120])


for k_ in sorted(x for x in globals() if re.match(r"p\d\d$", x)):
    safe(k_ + " " + (globals()[k_].__doc__ or "").split("\n")[0][:150], globals()[k_])
print("WALK %d/%d" % (sum(RES), len(RES)))
