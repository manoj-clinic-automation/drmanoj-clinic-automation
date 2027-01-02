#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1813.py <to> <live> -- S1813. Made-up data (walk_s1643's own), the real pages and the lab agent's own signing: the door that gives the lab PC the month's DTH Excel. With the old files: red."""
import base64
import importlib.util
import io
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "walk_s1643.py"), encoding="utf-8").read()
exec(compile(src[:src.index("\ndef u01():")], "walk_s1643_setup", "exec"))  # noqa: S102 -- the made-up lab and the real pages
from openpyxl import load_workbook                                         # noqa: E402

import lab_door as D                                                       # noqa: E402

sp = importlib.util.spec_from_file_location("lab_agent_w", os.path.join(HERE, "labpc", "lab_agent_signing.py"))
A = importlib.util.module_from_spec(sp)
sp.loader.exec_module(A)
LAB, DTH, BAD = b"\x11" * 32, b"\x22" * 32, b"\x33" * 32
D.KEYS_FILE = os.path.join(TMP, "keys.txt")
with open(D.KEYS_FILE, "w") as fh:
    fh.write("%s labpc\n%s dthpc\n" % (A.ed_public(LAB).hex(), A.ed_public(DTH).hex()))
U, NOW = "/finance/api/lab/dthxl", J.today
LS.con_rw().close()
STATE_F = os.path.join(TMP, "dthxl_pc.json")


def post(key=LAB, j=None, kind="dthxl", day=None, raw=None):
    WHO["user"] = ""                                                       # no login: the signature alone
    b = raw if raw is not None else json.dumps(j or {}).encode()
    ts = int(time.time())
    s = A.ed_sign(key, A.upload_message(kind, ts, "", "", b))
    J.today = (lambda: day) if day else NOW
    try:
        return cl.post(U, data=b, headers={"X-Rx-Time": str(ts), "X-Rx-Sig": s.hex(), "X-Rx-Name": "", "X-Rx-Mtime": ""})
    finally:
        J.today = NOW


def months(**k):
    return post(**k).get_json()["months"]


def wb(x):
    return load_workbook(io.BytesIO(base64.b64decode(x["b64"])))


WHO["user"] = "sandeep"
cl.post("/finance/lab/c/api", json=dict(a="dth_save", confirm=1, kind="dth_ipd", ipd="6401", receipt="3101", amt="600"))
bill(0, "10:20", 41, "MADE UP ONE", (CBC,), "DTH IPD", 600, "6401")
M = iso(0)[:7]


def c01():
    """the lab PC's own key gets the running month, with the day's patient in it, named SYSTEM"""
    r = post()
    x = r.get_json()["months"][0]
    return r.status_code == 200 and x["m"] == M and x["file"].endswith("%s SYSTEM.xlsx" % M[:4]) and any("MADE UP ONE" in str(v) for s in wb(x) for v in s.iter_rows(values_only=True)), (r.status_code, x["file"])


def c02():
    """another key, a signature for another door, the DTH laptop, a plain visitor and a wrong body get nothing"""
    WHO["user"] = "manoj"
    s = [post(key=BAD).status_code, post(kind="heartbeat").status_code, post(key=DTH).status_code, cl.post(U, data=b"{}").status_code, cl.get(U).status_code, post(raw=b"[1]").status_code]
    return s == [401, 401, 403, 401, 405, 400], s


def c03():
    """every sheet is locked and the first says so; the owner's own download is not changed"""
    w_ = wb(months()[0])
    import lab_dthxl as Z
    f_ = io.BytesIO()
    c = J.con()
    Z.build(c, M, f_)
    c.close()
    o = load_workbook(io.BytesIO(f_.getvalue()))
    return all(s.protection.sheet for s in w_) and "READ ONLY" in str(w_.worksheets[0]["E1"].value) and not any(s.protection.sheet for s in o) and o.worksheets[0]["E1"].value is None, [s.title for s in w_]


def c04():
    """nothing new: no bytes are sent; a new patient: the new file"""
    a = months()[0]
    b = months(j={"have": {M: a["tag"]}})[0]
    bill(0, "10:40", 42, "MADE UP TWO", (CBC,), "DTH OPD", 700)
    e = months(j={"have": {M: a["tag"]}})[0]
    return a["b64"] and b["b64"] is None and e["b64"] and e["tag"] != a["tag"] and any("MADE UP TWO" in str(v) for s in wb(e) for v in s.iter_rows(values_only=True)), (bool(b["b64"]), bool(e["b64"]))


def c05():
    """January alone, then the running month and the one before; the year's folder; the staff's own file name"""
    g = lambda d: [(x["m"], x["dir"], x["file"]) for x in months(day=d)]   # noqa: E731
    a, b, e = g("2027-01-02"), g("2027-02-01"), g("2027-04-01")
    s = post(day="2027-01-02").get_json()["staff"]
    return a == [("2027-01", "2026-27", "DTH PATHOLOGY STATEMENT JAN 2027 SYSTEM.xlsx")] and [x[0] for x in b] == ["2027-02", "2027-01"] and e[0][1:] == ("2027-28", "DTH PATHOLOGY STATEMENT APR 2027 SYSTEM.xlsx") \
        and e[1][1] == "2026-27" and s == {"m": "2027-01", "dir": "2026-27", "file": "DTH PATHOLOGY STATEMENT JAN 2027.xlsx"}, (a, b, e, s)


def c06():
    """what the PC says shows on the owner's box, as text; the records are unchanged"""
    k = lambda: hashlib.md5("".join(repr(q("SELECT * FROM %s" % t)) for t in ("lab_collect", "lab_sample", "lab_answer", "lab_event", "bills")).encode()).hexdigest()  # noqa: E731
    a = k()
    post(j={"state": {"file": "JAN <b>x</b>", "note": "open in Excel"}})
    WHO["user"] = "manoj"
    J.today = lambda: "2027-01-02"
    try:
        h = cl.get("/finance/lab/dthpay").get_data(as_text=True)
    finally:
        J.today = NOW
    return k() == a and "On the lab PC: JAN &lt;b&gt;x&lt;/b&gt; (open in Excel)" in h, "On the lab PC" in h


def c07():
    """the address is open to the signed door in finance_app.py, one line more than the live file"""
    a, b = (open(os.path.join(x, "finance_app.py"), encoding="utf-8").read().split("\n") for x in (TO, LIVE))
    return '"/finance/api/lab/dthxl"' in "\n".join(a[245:300]) and len(a) == len(b) + 1 and set(b) <= set(a), (len(a), len(b))


for k_ in sorted(x for x in globals() if re.match(r"c\d\d$", x)):
    safe(k_ + " " + (globals()[k_].__doc__ or "").split("\n")[0][:190], globals()[k_])
print("WALK %d/%d" % (sum(RES), len(RES)))