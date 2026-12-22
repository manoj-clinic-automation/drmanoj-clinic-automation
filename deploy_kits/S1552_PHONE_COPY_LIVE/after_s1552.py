#!/usr/bin/env python3
"""after_s1552.py -- read only: the card's lines as the server knows them now; the backup's list names the new store. Prints counts and states, no name."""
import importlib.util, os, sys
P, F = os.environ.get("PD", "/root/portal"), os.environ.get("FD", "/root/finance")
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
K = load("s1552_k", P + "/phone_copy.py")
L = K.card(K.RECEPTION)["lines"]
assert len(L) >= 11 and all(l["s"] in ("y", "n", "old") for l in L)
sys.path.insert(0, F)
W = load("s1552_w", F + "/pc_kits.py")
cp = W._s1551_card(K.RECEPTION)
assert cp and W._s1551_html(K.RECEPTION, cp).startswith("<details class=chk") and W._s1551_card("foldphone") is None
import json
assert "exportFormat" in json.load(open(K.SHELL % K.RECEPTION, encoding="utf-8"))
print("AFTER ok: %d lines, %d confirmed already: %s" % (len(L), sum(l["s"] == "y" for l in L), "".join({"y": "+", "n": "?", "old": "!"}[l["s"]] for l in L)))
