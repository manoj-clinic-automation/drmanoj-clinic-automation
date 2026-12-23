"""walk_s1583_browser.py <port> -- S1583: his library page beside the real ot_library.py on made-up data (srv5): an operation's list shows the
vendor sets, picks one, Copy puts its text on the clipboard, WhatsApp opens wa.me with it; the vendor set's own page has both; a new discharge line
picks up the Hindi of DTH for the same medicine, unticked; no dialog, no page error; at 390 and 1366 px."""
import sys, urllib.parse
from playwright.sync_api import sync_playwright
P=sys.argv[1]; B="http://127.0.0.1:%s"%P; res=[]
def ok(n,c,w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ")+n+("" if c else "  "+str(w)[:300]))
with sync_playwright() as p:
  b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
  for W in (1366,390):
    ctx=b.new_context(viewport={"width":W,"height":900}); ctx.grant_permissions(["clipboard-read","clipboard-write"],origin=B); pg=ctx.new_page()
    errs=[]; pg.on("pageerror",lambda e: errs.append(str(e))); pg.on("dialog",lambda d:(errs.append("DIALOG"),d.dismiss()))
    pg.add_init_script("window.__wa=[];window.open=function(u){window.__wa.push(u);return null;}")
    pg.goto(B+"/finance/ot"); pg.wait_for_function("typeof S!=='undefined' && S!==null"); pg.wait_for_timeout(300)
    pg.evaluate("SEC='ops';SEL.ops='op_upperlimb';draw()"); pg.wait_for_timeout(200)
    opts=pg.evaluate("[...document.querySelectorAll('#vs_pick option')].map(o=>o.textContent)")
    ok("A01 %d: an operation's list offers the vendor sets"%W, len(opts)==2 and "Distal humerus" in opts, opts)
    txt=pg.input_value("#vs_text"); ok("A02 %d: the set's text, numbered"%W, txt.startswith("Dr. Manoj Agarwal") and "\n1. " in txt, txt)
    pg.select_option("#vs_pick","vendor_proximal_tibia"); pg.wait_for_timeout(200)
    txt=pg.input_value("#vs_text"); ok("A03 %d: picking another set shows its items"%W, "Proximal tibia" in txt and "Posteromedial plate" in txt, txt[:120])
    pg.click("button[data-vcopy]"); pg.wait_for_timeout(300)
    clip=pg.evaluate("navigator.clipboard.readText()"); ok("A04 %d: Copy puts that text on the clipboard"%W, clip==txt, clip[:80])
    pg.click("button[data-vwa]"); pg.wait_for_timeout(200)
    wa=pg.evaluate("window.__wa"); ok("A05 %d: WhatsApp opens wa.me with the text"%W, wa and wa[-1].startswith("https://wa.me/?text=") and urllib.parse.unquote(wa[-1].split("=",1)[1])==txt, wa)
    pg.evaluate("SEL.ops='op_thr';draw()"); pg.wait_for_timeout(200)
    ok("A06 %d: on THR too (every operation)"%W, pg.locator("#vs_pick").count()==1)
    pg.evaluate("SEC='vendor';SEL.vendor='vendor_distal_humerus';draw()"); pg.wait_for_timeout(200)
    ok("A07 %d: the vendor set's own page has Copy and WhatsApp"%W, pg.locator("button[data-vcopy]").count()==1 and pg.locator("button[data-vwa]").count()==1 and "Medial LCP" in pg.input_value("#vs_text"))
    pg.evaluate("S.sets.forEach(s=>{if(s.id==='dis_dth1'||s.id==='dis_dth2')s.lines.forEach(l=>{if(l.hindi)l.hindi_ok=true;});});SEC='discharge';SEL.discharge='dis_chest';draw()"); pg.wait_for_timeout(200)   # his DTH lines are ticked on the live page
    pg.click("button[data-addline]"); pg.wait_for_timeout(200)
    last=pg.locator("tr[data-n]").last; inp=last.locator("input[data-l=item]"); inp.fill("Ceftum 500"); inp.dispatch_event("change"); pg.wait_for_timeout(250)
    lr=pg.locator("tr[data-n]").last
    ok("A08 %d: a new discharge line takes DTH's Hindi and frequency, unticked"%W, lr.locator("textarea[data-l=hindi]").input_value()=="\u0938\u0941\u092c\u0939-\u0936\u093e\u092e, 1-1 \u0917\u094b\u0932\u0940" and lr.locator("input[data-l=freq]").input_value()=="BD" and not lr.locator("input[data-l=hindi_ok]").is_checked(),
       [lr.locator("textarea[data-l=hindi]").input_value(), lr.locator("input[data-l=freq]").input_value()])
    inp2=lr.locator("input[data-l=item]"); lr.locator("textarea[data-l=hindi]").fill("my own words"); inp2.fill("Nutrolin B"); inp2.dispatch_event("change"); pg.wait_for_timeout(200)
    ok("A09 %d: a Hindi line already written is never replaced"%W, pg.locator("tr[data-n]").last.locator("textarea[data-l=hindi]").input_value()=="my own words")
    sw=pg.evaluate("document.documentElement.scrollWidth"); ok("A10 %d: no sideways scroll"%W, sw<=W+1, sw)
    ok("A11 %d: no dialog, no page error"%W, not errs, errs)
    ctx.close()
  b.close()
print("RESULT S1583B %d/%d"%(sum(res),len(res)))
