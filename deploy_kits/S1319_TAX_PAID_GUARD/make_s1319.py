#!/usr/bin/env python3
"""make_s1319.py -- kit S1319_TAX_PAID_GUARD (the parent, S697, 14-Dec-2026; his report 07:59 IST).
usage: make_s1319.py <live income_tax.py> <out income_tax.py>
His report: in the HUF's card a double click on the laptop marked the 15-Mar instalment paid as well as 15-Dec, and no 'saved' was
seen. Remakes the TO from the live bytes (the FROM must be S1294's TO d6618c64); six exact pieces, each found exactly once:
  1. VERSION S1294 -> S1319.
  2. /api/paid: an instalment whose month has not opened yet is saved only on a second, deliberate press (again=1); the first
     answers ok=false, again=true and says which instalment it is and when it opens. Nothing else in the door changes.
  3. paidSave(key, btn): the button greys and reads 'Saving...' and cannot be pressed again; on success 'Saved ✓ -- this
     instalment is marked paid' shows in the card for 1.5 s, then the page reloads; on 'not open yet' the form remembers the
     second press; on an error the button comes back.
  4. the 'Save as paid' button passes itself (this).
  5. stripUndo(a, key): two taps ('tap again to undo') undo any paid instalment from the strip; no confirm() (his browser
     cannot answer one).
  6. each 'paid ✓' cell of the four-date strip carries a small 'undo' link.
Exit 0 and the TO's md5, or exit 1 and why."""
import hashlib, sys
FROM = "d6618c64fc1ece2c47ec3bc0afa358e1"
EDITS = [
 ('VERSION = "S1294"  # S1280 + S1294 (the e-Pay Tax pre-login link)\n',
  'VERSION = "S1319"  # S1280 + S1294 (the e-Pay Tax pre-login link) + S1319 (Save as paid once; a not-yet-open instalment twice; undo on the strip)\n'),
 ('''    con.execute("INSERT OR IGNORE INTO tax_inst (key, person, ty, n) VALUES (?,?,?,?)", (k, m.group(1), int(m.group(2)), int(m.group(3))))
    con.execute("UPDATE tax_inst SET paid_date=?, paid_account=?, paid_amount_p=?, paid_at=?, paid_by=? WHERE key=?",''',
  '''    # S1319 (his 07:59 14-Dec): an instalment whose month has not opened yet is saved only on a second, deliberate press
    _s1319_it = instalments(int(m.group(2)))[int(m.group(3)) - 1]
    if _s1319_it["opens"] > _now().date().isoformat() and str(b.get("again") or "") != "1":
        return jsonify(ok=False, error="not_open_yet", again=True,
                       message="This is the %s instalment; it opens on %s. If you really paid it now, press Save as paid again."
                       % (_dm(_s1319_it["due"]), _dmy(_s1319_it["opens"])))
    con.execute("INSERT OR IGNORE INTO tax_inst (key, person, ty, n) VALUES (?,?,?,?)", (k, m.group(1), int(m.group(2)), int(m.group(3))))
    con.execute("UPDATE tax_inst SET paid_date=?, paid_account=?, paid_amount_p=?, paid_at=?, paid_by=? WHERE key=?",'''),
 ('''function paidSave(key){var f=document.getElementById('pf_'+key);var fd=new FormData(f);fd.append('key',key);
 post(BASE+'/api/paid',fd,true).then(function(j){if(j.ok){if(j.file_error){say('msg_'+key,'Saved as paid. The challan was not kept: '+j.file_error,'');setTimeout(function(){location.reload();},2500);}else{location.reload();}}else{say('msg_'+key,j.message||j.error,'bad');}});}''',
  '''function paidSave(key,btn){if(btn&&btn.disabled)return;var f=document.getElementById('pf_'+key);var fd=new FormData(f);fd.append('key',key);
 if(f.dataset.again==='1'){fd.append('again','1');}
 if(btn){btn.disabled=true;btn.dataset.t=btn.textContent;btn.textContent='Saving…';}
 function show(m,c){say('msg_'+key,m,c);var n=document.getElementById('msg_'+key);if(n){n.scrollIntoView({block:'nearest'});}}
 post(BASE+'/api/paid',fd,true).then(function(j){
  if(j.ok){if(btn){btn.textContent='Saved ✓';}
   if(j.file_error){show('Saved as paid. The challan was not kept: '+j.file_error,'');setTimeout(function(){location.reload();},2500);}
   else{show('Saved ✓ — this instalment is marked paid.','ok');setTimeout(function(){location.reload();},1500);}}
  else{if(btn){btn.disabled=false;btn.textContent=btn.dataset.t||'Save as paid';}
   if(j.again){f.dataset.again='1';show(j.message||'Press Save as paid again to confirm.','');}
   else{show(j.message||j.error,'bad');}}}).catch(function(){if(btn){btn.disabled=false;btn.textContent=btn.dataset.t||'Save as paid';}
   show('Not saved — the connection dropped. Press Save as paid again.','bad');});}'''),
 ("""onclick="paidSave(\\'%s\\')">Save as paid</button>""",
  """onclick="paidSave(\\'%s\\',this)">Save as paid</button>"""),
 ('''function paidUndo(key){post(BASE+'/api/paid',{key:key,undo:'1'}).then(function(j){if(j.ok){location.reload();}else{say('msg_'+key,j.message||j.error,'bad');}});}
''',
  '''function paidUndo(key){post(BASE+'/api/paid',{key:key,undo:'1'}).then(function(j){if(j.ok){location.reload();}else{say('msg_'+key,j.message||j.error,'bad');}});}
function stripUndo(a,key){if(a.dataset.sure!=='1'){a.dataset.sure='1';a.textContent='tap again to undo';return false;}
 if(a.dataset.busy==='1'){return false;}a.dataset.busy='1';a.textContent='undoing…';
 post(BASE+'/api/paid',{key:key,undo:'1'}).then(function(j){if(j.ok){location.reload();}else{a.dataset.busy='';a.textContent='could not undo';}});return false;}
'''),
 ("""            o.append('<div class="%s"><b>%s</b><br>%s</div>' % (s["tone"], _esc(s["label"]), _esc(s["words"])))\n""",
  """            o.append('<div class="%s"><b>%s</b><br>%s%s</div>' % (s["tone"], _esc(s["label"]), _esc(s["words"]),\n"""
  """                     (' <a href="#" class="mut" onclick="return stripUndo(this,\\'%s\\')">undo</a>' % s["key"]) if s.get("paid") else ""))\n"""),
]
def main(src, out):
    b = open(src, "rb").read()
    if hashlib.md5(b).hexdigest() != FROM:
        print("REFUSED: the live income_tax.py is %s, not S1294's TO %s" % (hashlib.md5(b).hexdigest()[:8], FROM[:8])); return 1
    s = b.decode("utf-8")
    for old, new in EDITS:
        n = s.count(old)
        if n != 1:
            print("REFUSED: a piece found %d times: %r" % (n, old[:70])); return 1
        s = s.replace(old, new)
    open(out, "w", encoding="utf-8", newline="\n").write(s)
    print("TO", hashlib.md5(open(out, "rb").read()).hexdigest()); return 0
if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
