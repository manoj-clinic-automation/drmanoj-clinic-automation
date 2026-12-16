"""make_s1409.py <old dir> <new dir> -- bhawna_home.py and staff_home.py of S1409 from the live ones; every piece must be there exactly as often as said."""
import re, sys
O, N = sys.argv[1:3]
TEXT = {"#161C1A": "#101C19", "#5B6661": "#2C3A36", "#3B4642": "#2C3A36", "#F4F6F5": "#E3EBE8"}                     # everywhere on the two homes
LAB = {"#B23A2E": "#9E2318", "#FBECEA": "#FBDDD8", "#A9730E": "#6B4200", "#7A520A": "#6B4200", "#FBF5E8": "#FFEFCB", "#1D5B8C": "#17487F", "#E3F0FA": "#D5E5F8",
       "#E2F0EB": "#D9EFE2", "#0E6E5C": "#0B5F5F", "#2E7D3A": "#1B5E38", "#CFE3DD": "#A9BAB3", "#EEDDB8": "#CFA24A"}                                             # the lab parts only
def colours(html, keep):
    """`keep`: a line that begins with one of these is not a lab part (attendance, petty book, scan, forms ...): its own colours stay."""
    out = []
    for ln in html.split("\n"):
        m = dict(TEXT) if ln.lstrip().startswith(keep) else dict(TEXT, **LAB)
        out.append(re.sub("|".join(m), lambda x: m[x.group(0)], ln))
    return "\n".join(out)
def edit(f, pairs, keep):
    s = open(O + "/" + f, encoding="utf-8").read()
    for a, b in pairs:
        if s.count(a) != 1: raise SystemExit("%s: %d times: %s" % (f, s.count(a), a[:100]))
        s = s.replace(a, b)
    i = s.index('HOME_HTML = r"""'); j = s.index('"""', i + 16)
    open(N + "/" + f, "w", encoding="utf-8").write(s[:i] + colours(s[i:j], keep) + s[j:])

CSS = ("#labbody{display:flex;flex-direction:column;gap:8px}"
       ".rows{background:#fff;border:1px solid #A9BAB3;border-radius:10px;overflow:hidden;display:flex;flex-direction:column}.rows .pt{padding:7px 10px}.rows .pt+.pt{border-top:1px solid #A9BAB3}"
       ".pt b{font-weight:800}.ln2{font-size:12px;font-weight:700;color:#2C3A36}.ln3{font-size:12px;font-weight:600;color:#2C3A36}.tags{display:flex;gap:4px;flex-wrap:wrap;justify-content:flex-end;align-items:center}\n")
# the helpers both pages share: dates as '14 Dec', SRL as Agilus, the two-line strip NK's strip_line makes
JS = r"""/* S1409: a date reads '14 Dec' -- a lab field that begins with one, a date with its time, a '14-Dec'; a range such as 10-12 is never touched */
var MN=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
function dd(d,m){return Number(d)+' '+MN[Number(m)-1];}
function nd(s,field){s=String(s==null?'':s);var D='(0?[1-9]|[12]\\d|3[01])-(0[1-9]|1[0-2])';
 if(field)s=s.replace(new RegExp('^'+D+'(?=$|[\\s,])'),function(_,d,m){return dd(d,m);});
 return s.replace(new RegExp('(^|[^\\d-])'+D+'(?=,? \\d\\d:\\d\\d)','g'),function(_,p,d,m){return p+dd(d,m);}).replace(/\b(\d{1,2})-(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b/g,function(_,d,m){return Number(d)+' '+m;});}
function agl(s){return String(s==null?'':s).replace(/\bSRL\b/g,'Agilus');}
function tag(t,c,bg){var s=el('span','stp',t);s.style.color=c;s.style.background=bg;s.style.borderColor=c;return s;}
function lateTag(n){n=Number(n);return tag(n>=60?(Math.round(n/60)+' h late'):(n+' min late'),'#FFFFFF','#B23A2E');}
/* name + tag . Lab No. and date, once . tests and the doctor (his 14:08: keep the doctor) */
function strip(r,stepTag){var a=el('a','pt');var l=el('div','l1'),g=el('span','tags');l.appendChild(el('b',null,r.name||''));
 if(Number(r.late_min)>0)g.appendChild(lateTag(r.late_min));if(r.dth&&!/DTH/.test(r.strip_line))g.appendChild(tag('DTH','#1D5B8C','#E3F0FA'));if(stepTag)g.appendChild(stepTag);l.appendChild(g);a.appendChild(l);
 a.appendChild(el('div','ln2',agl(nd(r.strip_line))));var t3=[agl(r.tests),r.doctor||''].filter(Boolean).join(' · ');if(t3)a.appendChild(el('div','ln3',t3));return a;}
"""

# ------------------------------------------------------------------ Dr Bhawna's home
edit("bhawna_home.py", [
 ('staff_home.py and in shavez_home.py are its after() and before(). Without the frame: the old tile home, no bars.\n"""',
  'staff_home.py and in shavez_home.py are its after() and before(). Without the frame: the old tile home, no bars.\n\n'
  'S1409_LAB_HOMES_LOOK (the parent, S723, 16-Dec-2026; NK S721\'s list, the owner\'s go on canvas SX6VfhWkgaZDzfodpmxVgF v3, board 3): the lab tile -- darker words on\n'
  'stronger colours (no text size changed), patients as rows of one box; with NK\'s `strip_line` a row is name + tag / Lab No. and date / tests; dates \'14 Dec\';\n'
  '\'Agilus\' for SRL; NK\'s `sugar` as two boxes at the foot. Without NK\'s fields a row says what it said before.\n"""'),
 ('VERSION = "S1397"  # ', 'VERSION = "S1409"  # S1409 (the lab tile\'s look) '),
 (".mut{font-size:12px;color:#5B6661}", ".mut{font-size:12px;font-weight:600;color:#5B6661}"),
 (".cnt{display:flex;gap:12px;font-size:12px;color:#5B6661;", ".cnt{display:flex;gap:12px;font-size:12px;font-weight:700;color:#161C1A;"),
 (".l2{font-size:12px;color:#3B4642}", ".l2{font-size:12px;font-weight:600;color:#3B4642}"),
 (".foot{font-size:12px;color:#5B6661;", CSS + ".sg{flex:1;background:#fff;border:1px solid #7FA5D3;border-radius:10px;padding:7px 10px;display:flex;align-items:center;gap:10px;font-size:13px;line-height:1.3}.sg>b{font-size:24px;line-height:1;font-weight:800;color:#1D5B8C}\n"
  ".foot{font-size:12px;font-weight:600;color:#5B6661;"),
 (' <div style="font-size:10px;color:#5B6661">time =', ' <div id=lablg style="font-size:10px;font-weight:600;color:#5B6661">time ='),
 ("function step(r){var t=r.step||'',c=", JS + "function step(r){var t=agl(r.step),c="),
 ("else if(/not printed/i.test(t)){c='#B23A2E';}", "else if(/not printed/i.test(t)){c='#B23A2E';bg='#FBECEA';}"),
 ("function prow(r,urgent){var a=el('a','pt');a.href=sh(r.url);var l1", "function prow(r,urgent){if(r.strip_line){var q=strip(r,r.step?step(r):null);q.href=sh(r.url);return q;}\n var a=el('a','pt');a.href=sh(r.url);var l1"),
 ("no.style.color='#5B6661';n.appendChild(no);l1.appendChild(n);\n var tm;if(r.late_min>0)", "no.style.cssText='color:#5B6661;font-weight:600';n.appendChild(no);l1.appendChild(n);\n var tm;if(r.late_min>0)"),
 ("else{tm=el('span',null,r.due||'');", "else{tm=el('span',null,nd(r.due,true));"),
 ("document.createTextNode((r.tests||'')+' · ')", "document.createTextNode(agl(r.tests)+' · ')"),
 ("['reported','#0E6E5C'],", "['reported','#1B5E38'],"),
 ("green:['#0E6E5C','#E2F0EB']};\n  ai.sort", "green:['#1B5E38','#E2F0EB']};\n  ai.sort"),
 (";padding:6px 8px;display:flex;flex-direction:column;gap:6px;background:'+(Number(al.red_n", ";padding:6px 8px;display:flex;flex-direction:column;gap:6px;background:'+(Number(al.red_n"),
 ("ac.style.color=rc;ab.appendChild(ac);", "ac.style.color=rc;ab.appendChild(ac);var aw=el('div','rows');ab.appendChild(aw);"),
 ("var t=LV[x.level]||LV.amber,a=el(x.url?'a':'div');if(x.url)a.href=sh(x.url);a.style.cssText='display:flex;flex-direction:column;gap:1px;border-left:4px solid '+t[0]+';background:#fff;border-radius:6px;padding:5px 8px';",
  "var t=LV[x.level]||LV.amber;\n   if(x.name&&x.strip_line){var sp=strip({name:x.name,strip_line:x.strip_line,tests:x.tests||''},tag(agl(nd(x.tag||x.title)),t[0],t[1]));if(x.url)sp.href=sh(x.url);sp.style.borderLeft='4px solid '+t[0];aw.appendChild(sp);return;}   /* S1409: an alert NK sends as a patient */\n"
  "   var a=el(x.url?'a':'div','pt');if(x.url)a.href=sh(x.url);a.style.borderLeft='4px solid '+t[0];"),
 ("a.appendChild(tx);}ab.appendChild(a);});", "a.appendChild(tx);}aw.appendChild(a);});"),
 ("if(!j||!j.ok)return;var b=document.getElementById('labbody');b.textContent='';", "if(!j||!j.ok)return;var b=document.getElementById('labbody');b.textContent='';\n"
  " document.getElementById('lablg').style.display=(j.urgent||[]).concat(j.pending||[]).some(function(r){return r.strip_line;})?'none':'';   /* the two words it explains are gone from the rows */"),
 ("l.appendChild(el('b',null,(x.test||'')+' '+(x.value||'')));l.appendChild(document.createTextNode(' · '+(x.name||'')+' #'+(x.lab_no||'')+' · '+(x.doctor||'')));t.appendChild(l);",
  "l.appendChild(el('b',null,agl(x.test)+' '+(x.value||'')));l.appendChild(document.createTextNode(' · '));var cn1=el('b',null,x.name||'');cn1.style.fontWeight='800';l.appendChild(cn1);\n"
  "  l.appendChild(document.createTextNode((x.strip_line?'':(' #'+(x.lab_no||'')))+' · '+(x.doctor||'')));t.appendChild(l);if(x.strip_line){var cl=el('span',null,nd(x.strip_line));cl.style.cssText='font-size:12px;font-weight:700';t.appendChild(cl);}"),
 ("return m?m[3]+'-'+['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+m[2]-1]+(m[4]?' '+m[4]:''):String(v);}", "return m?dd(m[3],m[2])+(m[4]?', '+m[4]:''):nd(v,true);}"),
 ("var tt=el('b',null,x.title||'');", "var tt=el('b',null,agl(nd(x.title)));"),
 ("w.style.cssText='font-size:11px;color:#5B6661;", "w.style.cssText='font-size:11px;font-weight:600;color:#5B6661;"),
 ("var tx=el('span',null,x.text);tx.style.cssText='font-size:12px;color:#3B4642';", "var tx=el('span',null,agl(nd(x.text)));tx.style.cssText='font-size:12px;font-weight:600;color:#3B4642';"),
 ("bx.appendChild(cp);list.forEach(function(r){bx.appendChild(prow(r,urgent));});", "bx.appendChild(cp);var rw=el('div','rows');list.forEach(function(r){rw.appendChild(prow(r,urgent));});bx.appendChild(rw);"),
 ("j.pending,j.pending_more||0,false);\n}).catch", "j.pending,j.pending_more||0,false);\n"
  " /* S1409: NK's sugar counts, at the foot */\n var sg=j.sugar||{},sv=[['Today so far',sg.today],['Yesterday',sg.yesterday]].filter(function(x){return x[1]&&typeof x[1]==='object';});\n"
  " if(sv.length){var sh1=el('div',null,'Sugar tests');sh1.style.cssText='font-size:14px;font-weight:800;color:#1D5B8C;margin:8px 0 4px';b.appendChild(sh1);var sr=el('div');sr.id='sugar';sr.style.cssText='display:flex;gap:8px';\n"
  "  sv.forEach(function(x){var l=Number(x[1].lab||0),d=Number(x[1].dth||0),c=el('div','sg'),t=el('div');c.appendChild(el('b',null,String(l+d)));var n=el('div',null,x[0]);n.style.fontWeight='800';t.appendChild(n);\n"
  "   var m=el('div',null,'Lab '+l+' · DTH '+d);m.style.cssText='font-weight:700;color:#3B4642';t.appendChild(m);c.appendChild(t);sr.appendChild(c);});b.appendChild(sr);}\n}).catch"),
], (".att{", ".pet{", ".scn{", ".snj{", '<a class="t att"', '<a class="t pet"', '<a class="t scn"', '<span class=ttl style="color:#5B3E96">Scan', '<div class="t snj"', "<a id=snjold", "a.present.forEach", ".foot{"))

# ------------------------------------------------------------------ the lab staff's home
edit("staff_home.py", [
 ('This file is the lab staff\'s page: page(login, preview) and api(login, today), and own_punch() for every staff home."""',
  'This file is the lab staff\'s page: page(login, preview) and api(login, today), and own_punch() for every staff home.\n\n'
  'S1409_LAB_HOMES_LOOK (the parent, S723, 16-Dec-2026; NK S721\'s list, the owner\'s go on canvas SX6VfhWkgaZDzfodpmxVgF v3): darker words on stronger colours (no text\n'
  'size changed); patients as rows of one box, with NK\'s `strip_line` name + tag / Lab No. and date / tests; dates \'14 Dec\'; \'balance\' for \'baaki\' in the lab card;\n'
  '\'Centres\' (it opens all four); \'Agilus\' for SRL. Without NK\'s field a row says what it said before."""'),
 ('VERSION = "S1397" ', 'VERSION = "S1409" '),
 (".mut{font-size:12px;color:#5B6661}", ".mut{font-size:12px;font-weight:600;color:#5B6661}"),
 (".cnt{display:flex;gap:12px;font-size:12px;color:#5B6661;", ".cnt{display:flex;gap:12px;font-size:12px;font-weight:700;color:#161C1A;"),
 (".l2{font-size:12px;color:#3B4642}", ".l2{font-size:12px;font-weight:600;color:#3B4642}"),
 ("gap:2px;font-size:11px;color:#5B6661}", "gap:2px;font-size:11px;font-weight:600;color:#5B6661}"),
 (".foot{font-size:12px;color:#5B6661;", CSS + ".foot{font-size:12px;font-weight:600;color:#5B6661;"),
 ('<a href="__BHATIA__">Dr Bhatia</a>', '<a href="__BHATIA__">Centres</a>'),
 ("function step(t){var c=", JS + "function step(t){t=agl(t).replace(/\\bprint baaki\\b/i,'print balance');var c="),
 ("else if(/print baaki|not printed/i.test(t)){c='#B23A2E';}", "else if(/print balance|not printed/i.test(t)){c='#B23A2E';bg='#FBECEA';}"),
 ("function prow(r,kind){var a=el('a','pt');", "function prow(r,kind){if(r.strip_line){var q=strip(r,r.step?step(String(r.step)):null);q.href=rh(r.url);return q;}\n var a=el('a','pt');"),
 ("no.style.color='#5B6661';n.appendChild(no);", "no.style.cssText='color:#5B6661;font-weight:600';n.appendChild(no);"),
 (".rep{display:flex;", ".crit{background:#B23A2E;color:#fff;border-radius:8px;padding:6px 8px;display:flex;flex-direction:column;gap:1px;font-size:13px}\n.rep{display:flex;"),
 (" sec(b,'k','Kal raat", " /* S1409 (his 14:08): the critical values come to the lab staff too; NK sends `critical` as on Dr Bhawna's home, and takes a value off once the doctor has been called */\n"
  " var ch=el('div');ch.style.cssText='display:flex;flex-direction:column;gap:6px';(d.critical||[]).forEach(function(x){var c1=el('a','crit');c1.href=rh(x.url);c1.appendChild(el('span','cap','Critical value'));var l=el('span');l.appendChild(el('b',null,agl(x.test)+' '+(x.value||'')));l.appendChild(document.createTextNode(' · '));\n"
  "  var cn1=el('b',null,x.name||'');cn1.style.fontWeight='800';l.appendChild(cn1);l.appendChild(document.createTextNode((x.strip_line?'':(' #'+(x.lab_no||'')))+(x.doctor?(' · '+x.doctor):'')));c1.appendChild(l);\n"
  "  if(x.strip_line){var cl=el('span',null,nd(x.strip_line));cl.style.cssText='font-size:12px;font-weight:700';c1.appendChild(cl);}ch.appendChild(c1);});if(ch.firstChild)b.insertBefore(ch,cn.nextSibling);\n sec(b,'k','Kal raat"),
 ("tm=el('span',null,r.since||r.due||'');", "tm=el('span',null,nd(r.since||r.due,true));"),
 ("else{tm=el('span',null,r.due||'');", "else{tm=el('span',null,nd(r.due,true));"),
 ("[r.tests||'',r.dth?'DTH'", "[agl(r.tests),r.dth?'DTH'"),
 (" list.forEach(function(r){bx.appendChild(prow(r,kind));});", " var rw=el('div','rows');list.forEach(function(r){rw.appendChild(prow(r,kind));});bx.appendChild(rw);"),
 ("['pending','baaki','#A9730E'],['carried','kal se',", "['pending','balance','#A9730E'],['carried','pehle se',"),
 ("['reported','report ho gayi','#0E6E5C']", "['reported','report ho gayi','#1B5E38']"),
 ("green:['#0E6E5C','#E2F0EB']};", "green:['#1B5E38','#E2F0EB']};"),
 ("'color:#0E6E5C;background:#E2F0EB;border:1px solid #CFE3DD'", "'color:#1B5E38;background:#E2F0EB;border:1px solid #CFE3DD'"),
 ("(np+' print baaki \\u00b7 '+nk+' OK baaki \\u2192')", "(np+' print balance \\u00b7 '+nk+' OK balance \\u2192')"),
 ("'Kal raat se baaki · '", "'Pehle se balance · '"),
 ("sec(b,'p','Baaki · '+", "sec(b,'p','Balance · '+"),
 ("(d.subah.n+' kaam subah ki list par'):'Subah ki list mein kuch baaki nahi ✓'", "('Subah ki list: '+d.subah.n+' balance'):'Subah ki list mein kuch balance nahi ✓'"),
 ("s.style.color='#5B6661';h.appendChild(s);w.appendChild(h);", "s.style.cssText='color:#5B6661;font-weight:600';h.appendChild(s);w.appendChild(h);"),
 ("[r.at,r.tests].filter(Boolean).length?(' · '+[r.at,r.tests].filter(Boolean).join(' · ')):''", "[r.at,r.tests].filter(Boolean).length?(' · '+[nd(r.at,true),agl(r.tests)].filter(Boolean).join(' · ')):''"),
 ("y=el('div','say',r.say)", "y=el('div','say',agl(nd(r.say)))"),
], (".kaam{", '<a href="__ATT__"', '<a href="__SCAN__"', '<a href="__FORMS__"', "if(a.ok&&a.inn)", "k.style.background", "var n=Number(d.open", ".rep{", "<a class=rep", ".foot{"))
