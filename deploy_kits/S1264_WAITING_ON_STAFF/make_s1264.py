#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1264.py -- builds kit S1264_WAITING_ON_STAFF's TO files FROM THE LIVE BYTES (F-472): refuses unless each live file is
the FROM it was built on, and every piece it replaces is found exactly once.
    python3 make_s1264.py <live owner_console.py> <live owner_console.html> <escalate.py of the kit> <out dir>"""
import hashlib
import os
import shutil
import sys

FROM = {"owner_console.py": "d841c472", "owner_console.html": "1662c51a"}

PY_BLOCK = r'''# ---- S1264 (kit S1264_WAITING_ON_STAFF . the parent S688 . 13-Dec-2026 . his FINAL 15:32 on mock-up Gf3dwM8bLqctqmjaw7ZrU5, his word 15:42) ---
#  K1 of the console build. ONE new section, 'Waiting on staff', right under 'Needs you': every line on a staff list that is late by its
#  class (escalate.py: A/C open from an earlier day; D/W/M past their own allowance), flagged 1 hour after that person's actual punch
#  (no punch: the stand-in's; nobody by noon: 12:00; Bhati 10:30; Amir's 'AnyDesk se kaam'), with his five buttons; 'Coming up'
#  shows what will reach him and when; 'On time' folds the rest. The section is escalate.section on the copy (nothing new is read
#  live). And the act door (POST /finance/console/api/act, his login alone) is mounted beside the console's own doors.
#  Fail-soft: escalate.py missing or faulty = one grey line in the section; the console and its doors stand as before.
try:
    import escalate as _s1264_esc                                    # noqa: PLC0415 -- beside this file
except Exception as _ex_s1264:                                       # noqa: BLE001
    _s1264_esc = None
    print("S1264 escalate.py not loaded: %r" % (_ex_s1264,), file=sys.stderr)
_init_before_s1264 = init


def init(app, db_getter, require_fn, unit="packs"):                  # noqa: F811 -- S1264: + the act door
    _init_before_s1264(app, db_getter, require_fn, unit)
    try:
        if _s1264_esc is not None:
            _s1264_esc.init(app, db_getter, require_fn, unit)
    except Exception as e:                                           # noqa: BLE001
        print("S1264 act door NOT mounted: %r" % (e,), file=sys.stderr)


def sec_waiting(con, cx):
    try:
        if _s1264_esc is None:
            raise RuntimeError("escalate.py is not loaded")
        return _s1264_esc.section(con, cx, L)
    except Exception as e:                                           # noqa: BLE001 -- never takes the reading down
        return dict(ok=False, name="Waiting on staff", chip="not read", cls="n", word="", lines=[unread("Waiting on staff", e)])


ORDER = tuple(x for k, f in ORDER for x in ([(k, f), ("waiting", sec_waiting)] if k == "needs" else [(k, f)]))
# ---- S1264 end ---------------------------------------------------------------------------------------------------------------------------
'''
PY_ANCHOR = 'if __name__ == "__main__":\n    if "--build" in sys.argv:\n'

HTML_SUBS = [
    ("@media (max-width:460px){ details.sec>summary{flex-wrap:wrap}",
     ".line>button.act{font:inherit;font-size:.8rem;color:var(--fg);background:var(--paper);white-space:nowrap;border:1px solid var(--line);"
     "border-radius:8px;padding:0 12px;min-height:42px;display:inline-flex;align-items:center;cursor:pointer}\n"
     ".line>button.act:disabled{opacity:.55;cursor:default}\n"
     ".line .done{display:block;font-size:.8rem;color:var(--warn-ink);font-weight:600}\n"
     ".line.flash{outline:2px solid var(--accent);outline-offset:1px}   /* S1264: the line a notification opened */\n"
     "@media (max-width:460px){ details.sec>summary{flex-wrap:wrap}"),
    ("  var S=null, LABEL='', openKeys={}, firstDraw=true, tries=0, timer=null, fills={};",
     "  var S=null, LABEL='', openKeys={}, firstDraw=true, tries=0, timer=null, fills={}, jumped=false;"),
    ("    if(l.table&&l.table.rows&&l.table.rows.length){\n      var ds=el('details','sub2');",
     "    if(l.aid)d.id=l.aid;   // S1264: a notification opens the console on this person's lines\n"
     "    if(l.acts&&l.act){ for(var ai=0;ai<l.acts.length;ai++){ (function(k,lab){ var bt=el('button','act',lab); bt.type='button';\n"
     "      bt.addEventListener('click',function(){ act(d,k,l.act); }); d.appendChild(bt); })(l.acts[ai][0],l.acts[ai][1]); } }\n"
     "    if(l.table&&l.table.rows&&l.table.rows.length){\n      var ds=el('details','sub2');"),
    ("  function draw(){\n",
     "  function act(row,k,a){   // S1264: one tap, recorded with his name and time; never a confirm dialog (his built-in browser cannot answer one)\n"
     "    var bs=row.querySelectorAll('button.act'), i, p={}, x;\n"
     "    for(i=0;i<bs.length;i++)bs[i].disabled=true;\n"
     "    for(x in a)p[x]=a[x]; p.act=k;\n"
     "    fetch('/finance/console/api/act',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(p)})\n"
     "     .then(function(r){ return r.json().catch(function(){ return {ok:false,error:'the server answered '+r.status}; }); })\n"
     "     .then(function(d){ var m=row.querySelector('.m'); if(m)m.appendChild(el('span','done',(d&&d.ok)?d.note:('Not recorded: '+((d&&d.error)||'try again'))));\n"
     "        if(!(d&&d.ok)){ for(i=0;i<bs.length;i++)bs[i].disabled=false; } else { setTimeout(function(){ tries=0; load(true); },4000); } })\n"
     "     .catch(function(){ for(i=0;i<bs.length;i++)bs[i].disabled=false; });\n"
     "  }\n"
     "  function jump(){   // S1264: '#w-<person>' opens Waiting on staff on that person's first line\n"
     "    var h=(location.hash||'').replace('#',''), e, s;\n"
     "    if(!/^w-[a-z_]+$/.test(h)){ jumped=true; return; }\n"
     "    e=document.getElementById(h); if(!e)return;\n"
     "    s=e.closest('details.sec'); if(s&&!s.open){ s.open=true; openKeys[s.getAttribute('data-k')]=true; }\n"
     "    e.classList.add('flash'); e.scrollIntoView({block:'center'}); jumped=true;\n"
     "  }\n"
     "  function draw(){\n"),
    ("    firstDraw=false;\n    tile(S.tile,S);\n    applyFills();\n",
     "    firstDraw=false;\n    tile(S.tile,S);\n    applyFills();\n    if(!jumped)jump();\n"),
    ("    else{b.textContent=(hm||'no reading yet')+' · refresh'; b.disabled=false;}",
     "    else{b.textContent=(hm?('Updated '+hm.replace(/^as of /,'')):'no reading yet')+' · auto'; b.disabled=false;\n"
     "         b.title='Refreshes itself every 2 minutes and when you come back to it; tap to refresh now';}   // S1264"),
    ("  setInterval(function(){ if(!document.hidden){tries=0; load(false);} },300000);",
     "  setInterval(function(){ if(!document.hidden&&!document.querySelector('details.sub2[open]')){tries=0; load(true); loadFills();} },120000);   // S1264 (his word 15:42): a fresh reading every 2 minutes while open; not while he has a table open\n"
     "  window.addEventListener('hashchange',function(){ jumped=false; jump(); });"),
]


def md5(b):
    return hashlib.md5(b).hexdigest()


def main(a):
    lpy, lhtml, esc, out = a[:4]
    os.makedirs(out, exist_ok=True)
    py, html = open(lpy, "rb").read(), open(lhtml, "rb").read()
    for name, b in (("owner_console.py", py), ("owner_console.html", html)):
        if md5(b)[:8] != FROM[name]:
            raise SystemExit("REFUSED: live %s is %s, not %s" % (name, md5(b)[:8], FROM[name]))
    t = py.decode("utf-8")
    if t.count(PY_ANCHOR) != 1 or "S1264" in t:
        raise SystemExit("REFUSED: owner_console.py anchor count %d, or S1264 already in it" % t.count(PY_ANCHOR))
    t = t.replace(PY_ANCHOR, PY_BLOCK + PY_ANCHOR)
    h = html.decode("utf-8")
    for old, new in HTML_SUBS:
        if h.count(old) != 1:
            raise SystemExit("REFUSED: owner_console.html piece found %d times: %r" % (h.count(old), old[:60]))
        h = h.replace(old, new)
    open(os.path.join(out, "owner_console.py"), "wb").write(t.encode("utf-8"))
    open(os.path.join(out, "owner_console.html"), "wb").write(h.encode("utf-8"))
    shutil.copyfile(esc, os.path.join(out, "escalate.py"))
    for f in ("owner_console.py", "owner_console.html", "escalate.py"):
        print("%s %s" % (md5(open(os.path.join(out, f), "rb").read()), f))


if __name__ == "__main__":
    main(sys.argv[1:])
