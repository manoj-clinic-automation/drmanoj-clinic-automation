"""walk_s1378.py <dir with owner_console.html staff_home.py portal.py> -- S1378 read from the files themselves (no browser; the pages are
driven in walk_s1378_js.js, offline). Today's files (the control) must give 3/10."""
import ast, importlib.util, os, re, sys
D = sys.argv[1]; R = []
def t(n, ok, what):
    R.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + " " + what)
rd = lambda n: open(os.path.join(D, n), encoding="utf-8").read()
c, p = rd("owner_console.html"), rd("portal.py")
DOORS = ("/scanapp/stationery/api/console", "/scanapp/procroom/api/console", "/finance/slips/film/order/api/console")
t("C1", all(c.count("u:'%s'" % d) == 1 for d in DOORS), "the console reads the Scan App's three doors, once each")
t("C2", len(re.findall(r"loadScan\(\);", c)) == 4, "read at opening, on refresh, on coming back and every 2 minutes")
t("C3", c.count("S.sections") == 1 and "not read just now." in c, "the server's reading is drawn through view(); a silent door is said")
t("C4", "confirm(" not in c and "prompt(" not in c and c.count("<script>") == 1 and c.rstrip().endswith("</html>"), "no confirm()/prompt(); the page is whole")
spec = importlib.util.spec_from_file_location("sh1378", os.path.join(D, "staff_home.py"))
try:
    sh = importlib.util.module_from_spec(spec); spec.loader.exec_module(sh); pg = {u: sh.page(u).get_data(as_text=True) for u in ("sukhveer", "ranjit")}
except Exception as e:  # noqa: BLE001
    print("   " + repr(e)[:200]); sh, pg = None, {"sukhveer": "", "ranjit": ""}
t("H1", sh is not None and sh.VERSION == "S1378", "the home's version moves, so a page left open renews itself")
t("H2", all("print baaki" in x and "OK baaki" in x and "c.to_ok" in x for x in pg.values()), "both homes: 'N print baaki . M OK baaki' from NK's count")
t("H3", all(re.search(r"\[hidden\]\{display:none!important\}", x) and not re.search(r"__[A-Z_]{3,}__", x) and x.rstrip().endswith("</html>") for x in pg.values()), "both homes whole, no placeholder left")
s = [n.value for n in ast.walk(ast.parse(p)) if isinstance(n, ast.Constant) and isinstance(n.value, str) and "getElementById('todayTile')" in n.value]
m = s[0][s[0].index("getElementById('todayTile')"):][:4500] if len(s) == 1 else ""
t("P1", all(m.count(d) == 1 for d in DOORS), "the Today tile asks the same three doors")
t("P2", "(last.needs_n||0)+flags" in m and m.count("scan();}") == 1, "its number is the console's count plus the flags, asked once")
t("P3", len(s) == 1 and "/finance/console/api/tile" in m, "the tile still asks its own door first")
print("RESULT S1378 %d/%d" % (sum(R), len(R)))
