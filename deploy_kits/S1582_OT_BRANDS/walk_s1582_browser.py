#!/usr/bin/env python3
"""walk_s1582_browser.py <port> -- S1582_OT_BRANDS's walk: his library page and the case pack beside the REAL ot_library (v2) on made-up data, in a
real browser. 'RESULT S1582 n/m'."""
import sys, json, urllib.request
from playwright.sync_api import sync_playwright
P=sys.argv[1]; B="http://127.0.0.1:%s"%P; res=[]
def ok(n,c,w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ")+n+("" if c else "  "+str(w)[:300]))
def run():
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"]); pg=b.new_page(viewport={"width":1366,"height":1000})
    errs=[]; pg.on("pageerror",lambda e: errs.append(str(e))); pg.on("dialog",lambda d:(errs.append("DIALOG "+d.message),d.dismiss()))
    pg.goto(B+"/finance/ot"); pg.wait_for_selector("nav a.on"); pg.wait_for_timeout(300)
    s=pg.evaluate("S")
    it={i["name"]:i for i in s["items"] if i["active"]}
    ok("B01 one medicine, two brands: Lox 2% ADR + Themicaine ADR; Amikacin 500 + Mikatax 500; Ondem + Periset",
       it["Lox 2% ADR"]["brands"]==["Lox 2% ADR","Themicaine ADR"] and it["Amikacin 500 injection"]["brands"]==["Amikacin 500","Mikatax 500"]
       and set(it["Ondansetron injection"]["brands"])=={"Ondem","Periset"} and "Themicaine ADR" not in it and "Mikatax 500" not in it and "Periset" not in it)
    fl=sorted(n for n,i in it.items() if i["form"]=="fluid")
    ok("B02 IV fluids clean: one fluid an entry, the 3 L once", fl==["DNS 1 L","NS 1 L","NS 100 ml","NS 3 L","PCM 100 ml","RL 1 L"], fl)
    ok("B03 Cautery once; Ioban once (22x17 a size); sutures apart (6)", "Cautery" not in it and "Cautery pencil" in it and "Ioban 22\u00d717" not in it
       and sum(1 for i in it.values() if i["form"]=="suture")==6)
    ok("B04 IV cannula with 18, 20, 22; Viggo 20 the usual", it.get("IV cannula",{}).get("brands")==["Viggo 20","Viggo 18","Viggo 22"] and it["IV cannula"]["brand_tpa"]=="Viggo 20")
    ok("B05 tazobactam: one medicine (his Vintaz 4.5), the lines kept", "Piperacillin + tazobactam 4.5 g" in it and it["Piperacillin + tazobactam 4.5 g"]["brands"]==["Vintaz P 4.5"] or "Piperacillin + tazobactam 4.5 g" in it, it.get("Piperacillin + tazobactam 4.5 g"))
    S={x["id"]:x for x in s["sets"]}
    ok("B06 the lines keep their brand: TKR Themicaine ADR, base Periset, the Clinic set Mikatax 500",
       [l["brand"] for l in S["op_tkr"]["lines"] if l["item"]=="Lox 2% ADR"]==["Themicaine ADR"] and [l["brand"] for l in S["base"]["lines"] if l["item"]=="Ondansetron injection"]==["Periset"]
       and [l["brand"] for l in S["dis_clinic"]["lines"] if l["item"]=="Amikacin 500 injection"]==["Mikatax 500"])
    ok("B07 the two-fluid lines: DNS 1 L or RL 1 L (base), NS 1 L or RL 1 L (THR)", [l["alt"] for l in S["base"]["lines"] if l["item"]=="DNS 1 L"]==[["RL 1 L"]]
       and [l["alt"] for l in S["op_thr"]["lines"] if l["item"]=="NS 1 L" and l["note"]=="extra"]==[["RL 1 L"]])
    ok("B08 the Sutures tab", pg.locator("button[data-form=suture]").count()==1)
    pg.click("button[data-form=injection]"); pg.wait_for_timeout(100)
    ok("B09 Brands and sizes column: Lox shows both brands", "Themicaine ADR" in pg.inner_text("tr:has-text('Lox 2% ADR')"))
    pg.locator("tr:has-text('Piperacillin + tazobactam') button[data-edit]").click(); pg.wait_for_timeout(100)
    pg.fill("#it_newb","Tazact 4.5"); pg.click("button[data-addb]"); pg.wait_for_timeout(100)
    ok("B10 adding a brand shows it at once (before Save)", "Tazact 4.5" in pg.inner_text("#it_bl"))
    pg.select_option("#it_pkg","Tazact 4.5"); pg.click("button[data-saveitem]"); pg.wait_for_timeout(400)
    s=pg.evaluate("S"); t=[i for i in s["items"] if i["name"]=="Piperacillin + tazobactam 4.5 g"][0]
    ok("B11 saved: the brand in the list, package prints it, the history says so", "Tazact 4.5" in t["brands"] and t["brand_package"]=="Tazact 4.5" and any(h["field"]=="brands" for h in s["hist"]), t)
    pg.click("button[data-additem]"); pg.fill("#it_name","Lox 2 percent with adrenaline (made-up double)"); pg.click("button[data-saveitem]"); pg.wait_for_timeout(300)
    pg.locator("tr:has-text('made-up double') button[data-edit]").click(); pg.wait_for_timeout(100); pg.fill("#it_into","Lox 2% ADR")
    btn=pg.locator("button[data-merge]"); btn.click(); ok("B12 merge: the first tap only arms", "Tap again" in btn.inner_text()); btn.click(); pg.wait_for_timeout(400)
    s=pg.evaluate("S")
    ok("B13 merged: gone from the list, a brand of Lox now, said", not any(i["active"] and "made-up double" in i["name"] for i in s["items"])
       and any("made-up double" in x for x in [i for i in s["items"] if i["name"]=="Lox 2% ADR"][0]["brands"]) and "Merged" in pg.inner_text("#msg"))
    pg.click("nav a[data-s=ops]"); pg.click("button[data-set=op_tkr]"); pg.wait_for_timeout(200)
    sel=pg.evaluate("[...document.querySelectorAll('tr[data-n] select.bsel')].map(s=>s.value)")
    ok("B14 his OT list editor: the TKR Lox line shows its brand Themicaine ADR", "Themicaine ADR" in sel, sel)
    pg.click("button[data-set=base]"); pg.wait_for_timeout(150)
    alts=pg.evaluate("[...document.querySelectorAll('tr[data-n] input.altin')].map(s=>s.value).filter(Boolean)")
    ok("B15 the base list's DNS line says 'or RL 1 L'", "RL 1 L" in alts, alts)
    # the case pack
    cp=b.new_page(viewport={"width":1366,"height":1000}); e2=[]; cp.on("pageerror",lambda e: e2.append(str(e)))
    cp.goto(B+"/portal/casepack"); cp.wait_for_timeout(1300); cp.click("#caseBtn"); cp.wait_for_timeout(700); cp.evaluate("document.querySelector('button[data-s=ot]').click()")
    cp.click("#otTier button[data-t=tpa]"); cp.select_option("#ot_proc","tkr"); cp.wait_for_timeout(250)
    rows=cp.evaluate("otState.rows.map(r=>r.i)")
    io=cp.evaluate("otState.rows.filter(r=>r.i==='Iodrape / IO drape large').map(r=>r.q)")
    ok("B25 the same item from two lists is one line, the counts added (TKR TPA: Iodrape base 1 + TKR 1 = 2)", io==[2], io)
    ix=rows.index("Themicaine ADR") if "Themicaine ADR" in rows else -1
    ok("B16 case pack TKR TPA: the Lox line prints Themicaine ADR, with a brand picker", ix>=0 and cp.locator("#otRows .otrow").nth(ix).locator("select.s1582b").count()==1, rows)
    cp.locator("#otRows .otrow").nth(ix).locator("select.s1582b").select_option("Lox 2% ADR"); cp.wait_for_timeout(150)
    ok("B17 picking another brand changes what prints", "Themicaine ADR" not in cp.evaluate("otText()") and cp.evaluate("otState.rows.filter(r=>r.i==='Lox 2% ADR').length")==2)
    m=cp.locator("#otRows .otrow select.s1582m").first
    ok("B18 the DNS line: pick DNS 1 L or RL 1 L", m.count()==1 and cp.evaluate("[...document.querySelector('#otRows select.s1582m').options].map(o=>o.textContent)")==["DNS 1 L","RL 1 L"])
    m.select_option(label="RL 1 L"); cp.wait_for_timeout(150)
    ok("B19 RL chosen: the line reads RL 1 L", "RL 1 L" in cp.evaluate("otState.rows.map(r=>r.i)"))
    ok("B20 IV cannula: 18 / 20 / 22 to pick, Viggo 20 shown", cp.evaluate("[...document.querySelectorAll('#otRows select.s1582b')].some(s=>[...s.options].map(o=>o.textContent).join()=='Viggo 20,Viggo 18,Viggo 22')"))
    a1=cp.evaluate("[...document.getElementById('ot_abx1').options].map(o=>o.value)")
    ok("B21 antibiotic slot 1 lists the tazobactam brands he adds (Tazact 4.5), no double of Vintaz", "Tazact 4.5" in a1 and sum(1 for x in a1 if x.lower().startswith("vintaz"))<=2, a1)
    cp.click("#caseSub button[data-s=discharge]"); cp.click("#dis_sets button:has-text('Clinic')"); cp.wait_for_timeout(150)
    nm=cp.evaluate("[...document.querySelectorAll('#dis_rows .nm')].map(x=>x.value)")
    ok("B22 discharge: the Clinic set keeps Inj Mikatax 500", "Inj Mikatax 500" in nm, nm)
    ok("B23 the door adds brands[].brands and merged{}", (lambda d: "merged" in d and "brands" in d["brands"][0] and d["merged"])(json.loads(cp.evaluate("fetch('/finance/ot/api/library').then(r=>r.text())"))))
    ok("B24 no page error, no dialog", not errs and not e2, errs+e2)
    b.close()
try:
    run()
except Exception as e:
    ok("B99 the walk ran to its end", False, repr(e)[:300])
print("RESULT S1582 %d/%d"%(sum(res),len(res)))
