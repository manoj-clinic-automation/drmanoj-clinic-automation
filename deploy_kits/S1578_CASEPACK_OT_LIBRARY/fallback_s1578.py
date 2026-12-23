import sys
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"]); out=[]
    for port in sys.argv[1:3]:
        pg=b.new_page(viewport={"width":1366,"height":900}); errs=[]; pg.on("pageerror",lambda e: errs.append(str(e)))
        pg.goto("http://127.0.0.1:%s/portal/casepack"%port); pg.wait_for_timeout(1200); pg.click("#caseBtn"); pg.wait_for_timeout(800); pg.evaluate("document.querySelector('button[data-s=ot]').click()"); pg.wait_for_timeout(300)
        res={}
        for t in ("ayush","pay","tpa"):
            pg.click("#otTier button[data-t=%s]"%t); pg.wait_for_timeout(100)
            res[t]=pg.evaluate("otText()").split("\n",2)[2]
        out.append((res,errs,pg.evaluate("(document.getElementById('ot_libnote')||{}).textContent||''")))
    print("F01 same lists as today when the library cannot be read:", out[0][0]==out[1][0])
    print("F02 the page says so:", out[0][2][:70]); print("F03 errors:", out[0][1], out[1][1])
