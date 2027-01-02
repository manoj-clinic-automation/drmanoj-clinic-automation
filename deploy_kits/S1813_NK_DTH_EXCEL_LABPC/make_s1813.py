#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1813.py <live folder> <to folder> -- anchored edits: lab_dthxl.py (the running month for the lab PC, its signed door), lab_dthpay.py (the door registered), finance_app.py (the door's address, one line)."""
import hashlib
import os
import sys

PIN = {"lab_dthxl.py": "78b36ee2", "lab_dthpay.py": "7dff2be8", "finance_app.py": "b30413d4"}
T = {}
for n, p in PIN.items():
    b = open(os.path.join(sys.argv[1], n), "rb").read()
    assert hashlib.md5(b).hexdigest()[:8] == p, n + " not at its pin"
    T[n] = b.decode("utf-8")


def one(n, a, z):
    assert T[n].count(a) == 1, (n, T[n].count(a), a[:70])
    T[n] = T[n].replace(a, z)


one("finance_app.py", '''                "/finance/api/lab/phone/setup",            # S1556
''', '''                "/finance/api/lab/phone/setup",            # S1556
                "/finance/api/lab/dthxl",                  # S1813: the lab PC fetches the month's DTH Excel; lab_dthxl.py checks its signature
''')
one("lab_dthpay.py", '''        bp.add_url_rule(BASE + "/excel", "s1809_excel", frame(XL.get))
''', '''        bp.add_url_rule(BASE + "/excel", "s1809_excel", frame(XL.get))
        bp.add_url_rule(XL.PC_URL, "s1813_dthxl", XL.pc, methods=["POST"])  # S1813
''')
X = "lab_dthxl.py"
one(X, "On lab_dthpay's page: box(u)", '''The lab PC (S1813, his "Set it up, and this will be a regular feature in the lab PC, and the system generated one will be read only"): pc() gives that PC, by its own signature, the running month and the one
before, as locked sheets; C:/ClinicLabAgent/dth_excel.py there places them. Nothing else is given by that door.
On lab_dthpay's page: box(u)''')
one(X, "import collections\nimport datetime as dt\nimport io\n", "import base64\nimport collections\nimport datetime as dt\nimport hashlib\nimport io\nimport json\nimport os\n")
one(X, "from flask import Response, request\n", "from flask import Response, jsonify, request\n")
one(X, 'FROM_M = "2026-12"\n', '''FROM_M = "2026-12"
PC_FROM, PC_URL = "2027-01", "/finance/api/lab/dthxl"
PC_STAFF = True                                                            # the lab PC also makes the staff's own blank Excel of the month from their template; False when they stop typing
PC_STATE = os.path.join(os.environ.get("LAB_HOME", "/root/labdata"), "dthxl_pc.json")
''')
one(X, "def build(c, month, out):\n", "def build(c, month, out, lock=None):\n")
one(X, "    wb.save(out)\n", "    if lock is not None:\n        lock.append(locked(wb))\n    wb.save(out)\n")
one(X, "def box(u, base):\n", '''def locked(wb):
    """The lab PC's copy: every sheet locked, the first says what it is. Returns the tag: the same while the figures and the day are the same."""
    from openpyxl.styles import Font                                       # noqa: PLC0415
    tag = hashlib.sha256((J.today() + repr([[s.title] + list(s.iter_rows(values_only=True)) for s in wb])).encode("utf-8")).hexdigest()[:24]
    s, n = wb.worksheets[0], J.stamp()
    for i, t in enumerate(("FILLED BY THE SYSTEM - READ ONLY", "Up to date: %d %s %s, %s" % (int(n[8:10]), MON[int(n[5:7]) - 1][:3], n[:4], n[11:16]),
                           "From the DTH entries, then reception, then Labmate. Correct a mistake there: it comes here by itself.")):
        s.cell(row=i + 1, column=5, value=t).font = Font(bold=i < 2, color="9E2318" if i == 0 else "1E2A2A")
    for s in wb:
        s.protection.sheet, s.protection.autoFilter, s.protection.sort, s.protection.formatColumns = True, False, False, False
    return tag


def pc_months():
    """The running month and the one before (a late correction still reaches it), from January 2027."""
    t = J.today()[:7]
    y, m = map(int, t.split("-"))
    return [k for k in (t, "%04d-%02d" % ((y, m - 1) if m > 1 else (y - 1, 12))) if k >= PC_FROM]


def pc_place(k):
    y, m = int(k[:4]), int(k[5:])
    a = y if m >= 4 else y - 1
    return "%d-%02d" % (a, (a + 1) % 100), "DTH PATHOLOGY STATEMENT %s %d SYSTEM.xlsx" % (MON[m - 1][:3], y)


def pc():
    """POST, signed by the lab PC's own key (lab_door): {have: {month: tag}, state: {...}} -> the running months; the bytes only where the tag is another one."""
    import lab_door as D                                                   # noqa: PLC0415
    label, body, _name, _mtime, err = D._signed("dthxl", 65536)
    if err:
        return err
    if D._is_dth(label):
        return D._no("REFUSED", "this file is for the lab PC", 403)
    try:
        j = json.loads(body.decode("utf-8"))
        have, state = dict(j.get("have") or {}), dict(j.get("state") or {})
    except (ValueError, TypeError, AttributeError, UnicodeDecodeError):
        return D._no("REFUSED", "not a JSON object", 400)
    out, c = [], J.con()
    try:
        for k in pc_months():
            f, g = io.BytesIO(), []
            build(c, k, f, g)
            d, n = pc_place(k)
            out.append({"m": k, "dir": d, "file": n, "tag": g[0], "b64": None if have.get(k) == g[0] else base64.b64encode(f.getvalue()).decode("ascii")})
    finally:
        c.close()
    try:
        t = "%s.%d.tmp" % (PC_STATE, os.getpid())
        with open(t, "w", encoding="utf-8") as fh:
            json.dump({"at": J.stamp(), "state": {str(a)[:20]: str(b)[:200] for a, b in list(state.items())[:12]}}, fh)
        os.chmod(t, 0o600)
        os.replace(t, PC_STATE)
    except OSError:                                                        # the file goes out all the same
        pass
    d, n = pc_place(J.today()[:7])
    return jsonify(ok=True, months=out, staff={"m": J.today()[:7], "dir": d, "file": n.replace(" SYSTEM", "")} if PC_STAFF else None)


def pc_line():
    """For his box: what the lab PC last said."""
    from html import escape                                                # noqa: PLC0415
    try:
        with open(PC_STATE, encoding="utf-8") as fh:
            d = json.load(fh)
        n, s = d["at"], d["state"]
        return "<div class=sm>On the lab PC: %s. Last checked %d %s, %s.</div>" % (
            escape(s.get("file") or "no file yet") + (" (%s)" % escape(s["note"]) if s.get("note") else ""), int(n[8:10]), MON[int(n[5:7]) - 1][:3].title(), n[11:16])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ""


def box(u, base):
''')
one(X, '''lists what does not agree.</div></section>" % " ".join(''', '''lists what does not agree.</div>%s</section>" % (" ".join(''')
one(X, "for i, k in enumerate(months()[:12]))\n", "for i, k in enumerate(months()[:12])), pc_line())\n")
for n in PIN:
    open(os.path.join(sys.argv[2], n), "wb").write(T[n].encode("utf-8"))