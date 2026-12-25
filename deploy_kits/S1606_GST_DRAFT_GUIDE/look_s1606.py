import json, asyncio
from playwright.async_api import async_playwright
L="/mnt/user-data/uploads/Downloads/ClaudeCowork/03_WORKING_PAPERS/S767/look6/"
N=[0,0]
def ck(n,ok,why=""):
    N[1]+=1; N[0]+=1 if ok else 0; print(("ok   " if ok else "FAIL ")+n+("" if ok else "  -- "+str(why)[:220]))
async def run(p, which, w, h, shot):
    page=open(L+"gst_page.html",encoding="utf-8").read(); api=json.load(open(L+"api_%s.json"%which))
    posts=[]; errs=[]
    if which=="open": api["steps"]={"login":{"at":"2027-01-04T10:00:00","by":"manoj"}}
    br=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
    ctx=await br.new_context(viewport={"width":w,"height":h}); pg=await ctx.new_page()
    pg.on("pageerror",lambda e: errs.append(str(e)))
    async def route(r):
        u=r.request.url
        if "/finance/packs/gst/q/" in u: return await r.fulfill(body=page,content_type="text/html; charset=utf-8")
        if "/finance/packs/gst/api/q/" in u: return await r.fulfill(body=json.dumps(api),content_type="application/json")
        if "/finance/packs/gst/api/step" in u:
            posts.append(json.loads(r.request.post_data)); return await r.fulfill(body='{"ok":true}',content_type="application/json")
        return await r.fulfill(status=404,body="")
    await pg.route("**/*",route)
    await pg.goto("https://followup.dr-manoj.in/finance/packs/gst/q/cmp08:2026-10"); await pg.wait_for_timeout(500)
    tag="%s %dpx:"%(which,w); t=await pg.inner_text("body"); d=api["draft"]
    ck(tag+" the draft's figures on the page", ("₹ %s"%("{:,}".format(d["total_r"]) if d["total_r"]<100000 else "")) in t or str(d["cgst_r"]) in t.replace(",",""), t[:300])
    ck(tag+" six steps and copy buttons", await pg.locator(".step").count()==6 and await pg.locator("[data-copy]").count()>=8)
    ck(tag+" nothing wider than the screen", await pg.evaluate("document.documentElement.scrollWidth<=window.innerWidth+1"), await pg.evaluate("[document.documentElement.scrollWidth,window.innerWidth]"))
    if which=="open":
        await pg.locator("[data-done='challan']").click(); await pg.wait_for_timeout(200)
        ck(tag+" Done on a step posts it", posts and posts[-1]=={"key":"cmp08:2026-10","step":"challan","done":True}, posts)
        n0=len(posts); await pg.locator("[data-undo='login']").click(); await pg.wait_for_timeout(150)
        ck(tag+" a done step folds; Undo asks for a second tap, nothing posted on the first", "Tap again" in await pg.inner_text("#s_login") and len(posts)==n0, posts)
    if which=="late": ck(tag+" late: the interest row shows", "Interest" in t and "late" in t)
    if which=="done":
        ck(tag+" done: NEFT seen, Hemant told, the chip says done", "NEFT of" in t and "Hemant told" in t and "done" in (await pg.inner_text("#st")))
        ck(tag+" done: no Done buttons left, steps folded", await pg.locator("[data-done]").count()==0 and await pg.locator("details.step[open]").count()==0)
        ck(tag+" done: no Undo left either", await pg.locator("[data-undo]").count()==0)
    ck(tag+" no Invalid date, no undefined or NaN", not any(x in t for x in ("Invalid","undefined","NaN")))
    ck(tag+" Sundays said calmly, not as a warning", "Sunday" in t and not await pg.locator("p.warn").count(), "")
    ck(tag+" each figure and its Copy on one line", await pg.evaluate("Array.from(document.querySelectorAll('.nw')).every(function(e){return e.getClientRects().length===1;})"))
    ck(tag+" no script error", not errs, errs)
    if shot: await pg.screenshot(path="/home/claude/s767/l6/%s_%d.png"%(which,w), full_page=True)
    await br.close()
async def main():
    async with async_playwright() as p:
        for which,w,h in (("open",1366,768),("open",1920,1080),("open",390,844),("late",1366,768),("done",1366,768)):
            await run(p,which,w,h,True)
    print("RESULT S1606-browser %d/%d"%tuple(N))
asyncio.run(main())
