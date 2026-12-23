import sys
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
    for w in (1366,390):
        pg=b.new_page(viewport={"width":w,"height":2600}); pg.goto("http://127.0.0.1:8781/portal/casepack"); pg.wait_for_timeout(1200); pg.click("#caseBtn"); pg.wait_for_timeout(600)
        pg.click("#caseSub button[data-s=ot]"); pg.click("#otTier button[data-t=tpa]"); pg.select_option("#ot_proc","thr")
        pg.click("#caseSub button[data-s=preop]"); pg.wait_for_timeout(200); pg.locator("#s1579pre").screenshot(path="pre_%d.png"%w)
        pg.click("#caseSub button[data-s=discharge]"); pg.wait_for_timeout(200); pg.click("#dis_sets button:has-text('DTH (1)')"); pg.wait_for_timeout(100); pg.locator("#pane_discharge").screenshot(path="dis_%d.png"%w)
    pg=b.new_page(viewport={"width":1366,"height":900}); pg.goto("http://127.0.0.1:8783/portal/casepack"); pg.wait_for_timeout(1200); pg.click("#caseBtn"); pg.wait_for_timeout(500)
    print("FALLBACK", pg.evaluate("[document.getElementById('pre_note').textContent, document.getElementById('dis_note').textContent, !!document.getElementById('preop_tx')]"))
