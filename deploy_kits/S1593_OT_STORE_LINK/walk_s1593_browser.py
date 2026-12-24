"""walk_s1593_browser.py <port> -- S1593: his library page beside the real ot_library.py on made-up data (srv6, a made-up counts door with an
implant line, a medicine, a suture, a fluid and a gloves size): 'From the OT store' lists the store lines not yet in his list, implants left out;
'Add as new item' makes the item in the right shelf and links it; 'Match' links to an item of his list; the door holds store_links; unlink takes two
taps; no dialog, no page error; 1366 and 390 px."""
import sys, json, urllib.request
from playwright.sync_api import sync_playwright
P=sys.argv[1]; B="http://127.0.0.1:%s"%P; res=[]
def ok(n,c,w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ")+n+("" if c else "  "+str(w)[:300]))
def lib(): return json.load(urllib.request.urlopen(B+"/finance/ot/api/library"))
with sync_playwright() as p:
  b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
  for W in (1366,390):
    pg=b.new_page(viewport={"width":W,"height":900}); errs=[]; pg.on("pageerror",lambda e: errs.append(str(e))); pg.on("dialog",lambda d:(errs.append("DIALOG"),d.dismiss()))
    pg.goto(B+"/finance/ot"); pg.wait_for_function("typeof S!=='undefined' && S!==null && STORE!==null"); pg.wait_for_timeout(200)
    pg.evaluate("SEC='store';draw()"); pg.wait_for_timeout(200)
    names=pg.evaluate("[...document.querySelectorAll('#main tbody tr td:first-child b')].map(x=>x.textContent)")
    if W==1366:
        ok("S01 the store lines not in his list, implants and K-wires left out", names==["Kitapill (ketamine) vial","Ethilon 3338P (1)","DNS 500 ml","Gloves ortho No.7.5"], names)
        ok("S02 the menu counts them", "From the OT store4" in pg.evaluate("[...document.querySelectorAll('#nav a')].map(a=>a.textContent).join('|')"))
        pg.click("button[data-sladd='ots:16']"); pg.wait_for_timeout(400)
        st=pg.evaluate("({l:S.store_links, it:S.items.filter(i=>i.name==='Kitapill (ketamine) vial').map(i=>[i.form,i.unit,i.kind,i.brands])})")
        ok("S03 'Add as new item': in Injections, a vial, linked", st["it"]==[["injection","vial","medicine",["Kitapill (ketamine) vial"]]] and st["l"].get("ots:16"), st)
        pg.click("button[data-sladd='ots:88']"); pg.wait_for_timeout(400); pg.click("button[data-sladd='ots:42']"); pg.wait_for_timeout(400)
        f=pg.evaluate("S.items.filter(i=>['Ethilon 3338P (1)','DNS 500 ml'].includes(i.name)).map(i=>i.name+':'+i.form)")
        ok("S04 a suture goes under Sutures, a fluid under IV fluids", sorted(f)==["DNS 500 ml:fluid","Ethilon 3338P (1):suture"], f)
        n=pg.evaluate("[...document.querySelectorAll('#main tbody tr')].findIndex(r=>r.textContent.includes('Gloves ortho No.7.5'))")
        pg.click("button[data-slmatch='ots:148']"); pg.wait_for_timeout(200)
        ok("S05 'Match' with nothing picked says so and links nothing", "ots:148" not in pg.evaluate("S.store_links") and "pick" in pg.inner_text("#msg").lower())
        pg.fill("#sl_%d"%n,"Gloves ortho No.7"); pg.click("button[data-slmatch='ots:148']"); pg.wait_for_timeout(400)
        gid=pg.evaluate("S.items.find(i=>i.name==='Gloves ortho No.7').id")
        ok("S06 'Match' links the store line to his item", pg.evaluate("S.store_links['ots:148']")==gid)
        ok("S07 every line placed: the page says so", "Every store line is in your list" in pg.inner_text("#main"))
        L=lib(); ok("S08 the door gives store_links (additive), every old key kept", set(L)>={"kits","brands","vendor_sets","merged","store_links"} and len(L["store_links"])==4, list(L))
        un=pg.locator("button[data-slun='ots:148']"); un.click(); ok("S09 unlink: the first tap only arms", "Tap again" in un.inner_text()); un.click(); pg.wait_for_timeout(400)
        ok("S10 unlinked: the line is back on the list", "ots:148" not in pg.evaluate("S.store_links") and "Gloves ortho No.7.5" in pg.inner_text("#main"))
    else:
        ok("S11 390: the one line left shows with its buttons", names==["Gloves ortho No.7.5"] and pg.locator("button[data-sladd]").count()==1, names)
    sw=pg.evaluate("document.documentElement.scrollWidth"); ok("S12 %d: no sideways scroll"%W, sw<=W+1, sw)
    ok("S13 %d: no dialog, no page error"%W, not errs, errs)
    pg.close()
  b.close()
print("RESULT S1593B %d/%d"%(sum(res),len(res)))
