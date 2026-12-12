#!/usr/bin/env python3
"""make_s1235.py -- builds the new stationery.py from the LIVE one (md5-pinned) by THREE exact, counted edits:
  E1 the demand order's 'Send from the reception phone' button: live when Variety Stationers has a WhatsApp number on the Vendors page;
  E2 its script: the order kept first (how 'sent'), then one POST to the reception-phone door (Sanjeevni's S1233,
     /finance/api/supplier-msg/queue) from his browser, the answer shown, the status read every 15 s until sent / failed;
  E3 the page hands the template the supplier's name and number (supplier_phone, read only) and the kit's mark.
Refuses if the live bytes are not the pinned ones or any anchor is not found exactly once.
    python3 -B make_s1235.py <from: stationery.py or the folder holding it> <out: a file or a folder>"""
import hashlib, os, sys
PIN = "460d3792"
E1_OLD = ('<button type=button class=b1 disabled title="joins the reception phone\'s queue next (the Sanjeevni chat\'s)">Send from the reception phone</button>\n'
          '<div style="font-size:12px;color:#5A5A55;margin-top:-4px">Joins the reception phone\'s queue next — until then, Copy and send it.</div>\n')
E1_NEW = ('{% if send_to %}<button type=button class=b1 id=s1235send>Send from the reception phone</button>\n'
          '<div style="font-size:12px;color:#5A5A55;margin-top:-4px" id=s1235said>Goes on WhatsApp from the reception phone to {{send_vendor}}; the order is kept first.</div>\n'
          '{% else %}<button type=button class=b1 disabled>Send from the reception phone</button>\n'
          '<div style="font-size:12px;color:#5A5A55;margin-top:-4px">No WhatsApp number for {{send_vendor}} on the Vendors page — add it there, or Copy and send it.</div>{% endif %}\n')
E2_OLD = ("document.getElementById('s1215print').addEventListener('click',function(){keep('printed',function(){window.print();});});})();</script>")
E2_NEW = ("document.getElementById('s1215print').addEventListener('click',function(){keep('printed',function(){window.print();});});\n"
          "/* S1235: Send from the reception phone -- the order kept first, then Sanjeevni's door (S1233) from this browser */\n"
          "var sb=document.getElementById('s1235send'),said=document.getElementById('s1235said'),VEND={{send_vendor|tojson}},TO={{send_to|tojson}};\n"
          "function say(s){if(said)said.textContent=s;}\n"
          "function poll(id,k){if(k>40)return;setTimeout(function(){fetch('/finance/api/supplier-msg/status?id='+id,{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){\n"
          "if(j.status==='sent'){say('Sent from the reception phone \\u2713');}else if(j.status==='failed'){say('The reception phone could not send it ('+(j.error||'?')+') \\u2014 it tries again; or Copy and send it.');poll(id,k+1);}else{poll(id,k+1);}}).catch(function(){poll(id,k+1);});},15000);}\n"
          "if(sb){sb.addEventListener('click',function(){if(sb.disabled)return;if(!msg()){alert('Tick at least one item.');return;}sb.disabled=true;say('Sending\\u2026');\n"
          "keep('sent',function(){fetch('/finance/api/supplier-msg/queue',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-Requested-With':'fetch'},\n"
          "body:JSON.stringify({kind:'stationery',vendor:VEND,to:TO,text:ta.value})}).then(function(r){return r.json().catch(function(){return {ok:false,message:'the finance app did not answer ('+r.status+') \\u2014 sign in to it once'};});})\n"
          ".then(function(j){if(j.ok){say((j.already?'Already queued a moment ago':'Queued')+' for the reception phone \\u2014 it goes out within a few minutes.');poll(j.id,0);}\n"
          "else{say('Not sent: '+(j.message||j.error||'?')+' \\u2014 Copy and send it.');sb.disabled=false;}}).catch(function(){say('Not sent (no answer) \\u2014 Copy and send it.');sb.disabled=false;});});});}\n"
          "})();</script>")
E3_OLD = ('def s1215_order_page():\n    db = AR.get_db()\n    rows = s1215_order_rows(db)\n'
          '    return AR.page(ORDER_ROW_S1215 + ORDER_TPL_S1215, rows=rows, low_n=len([r for r in rows if r["is_low"]]), kept=s1215_kept(db),\n')
E3_NEW = ('S1235 = "S1235_STATIONERY_ORDER_SEND"                                # S1235: the reception phone (Sanjeevni\'s door S1233)\n'
          'S1235_VENDOR = "Variety Stationers"\n\n\n'
          'def s1215_order_page():\n    db = AR.get_db()\n    rows = s1215_order_rows(db)\n'
          '    return AR.page(ORDER_ROW_S1215 + ORDER_TPL_S1215, rows=rows, low_n=len([r for r in rows if r["is_low"]]), kept=s1215_kept(db),\n'
          '                   send_vendor=S1235_VENDOR, send_to=supplier_phone(db, _skey(S1235_VENDOR)),\n')
src, dst = sys.argv[1], sys.argv[2]
if os.path.isdir(src):
    src = os.path.join(src, "stationery.py")
if os.path.isdir(dst):
    dst = os.path.join(dst, "stationery.py")
b = open(src, "rb").read()
if hashlib.md5(b).hexdigest()[:8] != PIN:
    sys.exit("REFUSED: %s is %s, not the pinned %s" % (src, hashlib.md5(b).hexdigest()[:8], PIN))
t = b.decode("utf-8")
for name, old, new in (("E1", E1_OLD, E1_NEW), ("E2", E2_OLD, E2_NEW), ("E3", E3_OLD, E3_NEW)):
    if t.count(old) != 1:
        sys.exit("REFUSED: anchor %s found %d times (expected 1)" % (name, t.count(old)))
    t = t.replace(old, new, 1)
open(dst, "w", encoding="utf-8", newline="").write(t)
print("made %s: %s -> %s (3 edits)" % (dst, PIN, hashlib.md5(t.encode("utf-8")).hexdigest()[:8]))
