#!/usr/bin/env python3
"""make_s1382.py <dir with the live calls_staff.py shavez_home.py> <out dir> -- S1382's two files from their live bytes (pinned): exact,
once-only edits. The Call Console's own lines on Shavez's home; today's open, earlier days folded."""
import hashlib, os, sys
SRC, OUT = sys.argv[1], sys.argv[2]
FROM = {"calls_staff.py": "9e2ae6419039388e615ad1b570ca4924", "shavez_home.py": "03abf32f1925da9087b0d492d0f4c63e"}


def rd(n):
    b = open(os.path.join(SRC, n), "rb").read()
    h = hashlib.md5(b).hexdigest()
    if h != FROM[n]:
        sys.exit("!! %s is %s, not %s" % (n, h[:8], FROM[n][:8]))
    return b.decode("utf-8")


def one(s, a, b):
    if s.count(a) != 1:
        sys.exit("!! %d hits for %r" % (s.count(a), a[:90]))
    return s.replace(a, b)


# ------------------------------------------------------------------------------------------------ calls_staff.py (added fields only)
c = rd("calls_staff.py")
c = one(c, "def build_lists(conn, key, now=None, inbox_path=None, fin_db=None):\n", '''# ---- S1382_SHAVEZ_CALL_LINES (the parent, S716, 15-Dec-2026; the owner 18:28 and 18:30: today's calls first, earlier days folded, and "use that
# exact formatting" of the Call Console). Every Incoming-missed and WhatsApp row also carries its DAY and the pieces of the Call Console's own
# line -- calls_console.needs_you (who . unknown . the last three contacts as icon and time . 'nobody has answered' . 'waiting ...' . how many
# missed) and calls_console.wa_awaiting (the chat's card) -- so a home draws exactly what the console draws. Added fields; nothing else moves.
def s1382_day_h(iso, today):
    try:
        d = _dt.date.fromisoformat(iso)
        return "" if d == today else d.strftime("%a %d-%b")
    except Exception:
        return ""


def s1382_miss(rr, p, calls, first, n, now, pt=None, more=""):
    """rr + the Needs-you line of this caller. `calls` in time order; a contact of another day than the missed call's says its day."""
    try:
        day = first["t"].date() if first.get("t") is not None else now.date()
        name = p.get("name") or (pt or {}).get("name", "")
        cid = p.get("cid") or (pt or {}).get("cid", "") or ""
        chain = []
        for x in (calls or [])[-3:]:
            t_h = x.get("t_h") or ""
            if x.get("t") is not None and x["t"].date() != day:
                t_h = ("aaj " if x["t"].date() == now.date() else x["t"].strftime("%d-%b ")) + t_h
            chain.append({"kind": x.get("kind") or "", "t_h": t_h, "svg": CC.ICONS.get(x.get("kind") or "", "")})
        rr["day"], rr["day_h"] = day.isoformat(), s1382_day_h(day.isoformat(), now.date())
        rr["line"] = {"who": (name + (" · " + cid if cid else "")) if name else (p.get("phone_h") or rr.get("phone_h") or ""),
                      "unknown": bool(p.get("unknown")), "chain": chain, "text": "nobody has answered",
                      "sub": " · ".join(x for x in (("waiting " + CC.wait_words(CC.wait_h(first["t"], now))) if first.get("t") is not None else "", more) if x),
                      "n": int(n or 1)}
    except Exception as ex:                              # noqa: BLE001 -- the row as it was
        print("S1382 line: %r" % (ex,), file=sys.stderr)
    return rr


def s1382_chat(rr, c, now):
    """rr + the WhatsApp card of this chat. Its day = the day the patient last wrote."""
    try:
        day = str(c.get("upto") or "")[:10] or now.date().isoformat()
        rr["day"], rr["day_h"] = day, s1382_day_h(day, now.date())
        rr["card"] = {"who": (c["name"] + (" · ID " + c["cid"] if c.get("cid") else "")) if c.get("name") else "Unknown number",
                      "wait_h": c.get("wait_h", ""), "tone": c.get("tone", ""), "phone_h": c.get("phone_h", ""), "last_h": c.get("last_h", ""),
                      "n": int(c.get("n") or 1), "first_h": c.get("first_h", ""), "media": c.get("media", ""), "text": c.get("text", ""),
                      "tried": c.get("tried", "")}
    except Exception as ex:                              # noqa: BLE001
        print("S1382 card: %r" % (ex,), file=sys.stderr)
    return rr


def build_lists(conn, key, now=None, inbox_path=None, fin_db=None):
''')
c = one(c, '''            missed.append(row(p["phone"], name, unknown, sub, hi=True, kind="missed",
                              sort=first["t"].strftime("%H:%M:%S") if first["t"] else "", dx=dx))''',
'''            missed.append(s1382_miss(row(p["phone"], name, unknown, sub, hi=True, kind="missed",
                                         sort=first["t"].strftime("%H:%M:%S") if first["t"] else "", dx=dx), p, p["calls"], first, len(open_), now, pt))''')
c = one(c, '''                missed.append(row(ph, name, unknown, " · ".join(b for b in bits if b), hi=True, kind="missed",
                                  sort=" " + first["t"].strftime("%H:%M:%S"), dx=dx))''',
'''                missed.append(s1382_miss(row(ph, name, unknown, " · ".join(b for b in bits if b), hi=True, kind="missed",
                                             sort=" " + first["t"].strftime("%H:%M:%S"), dx=dx), py, list(py["calls"]) + list(tcalls), first, len(open_),
                                         now, pt, more=" · ".join(x for x in (
                                             "missed after hours" if word == "Missed after hours" else "",
                                             ("tried %d time%s yesterday" % (ytries, "" if ytries == 1 else "s")) if ytries else "") if x)))''')
c = one(c, "        wa_rows.append(rr)\n", "        wa_rows.append(s1382_chat(rr, c, now))\n")

# ------------------------------------------------------------------------------------------------ shavez_home.py
h = rd("shavez_home.py")
h = one(h, 'VERSION = "S1367"\n', 'VERSION = "S1382"      # S1382 (the parent, S716, 15-Dec-2026; his 18:28, 18:30): the Call Console card in the console\'s own lines -- today\'s\n'
           '#                        missed calls and WhatsApps open, the earlier days\' folded (calls_staff.py gives each row its day and line)\n')
a = h.index(".nyr{display:grid;"); z = h.index(".cchip{border:")
h = h[:a] + '''.ny{display:flex;gap:10px;align-items:center;padding:9px 12px;margin:0;border-radius:8px;background:#fbe1de;border-left:3px solid #b3261e;color:#1d211f}
.ny .t{flex:1;min-width:0;font-size:14px;overflow-wrap:anywhere}.ny .t .sub{display:block;color:#3f4541;font-size:13.5px}.ny .n{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:15px;color:#b3261e}
.unk{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12px;padding:2px 8px;border-radius:999px;background:#fdf1c7;color:#7a5c00;white-space:nowrap}
.chain{display:inline-flex;flex-wrap:wrap;align-items:center;gap:4px 6px;vertical-align:middle}.ny .na{color:#b3261e;white-space:nowrap}.chain .c{display:inline-flex;align-items:center;gap:3px}.chain .c span{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12.5px}.chain .arr{color:#3f4541;font-size:12px}
.chain .ic,#clegend .ic{width:17px;height:17px;flex:none;display:block}
.btn{font-weight:600;font-size:12.5px;white-space:nowrap;border-radius:6px;padding:9px 12px;color:#fff;background:#1f5f4a;border:1px solid #1f5f4a}
.awc{border:1px solid #D5DBE1;border-radius:12px;background:#fff;padding:12px 14px;display:flex;flex-direction:column;gap:6px;min-width:0}
.awc .a1{display:flex;justify-content:space-between;gap:8px;font-size:14px;font-weight:600;color:#1B1F24}.awc .nm{min-width:0;overflow-wrap:anywhere}.awc .wt{white-space:nowrap}.awc .wt.rose{color:#B3261E}.awc .wt.amber{color:#8A5A00}
.awc .a2{font-size:13px;color:#4A5562;overflow-wrap:anywhere}.awc .a3{font-size:14px;color:#1B1F24;overflow-wrap:anywhere}
.awg{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:8px}.awb{min-height:42px;border:1px solid #1F5FBF;border-radius:8px;background:#fff;color:#1F5FBF;font-size:14px;font-weight:600;display:flex;align-items:center;justify-content:center}.awb.pri{background:#1F5FBF;color:#fff}
.cgh{font-size:13px;font-weight:800;margin:4px 0 0}details.cold{border:1px solid #CFE0F2;border-radius:10px;background:#fff}details.cold>summary{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:11px 12px;min-height:44px;font-size:13px;font-weight:800;color:#3B4642}
details.cold>div{display:flex;flex-direction:column;gap:6px;padding:0 10px 10px}
@media (max-width:640px){.ny{flex-wrap:wrap}.ny .t{flex:1 1 100%}.ny .chain{display:flex;width:100%;margin:3px 0}.ny .btn{margin-left:auto}}
''' + h[z:]
h = one(h, 'class=mut>…</div><div id=crows style="display:flex;flex-direction:column;gap:6px"></div><div id=clist', 'class=mut>…</div><div id=clist')
a = h.index("/* ---- calls (S1367):"); z = h.index("/* ---- his own counts (this page's api) */")
h = h[:a] + r'''/* ---- calls (S1367 the console's own lists; S1382 the console's own LINES): today's missed calls and WhatsApps open, the earlier days' under
   one folded line; the other three lists as chips. A row without its line (an older answer) is drawn from its name and words. */
var CT=[['again','Dobara call'],['eve','Shaam ke call'],['due','Follow-up call']],cOpen=false,cMore={};
var CL=[['in_ok','In'],['in_miss','Missed'],['out_ok','Out'],['out_miss','No answer'],['wa_in','WhatsApp aaya'],['wa_out','WhatsApp jawab']];
function cu(t){return '/portal/console/staff?tab='+t+(AS?('&as='+encodeURIComponent(AS)):'');}
function cMiss(r){var l=r.line||{who:r.name||r.phone_h||'',chain:[],text:'',sub:r.sub||'',n:1},w=el('div','ny'),t=el('div','t'),a=el('div');
 a.appendChild(el('b',null,l.who||''));if(l.unknown){a.appendChild(document.createTextNode(' '));a.appendChild(el('span','unk','unknown number'));}
 a.appendChild(document.createTextNode('  '));var ch=el('span','chain');(l.chain||[]).forEach(function(it,i){if(i)ch.appendChild(el('span','arr','→'));
  var c=el('span','c');c.innerHTML=String(it.svg||'');c.appendChild(el('span',null,it.t_h||''));ch.appendChild(c);});a.appendChild(ch);
 if(l.text){a.appendChild(document.createTextNode('  '));a.appendChild(el('b','na',l.text));}t.appendChild(a);if(l.sub)t.appendChild(el('span','sub',l.sub));w.appendChild(t);
 w.appendChild(el('b','n',String(l.n||1)));var b=el('a','btn','Call back');b.href=cu('missed');w.appendChild(b);return w;}
function cChat(r){var k=r.card||{who:r.name||r.phone_h||'',phone_h:r.phone_h||'',last_h:'',n:1,text:'',media:r.msg||r.sub||''},w=el('div','awc'),a=el('div','a1');
 a.appendChild(el('span','nm',k.who||''));a.appendChild(el('span','wt '+(k.tone||''),k.wait_h||''));w.appendChild(a);
 w.appendChild(el('div','a2',(k.phone_h||'')+(k.last_h?(' · last message '+k.last_h):'')+(Number(k.n)>1?(' · '+k.n+' messages since '+(k.first_h||'')):'')));
 var m=[k.media||'',k.text?('“'+k.text+'”'):''].filter(Boolean).join(' · ');if(m)w.appendChild(el('div','a3',m));if(k.tried)w.appendChild(el('div','a2',k.tried));
 var g=el('div','awg');[['Reply','awb pri'],['Call','awb']].forEach(function(b){var q=el('a',b[1],b[0]);q.href=cu('wa');g.appendChild(q);});w.appendChild(g);return w;}
function cPut(box,id,list,fn,max){list.forEach(function(r,i){var w=fn(r);if(i>=max&&!cMore[id])w.hidden=true;box.appendChild(w);});
 if(list.length>max&&!cMore[id]){var s=el('button',null,'+ '+(list.length-max)+' aur');s.type='button';s.style.cssText='font:inherit;font-size:12px;font-weight:700;color:#1D5B8C;background:none;border:0;padding:8px 0;text-align:left;cursor:pointer';
  s.onclick=function(){cMore[id]=true;Array.prototype.forEach.call(box.children,function(x){x.hidden=false;});s.remove();};box.appendChild(s);}}
function cGroup(box,title,col,id,list,fn,max){if(!list.length)return;var h=el('div','cgh',title);h.style.color=col;box.appendChild(h);var g=el('div');g.style.cssText='display:flex;flex-direction:column;gap:6px';cPut(g,id,list,fn,max);box.appendChild(g);}
function calls(){if(AS)$('cgo').href='/portal/console/staff?as='+encodeURIComponent(AS);
 j('/portal/console/staff/api/lists'+Q).then(function(d){var b=$('cbody'),C=$('cchips'),L=$('clist'),G=$('clegend');C.textContent='';L.textContent='';G.textContent='';
 if(!d||!d.ok||!d.counts){$('cnet').textContent='';$('cmiss').textContent='';b.className='am';b.textContent='Call ki list abhi nahi khuli — poora console kholiye';return;}
 var k=d.counts,left=Number(k.missed||0)+Number(k.wa||0),T=d.tabs||{},ms=T.missed||[],wa=T.wa||[],today=String(d.now||'').slice(0,10);
 function now(r){return !r.day||!today||r.day>=today;}function old(r){return !now(r);}
 var m1=ms.filter(now).reverse(),w1=wa.filter(now).reverse(),m0=ms.filter(old),w0=wa.filter(old);   /* today's: the newest first */
 CT.forEach(function(x){var n=Number(k[x[0]]||0);if(x[0]==='eve'&&!d.evening)return;left+=n;if(!n)return;var a=el('a','cchip',x[1]);a.href=cu(x[0]);a.appendChild(el('b',null,String(n)));C.appendChild(a);});
 var s=$('cnet');s.textContent=(m1.length||w1.length)?(' · aaj '+[m1.length?(m1.length+' missed'):'',w1.length?(w1.length+' WhatsApp'):''].filter(Boolean).join(' · ')+' baaki'):'';s.style.color='#b3261e';
 $('cmiss').textContent=d.built_h?('· '+d.built_h+' tak ka'):'';
 var read=d.fu_ok!==false&&d.wa_ok!==false&&d.carry_ok!==false,ok=!left&&read;b.className=(ok||(read&&!m1.length&&!w1.length))?'gr':'mut';
 b.textContent=ok?'Sab se baat ho gayi ✓':(!read?'Kuch list abhi nahi khuli — poora console kholiye':((!m1.length&&!w1.length)?'Aaj ka koi missed call ya WhatsApp baaki nahi ✓':''));
 if(ms.length||wa.length){var sv={};ms.forEach(function(r){((r.line||{}).chain||[]).forEach(function(i){sv[i.kind]=i.svg;});});CL.forEach(function(x){if(!sv[x[0]])return;var g=el('span');g.style.cssText='display:inline-flex;align-items:center;gap:4px;white-space:nowrap';g.innerHTML=String(sv[x[0]]);g.appendChild(document.createTextNode(x[1]));G.appendChild(g);});}
 cGroup(L,'Aaj ke missed call · '+m1.length,'#b3261e','m1',m1,cMiss,5);cGroup(L,'Aaj ke WhatsApp · '+w1.length,'#1e7a45','w1',w1,cChat,3);
 if(m0.length||w0.length){var D=el('details','cold');D.open=cOpen;var S=el('summary');
  S.appendChild(el('span',null,'Pichhle din ke baaki · '+[m0.length?(m0.length+' missed'):'',w0.length?(w0.length+' WhatsApp'):''].filter(Boolean).join(' · ')));var q=el('span',null,cOpen?'band karein':'dekhiye');q.style.color='#1D5B8C';S.appendChild(q);D.appendChild(S);
  D.addEventListener('toggle',function(){cOpen=D.open;q.textContent=cOpen?'band karein':'dekhiye';});
  var B=el('div'),days={};m0.forEach(function(r){(days[r.day]=days[r.day]||{h:r.day_h,m:[],w:[]}).m.push(r);});w0.forEach(function(r){(days[r.day]=days[r.day]||{h:r.day_h,m:[],w:[]}).w.push(r);});
  Object.keys(days).sort().reverse().forEach(function(y){var v=days[y];cGroup(B,'Missed call · '+(v.h||y),'#b3261e','m'+y,v.m,cMiss,20);cGroup(B,'WhatsApp · '+(v.h||y),'#1e7a45','w'+y,v.w,cChat,20);});
  D.appendChild(B);L.appendChild(D);}
 });}
''' + h[z:]
h = one(h, "function mine(){j('/finance/mine/api'+Q).then(function(d){",
        "function fresh(v){if(!v||v==='__VERSION__')return;try{if(sessionStorage.getItem('s1382v')===v)return;sessionStorage.setItem('s1382v',v);}catch(e){return;}location.reload();}   /* F-2211: a home left open renews itself, once per version */\n"
        "function mine(){j('/finance/mine/api'+Q).then(function(d){fresh(d&&d.version);")

for n, t in (("calls_staff.py", c), ("shavez_home.py", h)):
    compile(t, n, "exec")
    o = t.encode("utf-8")
    open(os.path.join(OUT, n), "wb").write(o)
    print("%s  %s" % (hashlib.md5(o).hexdigest(), n))
