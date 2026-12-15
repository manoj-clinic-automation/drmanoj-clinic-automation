#!/usr/bin/env python3
"""walk_s1385.py <dir holding shavez_home.py> [--out FILE] -- read from the page it serves. 'RESULT S1386 n/8'. CONTROL (S1385's file) -> 6/8."""
import importlib.util, os, re, sys
sys.dont_write_bytecode = True
RES = []
def ok(n, c, w=""):
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(w)[:160]))
try:
    s = importlib.util.spec_from_file_location("sv85", os.path.join(sys.argv[1], "shavez_home.py")); sv = importlib.util.module_from_spec(s); s.loader.exec_module(sv)
    h = sv.page_html("", "/portal", "/portal?tiles=1")
    if "--out" in sys.argv: open(sys.argv[sys.argv.index("--out") + 1], "w", encoding="utf-8").write(h)
    ok("H1 the page is whole; nothing left unfilled; no pop-up", h.rstrip().endswith("</html>") and "__" not in h.replace("__ckbar", "") and "confirm(" not in h)
    ok("H2 the same door, the staff's own console only", "/portal/console/staff/api/lists" in h and 'href="/portal/console"' not in h and "function cMiss" in h)
    ok("H3 the version moves: a home left open renews itself", sv.VERSION == "S1386" and "v==='S1386'" in h)
    ok("H4 every WhatsApp under one line, opened in place", "cFold(L,'wa'" in h and "Aaj ke WhatsApp" not in h)
    ok("H5 the older missed calls under one line", "cFold(L,'m0'" in h and "Pichhle din ke baaki" not in h)
    ok("H6 the phone's own sizes", re.search(r"@media \(max-width:640px\)\{\.calls\{padding:8px", h))
    ok("H7 the big WhatsApp card is gone", ".awc{" not in h and "'awc'" not in h and ".wr{" in h)
    ok("H8 the words 'nobody has answered' are not drawn; the wait stands in the line", "el('b','na'" not in h and ".na{" not in h and "a.appendChild(el('span','sub',l.sub))" in h)
except Exception as ex:                                  # noqa: BLE001
    ok("SETUP", False, repr(ex))
print("RESULT S1386 %d/8" % sum(RES))
