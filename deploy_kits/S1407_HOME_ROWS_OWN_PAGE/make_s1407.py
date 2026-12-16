"""make_s1407.py <old dir> <new dir> -- the three files of S1407 from the live ones; every piece must be there exactly once."""
import sys
O, N = sys.argv[1:3]
def edit(f, pairs):
    s = open(O + "/" + f, encoding="utf-8").read()
    for a, b in pairs:
        if s.count(a) != 1: raise SystemExit("%s: %d times: %s" % (f, s.count(a), a[:90]))
        s = s.replace(a, b)
    open(N + "/" + f, "w", encoding="utf-8").write(s)

# ------------------------------------------------------------------ the finance app's home helpers
edit("home_foot.py", [
 ('  foot(lang, preview, old, help) its foot; without the frame, the link to the old tiles alone.\n',
  '  foot(lang, preview, old, help) its foot; without the frame, the link to the old tiles alone.\n'
  '  doors()                        S1407: the morning lines\' own doors, from morning_entry.LINES (the one list of them).\n'
  '  preview(name, card)            S1407: the owner\'s preview of a staff home -- its line, and a tap that keeps ?as= or says what the person would see.\n'),
 ('import importlib.util\nimport os\n', 'import importlib.util\nimport json\nimport os\n'),
])
s = open(N + "/home_foot.py", encoding="utf-8").read().rstrip("\n") + '''


# ------------------------------------------------------------------ S1407_HOME_ROWS_OWN_PAGE (the parent, S723, 16-Dec-2026; F-2230, F-2231)
DOOR_FIX = {"blood": "/finance/slips/pending?t=blood"}              # 'Report baaki kholiye': the list where a late blood report is answered


def doors():
    """{morning line: the page where it is entered}. {} when the list cannot be read: the rows then open the morning card, as before."""
    try:
        import morning_entry                                        # noqa: PLC0415 -- the finance app's own module, already mounted
        out = {ln["key"]: ln["door"] for ln in morning_entry.LINES if str(ln.get("door") or "").startswith("/")}
        out.update({k: v for k, v in DOOR_FIX.items() if k in out})
        return out
    except Exception:                                               # noqa: BLE001
        return {}


def doors_js():
    return json.dumps(doors()).replace("<", "\\\\u003c")


# pages that take ?as= from the owner, and pages that show the owner something else than the staff login sees
AS_PAGES = ["/finance/aaj", "/finance/lab/c"]
OTHER = {
    "/finance/slips": "the slip desk, to write OPD and X-ray slips",
    "/finance/porders": "the order steps for staff: order, scan the bill, call the supplier",
    "/register/review": "the days whose attendance is still to be entered",
    "/register/me": "the punches of that login",
    "/register/attcorr": "their own step of the attendance correction",
    "/finance/clinic/match": "the morning match, to fill in",
    "/finance/clinic/check/mine": "the mistakes in their own name",
    "/finance/checks": "the questions waiting for them",
    "/portal/ring/list": "the list only, without your box on top",
    "/scanapp/intake": "the scan page only",
    "/finance/sanjeevni/alerts": "the medicine alerts in their own name",
    "/ledger": "the entry page for staff money",
}


def preview(name, card):
    """The owner's line at the top of a staff home he previews, in English. A tap on a page that takes ?as= keeps it; a tap on a page that is
    different for him says so first."""
    cfg = json.dumps(dict(card=card, as_=AS_PAGES, other=OTHER, name=name)).replace("<", "\\\\u003c")
    return ('<div id=s1407pv style="background:#FFF4D6;color:#7A520A;font-size:12px;padding:6px 10px;border-radius:8px">Preview of ' + name +
            '&#39;s home. Lines that wait in their own name (Check karein, Day check, medicine alerts) show only on their own login.</div>'
            '<script>(function(){var C=' + cfg + ',box;function as(){try{return new URLSearchParams(location.search).get("as")||"";}catch(e){return "";}}'
            'function say(t,go){if(box)box.remove();box=document.createElement("div");box.id="s1407say";box.setAttribute("role","status");'
            'box.style.cssText="position:fixed;left:12px;right:12px;bottom:12px;z-index:99998;max-width:560px;margin:0 auto;background:#161C1A;color:#fff;border-radius:12px;padding:12px 14px;font:14px/1.45 system-ui,sans-serif;display:flex;flex-direction:column;gap:10px";'
            'var p=document.createElement("div");p.textContent=t;box.appendChild(p);var r=document.createElement("div");r.style.cssText="display:flex;gap:10px";'
            '[["Open my page",function(){location.href=go;}],["Close",function(){box.remove();box=null;}]].forEach(function(b){var x=document.createElement("button");x.type="button";x.textContent=b[0];'
            'x.style.cssText="flex:1;min-height:44px;border:0;border-radius:8px;background:#fff;color:#161C1A;font:700 14px system-ui,sans-serif;cursor:pointer";x.onclick=b[1];r.appendChild(x);});box.appendChild(r);document.body.appendChild(box);}'
            'document.addEventListener("click",function(e){var a=e.target&&e.target.closest?e.target.closest("a[href]"):null;if(!a||!as())return;var u;try{u=new URL(a.href,location.href);}catch(x){return;}'
            'if(u.origin!==location.origin)return;var p=u.pathname.replace(/\\\\/$/,"");'
            'if(p==="/finance/subah"){u.searchParams.set("as",C.card);a.href=u.href;return;}'
            'if(C.as_.indexOf(p)>=0){u.searchParams.set("as",as());a.href=u.href;return;}'
            'var k=C.other[p]||(p.indexOf("/register/attcorr/")===0?C.other["/register/attcorr"]:"");if(!k)return;'
            'e.preventDefault();say("On "+C.name+"\\u2019s login this opens "+k+". Your own login shows a different page here.",u.href);},true);})();</script>')
'''
open(N + "/home_foot.py", "w", encoding="utf-8").write(s)

TICK = r"""/* S1407: work with no page of its own (or done on paper) is said done here: two taps, then the list's own door */
function tick(r,href){var w=el('div','ln'),t=el(href?'a':'span',null,r.text);if(href)t.href=href;w.appendChild(t);
 if(r.done){w.appendChild(el('span','s gr','✓'));return w;}
 if(!AS&&!r.can_tick){w.appendChild(el('span','s am','baaki'));return w;}
 var b=el('button','tk','Ho gaya'),k=0,h;b.type='button';b.onclick=function(){if(AS){b.textContent='Preview only';setTimeout(function(){b.textContent='Ho gaya';},2000);return;}
  if(!k){k=1;b.textContent='Pakka?';b.classList.add('on');h=setTimeout(function(){k=0;b.textContent='Ho gaya';b.classList.remove('on');},5000);return;}
  clearTimeout(h);b.disabled=true;b.textContent='…';fetch('/finance/aaj/api/tick',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:r.id})})
   .then(function(x){return x.json();}).catch(function(){return null;}).then(function(x){if(x&&x.ok){aaj();return;}k=0;b.disabled=false;b.classList.remove('on');b.textContent='Nahi hua — dobara';});};
 w.appendChild(b);return w;}
"""
TCSS = ".tk{flex:none;font:inherit;font-size:12px;font-weight:800;min-height:36px;padding:0 12px;border:1px solid #0E6E5C;border-radius:8px;background:#fff;color:#0E6E5C;cursor:pointer;white-space:nowrap}.tk.on{background:#0E6E5C;color:#fff}\n"

# ------------------------------------------------------------------ Shivani's home
edit("reception_home.py", [
 ('A part that cannot be read says so; it is never a tick. No data written. No patient name or number in this file."""',
  'A part that cannot be read says so; it is never a tick. No data written here (a tick goes to the list\'s own door). No patient name or number in this file.\n\n'
  'S1407_HOME_ROWS_OWN_PAGE (the parent, S723, 16-Dec-2026; his 12:23, F-2230, F-2231): every row opens its own job -- a morning line its own page (morning_entry.LINES, through\n'
  'home_foot.doors), the late order and the bill scan their own lists; work without a page has \'Ho gaya\' in the row. In the owner\'s preview her own-name doors are not asked\n'
  '(they would answer for him), the phone-alert bar is not drawn, and a tap keeps her name or says what she would see."""'),
 ('VERSION = "S1403"', 'VERSION = "S1407"'),
 ('    for k, v in (("__PREVIEW__", staff_home.PREVIEW_LINE % name if preview else ""), ("__NAME__", name),',
  '    for k, v in (("__PREVIEW__", home_foot.preview(name, "reception") if preview else ""), ("__NAME__", name), ("__DOORS__", home_foot.doors_js()),\n'
  '                 ("__PUSH__", "" if preview else \'<script src="/portal/push/lab.js" defer></script>\'),   # F-2231: the bar speaks of the browser it is in'),
 ('    import staff_home                                    # noqa: PLC0415\n    f = home_foot.frame()\n    name =', '    f = home_foot.frame()\n    name ='),
 ('.am{color:#A9730E!important}', TCSS + '.am{color:#A9730E!important}'),
 ("})();</script><script src=\"/portal/push/lab.js\" defer></script></body>", "})();</script>__PUSH__</body>"),
 ("function ck(){j(", "function ck(){if(AS)return;j("),
 ("/* ---- the three lists: one line each, opening under itself */\n", "/* ---- the three lists: one line each, opening under itself */\nvar D=__DOORS__,OWN={'reception.order_arrival':'/finance/porders/s454/late','reception.bill_scan':'/finance/porders/s454/scan'};   /* S1407: each row its own page */\nfunction dr(k){return k==='docterz'?'':sh(D[k],'/finance/subah');}   /* the Docterz reports are made in Docterz on the reception PC: no page here */\n" + TICK),
 ("$('w1').classList.toggle('ok',!o1);fill($('b1'),S.s);}", "$('w1').classList.toggle('ok',!o1);fill($('b1'),S.s);card();}"),
 ("var MON=/^", "/* the answers 'kal kuch nahi hua' are given on the morning card itself */\nfunction card(){var b=$('b1'),n=S.s.some(function(x){return x.nahi&&x.o<2;});if(!S.s.length)return;\n var a=line(n?'Kal kuch nahi hua? Card kholiye':'Subah ka card','→','bl','/finance/subah');a.id='sk';if(n)b.insertBefore(a,b.firstChild);else b.appendChild(a);}\nvar MON=/^"),
 ("var A=[],G=[],wait=0,memo={};", "var A=[],G=[],wait=0,hid=0,memo={};"),
 ("var href=sh(r.door,'/finance/aaj'),g=", "var own=OWN[r.id]||sh(r.door,''),href=own||'/finance/aaj',g="),
 ("if(r.kind==='tick'){if(r.later)return;add(g,{o:r.done?2:1,n:line(r.text,r.done?'✓':(s.key==='week'?'hafta':'baaki'),r.done?'gr':(s.key==='week'?'gy':'am'),href)});}",
  "if(r.kind==='tick'){if(r.later)return;add(g,{o:r.done?2:1,n:tick(r,own)});}\n  else if(AS&&r.preview){hid++;}   /* the door would answer for the owner, not for her */"),
 (" function end(){if(d.partial)A.push(", " function end(){if(hid)A.push({o:3,n:el('div','mut','Work in her own name ('+hid+') shows only on her own login')});if(d.partial)A.push("),
 ("function left(R){return R.filter(function(x){return x.o<2;}).length;}", "function left(R){return R.filter(function(x){return x.o<2;}).length;}function tot(R){return R.filter(function(x){return x.o<3;}).length;}"),
 ("var all=S.s.concat(S.a,S.m),dn=all.length-left(all);if(OK.s&&OK.a&&all.length&&", "var all=S.s.concat(S.a,S.m),al=tot(all),dn=al-left(all);if(OK.s&&OK.a&&al&&"),
 ("$('pgn').textContent=dn+'/'+all.length;$('pgf').style.width=Math.round(100*dn/all.length)+'%';", "$('pgn').textContent=dn+'/'+al;$('pgf').style.width=Math.round(100*dn/al)+'%';"),
 ("var lt=!ok&&!!(s.late||s.carried);R.push({o:ok?2:(lt?0:1),late:lt,", "var lt=!ok&&!!(s.late||s.carried);R.push({o:ok?2:(lt?0:1),late:lt,nahi:/^(scooty|bike|genset|repair)$/.test(s.key),"),
 ("n:line(t||((s.hi||'')+(s.carried?' ('+dm(s.day)+')':'')),ok?'✓':(lt?'late'", "n:line((t||((s.hi||'')+(s.carried?' ('+dm(s.day)+')':'')))+(s.key==='docterz'&&!ok?' — reception PC par Docterz se nikaliye':''),ok?'✓':(lt?'late'"),
 ("ok?'gr':(lt?'rd':'am'),'/finance/subah')});}", "ok?'gr':(lt?'rd':'am'),dr(s.key))});}"),
 ("R.push(FAIL(s.hi||'','/finance/subah'));", "R.push(FAIL(s.hi||'',dr(s.key)));"),
 (" j('/finance/clinic/check/api/mine').then(", " if(!AS)j('/finance/clinic/check/api/mine').then("),
])

# ------------------------------------------------------------------ Shavez's home
edit("shavez_home.py", [
 ('home_foot.py); this file is his page and his counts: page(login, preview) and api(login, today)."""',
  'home_foot.py); this file is his page and his counts: page(login, preview) and api(login, today).\n\n'
  'S1407_HOME_ROWS_OWN_PAGE (the parent, S723, 16-Dec-2026; F-2230 - F-2232, D1469): each morning line opens its own page; work without a page has \'Ho gaya\' in the\n'
  'row; the owner\'s preview does not ask his own-name doors; his phone alert renews itself here; Staff Ledger in the Staff box."""'),
 ('VERSION = "S1397" ', 'VERSION = "S1407" '),
 ('    import staff_home                                    # noqa: PLC0415\n    f = home_foot.frame()\n    return (HOME_HTML.replace("__PREVIEW__", staff_home.PREVIEW_LINE % "Shavez" if preview else "")',
  '    f = home_foot.frame()\n    return (HOME_HTML.replace("__PREVIEW__", home_foot.preview("Shavez", "shavez") if preview else "").replace("__DOORS__", home_foot.doors_js())\n'
  '            .replace("__PUSH__", "" if preview else \'<script src="/portal/push/lab.js" defer></script>\')   # F-2232'),
 ("details{margin:0}summary{cursor:pointer;", TCSS + "details{margin:0}summary{cursor:pointer;"),
 ('  <a href="/register/review"><span>Staff Register</span><span id=sr></span></a></div>', '  <a href="/register/review"><span>Staff Register</span><span id=sr></span></a>\n  <a href="/ledger"><span>Staff Ledger</span><span>entry</span></a></div>'),
 ("})();</script></body></html>", "})();</script>__PUSH__</body></html>"),
 ("function ck(){j(", "function ck(){if(AS)return;j("),
 ("var LIST={c1:[],c2:[],c3m:[]},", "var D=__DOORS__;   /* S1407: each morning line its own page */\n" + TICK + "var LIST={c1:[],c2:[],c3m:[]},"),
 ("function put(g,r){var href=sh(r.door,'/finance/aaj');", "function put(g,r){var own=sh(r.door,''),href=own||'/finance/aaj';"),
 ("if(ok)done++;G[g].push({o:ok?2:1,n:line(r.text,ok?'✓':'baaki',ok?'gr':'am',href)});return;}", "if(ok)done++;G[g].push({o:ok?2:1,n:r.kind==='tick'?tick(r,own):line(r.text,'✓','gr',href)});return;}\n  if(AS&&r.preview)return;   /* the door would answer for the owner, not for him */"),
 ("ok?'gr':(s.late||s.carried?'rd':'am'),'/finance/subah')});}", "ok?'gr':(s.late||s.carried?'rd':'am'),sh(D[s.key],'/finance/subah'))});}"),
 ("R.push(FAIL(s.hi||'','/finance/subah'));", "R.push(FAIL(s.hi||'',sh(D[s.key],'/finance/subah')));"),
 ("function daycheck(){j(", "function daycheck(){if(AS)return;j("),
])
