#!/usr/bin/env python3
"""make_s1014.py -- builds kit S1014_RETURNS_DESK's TO files from the FROM bytes by exact, counted anchors.
    python3 -B make_s1014.py <FROM dir: order_flow.py darpan_kal.html> <TO dir> <src dir: purchase_return.py blocks/>
A missing or doubled anchor, or a FROM not at its pin, stops it (nothing written)."""
import hashlib, os, shutil, sys
FR, TO, SRC = sys.argv[1], sys.argv[2], sys.argv[3]
PIN = {"order_flow.py": "f81e9f11", "darpan_kal.html": "8a391458"}


def rd(p):
    return open(p, encoding="utf-8").read()


src = {}
for f, h in PIN.items():
    b = open(os.path.join(FR, f), "rb").read()
    if hashlib.md5(b).hexdigest()[:8] != h:
        sys.exit("make_s1014: FROM %s is not %s" % (f, h))
    src[f] = b.decode("utf-8")
s = src["order_flow.py"]
END = "# ---- S1005 end --------------------------------------------------------------------------------------------------------------------------\n"
if s.count(END) != 1 or not s.endswith(END):
    sys.exit("make_s1014: order_flow.py does not end with S1005's end line")
s = s + rd(os.path.join(SRC, "blocks", "order_flow_block.py")).lstrip("\n").join(["\n\n", ""])
h = src["darpan_kal.html"]
if h.count("</body>") != 1:
    sys.exit("make_s1014: darpan_kal.html </body> found %d times" % h.count("</body>"))
h = h.replace("</body>", rd(os.path.join(SRC, "blocks", "darpan_js.txt")) + "</body>", 1)
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, "order_flow.py"), "w", encoding="utf-8").write(s)
open(os.path.join(TO, "darpan_kal.html"), "w", encoding="utf-8").write(h)
shutil.copy2(os.path.join(SRC, "purchase_return.py"), os.path.join(TO, "purchase_return.py"))
for f in ("order_flow.py", "darpan_kal.html", "purchase_return.py"):
    print(hashlib.md5(open(os.path.join(TO, f), "rb").read()).hexdigest(), "finance/" + f)
