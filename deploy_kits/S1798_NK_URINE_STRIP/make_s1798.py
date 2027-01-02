#!/usr/bin/env python3
"""make_s1798.py <live lab_urine_later.py> <to> -- one anchored edit: the red urine strip's own text colour (S1408's .red made it white on pale pink)."""
import hashlib
import sys

b = open(sys.argv[1], "rb").read()
assert hashlib.md5(b).hexdigest()[:8] == "c57d80ce", "not at its pin"
t, a = b.decode("utf-8"), ".ul .cd.red{border-left-color:#d64545;background:#fdeeee}"
assert t.count(a) == 1
open(sys.argv[2], "wb").write(t.replace(a, a[:-1] + ";color:#101C19}").encode("utf-8"))
