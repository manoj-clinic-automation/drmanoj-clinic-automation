#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""copied_s1734.py -- every function between scanner_full.js's @copied marks is scanner_widget.js's own text, byte for byte, whole, once.
   copied_s1734.py --widget scanner_widget.js --full scanner_full.js"""
import re, sys
opt = lambda k: sys.argv[sys.argv.index(k) + 1]                        # noqa: E731
W, F = open(opt("--widget"), encoding="utf-8").read(), open(opt("--full"), encoding="utf-8").read()
MUST = ("arOK autoDetect cvFindQuad quadFromContours quadFromPaper quadOK paperQuadOK edgesSharp brightInside otsuRange orderQuad cvWarp cvUpright fullCanvas sharpS618 blurRefuseS618 "
        "autoAdd enhanceGray warp pagesToBlob enqueue enqueueFile DELAYS sendOnce attempt pump watch retryItem renderStamps adjustOpen adjustDone cvLoad token").split()
bad, seen = [], []
for m in re.finditer(r"/\*@copied (\w+)\*/ (.*?) /\*@end\*/", F, re.S):
    n, t = m.groups(); seen.append(n)
    if n == "DELAYS":
        good = W.count("\n  " + t + "\n") == 1
    else:                                                              # the whole function: its own line's start, and nothing of it left behind
        i = W.find("\n  " + t); after = W[i + 3 + len(t):] if i >= 0 else ""
        good = W.count("\n  " + t) == 1 and t.startswith("function %s(" % n) and t.endswith("}") and re.match(r"[ \t]*(//[^\n]*)?\n", after) is not None
    if not good: bad.append(n)
R = [(len(seen) >= 55 and len(seen) == len(set(seen)), "%d functions carry the mark, none twice" % len(seen)), (not bad, "each is scanner_widget.js's own text, byte for byte" + ((" -- NOT: %s" % bad) if bad else "")),
     (not [n for n in MUST if n not in seen], "the finder, the straightening, the blur stop, the queue, the stamps and the PDF are all among them"),
     (not [n for n in seen if n != "DELAYS" and len(re.findall(r"function %s\(" % n, F)) != 1], "none is written a second time in the new file")]
for ok, n in R: print(("PASS " if ok else "FAIL ") + n)
nf = sum(1 for r in R if not r[0]); print("FAILS %d of %d" % (nf, len(R))); print("RESULT " + ("GREEN" if not nf else "RED"))
