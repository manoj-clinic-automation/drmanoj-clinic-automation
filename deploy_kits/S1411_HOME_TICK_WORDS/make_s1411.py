"""make_s1411.py <old dir> <new dir> -- reception_home.py and shavez_home.py of S1411 from the live ones; every piece there exactly as often as said."""
import sys
O, N = sys.argv[1:3]
def edit(f, pairs):
    s = open(O + "/" + f, encoding="utf-8").read()
    for a, b in pairs:
        if s.count(a) != 1: raise SystemExit("%s: %d times: %s" % (f, s.count(a), a[:100]))
        s = s.replace(a, b)
    open(N + "/" + f, "w", encoding="utf-8").write(s)
W = "'Tick karein'"
def tick(css):
    return [(" var b=el('button','tk','Ho gaya'),k=0,h;", " w.appendChild(el('span','s am','baaki'));t.style.cssText='flex:1;min-width:0';   /* S1411: the row says it is waiting; the button is only the way to say it is done */\n var b=el('button','tk'," + W + "),k=0,h;"),
            ("b.textContent='Preview only';setTimeout(function(){b.textContent='Ho gaya';},2000)", "b.textContent='Preview only';setTimeout(function(){b.textContent=" + W + ";},2000)"),
            ("h=setTimeout(function(){k=0;b.textContent='Ho gaya';b.classList.remove('on');},5000)", "h=setTimeout(function(){k=0;b.textContent=" + W + ";b.classList.remove('on');},5000)")]
edit("reception_home.py", tick("") + [
 ('(they would answer for him), the phone-alert bar is not drawn, and a tap keeps her name or says what she would see."""',
  '(they would answer for him), the phone-alert bar is not drawn, and a tap keeps her name or says what she would see.\n\n'
  'S1411_HOME_TICK_WORDS (the parent, S723, 16-Dec-2026; his 14:18 and 14:19): a waiting tick says \'baaki\' beside its button \'Tick karein\' (the button \'Ho gaya\' read as done);\n'
  'one late line is \'1 baaki (late)\', no longer counted twice; Subah ki entries has a colour of its own, not the missed calls\' red."""'),
 ('VERSION = "S1407"', 'VERSION = "S1411"'),
 (".k1{background:#FBECEA;border-color:#F0CFCB;border-left-color:#B23A2E}.k1 .t{color:#B23A2E}", ".k1{background:#DDF1F4;border-color:#A6D3DA;border-left-color:#0B6B7D}.k1 .t{color:#0B6B7D}"),
 ("$('l1').textContent=lt?(lt+' late'):'';", "$('l1').textContent=!lt?'':(lt===o1?'(late)':('· '+lt+' late'));   /* S1411: all that waits is late = said once */\n  "),
])
edit("shavez_home.py", tick("") + [
 ('his phone alert renews itself here; Staff Ledger in the Staff box."""', 'his phone alert renews itself here; Staff Ledger in the Staff box.\n\n'
  'S1411_HOME_TICK_WORDS (the parent, S723, 16-Dec-2026; his 14:18): a waiting tick says \'baaki\' beside its button \'Tick karein\'."""'),
 ('VERSION = "S1407" ', 'VERSION = "S1411" '),
])
