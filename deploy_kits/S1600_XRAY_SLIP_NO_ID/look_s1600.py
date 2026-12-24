import json, sys, asyncio
from playwright.async_api import async_playwright
L="/mnt/user-data/uploads/Downloads/ClaudeCowork/03_WORKING_PAPERS/S767/look/"
N=[0,0]
def ck(n,ok,why=""):
    N[1]+=1; N[0]+=1 if ok else 0; print(("ok   " if ok else "FAIL ")+n+("" if ok else "  -- "+str(why)[:200]))
async def run(p, who, w, h, shot):
    html=open(L+who+".html",encoding="utf-8").read(); state=json.load(open(L+who+"_state.json")); tiles=json.load(open(L+"tiles.json"))
    posts=[]; errs=[]
    br=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
    pg=await br.new_page(viewport={"width":w,"height":h})
    pg.on("pageerror",lambda e: errs.append(str(e)))
    async def route(r):
        u=r.request.url
        if u.endswith("/finance/slips/desk"): return await r.fulfill(body=html,content_type="text/html; charset=utf-8")
        if "/api/state" in u: return await r.fulfill(body=json.dumps(state),content_type="application/json")
        if "/api/tiles" in u: return await r.fulfill(body=json.dumps(tiles),content_type="application/json")
        if "/api/save" in u:
            posts.append(json.loads(r.request.post_data)); return await r.fulfill(body=json.dumps(dict(ok=True,msg="Parchi save",state=state["state"])),content_type="application/json")
        return await r.fulfill(status=404,body="")
    await pg.route("**/*",route)
    await pg.goto("https://followup.dr-manoj.in/finance/slips/desk"); await pg.wait_for_timeout(600)
    tag="%s %dpx:"%(who,w)
    bx=await pg.locator("#b-xp").bounding_box(); tk=await pg.locator("#xp_noid").bounding_box(); idb=await pg.locator("#xp_id").bounding_box()
    tl=await pg.locator("#tiles").bounding_box(); qb=await pg.locator("#q").bounding_box(); lb=await pg.locator("label:has(#xp_noid)").bounding_box()
    inside=lambda a,b: a and b and a["x"]>=b["x"]-1 and a["y"]>=b["y"]-1 and a["x"]+a["width"]<=b["x"]+b["width"]+1 and a["y"]+a["height"]<=b["y"]+b["height"]+1
    over=lambda a,b: not (a["x"]+a["width"]<=b["x"] or b["x"]+b["width"]<=a["x"] or a["y"]+a["height"]<=b["y"] or b["y"]+b["height"]<=a["y"])
    ck(tag+" the tick shows, inside the X-ray box", await pg.locator("#xp_noid").is_visible() and inside(lb,bx), (lb,bx))
    ck(tag+" the tick covers neither the ID box, the search nor the tiles", not over(lb,idb) and not over(lb,qb) and not over(lb,tl), (lb,idb,qb,tl))
    ck(tag+" the name box hidden until ticked", not await pg.locator("#xp_nm").is_visible())
    h0=(await pg.locator("#tiles").bounding_box())["y"]-(await pg.locator("#b-xp").bounding_box())["y"]; i0=await pg.locator("label:has(#xp_id)").bounding_box(); i0["y"]-=(await pg.locator("#b-xp").bounding_box())["y"]
    await pg.locator("#xp_noid").check(); await pg.wait_for_timeout(100)
    h1=(await pg.locator("#tiles").bounding_box())["y"]-(await pg.locator("#b-xp").bounding_box())["y"]; n1=await pg.locator("#xp_nmw").bounding_box(); n1["y"]-=(await pg.locator("#b-xp").bounding_box())["y"]
    ck(tag+" ticked: the name box takes the ID box's place, nothing below moves", abs(h1-h0)<=2 and abs(n1["y"]-i0["y"])<=3 and not await pg.locator("#xp_id").is_visible(), (h0,h1,i0,n1))
    nb=await pg.locator("#xp_nmw").bounding_box()
    bx=await pg.locator("#b-xp").bounding_box(); qb=await pg.locator("#q").bounding_box(); tl=await pg.locator("#tiles").bounding_box()
    ck(tag+" ticked: the name box shows, the ID box is off, the cursor in the name", await pg.locator("#xp_nm").is_visible() and await pg.locator("#xp_id").is_disabled() and await pg.evaluate("document.activeElement.id")=="xp_nm")
    ck(tag+" ticked: the name box inside the box, over neither the search nor the tiles", inside(nb,bx) and not over(nb,qb) and not over(nb,tl), (nb,bx))
    if shot: await pg.screenshot(path="/home/claude/s767/%s_%d_ticked.png"%(who,w))
    await pg.locator("#xp_go").click(); await pg.wait_for_timeout(100)
    n0=len(posts)
    await pg.locator("#tiles button").first.click(); await pg.locator("#xp_go").click(); await pg.wait_for_timeout(150)
    ck(tag+" ticked with no name: nothing sent, a name asked for", len(posts)==0 and ("naam likhein" in await pg.locator("#msg").inner_text() or "write the patient" in await pg.locator("#msg").inner_text()), (posts, await pg.locator("#msg").inner_text()))
    await pg.locator("#xp_nm").fill("Gita Namoona"); await pg.locator("#xp_nm").press("Enter"); await pg.wait_for_timeout(200)
    b=posts[-1] if posts else {}
    ck(tag+" Enter in the name saves: noid, the name, no clinic ID, the item", b.get("noid") is True and b.get("no_id_name")=="Gita Namoona" and b.get("clinic_id")=="" and len(b.get("items") or [])==1 and b.get("series")=="xp", b)
    ck(tag+" after the save the tick is off and the boxes clear", not await pg.locator("#xp_noid").is_checked() and not await pg.locator("#xp_nm").is_visible() and await pg.locator("#xp_nm").input_value()=="" and not await pg.locator("#xp_id").is_disabled())
    await pg.locator("#xp_noid").check(); await pg.locator("#xp_chips button").first.click(); await pg.wait_for_timeout(100)
    ck(tag+" a patient chip tapped with the tick on: the tick goes off, the ID is taken", not await pg.locator("#xp_noid").is_checked() and await pg.locator("#xp_id").input_value()!="" , await pg.locator("#xp_id").input_value())
    await pg.locator("#tiles button").first.click(); await pg.locator("#xp_go").click(); await pg.wait_for_timeout(200)
    b=posts[-1]
    ck(tag+" a patient with an ID saves as before (noid false)", b.get("noid") is False and b.get("clinic_id")!="" and b.get("no_id_name")=="", b)
    if shot: await pg.screenshot(path="/home/claude/s767/%s_%d_plain.png"%(who,w))
    ck(tag+" no script error", not errs, errs)
    await br.close()
async def main():
    async with async_playwright() as p:
        for who,w,h in (("staff",1366,768),("staff",1920,1080),("staff",1280,720),("staff",390,844),("his",1366,768)):
            await run(p,who,w,h,True)
    print("RESULT S1600-browser %d/%d"%tuple(N))
asyncio.run(main())
