#!/usr/bin/env python3
"""make_s996.py -- builds kit S996's two changed files from their FROM bytes (exact anchors, each found once)."""
import sys, hashlib, os
K = os.path.dirname(os.path.abspath(__file__))
def md5(b): return hashlib.md5(b).hexdigest()
def sub(t, old, new, what):
    n = t.count(old)
    if n != 1:
        sys.exit("anchor %s found %d times" % (what, n))
    return t.replace(old, new)

# ---- the Staff Register: one route + one desk button
src = open(os.path.join(K, "from/staff_register/staff_register.py"), encoding="utf-8").read()
assert md5(src.encode()) == "2ddeef432fd5f6a0ab37070615007766", "staff_register FROM"
src = sub(src, "v0.18(S238) — Step 0 condensed for print",
          "v0.19(S996, S559, 29-Nov-2026; D1143) — THE STAFF-ADVANCE VIEW: /register/salary/advances (owner only,\n"
          "              read only, advance_view.py on salary_policy.compute): left to give now per staff, the\n"
          "              month's money lines in rupees, running advances, 'Give now' opens the ledger's New entry\n"
          "              filled in; a 'Staff advances' button on the salary desk. No 50 % limit on that page.\n"
          "v0.18(S238) — Step 0 condensed for print", "docstring")
src = sub(src, '  <a class="btn" href="{{ prefix }}/salary/flow/preview?ym={{ ym }}">&#128196; Salary sheets</a>\n',
          '  <a class="btn" href="{{ prefix }}/salary/flow/preview?ym={{ ym }}">&#128196; Salary sheets</a>\n'
          '  <a class="btn" href="{{ prefix }}/salary/advances" title="Before you give an advance: what is left of the month">&#128176; Staff advances</a>\n',
          "desk button")
ROUTE = '''@app.route(APP_PREFIX + "/salary")
@require("salary")
def salary_view():
    return _render_salary(request.args.get("ym"), current_user(request))
'''
NEW = ROUTE + '''

# S996 (D1143, his words 29-Nov-2026 14:43-15:57): THE STAFF-ADVANCE VIEW. Owner only (the salary gate), READ ONLY:
# advance_view.py renders it from salary_policy.compute(ym) and the staff ledger's own close dry run. Writes nothing.
@app.route(APP_PREFIX + "/salary/advances")
@require("salary")
def salary_advances_view():
    _hdr = {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"}
    P, perr = _policy_module()
    if P is None:
        return ("The salary engine could not be loaded (%s). Nothing was changed." % html.escape(perr)), 500, _hdr
    try:
        import advance_view as _AV
    except Exception as e:                                   # noqa: BLE001
        return ("The advance view could not be loaded (%s). Nothing was changed." % type(e).__name__), 500, _hdr
    os.environ.setdefault("ATT_REGISTER_DB", DB_PATH)
    try:
        body, code = _AV.render((request.args.get("ym") or "").strip(), (request.args.get("staff") or "").strip(),
                                P, prefix=APP_PREFIX)
    except Exception as e:                                   # noqa: BLE001
        return ("The advance view could not be worked out (%s). Nothing was changed; the salary desk still "
                "works." % type(e).__name__), 500, _hdr
    return body, code, _hdr
'''
src = sub(src, ROUTE, NEW, "route")
os.makedirs(os.path.join(K, "to/staff_register"), exist_ok=True)
open(os.path.join(K, "to/staff_register/staff_register.py"), "w", encoding="utf-8").write(src)

# ---- the Staff Ledger: New entry filled from the view's link + an "Advances view" nav link
led = open(os.path.join(K, "from/staff_ledger.py"), encoding="utf-8").read()
assert md5(led.encode()) == "3a712d08c7deb30c0f170abc4b328a38", "staff_ledger FROM"
led = sub(led, 'APP_VERSION = "4.4-S995-REPAY"', 'APP_VERSION = "4.5-S996-PREFILL"', "version")
led = sub(led, "                          f'<a href=\"{URL_PREFIX}/advances\">Advances</a>',\n",
          "                          f'<a href=\"{URL_PREFIX}/advances\">Advances</a>',\n"
          "                          '<a href=\"/register/salary/advances\"><b>Advances view</b></a>',   # S996\n",
          "nav")
led = sub(led, '''        return page("New entry", body, u)

    @app.route(URL_PREFIX + "/mine")''', '''        if request.method == "GET":                                   # S996: filled from the Advances view
            body += s996_prefill_js(request.args, cats, staff_names())
        return page("New entry", body, u)

    @app.route(URL_PREFIX + "/mine")''', "entry return")
FN = '''

def s996_prefill_js(args, cats, names):
    """S996 (D1143): the Staff Register's Advances view opens New entry as
    ?staff=<name>&amount=<rupees>&category=ADVANCE_ISSUE. Only a known staff name, a category this login may
    enter and a whole amount are taken; anything else is ignored. The form is only FILLED -- nothing is saved
    until he presses Save entry, and every check of the form (ceiling, chooser, duplicate) runs as before."""
    st = (args.get("staff") or "").strip()
    cat = (args.get("category") or "").strip()
    amt = (args.get("amount") or "").strip()
    fill = {}
    if st and st not in names:
        return ""                     # S996 second look: a name not on the list fills NOTHING (never the first staff)
    if st:
        fill["staff"] = st
    if cat and cat in cats:
        fill["category"] = cat
    if amt.isdigit() and 0 < int(amt) <= 10000000:
        fill["amount"] = int(amt)
    if not fill:
        return ""
    return ("<script>(function(){var F=%s,f=document.getElementById('ef');if(!f)return;"
            "function ev(e,t){try{e.dispatchEvent(new Event(t,{bubbles:true}));}catch(x){}}"
            "function put(n,v){var e=f.elements[n];if(!e)return;e.value=String(v);ev(e,'input');ev(e,'change');}"
            "if(F.staff!==undefined)put('staff',F.staff);if(F.category!==undefined)put('category',F.category);"
            "if(F.amount!==undefined)put('amount',F.amount);"
            "if(f.date_from&&!f.date_from.value){var d=new Date(),p=function(n){return(n<10?'0':'')+n;};"
            "put('date_from',d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate()));}"
            "})();</script>" % json.dumps(fill).replace("</", "<\\\\/"))
'''
led = sub(led, "\ndef s995_words(sched):", FN + "\n\ndef s995_words(sched):", "prefill fn")
open(os.path.join(K, "to/staff_ledger.py"), "w", encoding="utf-8").write(led)
print("MADE", md5(src.encode()), md5(led.encode()))
