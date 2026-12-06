"""walk_s1100 -- kit S1100_PACK_PARTS_2_4. A COPY of the database (the real shelf and its slots) and a MADE-UP asset database
(made-up vendors, no patient data) standing in for the asset app's; the mail goes to a stub folder (nothing is sent; a made-up
address); the routes through a test request; the page's two new tables drawn by node. Prints pass / fail and counts only.
Usage: walk_s1100.py <finance code dir> <db> <side> <scratch dir>"""
import email
import glob
import json
import os
import re
import sqlite3
import subprocess
import sys

code, dbsrc, side, tmpd = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3], os.path.abspath(sys.argv[4])
stub = os.path.join(tmpd, "mail1100_%s" % side)
up = os.path.join(tmpd, "up1100_%s" % side)
for d in (stub, up):
    os.makedirs(d, exist_ok=True)
    for f in glob.glob(os.path.join(d, "*")):
        os.remove(f)
os.environ.update(PACKS_MAIL_STUB=stub, TZ="Asia/Kolkata", PACKS_TODAY="2026-12-06")
sys.path.insert(0, code)
os.chdir(code)
work = os.path.join(tmpd, "walk1100_%s.db" % side)
fake = os.path.join(tmpd, "assets1100_%s.db" % side)
for p in (work, fake):
    if os.path.exists(p):
        os.remove(p)
_s = sqlite3.connect("file:%s?mode=ro" % dbsrc, uri=True)
con = sqlite3.connect(work)
_s.backup(con)
_s.close()
con.row_factory = sqlite3.Row
res = []
M = "2026-11"


def ok(name, cond):
    res.append(bool(cond))
    print("%s  %s" % ("PASS" if cond else "FAIL", name))


try:
    from flask import Flask
    import packs as P
    a = sqlite3.connect(fake)
    a.execute("CREATE TABLE bills (id INTEGER PRIMARY KEY, stamp_no TEXT, vendor TEXT, bill_no TEXT, bill_date TEXT, bill_month TEXT, total_amount REAL,"
              " source_stored TEXT, late_for TEXT, created_at TEXT, lane TEXT, subgroup TEXT, doc_kind TEXT, challan_state TEXT, to_accountant INTEGER,"
              " status TEXT, pe_who TEXT)")
    papers = [  # stamp, vendor, date, total, lane, subgroup, kind, challan_state, to_accountant, status
        ("B-9001", "Walk Films A", "2026-11-04", 4200.0, "clinic", "xray_small", "bill", "", 0, "captured"),
        ("B-9002", "Walk Films A", "2026-11-20", 3800.0, "clinic", "xray_11x14", "bill", "", 0, "captured"),
        ("B-9003", "Walk Films A", "2026-11-21", 999.0, "clinic", "xray", "bill", "", 0, "rejected"),
        ("B-9004", "Walk Films A", "2026-10-30", 500.0, "clinic", "xray", "bill", "", 0, "captured"),
        ("B-9005", "Walk Surgicals", "2026-11-06", 1200.0, "clinic", "procedure", "challan", "", 0, "captured"),
        ("B-9006", "Walk Surgicals", "2026-11-18", 900.0, "clinic", "procedure", "challan", "", 0, "captured"),
        ("B-9007", "Walk Stationers", "2026-11-10", 650.0, "clinic", "stationery", "challan", "", 0, "captured"),
        ("B-9008", "Walk Builders", "2026-11-12", 25000.0, "clinic", "construction", "estimate", "", 0, "captured"),
        ("B-9009", "Walk Builders", "2026-11-14", 8000.0, "other_doc", "construction", "estimate", "", 0, "captured"),
        ("B-9010", "Walk Builders", "2026-11-15", 30000.0, "clinic", "construction", "bill", "", 1, "captured"),
        ("B-9011", "Walk Electricals", "2026-11-26", 5200.0, "clinic", "rm", "estimate", "", 0, "captured"),
        ("B-9012", "Walk Pharma", "2026-11-08", 7000.0, "pharmacy", "", "bill", "", 0, "captured"),
        ("B-9013", "Walk Stationers", "2026-11-25", 300.0, "clinic", "stationery", "challan", "final", 0, "captured"),
    ]
    for i, (st, v, d, t, ln, sg, dk, cs, ta, stt) in enumerate(papers, 1):
        fn = "walk1100_%02d.pdf" % i
        with open(os.path.join(up, fn), "wb") as fh:
            fh.write(P._text_pdf("walk paper %d" % i, ["made-up paper"]))
        a.execute("INSERT INTO bills (id, stamp_no, vendor, bill_no, bill_date, bill_month, total_amount, source_stored, created_at, lane, subgroup,"
                  " doc_kind, challan_state, to_accountant, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (9000 + i, st, v, "W%d" % i, d, d[:7], t, fn, d + "T10:00:00", ln, sg, dk, cs, ta, stt))
    a.commit()
    a.close()

    def acon():
        c = sqlite3.connect(fake)
        c.row_factory = sqlite3.Row
        return c
    P._assets_con = acon
    P.UPLOADS = up
    P.ensure(con)
    con.execute("DELETE FROM pack_tick WHERE month=? AND (item LIKE 'send:%' OR item LIKE 'send8:%' OR item LIKE 'nosend:%')", (M,))
    con.execute("DELETE FROM pack_send WHERE month=?", (M,))
    con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('packs.accountant_to', 'walk@example.invalid')")
    con.commit()
    P._owner = lambda: ({"user": "walk"}, None)
    app = Flask("walk1100")

    def call(fn, method="GET", **b):
        P._db = lambda: con                # pack_rows mounts the app, whose init() resets packs._db to the live getter
        if not hasattr(P, fn):
            return {}
        if method == "GET":
            ctx = app.test_request_context("/?" + "&".join("%s=%s" % kv for kv in b.items()))
        else:
            ctx = app.test_request_context(json=b, method="POST")
        with ctx:
            r = getattr(P, fn)()
        r = r[0] if isinstance(r, tuple) else r
        return r.get_json()

    d = call("api_s1100", month=M)
    by = {x["key"]: x for x in d.get("lanes", [])}
    ok("X01 the groups read: X-ray 2 bills ready (rejected, October, pharmacy left out); procedure 2 challans waiting; stationery waiting; "
       "construction 2 estimate slips waiting (the accountant's bill is 8.4's); R&M waiting; others none",
       d.get("ok") and by.get("xray_films", {}).get("bills") == 2 and by["xray_films"]["status"] == "ready"
       and by["procedure_room"]["status"] == "waiting" and "2 challans" in by["procedure_room"]["scanned"]
       and by["stationery"]["status"] == "waiting" and by["stationery"]["bills"] == 1 and by["construction_other"]["bills"] == 0 and "2 estimate slips" in by["construction_other"]["scanned"]
       and by["repair_maintenance"]["status"] == "waiting" and by["other_consumables"]["status"] == "none"
       and all("bill_rows" not in x for x in d["lanes"]) and not any(x["on"] for x in d["lanes"]))
    cad = d.get("cadence") or []
    q = [x for x in cad if x["every"] == 3]
    h = [x for x in cad if x["every"] == 6]
    ok("X02 the cadence lines for November: %d quarterly (Jul-Sep, next due 31-Dec), %d half-yearly (Apr-Sep, next due 31-Mar)" % (len(q), len(h)),
       d.get("ok") and q and h and all(x["last"] == "July – September 2026" and x["next_due"] == "31-Dec-2026" for x in q)
       and all(x["last"] == "April – September 2026" and x["next_due"] == "31-Mar-2027" for x in h)
       and all(x["status"] in ("ready", "missing") for x in cad))
    d12 = call("api_s1100", month="2026-12")
    q12 = [x for x in d12.get("cadence") or [] if x["every"] == 3]
    ok("X03 in December (its quarter not over on 06-Dec) a quarterly line not on the shelf reads 'not due', due after 31-Dec",
       q12 and all(x["last"] == "October – December 2026" and (x["status"] == "ready" or (x["status"] == "notdue" and "31-Dec-2026" in x["left"])) for x in q12))
    rows, att = P.pack_rows(con, M)
    base_rows, base_att = P._s1100_pack_rows(con, M) if hasattr(P, "_s1100_pack_rows") else (None, None)
    ok("X04 nothing ticked: the pack's rows and files are exactly as before S1100",
       base_rows is not None and [r["key"] for r in rows] == [r["key"] for r in base_rows] and [x[0] for x in att] == [x[0] for x in base_att])
    j = call("api_sendpick", method="POST", month=M, all=True, on=False)
    j = call("api_sendpick", method="POST", month=M, keys=["bundle:xray_films"], on=True)
    rows, att = P.pack_rows(con, M)
    xr = [r for r in rows if r["key"] == "bundle:xray_films"]
    ok("X05 X-ray ticked: one row (marked apart from part 1), its numbered bundle the only file to go",
       j.get("ok") and len(xr) == 1 and xr[0].get("s1100") and xr[0]["status"] == "ready" and [x[0] for x in att] == ["X-ray films - November 2026.pdf"]
       and att[0][1][:4] == b"%PDF")
    body, code_ = P.send_pack(con, {"user": "walk"}, M)
    emls = sorted(glob.glob(os.path.join(stub, "*.eml")))
    names, text = set(), ""
    if emls:
        msg = email.message_from_bytes(open(emls[0], "rb").read())
        for part in msg.walk():
            if part.get_filename():
                names.add(part.get_filename())
            elif part.get_content_type() == "text/plain":
                text = part.get_payload(decode=True).decode("utf-8", "replace")
    ok("X06 the mail carries the X-ray bundle and names it (%s)" % code_, code_ == 200 and names == {"X-ray films - November 2026.pdf"}
       and "9 · Scanned bills: X-ray films" in text)
    d2 = call("api_s1100", month=M)
    ok("X07 the page's group line shows the tick", {x["key"]: x for x in d2.get("lanes", [])}.get("xray_films", {}).get("on") is True)
    P._assets_con = lambda: None
    d3 = call("api_s1100", month=M)
    rows3, att3 = P.pack_rows(con, M)
    ok("X08 the asset app out of reach: the groups say so, the cadence still reads, the pack still builds",
       d3.get("ok") and d3["lanes"] == [] and "not readable" in d3.get("lanes_why", "") and d3.get("cadence") and rows3)
    P._assets_con = acon
    hp = open(os.path.join(code, "packs.html"), encoding="utf-8").read()
    ok("X09 the page: two new open sections, part 1 without the groups' rows, both drawn after the pack",
       'id="d_cad" open' in hp and 'id="d_lanes" open' in hp and "s1099Rows(s1100Part1(j)); s1100Load(j.month);" in hp and ".cn{" in hp)
    js = "\n".join(re.findall(r"<script>(.*?)</script>", hp, re.S))
    if js and subprocess.run(["sh", "-c", "command -v node"], capture_output=True).returncode == 0:
        p = os.path.join(tmpd, "packs1100_%s.js" % side)
        open(p, "w").write(js)
        ok("X10 the page's script parses", subprocess.run(["node", "--check", p], capture_output=True).returncode == 0)
        fns = "\n".join(m.group(0) for m in re.finditer(r"^function s1100(Chip|Sort|Cad|Lanes)\(.*?(?=^function )", js, re.S | re.M))
        qf = os.path.join(tmpd, "draw1100_%s.js" % side)
        open(qf, "w").write(
            "function esc(s){return (s==null?'':String(s)).replace(/[&<>\"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}[c]})}\n"
            + fns + "\nvar d=" + json.dumps(d2) + ";\nprocess.stdout.write(s1100Cad(d)+'\\n@@\\n'+s1100Lanes(d));\n")
        pr = subprocess.run(["node", qf], capture_output=True, text=True)
        cadh, laneh = (pr.stdout.split("\n@@\n") + ["", ""])[:2]
        lk = re.findall(r'<tr class="([^"]*)"><td>([^<]*)</td>', laneh)
        order = [c for c, _n in lk]
        ok("X11 node draws both: cadence lines, groups waiting before ready before none, a send box only where bills are (X-ray ticked, stationery not)",
           pr.returncode == 0 and "Quarterly" in cadh and "Half-yearly" in cadh and len(lk) == 6
           and order == sorted(order, key=lambda c: ["r-miss", "r-wait", ""].index(c)) and laneh.count('type="checkbox"') == 2
           and "checked onchange=\"sendPick(['bundle:xray_films']" in laneh)
except Exception as ex:                                    # noqa: BLE001
    import traceback
    traceback.print_exc()
    ok("the walk ran to its end (%s)" % type(ex).__name__, False)
print("RESULT %s %d/%d" % (side, sum(res), len(res)))
