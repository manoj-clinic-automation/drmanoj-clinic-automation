#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1131.py -- S1131_VEHICLE_PAPERS: exact, counted edits on the FROM bytes -> the TO files.

    python3 -B make_s1131.py <from dir (the live assetapp)> <to dir>

FROM pins: rm.py e3e22ff5 (S1126) . renewals_one.py ff3a02f1 (S1130). V4b part 1 of S624_VEHICLES_RENEWALS_PLAN (board 2):
rm.py  R1 papers() carries the id of the paper kept with the row (renewals_one.paper_of -- read only, as rm reads renewals_one);
       R2 the vehicle page's Scan column: 'Open' (the kept paper) or 'not on file'; the last column 'Done ✓' opening that row's
       form on the Renewals list (no row: 'Renewals ›' as before); R3 the note under the table.
renewals_one.py  N1 the Renewals page opens the row a link names (#s1130x<id>): its Done ✓ form unfolded, scrolled to.
"""
import hashlib
import os
import sys

FROM, TO = sys.argv[1], sys.argv[2]
PINS = {"rm.py": "e3e22ff5", "renewals_one.py": "ff3a02f1"}


def load(n):
    raw = open(os.path.join(FROM, n), "rb").read()
    if hashlib.md5(raw).hexdigest()[:8] != PINS[n]:
        sys.exit("STOP: %s is %s, not its FROM pin %s" % (n, hashlib.md5(raw).hexdigest()[:8], PINS[n]))
    return raw.decode("utf-8")


def edit(s, old, new, name):
    c = s.count(old)
    if c != 1:
        sys.exit("STOP: %s: %r found %d times" % (name, old[:70], c))
    return s.replace(old, new)


rm = load("rm.py")
rm = edit(rm, '''def papers(db, v):
    out = []
    for k, w, rows in _paper_rows(db, v):
        if rows:
            r = rows[0]
            d, st = _paper_state(r)
            out.append({"key": k, "word": w, "row": r, "till": r["expires_on"], "days": d, "state": st, "more": len(rows) - 1})
        else:
            out.append({"key": k, "word": w, "row": None, "till": None, "days": None, "state": "none", "more": 0})
    return out
''', '''def _s1131_pid(db, item_id):
    """S1131: the id of the paper kept with a Renewals row (renewals_one.paper_of, S1130) -- read only; None when none or not mounted."""
    ro = sys.modules.get("renewals_one")
    try:
        p = ro.paper_of(db, item_id) if (ro is not None and hasattr(ro, "paper_of")) else None
        return p["id"] if p is not None else None
    except Exception:                                                # noqa: BLE001
        return None


def papers(db, v):
    out = []
    for k, w, rows in _paper_rows(db, v):
        if rows:
            r = rows[0]
            d, st = _paper_state(r)
            out.append({"key": k, "word": w, "row": r, "till": r["expires_on"], "days": d, "state": st, "more": len(rows) - 1,
                        "pid": _s1131_pid(db, r["id"])})
        else:
            out.append({"key": k, "word": w, "row": None, "till": None, "days": None, "state": "none", "more": 0, "pid": None})
    return out
''', "R1")
rm = edit(rm, '''<td class=sub>not on file yet</td><td><a href="{{url_for('renewals')}}">Renewals ›</a></td></tr>{% endfor %}</table>''',
          '''<td>{% if p.pid %}<a href="{{url_for('s1130_paper_file', pid=p.pid)}}" target=_blank rel=noopener>Open</a>{% else %}<span class=sub>not on file</span>{% endif %}</td>'''
          '''<td>{% if p.row %}<a href="{{url_for('renewals', all=1)}}#s1130x{{p.row.id}}" style="font-weight:600">Done ✓</a>{% else %}<a href="{{url_for('renewals')}}">Renewals ›</a>{% endif %}</td></tr>{% endfor %}</table>''',
          "R2")
rm = edit(rm, "The dates are the Renewals list's own rows. Its “Done ✓” and the paper's scan come with the next step.",
          "The dates are the Renewals list's own rows. “Done ✓” opens that row on the Renewals list; a paper kept with it opens here.", "R3")
ro = load("renewals_one.py")
ro = edit(ro, "function s1130p(s){var f=s.form;f.querySelector('.s1130file').hidden=(s.value!=='file');f.querySelector('.s1130pick').hidden=(s.value!=='pick');}\n",
          "function s1130p(s){var f=s.form;f.querySelector('.s1130file').hidden=(s.value!=='file');f.querySelector('.s1130pick').hidden=(s.value!=='pick');}\n"
          "document.addEventListener('DOMContentLoaded',function(){var h=location.hash||'';if(!/^#s1130x\\\\d+$/.test(h)){return;}"
          "var e=document.getElementById(h.slice(1));if(e){e.hidden=false;e.scrollIntoView({block:'center'});}});\n", "N1")
os.makedirs(TO, exist_ok=True)
for n, s in (("rm.py", rm), ("renewals_one.py", ro)):
    open(os.path.join(TO, n), "wb").write(s.encode("utf-8"))
    print("%s %s -> %s" % (n, PINS[n], hashlib.md5(s.encode("utf-8")).hexdigest()[:8]))
