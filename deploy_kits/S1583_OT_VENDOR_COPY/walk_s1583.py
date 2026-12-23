#!/usr/bin/env python3
"""walk_s1583.py <new ot_library.py> <live ot_library.py> -- S1583_OT_VENDOR_COPY (the parent, S765, 24-Dec-2026). The new file is the live one
(S1582's) with only its opening note and its page (PAGE) changed: every function, table, door and the change of S1582 the same; the page gains
the vendor strip on an operation's list (pick a set, Copy, Send on WhatsApp), the same two on a vendor set, and the DTH Hindi for a new discharge
line, unticked, never over a line already written; no confirm(), prompt() or alert(). The browser walk (22 checks at 1366 and 390 px) ran in the
build. The control: the live file goes RED. Prints 'RESULT S1583 n/m'."""
import ast, re, sys
new, live = (open(p, encoding="utf-8").read() for p in sys.argv[1:3])
res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  " + str(w)[:200]))
def parts(src):
    m = ast.parse(src); doc = ast.get_docstring(m, clean=False); page = None; rest = []
    for nd in m.body[1:]:
        if isinstance(nd, ast.Assign) and any(getattr(t, "id", "") == "PAGE" for t in nd.targets):
            page = nd.value.value
        else:
            rest.append(ast.dump(nd))
    return doc, page, rest
dn, pn, rn = parts(new); dl, pl, rl = parts(live)
NOTE = re.compile(r"S1583_OT_VENDOR_COPY .*?unticked\.\n", re.S)
ok("V01 every function, table and door the same as the live file", rn == rl)
ok("V02 the opening note: the live note with the S1583 paragraph added, nothing else", NOTE.search(dn or "") is not None and NOTE.sub("", dn, 1) == dl)
ok("V03 an operation's list shows the vendor sets: pick one, Copy, Send on WhatsApp", pn is not None and all(s in pn for s in ("function vendorStrip", 'id="vs_pick"', "data-vcopy", "data-vwa", 'd.kind!=="op"')))
ok("V04 WhatsApp opens wa.me with the text; Copy uses the clipboard with a fallback", pn is not None and "https://wa.me/?text=" in pn and "navigator.clipboard.writeText" in pn and 'execCommand("copy")' in pn)
ok("V05 a new discharge line takes DTH (1) / (2)'s Hindi for the same medicine, unticked, never over a written line", pn is not None and
   "function dthHindi" in pn and '["dis_dth1","dis_dth2"]' in pn and "l0.hindi_ok=false" in pn and '!String(l0.hindi||"").trim()' in pn)
ok("V06 the page posts to no new address", pn is not None and set(re.findall(r'fetch\("([^"]+)"', pn)) == set(re.findall(r'fetch\("([^"]+)"', pl)))
ok("V07 no confirm(), prompt() or alert() in the page", pn is not None and not re.search(r"\b(confirm|prompt|alert)\(", pn))
print("RESULT S1583 %d/%d" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
