#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1140.py -- S1140_DESK_RENEWAL_LINE: exact, counted edits on the FROM bytes of sorting_desk.py (ff415d21, S1106 TO, read whole
at S637) and renewals_one.py (146fb889, S1131 TO) -> the TO files. V4b-2 of S624_VEHICLES_RENEWALS_PLAN (mock-up v2 FINAL, board 4).

    python3 -B make_s1140.py <from dir (the live assetapp)> <to dir>

sorting_desk.py: E1 the line's box (#rn1140) under the flags; E2 paint() calls s1140paint; E3 the painter + Not this, before the page's
script ends; E4 the block (block_s1140_desk.py) appended at the foot (paper_json wrapped: {'ren': ...} from renewals_one.desk_offer).
renewals_one.py: E5 init() mounts the door /renewals/one/desk/no; E6 a second DOMContentLoaded handler: the pick and the expiry from the
link pre-filled in that row's Done form (the S1130 handler kept byte for byte); E7 the block (block_s1140_renewals.py) inserted ONCE
before the CLI (the table renewal_desk_no, desk_offer, the door).
"""
import hashlib, os, sys
FROM, TO = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
PIN = {"sorting_desk.py": "ff415d216756fd0fde2cdcf3a2bdb15e", "renewals_one.py": "146fb889d412daec96bb9f1d08236495"}

JS = r"""// S1140_DESK_RENEWAL_LINE: "This looks like the X renewal" -- Yes is a link to that row's Done form on Renewals with this paper picked
// (nothing is saved until that form's Save); Not this hides the line for this paper (renewals_one's own POST).
function s1140paint(j){var x=$('rn1140');if(!x){return;}var r=j.ren||null,h='';
 if(r){h='<div>This looks like the <b>'+esc(r.what)+'</b> renewal'+(r.exp?' — new expiry '+esc(r.exp)+' read on the paper':'')+'.</div><div style="display:flex;gap:8px;flex-wrap:wrap"><a href="'+esc(r.href)+'" data-rn1140y=1 style="padding:5px 12px;background:#1f6b3a;color:#fff;border-radius:6px;font-weight:600;text-decoration:none">Yes, mark it done</a><button type=button class=b data-rn1140n="'+r.item+'">Not this</button></div>';}
 x.innerHTML=h;x.style.display=h?'flex':'none';}
document.addEventListener('click',function(e){var t=e.target.closest?e.target.closest('[data-rn1140n]'):null;if(!t||!S.cur||!S.cur.ren){return;}var j=S.cur;
 jpost(j.ren.no,{paper:j.id,item:parseInt(t.getAttribute('data-rn1140n'),10)}).then(function(r){if(!r.ok){$('err').textContent=r.error||'Not saved.';return;}$('savednote').textContent=r.message||'';openPaper(j.id);});});
""" + '})();\n</script></body></html>"""'

OLD_DCL = "document.addEventListener('DOMContentLoaded',function(){var h=location.hash||'';if(!/^#s1130x\\\\d+$/.test(h)){return;}var e=document.getElementById(h.slice(1));if(e){e.hidden=false;e.scrollIntoView({block:'center'});}});\n"
NEW_DCL = (OLD_DCL + "document.addEventListener('DOMContentLoaded',function(){var h=location.hash||'';if(!/^#s1130x\\\\d+$/.test(h)){return;}var e=document.getElementById(h.slice(1));if(e){s1140pre(e);}});\n"
           "function s1140pre(e){var q=new URLSearchParams(location.search),p=q.get('pick')||'',x=q.get('exp')||'',f=e.querySelector('form');if(!f||!p){return;}"
           "var s=f.querySelector('select[name=paper]');if(s){s.value='pick';s1130p(s);}var i=f.querySelector('input[name=pick]');if(i){i.value=p;}"
           "if(/^\\\\d{4}-\\\\d{2}-\\\\d{2}$/.test(x)){var d=f.querySelector('input[name=new_expiry]');if(d){d.value=x;}}"
           "var n=document.createElement('div');n.className='muted';n.id='s1140note';n.textContent='Paper '+p+' picked from the sorting desk'+(x?', new expiry as read on it':'')+' — check, then Save. Nothing is saved until you do.';f.insertBefore(n,f.firstChild.nextSibling);}\n")

EDITS = {
    "sorting_desk.py": [
        ('<div id=flags style="display:flex;flex-direction:column;gap:6px"></div>\n',
         '<div id=flags style="display:flex;flex-direction:column;gap:6px"></div>\n'
         '<div class=box id=rn1140 style="display:none;background:#eef6ee;border-color:#9cc89c;font-size:14px"></div>\n'),
        ("s835paint(j);s1059paint(j);paint2();}", "s835paint(j);s1059paint(j);s1140paint(j);paint2();}"),
        ('})();\n</script></body></html>"""', JS),
    ],
    "renewals_one.py": [
        ("    _s1130_mount(app, lr)\n", "    _s1130_mount(app, lr)\n    _s1140_mount(app, lr)                                            # S1140: the desk's Not this\n"),
        (OLD_DCL, NEW_DCL),
        ("\n\n# ------------------------------------------------------------------------------------------------------------- CLI\n",
         None),   # the S1140 block goes in before the CLI
    ],
}
BLOCK = {"renewals_one.py": "block_s1140_renewals.py", "sorting_desk.py": "block_s1140_desk.py"}

os.makedirs(TO, exist_ok=True)
for f, edits in EDITS.items():
    raw = open(os.path.join(FROM, f), "rb").read()
    got = hashlib.md5(raw).hexdigest()
    if got != PIN[f]:
        sys.exit("STOP: %s is %s, pinned %s" % (f, got, PIN[f]))
    s = raw.decode("utf-8")
    blk = open(os.path.join(HERE, BLOCK[f]), encoding="utf-8").read()
    for old, new in edits:
        n = s.count(old)
        if n != 1:
            sys.exit("STOP: %s anchor found %d times: %r" % (f, n, old[:80]))
        if new is None:
            new = blk.rstrip("\n") + "\n" + old
            blk = None
        s = s.replace(old, new, 1)
    if blk is not None:
        s = s.rstrip("\n") + "\n" + blk.lstrip("\n")
    open(os.path.join(TO, f), "wb").write(s.encode("utf-8"))
    print("%s %s -> %s (%d edits + block)" % (f, PIN[f][:8], hashlib.md5(s.encode("utf-8")).hexdigest()[:8], len(edits)))
