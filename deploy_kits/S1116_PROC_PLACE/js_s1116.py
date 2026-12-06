#!/usr/bin/env python3
"""js_s1116.py -- the Procedure room card's script in a browser stand-in (jsdom): the walk's real room page, the Scan App's real tile
markup (procroom.py's own template lines, rendered by jinja2 with made-up figures). usage: js_s1116.py <walk scratch> <procroom.py> <jsdom dir>"""
import json, os, re, subprocess, sys
scr, pr, jsd = sys.argv[1:4]
page = json.load(open(os.path.join(scr, "fn", "out.json")))["pages"]["manoj /finance/slips/proc?tab=room"]["html"]
src = open(pr, encoding="utf-8").read()
i = src.index('<nav class=tiles aria-label="At a glance" id=s831tiles>')
j = src.index("</nav>", i) + 6
import jinja2
m = {"ym": "2026-12", "label": "December 2026", "cur": {"bought": 4200, "nch": 2, "procs": 41, "ili": 9000, "other": 15500, "cast_n": 20,
     "ili_n": 9, "other_n": 12}, "book_ok": True, "floor": "2026-10-01",
     "fib": [{"size": "3 inch", "word": "6 rolls", "red": False}, {"size": "4 inch", "word": "1 roll", "red": True}], "fib_counted": True,
     "wait_n": 1, "wait_words": "1 challan waiting", "mo": {"n": 2, "words": "05-Dec: 2 slips"}}
tiles = jinja2.Environment().from_string(src[i:j]).render(m=m, this_ym="2026-12", rs=lambda x: "Rs %s" % x, dmy=lambda x: x)
evil = tiles.replace("1 challan waiting", "<img src=x onerror=\"window.pwn=1\">")
FORM = '<form><input id=s831mo type=month name=ym value="%s"></form>'
good = "<!doctype html><html><head><title>Procedure room</title></head><body><h1>x</h1>" + FORM % "2026-12" + tiles + "</body></html>"
back = good.replace(FORM % "2026-12", FORM % "2026-11")
bad = "<!doctype html><html><head></head><body>" + evil + "</body></html>"
login = "<!doctype html><html><body><form>Sign in</form></body></html>"
js = r"""
const {JSDOM}=require(process.argv[2]+'/node_modules/jsdom');
const page=process.argv[3], body=process.argv[4], mode=process.argv[5], wait=+(process.argv[6]||300);
const dom=new JSDOM(page,{runScripts:'dangerously',url:'https://followup.dr-manoj.in/finance/slips/proc?tab=room',
 beforeParse(w){w.fetch=function(u,o){w.__u=u;w.__o=o;
  if(mode==='reject')return Promise.reject(new Error('net'));
  if(mode==='hang')return new Promise(function(res,rej){if(o&&o.signal)o.signal.addEventListener('abort',function(){rej(new Error('abort'));});});
  return Promise.resolve({ok:mode!=='500',status:mode==='500'?500:200,text:()=>Promise.resolve(body)});};}});
setTimeout(()=>{const d=dom.window.document,b=d.getElementById('pr-tiles');
 const t=[...b.querySelectorAll('a')].map(a=>({k:a.getAttribute('data-t'),h:a.getAttribute('href'),tl:(a.querySelector('.tl')||{}).textContent,
  tb:(a.querySelector('.tb')||{}).textContent,ts:(a.querySelector('.ts')||{}).textContent,fib:[...a.querySelectorAll('.fib b')].map(x=>[x.textContent,x.className])}));
 console.log(JSON.stringify({url:dom.window.__u,cred:(dom.window.__o||{}).credentials,tiles:t,shown:b.style.display,msg:d.getElementById('pr-msg').textContent,
  cls:d.getElementById('pr-msg').className,head:d.getElementById('pr-h').textContent,morning:d.getElementById('pr-morning').textContent,pwn:dom.window.pwn||null,img:b.querySelectorAll('img').length}));},wait);
"""
open(os.path.join(scr, "j.js"), "w").write(js)
R = []
def ok(n, c, why=""):
    R.append(bool(c)); print("%s  %s%s" % ("PASS" if c else "FAIL", n, ("   -- " + why) if not c and why else ""))
def run(body, mode, wait=300):
    for nm, v in (("p.html", page), ("b.html", body)):
        open(os.path.join(scr, nm), "w").write(v)
    p = subprocess.run(["node", os.path.join(scr, "j.js"), jsd, page, body, mode, str(wait)], capture_output=True, text=True, timeout=60)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        return {"err": p.stdout[-300:] + p.stderr[-500:]}
g = run(good, "ok")
ks = [t["k"] for t in g.get("tiles", [])]
ok("J1 six tiles, the Scan App's own words and figures, each opening the Procedure room at its place",
   ks == ["spent", "rev", "done", "fib", "wait", "morning"] and g["url"] == "/scanapp/procroom?ym=2026-12" and g["cred"] == "same-origin"
   and g["tiles"][0]["h"] == "/scanapp/procroom?ym=2026-12#m2026-12" and g["tiles"][3]["h"] == "/scanapp/procroom?ym=2026-12#s637stock"
   and g["tiles"][0]["tb"] == "Rs 4200" and g["tiles"][1]["tb"] == "Rs 24500" and "2 dealer challans counted" in g["tiles"][0]["ts"]
   and g["tiles"][2]["tb"] == "41" and g["msg"] == "", json.dumps(g)[:600])
ok("J2 Fibrecast sizes with the red one red; the morning screen card filled",
   g.get("tiles") and g["tiles"][3]["fib"] == [["6 rolls", ""], ["1 roll", "red"]] and g["morning"].startswith("2 ") and "05-Dec: 2 slips" in g["morning"])
e = run(bad, "ok")
ok("J3 markup inside a figure is shown as text, never run (no image made, nothing executed)", e.get("pwn") is None and e.get("img") == 0 and
   len(e.get("tiles", [])) == 6, json.dumps(e)[:300])
for nm, body, mode in (("J4 the Scan App not answering", good, "reject"), ("J5 the Scan App's sign-in page instead", login, "ok"),
                       ("J6 the Scan App answering 500", good, "500")):
    f = run(body, mode)
    ok(nm + ": the card says so and links the page; no tile", f.get("shown") == "none" and f.get("cls") == "pr-bad" and
       "could not be read" in f.get("msg", "") and not f.get("tiles"), json.dumps(f)[:300])
b2 = run(back, "ok")
ok("J7 the Scan App showing another month (its own clock): the heading names that month, the tiles still shown",
   b2.get("head") == "Procedure room \u2014 November 2026 (the month the Scan App shows just now)" and len(b2.get("tiles", [])) == 6
   and g.get("head") == "Procedure room \u2014 December 2026", json.dumps([b2.get("head"), g.get("head")]))
hg = run(good, "hang", 12800)
ok("J8 the Scan App not answering at all: after 12 seconds the card says so (no endless 'Reading')", hg.get("cls") == "pr-bad" and
   "sign in to the Scan App" in hg.get("msg", "") and hg.get("shown") == "none", json.dumps(hg)[:300])
print("RESULT S1116-JS %d/%d" % (sum(R), len(R)))
