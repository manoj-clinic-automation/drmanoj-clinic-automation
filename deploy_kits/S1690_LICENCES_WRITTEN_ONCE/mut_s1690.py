#!/usr/bin/env python3
"""mut_s1690.py -- S1690's mutants (the session's proof). python3 -B mut_s1690.py --live <app folder> --kit <kit folder>"""
import os, shutil, subprocess, sys, tempfile
def opt(k): return sys.argv[sys.argv.index(k) + 1]
LIVE, KIT = opt("--live"), opt("--kit")
M = [('def s1273_item_view(**kw):\n    out = s1265_item_view(**kw)', 'def s1273_item_view(**kw):\n    out = _ITEM_BASE(**kw)', "the S1265 link skipped"),
     ('    nid = s1279_renew_item(db, item_id, new_expiry, *a, **k)', '    nid = s1273_renew_item(db, item_id, new_expiry, *a, **k)', "S1279's carry skipped"),
     ('            _RN_DUE_LIST = RN.due_list\n            RN.due_list = s1279_due_list\n', '            _RN_DUE_LIST = RN.due_list\n', "due_list not re-bound"),
     ('add it here with <b>+ Add a receipt</b>.</div>\n{% for p in props %}', 'add it here.</div>\n{% for p in props %}', "the box's help words"),
     ('NN_PORTAL = ("https://e-nagarsewaup.gov.in/", "Pay on e-NagarSewa")', 'NN_PORTAL = ("https://ptms-citizen.nagarnigambareilly.com/", "Pay on the Nagar Nigam portal")', "the portal button"),
     ('    if d.get("portal") != "e-NagarSewa":\n        return n\n', '', "receipt_note's portal word"),
     ('        try:\n            ar.app.before_request(_s1292_before)', '        try:\n            pass', "S1292's before_request"),
     ('    if not S1265_MOUNTED or S1273_MOUNTED:', '    if S1273_MOUNTED:', "S1273's condition"),
     ('    return parse_enagarsewa(t) if is_enagarsewa(t) else _parse_receipt_pre1296(t)', '    return _parse_receipt_pre1296(t)', "the e-NagarSewa reader"),
     ('    nid = renew_item(db, item_id, new_expiry, *a, **k)\n    try:\n        why = nopaper_map', '    nid = _RN_RENEW(db, item_id, new_expiry, *a, **k)\n    try:\n        why = nopaper_map', "S1229's carry skipped")]
red = 0
for i, (a, b, what) in enumerate(M, 1):
    w = tempfile.mkdtemp(prefix="mut_s1690_")
    s = open(os.path.join(KIT, "licences.py"), encoding="utf-8").read()
    if s.count(a) != 1:
        print("M%02d %s: anchor not once (%d) -- counted red" % (i, what, s.count(a))); red += 1; continue
    open(os.path.join(w, "licences.py"), "w", encoding="utf-8").write(s.replace(a, b))
    out = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.join(KIT, "walk_s1690.py"), "--live", LIVE, "--files", w],
                         capture_output=True, text=True, timeout=300).stdout
    r = "RESULT GREEN" not in out
    red += r
    print("M%02d %s %s" % (i, what, "RED" if r else "GREEN (missed!)"))
    shutil.rmtree(w, ignore_errors=True)
print("MUTANTS %d/%d red" % (red, len(M)))
