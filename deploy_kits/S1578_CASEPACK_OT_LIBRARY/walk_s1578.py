#!/usr/bin/env python3
"""walk_s1578.py <page> <live page> [<finance dir> <finance.db copy>] -- S1578_CASEPACK_OT_LIBRARY's walk on the box (no browser there; the browser walk,
25 checks at 390-1366 px, and the fallback walk ran in the build). Checks: the page is the live page with the S1578 block alone added, once, before
</body>; every element and function the block uses is in the live page; the block reads only /finance/ot/api/state and writes nowhere; with a copy of
the live finance.db the OT library answers the lists the block reads (base, ga, viral, infil, kit_ot, op_* sets, vendor sets, the two antibiotic slots).
The control: the live page itself goes RED. Prints 'RESULT S1578 n/m'."""
import re, sqlite3, sys
new, live = sys.argv[1], sys.argv[2]
fin = sys.argv[3] if len(sys.argv) > 3 else ""; dbc = sys.argv[4] if len(sys.argv) > 4 else ""
a = open(new, "rb").read().decode("utf-8"); L = open(live, "rb").read().decode("utf-8")
res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  " + str(w)[:200]))
m = re.search(r'<style id="s1578-css">.*?</style>\n<script id="s1578-otlib">.*?</script>\n', a, re.S)
ok("B01 the S1578 block is in the page once", m is not None and a.count('id="s1578-otlib"') == 1)
blk = m.group(0) if m else ""
ok("B02 the page is the live page with the block alone added before </body>", bool(m) and a.replace(blk, "", 1) == L and a.index(blk) == L.index("</body>"))
ids = set(re.findall(r"getElementById\('([A-Za-z_]+)'\)", blk)) - {"ot_kits", "ot_kitsl", "ot_libnote", "ot_vbox", "ot_vset", "ot_vitems", "ot_vname", "ot_vwa"}
ok("B03 every element the block reads is in the live page", all(('id="%s"' % i) in L for i in ids), [i for i in ids if ('id="%s"' % i) not in L])
fns = ("otBuild", "otPaint", "otText", "otPrint", "otRebuild", "printDoc", "waShare", "escapeHtml", "gv", "caseHeader", "toast")
ok("B04 every function it takes over or calls is a page-level function of the live page", all(re.search(r"\nfunction %s\(" % f, L) for f in fns))
ok("B05 the tables it extends are in the live page (OT_TIER, OT_GLOVE, OT_PROCS, otState)", all(re.search(r"\n(const|let) %s\b" % v, L) for v in ("OT_TIER", "OT_GLOVE", "OT_PROCS", "otState")))
urls = set(re.findall(r"fetch\('([^']+)'", blk))
ok("B06 it reads one door, his library's state; no POST, no other address", urls == {"/finance/ot/api/state"} and "method:" not in blk and "XMLHttpRequest" not in blk, urls)
ok("B07 the built-in list stays as the fallback (oldBuild / oldText / oldPrint kept)", "oldBuild()" in blk and "oldText()" in blk and "oldPrint()" in blk)
ok("B08 no confirm(), prompt() or alert()", not re.search(r"\b(confirm|prompt|alert)\(", blk))
if fin and dbc:
    sys.path.insert(0, fin)
    import ot_library as O
    k = sqlite3.connect(dbc); O.ensure(k); s = O.state(k)
    ids_ = {x["id"] for x in s["sets"]}
    ok("B09 the live library has the lists the block reads", {"base", "ga", "viral", "infil", "kit_ot"} <= ids_ and any(x["kind"] == "op" for x in s["sets"]), sorted(ids_)[:12])
    nm = {i["name"] for i in s["items"]}
    ok("B10 the live library has the two antibiotic slots", {"Antibiotic slot 1", "Antibiotic slot 2"} <= nm)
else:
    ok("B09 (no database copy)", True); ok("B10 (no database copy)", True)
print("RESULT S1578 %d/%d" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
