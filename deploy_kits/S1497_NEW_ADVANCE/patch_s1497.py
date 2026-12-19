#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""patch_s1497.py -- the small counted edits of kit S1497 in three files other kits also change. Every anchor must be found exactly once or
NOTHING is written.   python3 patch_s1497.py <file> <out>   (the name of <file> says which edits)"""
import os, sys
NP = '    print("no_punch not installed: %s: %s" % (type(_nopunch_err).__name__, _nopunch_err), file=sys.stderr)\n'
EDITS = {
    "staff_register.py": [(NP, NP + '''
# S1497 (the same session; the owner's FINAL drawing of 20:24): the New advance page and the staff's own request for one live in
# advance_new.py. The S996 page above stays underneath (other months, ?view=old, or a fault).
try:
    import advance_new as _advnew
    _advnew.install(app, sys.modules[__name__])
except Exception as _advnew_err:                         # noqa: BLE001
    print("advance_new not installed: %s: %s" % (type(_advnew_err).__name__, _advnew_err), file=sys.stderr)
''')],
    "staff_ledger.py": [
        ("""                          '<a href="/register/salary/advances"><b>Advances view</b></a>',   # S996\n""",
         """                          '<a href="/register/salary/advances"><b>New advance</b></a>',     # S996, S1497\n"""),
        ('''        body = msg + f"""<div class="card"><form method="post" id="ef">\n''',
         '''        if is_checker:                                                # S1497: advances have their own page; the rest stays here\n'''
         '''            msg += ('<div class="card" style="display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;max-width:674px">'\n'''
         '''                    '<span>An advance? Its own page shows what is left to give.</span>'\n'''
         '''                    '<a href="/register/salary/advances" style="background:#22c55e;color:#08240f;font-weight:700;border-radius:12px;padding:12px 18px">'\n'''
         '''                    'New advance</a></div>')\n'''
         '''        body = msg + f"""<div class="card"><form method="post" id="ef">\n'''),
    ],
    "owner_console.html": [
        ("{k:'np',name:'Attendance requests',u:'/register/nopunch/api/console',pre:''}]",
         "{k:'np',name:'Attendance requests',u:'/register/nopunch/api/console',pre:''},\n"
         "                  {k:'ad',name:'Advance requests',u:'/register/advance/api/console',pre:''}]"),
        ("if(u){ln.href=u; ln.link=dr.name;} if(l.b)", "if(u){ln.href=u; ln.link=l.link||dr.name;} if(l.b)"),
    ],
}


def patch(name, s):
    for a, b in EDITS[name]:
        n = s.count(a)
        if n != 1:
            raise SystemExit("%s: anchor found %d times, not once: %s" % (name, n, a[:90]))
        s = s.replace(a, b)
    return s


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    with open(src, encoding="utf-8", newline="") as f:
        s = f.read()
    new = patch(os.path.basename(src), s)
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write(new)
    print("patched", os.path.basename(src))
