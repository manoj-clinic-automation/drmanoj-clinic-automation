#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# walk_s1063.py · kit S1063_NAV_FRESH (K3: the Hub whole even to a browser that cached it): the bar on a test Flask app with the kit's own order_flow.
#   python3 walk_s1063.py FINANCE_DIR [--control]  -> "S1063 walk N/N" | "CONTROL: k of k went red as they must"
import importlib, os, re, subprocess, sys, tempfile

D = sys.argv[1]
CONTROL = "--control" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [D] + [p for p in sys.path if p not in (D, HERE, "")]
res, must_red = [], {"W07"}


def ok(code, cond, what):
    res.append((code, bool(cond)))
    print(("ok   " if cond else "RED  ") + code + " " + what)


F = importlib.import_module("order_flow")
from flask import Flask, jsonify, redirect                       # noqa: E402

ok("W01", hasattr(F, "s1060_mount") and getattr(F, "_init_before_s1060", None) is not None and F.init.__code__.co_filename.endswith("order_flow.py"),
   "order_flow carries the bar and its init wraps the one before (S1014)")
app = Flask("w1060")
PAGES = ["/finance/purchase/page/hub", "/finance/purchase/page/check", "/finance/purchase/page/scans", "/finance/porders/flow",
         "/finance/stockcheck/", "/finance/purchase/page/pay", "/finance/approvals", "/finance/purchase/page/pay/2026-12"]
for i, pth in enumerate(PAGES + ["/finance/porders", "/finance/purchase/page/pay/2026-12/letter", "/finance/somewhere"]):
    app.add_url_rule(pth, "p%d" % i, (lambda p=pth: '<!doctype html><html><head><title>t</title></head><body class="x"><h1>%s</h1></body></html>' % p),
                     methods=["GET", "POST"])
app.add_url_rule("/finance/purchase/page/hub/json", "j", lambda: jsonify(ok=True))
_HUBF = os.path.join(tempfile.mkdtemp(), "finance_approvals.html")
open(_HUBF, "w").write('<!doctype html><html><head><title>t</title></head><body class="x"><h1>/finance/approvals</h1></body></html>')
from flask import send_file                                       # noqa: E402
app.view_functions["p6"] = lambda: send_file(_HUBF)               # the Hub is a file answer on the live app (finance_app.page_approvals)
app.add_url_rule("/finance/raw_hub_file", "rawhub", lambda: send_file(_HUBF))   # the same file, no bar: the tag a pre-S1061 browser holds
app.add_url_rule("/finance/purchase/page/redir", "r", lambda: redirect("/finance/porders/flow"))
try:
    F.s1060_mount(app)
    F.s1060_mount(app)
    mounted = True
except Exception as e:                                            # noqa: BLE001
    print("mount: %r" % (e,))
    mounted = False
c = app.test_client()


def get(p, **kw):
    r = c.get(p, **kw) if not kw.get("post") else c.post(p)
    return r.status_code, r.get_data(as_text=True)


good, why = mounted, []
names = ["Purchase hub", "Purchase check", "Purchase bills", "Purchase orders", "Stock check", "Vendor payments", "Sanjeevni Hub", "Vendor payments"]
for p, n in zip(PAGES, names):
    st, h = get(p)
    on = re.findall(r'<a href="[^"]+" data-p="[^"]+" class="on">([^<]+)</a>', h)
    if not (st == 200 and h.count('id="s1060nav"') == 1 and h.index('id="s1060nav"') > h.index('<body class="x">') and on == [n]
            and len(re.findall(r'data-p="', h)) == 7 and "target=" not in h.split('id="s1060nav"')[1].split("</nav>")[0]):
        good = False
        why.append(p)
ok("W02", good, "the Hub's file answer too; the bar once, at the top of the body, on all seven pages (+ a month's payments sheet), the page marked, same tab%s" % (": " + ", ".join(why) if why else ""))
none = [("/finance/porders/flow?rec=1", {}), ("/finance/porders", {}), ("/finance/purchase/page/pay/2026-12/letter", {}), ("/finance/somewhere", {}),
        ("/finance/purchase/page/hub/json", {}), ("/finance/purchase/page/check", {"post": True})]
leak = [p for p, kw in none if 's1060nav' in get(p, **kw)[1]]
st, h = get("/finance/purchase/page/redir")
ok("W03", mounted and not leak and st == 302 and "s1060nav" not in h, "no bar on reception's preview, reception's page, other pages, JSON, a POST or a redirect%s" % (": " + ", ".join(leak) if leak else ""))
if mounted:
    hooks = [f for f in app.after_request_funcs.get(None, []) if f.__name__ == "_s1060_after"]
    twice = F.s1060_insert(F.s1060_insert("<body>x", "/finance/approvals"), "/finance/approvals")
    ok("W04", len(hooks) == 1 and twice.count('id="s1060nav"') == 1,
       "mounted once; a page already carrying the bar never gets a second")
    keep = F.s1060_insert
    F.s1060_insert = lambda h, p: (_ for _ in ()).throw(RuntimeError("walk: a fault"))
    st, h = get("/finance/purchase/page/check")
    F.s1060_insert = keep
    ok("W05", st == 200 and "s1060nav" not in h and "<h1>/finance/purchase/page/check</h1>" in h, "a fault in the bar: the page exactly as it was")
    js = re.search(r"<script>(.*?)</script>", F.s1060_bar("/finance/approvals"), re.S).group(1)
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as t:
        t.write(js)
    try:
        r = subprocess.run(["node", "--check", t.name], capture_output=True, text=True, timeout=30)
        ok("W06", r.returncode == 0, "the back link's script parses (node)%s" % ("" if r.returncode == 0 else ": " + r.stderr[:120]))
    except FileNotFoundError:
        print("NOTE W06 skipped: no node here")
    finally:
        os.remove(t.name)
else:
    ok("W04", False, "not mounted")
    ok("W05", False, "not mounted")
# W07 -- a browser holding the old file's tag still gets the whole Hub with the bar (no 304)
try:
    r0 = c.get("/finance/raw_hub_file")
    tag = r0.headers.get("ETag")
    from email.utils import formatdate                            # noqa: E402
    r1 = c.get("/finance/approvals", headers={"If-None-Match": tag, "If-Modified-Since": formatdate(usegmt=True)})
    ok("W07", bool(tag) and r1.status_code == 200 and 'id="s1060nav"' in r1.get_data(as_text=True),
       "a browser asking 'changed since?' with the old tag gets the whole Hub with the bar (status %d)" % r1.status_code)
except Exception as e:                                            # noqa: BLE001
    ok("W07", False, "the cached-Hub case: %r" % (e,))
n, g = len(res), sum(1 for _c, v in res if v)
if CONTROL:
    reds = [c for c, v in res if not v and c in must_red]
    print("CONTROL: %d of %d went red as they must" % (len(reds), len(must_red)) if len(reds) == len(must_red) else "CONTROL: only %s of %s went red" % (reds, sorted(must_red)))
else:
    print("S1063 walk %d/%d" % (g, n))
