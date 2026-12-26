#!/usr/bin/env python3
"""walk_s1675.py -- S1675_STAFF_HOME_LINKS. walk_s1675.py <dir with the staff_home.py + shavez_home.py to test> <the finance dir (home_foot)>
Renders each lab home as the page gives it and reads the links in its markup (scripts left out, as the login walk reads them):
Sukhveer carries no /finance/lab/c, no /finance/lab/dth; Sandeep and Surendra no /finance/lab/c but their DTH card; Ranjit his
Centres / DTH row. Every other byte of each page as before (the only difference is the removed rows). Shavez's page starts its NK
balance link at /finance/lab/r/balance. Run on the live files: red. Writes nothing. Last line: RESULT S1675 n/m."""
import importlib.util, os, re, sys
NEW, FIN = (os.path.abspath(x) for x in sys.argv[1:3])
sys.path.insert(0, FIN); sys.dont_write_bytecode = True
res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
def load(path, name):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def links(body):
    b = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", body)
    return set(m.group(1).split("?")[0] for m in re.finditer(r"""href\s*=\s*["']([^"'<>\s]+)["']""", b))
try:
    SH = load(os.path.join(NEW, "staff_home.py"), "s1675_sh")
    REF = load(os.path.join(FIN, "staff_home.py"), "s1675_ref")
except Exception as ex:
    ok("the two staff_home.py import", False, ex); print("RESULT S1675 %d/%d" % (sum(res), len(res))); sys.exit(1)
P = {k: SH.page(k) for k in ("sukhveer", "ranjit", "sandeep", "surendra")}
L = {k: links(v) for k, v in P.items()}
ok("H01 Sukhveer's page carries no Centres and no DTH link", not ({"/finance/lab/c", "/finance/lab/dth"} & L["sukhveer"]), L["sukhveer"])
ok("H02 ... and still his own pages (pending, report, attendance)", {"/finance/lab/pending", "/register/me"} <= L["sukhveer"], L["sukhveer"])
ok("H03 Sandeep: no Centres link; his DTH card's links stand", "/finance/lab/c" not in L["sandeep"] and "/finance/lab/dth" in L["sandeep"], L["sandeep"])
ok("H04 Surendra the same", "/finance/lab/c" not in L["surendra"] and "/finance/lab/dth" in L["surendra"], L["surendra"])
ok("H05 Ranjit keeps his Centres / DTH row", {"/finance/lab/c", "/finance/lab/dth"} <= L["ranjit"] and 'id=places hidden' in P["ranjit"], L["ranjit"])
ok("H06 the DTH card goes only to the DTH lab's two", all(('id=dthc' in P[k]) == (k in ("sandeep", "surendra")) for k in P))
def strip(p):
    p = re.sub(r'<div class=places id=places hidden>.*?</div>\n', "", p, count=1, flags=re.S)
    a, b = p.find('<div class="card lab" id=dthc hidden>'), p.find('<div class="card lab" id=nkc>')
    return p[:a] + p[b:] if 0 <= a < b else p
same = all(strip(SH.page(k)) == strip(REF.page(k)) for k in P)
ok("H07 every other byte of the four pages as before", same)
ok("H08 the script still finds what it switches (places for Ranjit, dthc for the DTH two)",
   all(("$('places')" in P[k]) for k in P) and 'id=places' in P["ranjit"] and all('id=dthc' in P[k] for k in ("sandeep", "surendra")))
ok("H09 a preview by the owner is the same page", strip(SH.page("sukhveer", True)) == strip(REF.page("sukhveer", True)) and "/finance/lab/c" not in links(SH.page("sukhveer", True)))
src = open(os.path.join(NEW, "shavez_home.py"), encoding="utf-8").read()
ok("H10 Shavez's NK balance link starts at his own tab, and falls back to it", 'id=nkb href="/finance/lab/r/balance"' in src and "sh(d.url_staff||d.url,'/finance/lab/r/balance')" in src)
ok("H11 ... no code path left to the owner's balances page", not re.search(r"""(href=|,)['"]/finance/lab/balances['"]""", src))
print("RESULT S1675 %d/%d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
