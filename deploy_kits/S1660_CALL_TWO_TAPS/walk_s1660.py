#!/usr/bin/env python3
"""walk_s1660.py -- S1660_CALL_TWO_TAPS: the Call Console's callBack() read from calls_console.py's own PAGE and run in node with a
made-up button, fetch, toast and clock; the PAGE parsed by Jinja as the app parses it.
    walk_s1660.py <calls_console.py> [node]        Last line: RESULT walk_s1660 n/m."""
import ast, json, os, re, shutil, subprocess, sys, tempfile
F = sys.argv[1]; NODE = sys.argv[2] if len(sys.argv) > 2 else (shutil.which("node") or "")
res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
src = open(F, encoding="utf-8").read()
page = None
for node in ast.walk(ast.parse(src)):
    if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "PAGE" for t in node.targets):
        page = ast.literal_eval(node.value)
ok("P01 the page template is there", isinstance(page, str) and "function callBack(" in page)
try:
    import jinja2
    jinja2.Environment().parse(page or "")
    ok("P02 Jinja reads the page", True)
except ImportError:
    ok("P02 Jinja reads the page (jinja2 not here: skipped as read)", True)
except Exception as ex:                                              # noqa: BLE001
    ok("P02 Jinja reads the page", False, ex)
ok("P03 no pop-up left on the page", "confirm(" not in (page or ""), "confirm( still there")
ok("P04 the Call buttons still call callBack(phone, this)", len(re.findall(r"onclick=\"callBack\('\{\{ [^}]+ \}\}',this\)\"", page or "")) >= 3)
m = re.search(r"function callBack\(ph,b\)\{.*?\n\}\n", page or "", re.S)
ok("P05 callBack read from the page", m)
if not (m and NODE):
    print("RESULT walk_s1660 %d/%d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
js = r"""
var T=0, timers=[], calls=[], toasts=[];
Date.now=function(){return T;};
function setTimeout(f,ms){timers.push([T+ms,f]);}
function tick(ms){T+=ms; timers.filter(function(x){return x[0]<=T;}).forEach(function(x){x[1]();}); timers=timers.filter(function(x){return x[0]>T;});}
function confirm(){ throw new Error('a pop-up was asked'); }
function toast(t){toasts.push(t);}
var pending=[];
function fetch(u,o){calls.push([u,JSON.parse(o.body)]); return {then:function(f){var p={then:function(g){pending.push(function(){g(f({json:function(){return {msg:'Ringing your phone'};}}));});return {catch:function(){}};}};return p;}};}
function btn(){var cl={};return {textContent:'Call',dataset:{},disabled:false,isConnected:true,classList:{add:function(c){cl[c]=1;},remove:function(c){delete cl[c];},has:function(c){return !!cl[c];}}};}
""" + m.group(0) + r"""
var out={};
try{
var b=btn(); T=1000; callBack('5555555555',b);
out.first=[calls.length, b.textContent, b.classList.has('sure')];
tick(300); callBack('5555555555',b); out.quick=calls.length;
tick(600); callBack('5555555555',b);
out.second=[calls.length, calls.length?calls[0][1].phone10:'', b.disabled, b.textContent];
pending.forEach(function(f){f();}); out.after=[b.disabled, b.textContent, b.classList.has('sure'), toasts.slice(-1)[0]||''];
var b2=btn(); callBack('5555555555',b2); tick(6100); out.reset=[b2.textContent, b2.classList.has('sure'), calls.length];
var b3=btn(); callBack('777777777777777',b3); out.abroad=[calls.length, b3.textContent, toasts.slice(-1)[0]||''];
}catch(e){ out.error=String(e); }
console.log(JSON.stringify(out));
"""
t = tempfile.mkdtemp(prefix="w1660_")
try:
    p = os.path.join(t, "w.js"); open(p, "w").write(js)
    r = subprocess.run([NODE, p], capture_output=True, text=True, timeout=60)
    o = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {"error": r.stderr[-200:]}
finally:
    shutil.rmtree(t, ignore_errors=True)
print("   ", o)
ok("N01 no pop-up is asked", "error" not in o, o.get("error"))
ok("N02 the first tap places no call; the button says 'Tap again to call' in yellow", o.get("first") == [0, "Tap again to call", True], o.get("first"))
ok("N03 a second tap within 0.7 s is not taken", o.get("quick") == 0, o.get("quick"))
ok("N04 the second tap places ONE call to the number; the button locks and says 'Calling…'", o.get("second") == [1, "5555555555", True, "Calling…"], o.get("second"))
ok("N05 after the answer: the server's words shown, the button back as it was", o.get("after") == [False, "Call", False, "Ringing your phone"], o.get("after"))
ok("N06 a first tap left alone for 6 s goes back, no call", o.get("reset") == ["Call", False, 1], o.get("reset"))
ok("N07 a number from abroad: told, no call, nothing armed", o.get("abroad", [0, ""])[0] == 1 and o["abroad"][1] == "Call" and "abroad" in o["abroad"][2], o.get("abroad"))
print("RESULT walk_s1660 %d/%d" % (sum(res), len(res)))
