#!/usr/bin/env python3
"""make_s1378.py <dir with the live owner_console.html staff_home.py portal.py> <out dir> -- S1378's three files from their live bytes
(pinned): exact, once-only edits. The Scan App's three console doors on his console and in his Today tile; 'N print baaki . M OK baaki'."""
import hashlib, os, sys
SRC, OUT = sys.argv[1], sys.argv[2]
FROM = {"owner_console.html": "8e498772cb7e60d8ea47fdb944555921", "staff_home.py": "67129ffdaefde163b31e72af3380d9ff",
        "portal.py": "554af405f34f55ff3681af0fe64d35a5"}


def rd(n):
    b = open(os.path.join(SRC, n), "rb").read()
    h = hashlib.md5(b).hexdigest()
    if h != FROM[n]:
        sys.exit("!! %s is %s, not %s" % (n, h[:8], FROM[n][:8]))
    return b.decode("utf-8")


def one(s, a, b):
    if s.count(a) != 1:
        sys.exit("!! %d hits for %r" % (s.count(a), a[:80]))
    return s.replace(a, b)


# ------------------------------------------------------------------------------------------------ his command console (the page only)
c = rd("owner_console.html")
SCAN = r'''  /* S1378 (the parent, S716, 15-Dec-2026): THE SCAN APP'S LINES. Its three console doors (S1357 stationery, S1362 procedure room, S1365
     X-ray film orders; owner only) are read by his own browser, each {ok, lines:[{level, text, url}]}: a 'flag' line goes into Needs you
     and is counted there and in the top bar; an 'info' line goes under Scans & papers. The words and the pages are the Scan App's own.
     A door that does not answer is SAID (one grey line), never silent. The server's reading (S) is never changed: view() makes the copy. */
  var SCAN_DOORS=[{k:'st',name:'Stationery',u:'/scanapp/stationery/api/console',pre:'/scanapp'},
                  {k:'pr',name:'Procedure room',u:'/scanapp/procroom/api/console',pre:'/scanapp'},
                  {k:'xf',name:'X-ray films',u:'/finance/slips/film/order/api/console',pre:''}], scanGot={}, scanSeen='';
  function loadScan(){
    var left=SCAN_DOORS.length, got={};
    SCAN_DOORS.forEach(function(dr){
      fetch(dr.u,{credentials:'same-origin',cache:'no-store'}).then(function(r){
        return (r.ok&&(r.headers.get('Content-Type')||'').indexOf('json')>=0)?r.json():null; }).catch(function(){return null;}).then(function(d){
        got[dr.k]=(d&&d.ok&&Array.isArray(d.lines))?{ok:true,lines:d.lines}:{ok:false,lines:[]};
        if(--left)return;
        scanGot=got; var now=JSON.stringify(got);
        if(now!==scanSeen&&S&&!document.querySelector('details.sub2[open]')&&!(document.activeElement&&document.activeElement.className==='s1331f')){ draw(); }   // drawn again only when a line changed; never under a table he has open or the cash card he is in
      });
    });
  }
  function scanLines(){
    var out={flag:[],info:[]};
    SCAN_DOORS.forEach(function(dr){ var g=scanGot[dr.k]; if(!g)return;
      if(!g.ok){ out.info.push({dot:'n',text:dr.name+': not read just now.'}); return; }
      g.lines.forEach(function(l){ var t=String((l&&l.text)||'').trim(), u=String((l&&l.url)||''); if(!t)return;
        if(!/^\/(?!\/)/.test(u))u=''; else if(dr.pre&&u.indexOf(dr.pre+'/')!==0)u=dr.pre+u;
        var ln={dot:l.level==='flag'?'w':'n',text:t}; if(u){ln.href=u; ln.link=dr.name;}
        out[l.level==='flag'?'flag':'info'].push(ln); }); });
    return out;
  }
  function view(){
    var base=S.sections||{}, x={}, k, g=scanLines(), n=g.flag.length, nd, pp, ls, at, i, ch, m;
    for(k in base)x[k]=base[k];
    if(n&&!x.needs){ g.info=g.flag.concat(g.info); n=0; }
    if(n){
      nd=Object.assign({},x.needs); ls=(nd.lines||[]).filter(function(l){return !(l.dot==='g'&&/^Nothing/.test(l.text||''));});
      at=ls.length;   // above the older lines and above the two lines he wants at the bottom
      for(i=0;i<ls.length;i++){ m=(ls[i].b||'')+' '+(ls[i].text||''); if(ls[i].grp==='needs-old'||/\bdays? to approve\b/i.test(m)||S1331RX.test(m)){at=i;break;} }
      nd.lines=ls.slice(0,at).concat(g.flag,ls.slice(at));
      ch=(parseInt(nd.chip,10)||0)+n; nd.chip=String(ch); if(nd.cls!=='b')nd.cls='w';
      nd.word=/^\d+ to act/.test(nd.word||'')?nd.word.replace(/^\d+/,String(ch)):(ch+' to act'); x.needs=nd;
      if(x.cards&&x.cards.head){ x.cards=Object.assign({},x.cards); x.cards.head=Object.assign({},x.cards.head);
        x.cards.head.chips=(x.cards.head.chips||[]).map(function(c){ var q=/^(\d+) needs? you/.exec(c.t||''), t; if(!q)return c; t=Number(q[1])+n;
          return Object.assign({},c,{t:c.t.replace(q[0],t+(t===1?' needs':' need')+' you'),c:c.c==='b'?'b':'w'}); }); }
    }
    if(g.info.length){ pp=Object.assign({},x.papers||{name:'Scans & papers',chip:'',cls:'n',word:''}); pp.lines=(pp.lines||[]).concat(g.info); x.papers=pp; }
    return x;
  }
  function draw(){
    var V=view(); scanSeen=JSON.stringify(scanGot);
'''
c = one(c, "  function draw(){\n", SCAN)
a = c.index("    var V=view(); scanSeen="); z = c.index("  function setFill(key,text,dot,btn){")
body = c[a:z]
assert body.count("(S.sections||{})") == 5, body.count("(S.sections||{})")
body = body.replace("(S.sections||{})", "V")
c = c[:a] + body + c[z:]
c = one(c, "var c0=(S.sections||{}).cards; if(c0&&c0.layout)head(c0.head);", "var c0=view().cards; if(c0&&c0.layout)head(c0.head);")
c = one(c, "tries=0; load(true); loadFills();} },120000);", "tries=0; load(true); loadFills(); loadScan();} },120000);")
c = one(c, "if(!document.hidden){tries=0; load(true); loadFills(); loadSwitch();} });", "if(!document.hidden){tries=0; load(true); loadFills(); loadSwitch(); loadScan();} });")
c = one(c, "addEventListener('click',function(){tries=0; load(true); loadFills(); loadSwitch();});", "addEventListener('click',function(){tries=0; load(true); loadFills(); loadSwitch(); loadScan();});")
c = one(c, "  load(true); loadFills(); loadSwitch();   // S542", "  load(true); loadFills(); loadSwitch(); loadScan();   // S542")

# ------------------------------------------------------------------------------------------------ the lab staff's home
h = rd("staff_home.py")
h = one(h, 'VERSION = "S1375"\n', 'VERSION = "S1378"\n')
h = one(h, "url); F-2180 -- NK's staff_home route takes ~11 s, so the lab card says it is coming (it fills when the route answers).\"\"\"",
        "url); F-2180 -- NK's staff_home route takes ~11 s, so the lab card says it is coming (it fills when the route answers).\n\n"
        "S1378 (the parent, S716, 15-Dec-2026; NK's S1376 counts.to_ok + to_ok_url): the lab card says 'N print baaki . M OK baaki' and opens the\n"
        "page where both are done -- the home said 2 while that page listed 17. Without NK's count the card is as before.\"\"\"")
h = one(h, " var c=d.counts||{},cn=el('div','cnt');[['samples',",
        " var c=d.counts||{},cn=el('div','cnt'),np=Number(c.pending||0),nk=(typeof c.to_ok==='number')?c.to_ok:null;   /* S1378: printed, waiting for the lab's OK */\n [['samples',")
h = one(h, "['urgent','urgent','#B23A2E']].forEach(function(k){\n",
        "['urgent','urgent','#B23A2E']].forEach(function(k){if(k[0]==='pending'&&nk!==null)return;\n")
h = one(h, "cn.appendChild(s);});b.appendChild(cn);\n",
        "cn.appendChild(s);});b.appendChild(cn);\n"
        " if(nk!==null){var wk=el('a',null,(np||nk)?(np+' print baaki \\u00b7 '+nk+' OK baaki \\u2192'):'Sab print aur OK ho gaya \\u2713');wk.id='okn';wk.href=rh(d.to_ok_url);\n"
        "  wk.style.cssText='display:flex;align-items:center;min-height:44px;font-size:15px;font-weight:800;border-radius:8px;padding:6px 10px;margin:6px 0;'+((np||nk)?'color:#7A520A;background:#FBF5E8;border:1px solid #EEDDB8':'color:#0E6E5C;background:#E2F0EB;border:1px solid #CFE3DD');b.appendChild(wk);}\n")

# ------------------------------------------------------------------------------------------------ his Today tile counts the same flags
p = rd("portal.py")
p = one(p, "         var n=x.needs_n||0;\n         put('ttNeeds',String(n),n?(x.needs_late?'b':'w'):'g');\n"
           "         put('ttNeedsW','waiting for you'+(x.needs_late?(' \\u00b7 '+x.needs_late+' late'):''));\n",
        "         last=x; needs(); if(!asked){asked=true;scan();}\n")
p = one(p, "  var t=document.getElementById('todayTile');\n  if(!t)return;\n  var tries=0;\n",
        "  var t=document.getElementById('todayTile');\n  if(!t)return;\n  var tries=0,last=null,asked=false,flags=0;\n"
        "  /* S1378: the Scan App's flag lines (stationery, procedure room, X-ray film orders) are in the console's Needs you: counted here too,\n"
        "     so the tile and the console say the same number. Asked once, after the tile's own door has answered (the owner only). */\n"
        "  function needs(){\n"
        "    if(!last)return;\n"
        "    var n=(last.needs_n||0)+flags;\n"
        "    put('ttNeeds',String(n),n?(last.needs_late?'b':'w'):'g');\n"
        "    put('ttNeedsW','waiting for you'+(last.needs_late?(' \\u00b7 '+last.needs_late+' late'):''));\n"
        "  }\n"
        "  function scan(){\n"
        "    ['/scanapp/stationery/api/console','/scanapp/procroom/api/console','/finance/slips/film/order/api/console'].forEach(function(u){\n"
        "      fetch(u,{credentials:'same-origin'}).then(function(r){return r.ok?r.json():null;}).then(function(d){\n"
        "        if(!d||!d.ok)return;\n"
        "        (d.lines||[]).forEach(function(l){if(l&&l.level==='flag'&&l.text)flags++;});\n"
        "        needs();\n"
        "      }).catch(function(){});\n"
        "    });\n"
        "  }\n")
for n, t in (("owner_console.html", c), ("staff_home.py", h), ("portal.py", p)):
    if n.endswith(".py"):
        compile(t, n, "exec")
    o = t.encode("utf-8")
    open(os.path.join(OUT, n), "wb").write(o)
    print("%s  %s" % (hashlib.md5(o).hexdigest(), n))
