#!/usr/bin/env python3
"""after_s1555.py -- read only: the card's lines as the server knows them now; the backup's list names the new store. Prints counts and states, no name."""
import importlib.util, os, sys
P, F = os.environ.get("PD", "/root/portal"), os.environ.get("FD", "/root/finance")
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
K = load("s1555_k", P + "/phone_copy.py")
L = K.card(K.RECEPTION)["lines"]
assert len(L) >= 10 and all(l["s"] in ("y", "n", "old") for l in L)
sys.path.insert(0, F)
W = load("s1555_w", F + "/pc_kits.py")
cp = W._s1551_card(K.RECEPTION)
assert cp and W._s1551_html(K.RECEPTION, cp).startswith("<details class=chk") and len(W._s1551_card("foldphone")["lines"]) == 8
import json
assert "exportFormat" in json.load(open(K.SHELL % K.FOLD, encoding="utf-8")) and K.bank_key(), "the Fold"
assert "exportFormat" in json.load(open(K.SHELL % K.RECEPTION, encoding="utf-8"))
c = K.con()
for q in c.execute("SELECT v FROM kv WHERE k='report'").fetchall():
    d = json.loads(q["v"])
    assert not (set(d.get("apps") or []) | set(d.get("media") or [])) - K.APPS, "an app list is still there"
c.close()
print("AFTER ok: %d lines, %d confirmed already: %s" % (len(L), sum(l["s"] == "y" for l in L), "".join({"y": "+", "n": "?", "old": "!"}[l["s"]] for l in L)))
