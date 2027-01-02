#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1803.py <live folder> <to folder> -- anchored edits to lab_correct.py, lab_collect.py and lab_dthdis.py; lab_dthfix.py is new."""
import hashlib
import os
import sys

PIN = {"lab_correct.py": "af3dcfad", "lab_collect.py": "0ec4b09e", "lab_dthdis.py": "ea099f40"}
T = {}
for n, p in PIN.items():
    b = open(os.path.join(sys.argv[1], n), "rb").read()
    assert hashlib.md5(b).hexdigest()[:8] == p, n + " not at its pin"
    T[n] = b.decode("utf-8")


def one(n, a, z):
    assert T[n].count(a) == 1, (n, T[n].count(a), a[:80])
    T[n] = T[n].replace(a, z)


C = "lab_correct.py"
one(C, '"hipd": "IPD no., by the hospital slip"}', '"hipd": "IPD no., by the hospital slip", "co": "Company", "nobill": "No bill in Labmate"}      # the last two: S1803, lab_dthfix')
one(C, """        print("lab_correct: the slips' IPD numbers were not read: %r" % ex, file=sys.stderr)
    return out
""", """        print("lab_correct: the slips' IPD numbers were not read: %r" % ex, file=sys.stderr)
    if only is None:
        try:                                                               # S1803: what the DTH staff entered, against Labmate
            import lab_dthfix as F                                         # noqa: PLC0415
            out.update(F.differ(c, s0))
        except Exception as ex:                                            # noqa: BLE001 -- the list without them, and said in the log
            print("lab_correct: the DTH entries were not read: %r" % ex, file=sys.stderr)
    return out
""")
one(C, """    b = P.info(c, x["bkey"]) or {}
    box =""", """    b = P.info(c, x["bkey"]) or {}
    if x["kind"] == "nobill":                                              # S1803
        import lab_dthfix as F                                             # noqa: PLC0415
        t, note, hint = F.card(c, x, since())
        b = {"name": t, "day": x["day"]}
        bt = lambda a, w, ask: "<button type='button' style='%s' onclick=\\"fxp(%s,this,'%s')\\">%s</button>" % (LINK, _q(a=a, k=x["key"]), ask, w)      # noqa: E731
        foot = "<div style='display:flex;justify-content:flex-end;gap:14px;flex-wrap:wrap'>%s%s</div>" % (bt("drop", "No such sample came", "Remove the DTH entry"), bt("same", "Yes, it is IPD %s" % hint, "Same patient") if hint else "")
    box =""")
one(C, """"Hospital slip" if x["kind"] == "hipd" else "Reception",""", """"Hospital slip" if x["kind"] == "hipd" else "DTH entry" if x["kind"] in ("co", "nobill") else "Reception",""")
one(C, """    return x["kind"] in ("pay", "slip", "ipd", "receipt") and""", """    if x["kind"] == "co":                                                  # S1803: a patient whose kind was changed
        import lab_dthfix as F                                             # noqa: PLC0415
        return F.indoor_swap(x)
    return x["kind"] in ("pay", "slip", "ipd", "receipt") and""")
one(C, """    if x["kind"] in ("slip", "ipd", "receipt"):
        return True""", """    if x["kind"] in ("slip", "ipd", "receipt", "co"):
        return True""")
one(C, """    bk = x["bkey"]
    d = J.item_of(c, None, bk)
    s = (d or {}).get("sample")
    if not s:""", """    bk = x["bkey"]
    if x["kind"] == "co":                                                  # S1803
        import lab_dthfix as F                                             # noqa: PLC0415
        return F.act(c, who, x, "ours", since())
    d = J.item_of(c, None, bk)
    s = (d or {}).get("sample")
    if not s:""")
one(C, """    if a not in ("right", "ours", "keep"):""", """    if a not in ("right", "ours", "keep", "same", "drop"):""")
one(C, """W.may_lab(u) if a == "right" else""", """W.may_lab(u) if a in ("right", "same", "drop") else""")
one(C, """        if a == "right":
            if not can_be_right(x):""", """        if a in ("same", "drop"):                                          # S1803
            import lab_dthfix as F                                         # noqa: PLC0415
            F.act(c, u, x, a, since())
            keep(c)
        elif a == "right":
            if not can_be_right(x):""")
one("lab_collect.py", """                w = J.ipd_warning(c, ipd)
                if w:
                    asks.append(w)
""", """                w = J.ipd_warning(c, ipd)
                if w:
                    asks.append(w)
                try:                                                       # S1803: paid till now, Ayushman today (or the other way)
                    import lab_dthfix as F                                 # noqa: PLC0415
                    w = F.changed_kind(c, kind, ipd)
                except Exception as ex:                                    # noqa: BLE001 -- the entry is saved without the question
                    print("lab_collect: lab_dthfix: %r" % ex, file=sys.stderr)
                    w = None
                if w:
                    asks.append(w)
""")
one(C, """        sys.path.append(site.getusersitepackages())
""", """        sys.path.append(site.getusersitepackages())
        sys.path.append("/usr/local/lib/python%d.%d/site-packages" % sys.version_info[:2])      # S1803: where flask lies on this server; -I hides it too, and the cron had not kept the list
""")
D = "lab_dthdis.py"
one(D, """def refill(c, did):
""", """def still_open(c):
    \"\"\"S1803: the Ayushman / TPA admissions with a bill in the last 45 days and no discharge: not entered here, not by the lab, not in the old Excel.\"\"\"
    out, ans = [], LS.answers(c)
    have = set(r["ipd"] for r in rows(c, "AND did IS NULL"))
    for ipd, fy in c.execute("SELECT ipd_no, fy FROM bills WHERE cancelled=0 AND bill_date>=? AND ipd_no IS NOT NULL AND ipd_no<>'' AND (UPPER(company) LIKE '%AYUSH%' OR UPPER(company) LIKE '%CASHLESS%'"
                             " OR UPPER(company) LIKE '%TPA%') GROUP BY ipd_no, fy", (LS.days_ago(45),)).fetchall():
        ipd = str(ipd)
        x = LS.admission_info(c, ans, ipd, fy)["excel"]
        p = find(c, ipd) if ipd not in have and not (x and x[3]) else None
        if p and p["fy"] == fy and not p["did"] and p["class"] in ("ayushman", "tpa"):
            out.append(p)
    return sorted(out, key=lambda p: p["first"])


def refill(c, did):
""")
one(D, """        body = form + "<section class='dd'><h2>स्लिप""", """        op = still_open(c)                                                 # S1803: one tap puts the IPD in the form
        ol = "".join("<div class='cd'><div class='row'><div class='f1'><div class='ln'><b>IPD %s · %s</b> · %s</div><div class='sm2 mu'>जाँच %s%s · कुल %s</div></div><button class='bt2' onclick=\\"dopen('%s')\\">डिस्चार्ज हुआ</button></div></div>" % (
            esc(p["ipd"]), esc(LS.SCHEME_EN.get(p["class"], "")), esc(p["name"]), dm(p["first"]), "" if p["last"] == p["first"] else " से %s" % dm(p["last"]), LS.inr(p["total"]), esc(p["ipd"])) for p in op)
        form += "<section class='dd'><h2>डिस्चार्ज नहीं भरा · %d</h2>%s</section>" % (len(op), ol or "<div class='cd'>कोई नहीं।</div>")
        body = form + "<section class='dd'><h2>स्लिप""")
one(D, "function dphoto(){", "function dopen(v){var e=document.getElementById('di');e.value=v;dfind();window.scrollTo(0,0)}\nfunction dphoto(){")
for n in PIN:
    open(os.path.join(sys.argv[2], n), "wb").write(T[n].encode("utf-8"))
