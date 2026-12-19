#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""patch_s1495.py -- the small counted edits of kit S1495 in files that other kits also change. Every anchor must be found exactly once (or the
number said) or NOTHING is written.   python3 patch_s1495.py <file> <out>   (the name of <file> says which edits)"""
import os, sys
TAG = '<script src="/register/nopunch.js" defer></script>'
PUSH = ("})();</script>__PUSH__</body></html>", "})();</script>__PUSH__" + TAG + "</body></html>")
EDITS = {
    "staff_register.py": [('    print("att_correction not installed: %s: %s" % (type(_attcorr_err).__name__, _attcorr_err), file=sys.stderr)\n',
         '    print("att_correction not installed: %s: %s" % (type(_attcorr_err).__name__, _attcorr_err), file=sys.stderr)\n\n# S1495 (the parent, S741, 19-Dec-2026; the owner\'s FINAL drawing of 20:24): the salary month-end in six steps lives in salary_month.py beside\n# this file. It wraps the salary pages above and the lock; those stay underneath and are shown if it is missing or at fault. The selftest\n# walks the pages underneath (the kit\'s own walk walks the new ones).\nif "--selftest" not in sys.argv:\n    try:\n        import salary_month as _salmonth\n        _salmonth.install(app, sys.modules[__name__])\n    except Exception as _salmonth_err:                   # noqa: BLE001\n        print("salary_month not installed: %s: %s" % (type(_salmonth_err).__name__, _salmonth_err), file=sys.stderr)\n\n# S1495 (the same session; the owner\'s FINAL drawing of 18:51): the days without a punch on the staff\'s own screens, asked for with a tap,\n# approved by Shavez and then the owner, live in no_punch.py. The requests are ordinary present_request rows.\ntry:\n    import no_punch as _nopunch\n    _nopunch.install(app, sys.modules[__name__])\nexcept Exception as _nopunch_err:                        # noqa: BLE001\n    print("no_punch not installed: %s: %s" % (type(_nopunch_err).__name__, _nopunch_err), file=sys.stderr)\n')],
    "staff_ledger.py": [('            return page("Salary", "<p style=\'color:red\'>bad month</p>", u)\n        msg = request.args.get("msg", "")\n',
         '            return page("Salary", "<p style=\'color:red\'>bad month</p>", u)\n        # S1495 (the owner, 19-Dec-2026): this page is retired. The informed flags and the close are steps 2 and 3 of the register\'s\n        # salary month. ?old=1 still draws it (the selftest, and a way back).\n        if request.args.get("old") != "1":\n            return redirect("/register/salary/flow" + (f"?ym={month}" if request.args.get("m") else ""))\n        msg = request.args.get("msg", "")\n'),
        ('.get(URL_PREFIX + f"/salary?m={YM}")', '.get(URL_PREFIX + f"/salary?m={YM}&old=1")'),
        ('.get(URL_PREFIX + "/salary?m=2031-03")', '.get(URL_PREFIX + "/salary?m=2031-03&old=1")'),
        ],
    "reception_home.py": [PUSH],
    "darpan_home.py": [PUSH],
    "staff_home.py": [('})();</script><script src="/portal/push/lab.js" defer></script></body></html>',
                       '})();</script><script src="/portal/push/lab.js" defer></script>' + TAG + "</body></html>")],
    "aaj_kaam.html": [("\n</body></html>", "\n" + TAG + "\n</body></html>")],
    # Shavez: the requests in his red bar and on top of his Aaj ka kaam (S1495). The rows are window.npRow's, from the same script.
    "shavez_home.py": [
        PUSH,
        ("function ck(){if(AS)return;j('/finance/checks/api/bar').then(function(d){var s=$('ck');",
         "var NP=[];   /* S1495: attendance requests waiting for him, answered in place */\n"
         "function npBar(){var s=$('ck'),C=$('ckchips'),o=$('npchip');if(o)o.remove();if(!NP.length){if(s.dataset.np){s.hidden=true;delete s.dataset.np;}return;}\n"
         " if(s.hidden){s.hidden=false;s.dataset.np='1';C.textContent='';$('ckbig').textContent='Check karein';}\n"
         " var a=el('a','chip','Attendance ');a.id='npchip';a.href='#c2b';a.appendChild(el('b',null,String(NP.length)));C.insertBefore(a,C.firstChild);}\n"
         "function np(){if(AS)return;j('/register/nopunch/api/waiting').then(function(d){NP=(d&&d.ok&&d.rows)||[];npBar();paint();});}\n"
         "window.npReady=np;\n"
         "function npRows(){return NP.map(function(w){return {o:0,n:window.npRow?window.npRow(w,np):line(w.name+' · '+w.day,'attendance','am','/register/review')};});}\n"
         "function ck(){if(AS)return;j('/finance/checks/api/bar').then(function(d){ckDraw(d);npBar();});}\n"
         "function ckDraw(d){var s=$('ck');delete s.dataset.np;"),
        ("else a.textContent=p;C.appendChild(a);});});}", "else a.textContent=p;C.appendChild(a);});}"),
        ("function paint(){var a1=SB.rows.concat(LIST.c1),a2=LIST.c2;", "function paint(){var a1=SB.rows.concat(LIST.c1),a2=npRows().concat(LIST.c2);"),
        ("var t=PG.all+MH.all+SB.all,", "var t=PG.all+MH.all+SB.all+NP.length,"),
        ("function all(){head();ck();", "function all(){head();ck();np();"),
    ],
    # the owner's console: one more door in its own list; a line may carry its two buttons
    "owner_console.html": [
        ("{k:'xf',name:'X-ray films',u:'/finance/slips/film/order/api/console',pre:''}]",
         "{k:'xf',name:'X-ray films',u:'/finance/slips/film/order/api/console',pre:''},\n"
         "                  {k:'np',name:'Attendance requests',u:'/register/nopunch/api/console',pre:''}]"),
        ("var ln={dot:l.level==='flag'?'w':'n',text:t}; if(u){ln.href=u; ln.link=dr.name;}",
         "var ln={dot:l.level==='flag'?'w':'n',text:t}; if(u){ln.href=u; ln.link=dr.name;} if(l.b)ln.b=l.b; if(l.acts&&l.act){ln.acts=l.acts; ln.act=l.act;}   // S1495"),
        ("fetch('/finance/console/api/act',{method:'POST'", "fetch(a.url||'/finance/console/api/act',{method:'POST'"),
        ("else { setTimeout(function(){ tries=0; load(true); },4000); } })", "else { setTimeout(function(){ if(a.url){loadScan(); return;} tries=0; load(true); },a.url?1500:4000); } })"),
    ],
}


def patch(name, s):
    if name == "staff_ledger.py":                             # the selftest's two reads of one address
        x = '.get(URL_PREFIX + "/salary?m=2031-02")'
        if s.count(x) != 2:
            raise SystemExit("staff_ledger.py: %d selftest reads, not two" % s.count(x))
        s = s.replace(x, x[:-2] + '&old=1")')
    for a, b in EDITS[name]:
        n = s.count(a)
        if n != 1:
            raise SystemExit("%s: anchor found %d times, not once: %s" % (name, n, a[:90]))
        s = s.replace(a, b)
    return s


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    nm = sys.argv[3] if len(sys.argv) > 3 else os.path.basename(src)
    with open(src, encoding="utf-8", newline="") as f:
        s = f.read()
    new = patch(nm, s)
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write(new)
    print("patched", nm)
