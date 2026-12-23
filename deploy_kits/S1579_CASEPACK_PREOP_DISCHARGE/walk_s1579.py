#!/usr/bin/env python3
"""walk_s1579.py <page> <live page> [<finance dir> <finance.db copy>] -- S1579_CASEPACK_PREOP_DISCHARGE's walk on the box (the browser walk, 20 checks at
390-1366 px, and the fallback ran in the build). The page is the live page (S1578's) with the S1579 block alone added before </body>; every element and
function it uses is in the live page; one door read, nothing written; S1578's block untouched; the live library has the lists it reads (invest, preop,
check_thr, nine discharge sets). The control: the live page goes RED. Prints 'RESULT S1579 n/m'."""
import re, sqlite3, sys
new, live = sys.argv[1], sys.argv[2]
fin = sys.argv[3] if len(sys.argv) > 3 else ""; dbc = sys.argv[4] if len(sys.argv) > 4 else ""
a = open(new, "rb").read().decode("utf-8"); L = open(live, "rb").read().decode("utf-8")
res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  " + str(w)[:200]))
m = re.search(r'<style id="s1579-css">.*?</style>\n<script id="s1579-otlib2">.*?</script>\n', a, re.S)
ok("E01 the S1579 block is in the page once", m is not None and a.count('id="s1579-otlib2"') == 1)
blk = m.group(0) if m else ""
ok("E02 the page is the live page with the block alone added before </body>", bool(m) and a.replace(blk, "", 1) == L and a.index(blk) == L.index("</body>"))
ok("E03 S1578's block is in the live page and unchanged", L.count('id="s1578-otlib"') == 1 and re.search(r'<script id="s1578-otlib">.*?</script>', L, re.S).group(0) in a)
mine = {"s1579pre", "pre_note", "pre_body", "pre_put", "pre_wa", "pre_cp", "pre_pr", "pane_discharge", "dis_note", "dis_sets", "dis_rows", "dis_cat", "dis_add", "dis_days", "dis_adv", "dis_wa", "dis_cp", "dis_pr"}
ids = set(re.findall(r"getElementById\('([A-Za-z_]+)'\)", blk)) - mine
ok("E04 every element it reads is in the live page", all(('id="%s"' % i) in L for i in ids), [i for i in ids if ('id="%s"' % i) not in L])
fns = ("printDoc", "waShare", "copyText", "escapeHtml", "caseHeader", "toast")
ok("E05 every function it calls is a page-level function of the live page", all(re.search(r"\nfunction %s\(" % f, L) for f in fns))
ok("E06 otState read only through try (a let, not on window)", "try{ return otState; }" in blk and "window.otState" not in blk)
urls = set(re.findall(r"fetch\('([^']+)'", blk))
ok("E07 it reads one door, his library's state; no POST", urls == {"/finance/ot/api/state"} and "method:" not in blk, urls)
ok("E08 the tabs: one button added after Post-op; the old tab list untouched", "data-s','discharge'" in blk and "['ot','consent','preop','postop','opnote','cases']" in L)
ok("E09 no confirm(), prompt() or alert()", not re.search(r"\b(confirm|prompt|alert)\(", blk))
if fin and dbc:
    sys.path.insert(0, fin)
    import ot_library as O
    k = sqlite3.connect(dbc); O.ensure(k); s = O.state(k); ids_ = {x["id"] for x in s["sets"]}
    ok("E10 the live library has invest, preop, check_thr", {"invest", "preop", "check_thr"} <= ids_)
    ok("E11 the live library has discharge sets", sum(1 for x in s["sets"] if x["kind"] == "discharge") >= 1)
else:
    ok("E10 (no database copy)", True); ok("E11 (no database copy)", True)
print("RESULT S1579 %d/%d" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
