#!/usr/bin/env python3
"""walk_s1579_browser.py <port> -- S1579's walk: the case pack page beside the REAL ot_library on made-up data, in a real browser. 'RESULT S1579 n/m'."""
import sys
from playwright.sync_api import sync_playwright
PORT=sys.argv[1]; U="http://127.0.0.1:%s/portal/casepack"%PORT; res=[]
def ok(n,c,w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ")+n+("" if c else "  "+str(w)[:300]))
def run():
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"]); pg=b.new_page(viewport={"width":1366,"height":900})
    errs=[]; pg.on("pageerror",lambda e: errs.append(str(e))); pg.on("dialog",lambda d:(errs.append("DIALOG "+d.message),d.dismiss()))
    pg.goto(U); pg.wait_for_timeout(1200); pg.click("#caseBtn"); pg.wait_for_timeout(700)
    tabs=pg.evaluate("[...document.querySelectorAll('#caseSub button')].map(b=>b.dataset.s)")
    ok("D01 the tabs: Discharge after Post-op, every other tab as before", tabs==["ot","consent","preop","postop","discharge","opnote","cases"], tabs)
    pg.click("#caseSub button[data-s=ot]"); pg.click("#otTier button[data-t=tpa]"); pg.select_option("#ot_proc","thr"); pg.wait_for_timeout(200)
    pg.click("#caseSub button[data-s=preop]"); pg.wait_for_timeout(200)
    t=pg.evaluate("document.getElementById('s1579pre').innerText+' '+[...document.querySelectorAll('#pre_body textarea')].map(x=>x.value).join(' | ')")
    ok("D02 pre-op: the library's lines for TPA (hemogram, LFT, viral markers, HbA1c; Pantop IV OD; Vinbactum DS + Vintob 80)", all(x in t for x in ("hemogram","LFT","Viral markers","HbA1c","Pantop IV OD","Vinbactum DS IV BD + Vintob 80 IV BD")), t[:300])
    ok("D03 pre-op: the THR planning checklist for a THR", "THR planning checklist" in t and "DVT prophylaxis" in t)
    ok("D04 the pre-op sheet itself is still there", pg.locator("#preop_tx").count()==1 and pg.locator("#preop_build").count()==1)
    pg.click("#caseSub button[data-s=ot]"); pg.click("#otTier button[data-t=ayush]"); pg.select_option("#ot_proc","generic"); pg.click("#caseSub button[data-s=preop]"); pg.wait_for_timeout(200)
    t=pg.evaluate("document.getElementById('s1579pre').innerText+' '+[...document.querySelectorAll('#pre_body textarea')].map(x=>x.value).join(' | ')")
    ok("D05 Ayushman: Hb, creatinine, Aciloc IV BD; no LFT, no checklist", "Hb" in t and "creatinine" in t and "Aciloc IV BD" in t and "LFT" not in t and "checklist" not in t, t[:300])
    pg.click("#caseSub button[data-s=ot]"); pg.click("#otTier button[data-t=pay]"); pg.click("#caseSub button[data-s=preop]"); pg.wait_for_timeout(200)
    t=pg.evaluate("document.getElementById('s1579pre').innerText+' '+[...document.querySelectorAll('#pre_body textarea')].map(x=>x.value).join(' | ')")
    ok("D06 Paying: 'as TPA' and 'same' written out (Vinbactum DS + Vintob 80; the instructions)", "Vinbactum DS IV BD + Vintob 80 IV BD" in t and "Nil orally" in t and "as TPA" not in t, t[:400])
    pg.locator("#pre_body textarea").first.fill("general list + ESR"); pg.click("#pre_put"); pg.wait_for_timeout(100)
    sheet=pg.input_value("#preop_tx")
    ok("D07 'Put into the pre-op sheet' adds the edited lines under a marker, once", "from the OT library" in sheet and "general list + ESR" in sheet)
    pg.click("#pre_put"); pg.wait_for_timeout(100); ok("D08 a second put replaces, not doubles", pg.input_value("#preop_tx").count("from the OT library")==1)
    pg.click("#caseSub button[data-s=discharge]"); pg.wait_for_timeout(200)
    vis=pg.evaluate("[...document.querySelectorAll('.casepane')].filter(x=>getComputedStyle(x).display!=='none').map(x=>x.id)")
    ok("D09 the Discharge tab shows its own pane alone", vis==["pane_discharge"], vis)
    chips=pg.evaluate("[...document.querySelectorAll('#dis_sets button')].map(b=>b.textContent)")
    ok("D10 nine discharge sets, the injury set chosen", len(chips)==9 and pg.evaluate("document.querySelector('#dis_sets button.on').textContent")=="Injury primary medication", chips)
    hi=pg.evaluate("[...document.querySelectorAll('#dis_rows .hi')].map(x=>x.value)")
    ok("D11 the injury set's six Hindi lines as on his screen, none marked unchecked", len(hi)==6 and hi[0].startswith("\u0938\u0941\u092c\u0939") and pg.locator("#dis_rows .s1579tag").count()==0, hi[:2])
    ok("D12 for 5 days", pg.input_value("#dis_days")=="5")
    pg.click("#dis_sets button:has-text('DTH (1)')"); pg.wait_for_timeout(100)
    ok("D13 another set: its lines, 'not yet checked' shown on the drafts, the injection named as written", pg.locator("#dis_rows .s1579m").count()==7 and pg.locator("#dis_rows .s1579tag").count()>=5
       and "Inj Vintob 80" in pg.evaluate("[...document.querySelectorAll('#dis_rows .nm')].map(x=>x.value).join('|')"))
    pg.click("#dis_sets button:has-text('Blunt injury chest')"); pg.wait_for_timeout(100)
    ok("D14 advice and days from the set", "rib belt" in pg.input_value("#dis_adv") and pg.input_value("#dis_days")=="3")
    pg.locator("#dis_rows .hi").first.fill("\u0938\u0941\u092c\u0939 1 \u0917\u094b\u0932\u0940"); pg.locator("#dis_rows .del").last.click(); pg.click("#dis_add")
    pg.locator("#dis_rows .nm").last.fill("Ketorol DT"); pg.locator("#dis_rows .fq").last.fill("SOS")
    t=pg.evaluate("(function(){var o;window.waShare=function(x){o=x};document.getElementById('dis_wa').click();return o;})()") or ""
    ok("D15 the patient's message: edited Hindi line, the removed medicine gone, the added one in, days and advice",
       "\u0938\u0941\u092c\u0939 1 \u0917\u094b\u0932\u0940" in t and "Ceftum 500" not in t and "Ketorol DT \u2014 SOS" in t and "3 \u0926\u093f\u0928" in t and "rib belt" in t, t)
    pg.click("#caseSub button[data-s=postop]"); pg.wait_for_timeout(100)
    vis=pg.evaluate("[...document.querySelectorAll('.casepane')].filter(x=>getComputedStyle(x).display!=='none').map(x=>x.id)")
    ok("D16 back to Post-op: the discharge pane hides", vis==["pane_postop"], vis)
    pg.click("#caseSub button[data-s=ot]"); pg.wait_for_timeout(100)
    ok("D17 the OT list (S1578) untouched: still reads the library", "From your OT library" in pg.inner_text("#ot_libnote"))
    for w in (390,1024):
        pg.set_viewport_size({"width":w,"height":900}); pg.click("#caseSub button[data-s=discharge]"); pg.wait_for_timeout(150)
        sw=pg.evaluate("document.getElementById('pane_discharge').scrollWidth-document.getElementById('pane_discharge').clientWidth")
        pg.click("#caseSub button[data-s=preop]"); pg.wait_for_timeout(150)
        sw2=pg.evaluate("document.getElementById('pane_preop').scrollWidth-document.getElementById('pane_preop').clientWidth")
        ok("D18 %d px: neither tab runs off the side"%w, sw<=1 and sw2<=1, (sw,sw2))
    ok("D19 no page error, no dialog", not errs, errs)
    b.close()
try:
    run()
except Exception as e:
    ok("D99 the walk ran to its end", False, repr(e)[:200])
print("RESULT S1579 %d/%d"%(sum(res),len(res)))
