# -*- coding: utf-8 -*-
"""make_s1727.py <folder of the live files> <folder to write> -- anchored edits of lab_typed.py, lab_collect.py, lab_report_check.py, lab_door.py (each anchor once, else stop)."""
import hashlib
import os
import sys

LIVE, TO = sys.argv[1], sys.argv[2]
FROM = {"lab_typed.py": "df1fd61f", "lab_collect.py": "6db1d5b8", "lab_report_check.py": "64eaf6a6", "lab_door.py": "10eebf96"}


def edit(name, pairs):
    raw = open(os.path.join(LIVE, name), "rb").read()
    if hashlib.md5(raw).hexdigest()[:8] != FROM[name]:
        sys.exit("%s is not at its FROM pin" % name)
    t = raw.decode("utf-8")
    for a, b in pairs:
        if t.count(a) != 1:
            sys.exit("%s: anchor %d times: %r" % (name, t.count(a), a[:90]))
        t = t.replace(a, b)
    out = t.encode("utf-8")
    open(os.path.join(TO, name), "wb").write(out)
    print(name, FROM[name], "->", hashlib.md5(out).hexdigest()[:8])


edit("lab_typed.py", [
    ('report\' as before. The range is the letter\'s own.', 'report\' as before. The range is the letter\'s own (S1727: in the old words or the new ones of 24-Dec-2026; \'below 5.7\' = 5.7 itself is high).'),
    ('rx(r"do not exceed ()(\\d+)"))],', 'rx(r"(?:do not exceed ()|CRP is usually (below) )(\\d+)"))],'),
    ('rx(r"^Normal value\\s+" + R2))],', 'rx(r"^(?:Normal value\\s+|Sufficient\\s*:\\s*)" + R2))],'),
    ('    "G01S03T18": [(None, rx(r"^Patient\'?s? Value\\s*=\\s*" + N), rx(r"^Normal\\s*-?\\s+" + R2 + r"\\s*%"))],',
     '    "G01S03T18": [(None, rx(r"^Patient\'?s? Value\\s*(?:%\\s*HbA[1I]C\\s*)?=\\s*" + N), (rx(r"^Normal\\s*-?\\s+" + R2 + r"\\s*%"), rx(r"^(Below) (\\d+(?:\\.\\d+)?)\\s*%\\s*:\\s*Normal\\b")))],'),
    ('BLANK = {"G01S03T24"', 'BLANK = {"G01S03T18": rx(r"^Patient\'?s? Value\\s*(?:%\\s*HbA[1I]C\\s*)?=\\s*(?:[a-z%]|$)"), "G01S03T24"'),
    ('    g = one(p, t) if p else None\n    return (g[0], g[1]) if g else ("", "")',
     '    for q in p if isinstance(p, tuple) else (p,):                          # S1727: the old words, else the new\n        g = one(q, t) if q else None\n        if g:\n            return ("".join(g[:-1]), g[-1])\n    return ("", "")'),
    ('            out.append({"name": name, "v": g[0] + g[1], "a": a, "b": b, "word": False})',
     '            lt = a.lower() == "below"                                      # S1727: normal is under this figure, the figure itself is not\n            out.append({"name": name, "v": g[0] + g[1], "a": "" if lt else a, "b": b, "word": False, "lt": lt})'),
    ('        return "high" if float(m.group(2)) > float(x["b"]) or (m.group(1) == ">" and float(m.group(2)) >= float(x["b"]))',
     '        return "high" if float(m.group(2)) > float(x["b"]) or ((m.group(1) == ">" or (x.get("lt") and not m.group(1))) and float(m.group(2)) >= float(x["b"]))'),
])
edit("lab_collect.py", [
    ("        hi = (dt.date.fromisoformat(r[\"day\"]) + dt.timedelta(days=2)).isoformat() + \" 99\"\n",
     "        hi = (dt.date.fromisoformat(r[\"day\"]) + dt.timedelta(days=2)).isoformat() + \" 99\"\n"
     "        sid = slip_sample(c, r, hi)                    # S1727: reception's entry of the very same slip, however it was entered\n"
     "        if sid:\n"
     "            link(c, r[\"id\"], sid, \"slip\")\n"
     "            n += 1\n"
     "            continue\n"),
    ("def _claimed(c, bk, rid):\n",
     "def slip_sample(c, r, hi):\n"
     "    \"\"\"S1727 (his OK 29-Dec-2026 21:51): the one sample entered at reception with this entry's own slip number, of the same slip book and\n"
     "    the same days, that no other entry holds -- so the slip's photo shows on its card. Not certain in every point = None.\"\"\"\n"
     "    slip = J.norm_num(r[\"slip_no\"])\n"
     "    if not slip or r[\"kind\"] not in (\"centre\", \"dth_opd\"):\n"
     "        return None\n"
     "    xs = [(i, k, b) for i, k, b, s in c.execute(\"SELECT id, kind, book, slip_no FROM lab_sample WHERE cancelled_at IS NULL AND day>=? AND day<=?\", (r[\"day\"], hi))\n"
     "          if J.norm_num(s) == slip]\n"
     "    if len(xs) != 1:\n"
     "        return None\n"
     "    sid, kind, book = xs[0]\n"
     "    if not (book == r[\"place\"] if r[\"kind\"] == \"centre\" else kind == \"dth_opd\" or book == \"DTH OPD\"):\n"
     "        return None\n"
     "    for i, s, x in c.execute(\"SELECT id, slip_no, sample_id FROM lab_collect WHERE cancelled_at IS NULL AND id<>?\", (r[\"id\"],)):\n"
     "        if x == sid or J.norm_num(s) == slip:\n"
     "            return None\n"
     "    m = c.execute(\"SELECT bkey FROM lab_match WHERE sample_id=?\", (sid,)).fetchone()\n"
     "    if m and m[0] and c.execute(\"SELECT 1 FROM lab_collect WHERE bkey=? AND id<>?\", (m[0], r[\"id\"])).fetchone():\n"
     "        return None\n"
     "    return sid\n\n\n"
     "def _claimed(c, bk, rid):\n"),
])
t = open(os.path.join(LIVE, "lab_report_check.py"), encoding="utf-8").read()
i, j = t.index("    h = \"\"\n    if rows:\n        h += (\"<h2>Notes to change in Labmate"), t.index("    if LT.may_set(u):\n        h += \"<div class='kl'><a href='%s'>Report fixes")
edit("lab_report_check.py", [
    (t[i:j], "    # S1727: the wording is handed out as a Notepad file (lab_notes.py), never to be copied off a web page: the layout is spoilt that way\n"
             "    h = (\"<div class='cd'><b>Report notes for Labmate%s</b><div class='kl'>Each note as a Notepad file, and the sheet for Dr Bhawna.</div><div class='big'>\"\n"
             "         \"<a class='kbt gn' href='%s'>Open the report notes</a></div></div>\") % (\" \\u00b7 %d to paste\" % len(rows) if rows else \"\", LT.BASE + \"/notes\")\n"),
    ('"approved": "Approved \\u00b7 support types it into Labmate"', '"approved": "Approved \\u00b7 to be pasted into Labmate from its Notepad file"'),
])
edit("lab_door.py", [
    ('    ("S1377", "lab_html_fix", None,', '    ("S1727", "lab_notes", "S1595", "the report notes for Labmate as Notepad files, and the sheet for Dr Bhawna"),\n    ("S1377", "lab_html_fix", None,'),
])
