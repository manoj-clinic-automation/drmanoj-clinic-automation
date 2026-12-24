#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""codes_look.py <live lab.db> <dir with lab_codes.py> -- S1587: lab_codes.build() on a COPY of the live lab.db (read-only open, sqlite backup), counts printed,
the copy removed. Exit 1 when the build fails or finds too few codes. Labmate's code names only: no patient field is read or printed."""
import os
import shutil
import sqlite3
import sys
import tempfile

src, kdir = sys.argv[1], sys.argv[2]
tmp = tempfile.mkdtemp(prefix="s1587_look_")
try:
    dst = os.path.join(tmp, "lab.db")
    a = sqlite3.connect("file:%s?mode=ro" % src, uri=True, timeout=60)
    b = sqlite3.connect(dst)
    a.backup(b)
    a.close()
    b.close()
    sys.path.insert(0, kdir)
    import lab_codes as C                                                  # noqa: E402
    r = C.build(db=dst)
    c = sqlite3.connect(dst)
    k = dict(c.execute("SELECT kind, COUNT(*) FROM lm_code GROUP BY kind"))
    c.close()
    ok = r.get("ok") and r["codes"] >= 300 and k.get("package", 0) >= 20 and r["upto"]
    print("LOOK %s: copy as of %s . codes %s (tests %s, packages %s) . bills to %s . used in the year %s . same test twice %s (codes to delete %s)" % (
        "green" if ok else "RED", r.get("asof"), r.get("codes"), k.get("test"), k.get("package"), r.get("upto"), r.get("used"), r.get("dups"), r.get("deletes")))
    sys.exit(0 if ok else 1)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
