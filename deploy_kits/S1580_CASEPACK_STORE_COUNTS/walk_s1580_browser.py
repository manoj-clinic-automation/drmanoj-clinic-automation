#!/usr/bin/env python3
"""walk_s1580_browser.py <port> [<port with the counts door down>] -- S1580's walk: the case pack page beside the REAL ot_library and a made-up
counts door (Syringe 10 ml 3, IV set 25, Avil 9, Betadine scrub 0, Butrum 2 mg 2), in a real browser. 'RESULT S1580 n/m'."""
import sys
from playwright.sync_api import sync_playwright
res=[]
def ok(n,c,w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ")+n+("" if c else "  "+str(w)[:300]))
def openp(b,port,w=1366):
    pg=b.new_page(viewport={"width":w,"height":1200}); errs=[]; pg.on("pageerror",lambda e: errs.append(str(e))); pg.on("dialog",lambda d:(errs.append("DIALOG "+d.message),d.dismiss()))
    pg.goto("http://127.0.0.1:%s/portal/casepack"%port); pg.wait_for_timeout(1200); pg.click("#caseBtn"); pg.wait_for_timeout(800)
    pg.evaluate("document.querySelector('button[data-s=ot]').click()"); pg.wait_for_timeout(200); return pg, errs
def tag(pg,name):
    return pg.evaluate("""(n)=>{const rs=[...document.querySelectorAll('#otRows .otrow')];return rs.filter(r=>r.querySelector('.in').firstChild.textContent.trim()===n).map(r=>{const t=r.querySelector('.s1580');return t?t.textContent.trim():''})}""", name)
def run():
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
    pg,errs=openp(b,sys.argv[1])
    pg.click("#otTier button[data-t=pay]"); pg.select_option("#ot_proc","generic"); pg.wait_for_timeout(200)
    ok("S01 the store line under the library line", "Our OT store now" in pg.inner_text("#ot_storenote"), pg.inner_text("#ot_storenote"))
    ok("S02 Paying, syringe 10 ml x5, store 3: '3 from the store, 2 from DTH pharmacy'", tag(pg,"Syringe 10 ml")==["store has 3 \u00b7 2 from DTH pharmacy \u00b7 exp 2027-02-28"], tag(pg,"Syringe 10 ml"))
    ok("S03 IV set x1, store 25: in our OT store", tag(pg,"IV set")==["in our OT store (25)"], tag(pg,"IV set"))
    ok("S04 Betadine scrub x2 (Paying), store 0: all from DTH pharmacy", tag(pg,"Betadine scrub")==["store has 0 \u00b7 2 from DTH pharmacy"], tag(pg,"Betadine scrub"))
    ok("S05 a line the store has not linked shows nothing (Lox 2% ADR)", tag(pg,"Lox 2% ADR")==[""], tag(pg,"Lox 2% ADR"))
    t=pg.evaluate("otText()")
    ok("S06 Paying text: no DTH pharmacy list (not package)", "From the DTH pharmacy" not in t)
    pg.click("#otTier button[data-t=pkg]"); pg.wait_for_timeout(300)
    t=pg.evaluate("otText()")
    ok("S07 Package text: the DTH pharmacy list with the shortfall", "From the DTH pharmacy" in t and "Betadine scrub \u00d71" in t, t[-300:])
    ok("S08 Package: the OT kit's items not asked of the store twice (syringe 10 ml: kit 2, 3 more, store 3 -> covered)", tag(pg,"Syringe 10 ml")==["in our OT store (3) \u00b7 exp 2027-02-28"], tag(pg,"Syringe 10 ml"))
    h=pg.evaluate("(function(){var o;var pd=window.printWithTitle;window.printWithTitle=function(){o=document.getElementById('printArea').innerHTML};document.getElementById('ot_pr').click();window.printWithTitle=pd;return o;})()") or ""
    ok("S09 Package print: the DTH pharmacy list at the end of the OT list", "From the DTH pharmacy" in h and h.rstrip().endswith("</div>"), h[-200:])
    pg.check("#ot_ga"); pg.wait_for_timeout(200)
    ok("S10 GA ticked: Avil x2, store 9 -> in our OT store", tag(pg,"Avil")==["in our OT store (9)"], tag(pg,"Avil"))
    pg.fill("#otRows .otrow:has-text('Avil') input.q","12"); pg.locator("#otRows .otrow:has-text('Avil') input.q").dispatch_event("input")
    pg.uncheck("#ot_ga"); pg.check("#ot_ga"); pg.wait_for_timeout(200)
    ok("S11 the S1578 list works as before (kinds, kits, optional rows)", pg.evaluate("document.getElementById('ot_kits').checked") and "From your OT library" in pg.inner_text("#ot_libnote"))
    ok("S12 no page error, no dialog", not errs, errs)
    if len(sys.argv)>2:
        pg2,errs2=openp(b,sys.argv[2]); pg2.wait_for_timeout(300)
        ok("S13 counts door down: says so, the list as S1579's", "could not be read" in pg2.inner_text("#ot_storenote") and pg2.locator("#otRows .s1580").count()==0 and not errs2, pg2.inner_text("#ot_storenote"))
    pg3,errs3=openp(b,sys.argv[1],390); pg3.click("#otTier button[data-t=pkg]"); pg3.wait_for_timeout(200)
    sw=pg3.evaluate("document.getElementById('pane_ot').scrollWidth-document.getElementById('pane_ot').clientWidth")
    ok("S14 phone width: nothing runs off the side", sw<=1, sw)
    b.close()
try:
    run()
except Exception as e:
    ok("S99 the walk ran to its end", False, repr(e)[:200])
print("RESULT S1580 %d/%d"%(sum(res),len(res)))
