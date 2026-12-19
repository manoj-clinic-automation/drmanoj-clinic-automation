#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""same_look.py <old lab_*.py> <new> <live finance folder> <live lab folder> <scratch> -- S1478, S1480. On a COPY of the live lab.db, the old files and the new: what this kit must NOT change --
every test's rate, cost, report time and name, every package's tests, price and MRP, the Estimate, the packages' changes asked of Labmate and every rate asked for. What may go: Labmate's
second entries of a test (TL.TWINS) as rows of their own. Codes and counts only, never a patient. The live databases are only read."""
import json
import os
import sqlite3
import subprocess
import sys
import time

if len(sys.argv) == 6:
    OLD, NEW, FIN, LAB, TMP = (os.path.abspath(x) for x in sys.argv[1:6])
    os.makedirs(os.path.join(TMP, "dth"), exist_ok=True)
    for n in ("lab.db", "dth/lab.db"):
        if os.path.isfile(os.path.join(LAB, n)):
            a, b = sqlite3.connect("file:%s?mode=ro" % os.path.join(LAB, n), uri=True, timeout=30), sqlite3.connect(os.path.join(TMP, n))
            a.backup(b)
            a.close()
            b.close()
    out = []
    for d in (OLD, NEW):
        env = dict(os.environ, LAB_DISC_SINCE="off", LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"), LAB_DTH_DB=os.path.join(TMP, "dth", "lab.db"), LAB_PUSH_STUB=os.path.join(TMP, "x"), FIN_DB=os.environ.get("FIN_DB", os.path.join(FIN, "finance.db")),
                   LAB_MASTERS_SRC=os.environ.get("LAB_MASTERS_SRC", os.path.join(LAB, "masters", "masters_sources.json")))
        r = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), d, FIN], env=env, capture_output=True, text=True, timeout=300)
        try:
            out.append(json.loads(r.stdout.strip().splitlines()[-1]))
        except Exception:                                                  # noqa: BLE001
            print("SAME not read (%s)" % (r.stderr.strip().splitlines() or ["no answer"])[-1][:200])
            sys.exit(1)
    o, n = out
    tw, bad = set(n["twins"]), []
    bad += ["test %s: %s -> %s" % (k, o["tests"].get(k), n["tests"].get(k)) for k in sorted(set(o["tests"]) | set(n["tests"])) if o["tests"].get(k) != n["tests"].get(k) and not (k[3:] in tw and k not in n["tests"])]
    bad += ["Labmate's other tests: %s" % k for k in sorted(set(o["old"]) ^ set(n["old"])) if k[3:] not in tw]
    bad += ["package %s" % k for k in sorted(set(o["packs"]) | set(n["packs"])) if o["packs"].get(k) != n["packs"].get(k)]
    bad += ["Estimate %s" % k for k in sorted(set(o["est"]) | set(n["est"])) if o["est"].get(k) != n["est"].get(k) and not (k in tw and k not in n["est"])]
    bad += ["asked of Labmate, package %s" % k for k in sorted(set(o["lm_packs"]) | set(n["lm_packs"])) if o["lm_packs"].get(k) != n["lm_packs"].get(k)]
    bad += ["asked of Labmate, rate %s" % k for k in sorted(set(o["lm_rates"]) | set(n["lm_rates"])) if o["lm_rates"].get(k) != n["lm_rates"].get(k) and not (k in tw and k not in o["lm_rates"])]
    bad += ["the Estimate's line %s" % k for k in sorted(set(o["model"]) | set(n["model"])) if o["model"].get(k) != n["model"].get(k)]
    bad += [] if n["again"] == n["model"] else ["the Estimate opened again is another"]
    bad += ["the money: %s -> %s" % (o["money"], n["money"])] if o["money"] != n["money"] else []
    if bad:
        print("SAME not: %d differ: %s" % (len(bad), "; ".join(bad[:6])))
        sys.exit(1)
    print("SAME ok; the Estimate %d lines the same, %d ms then %d ms (before %d ms each time); balances and today's money the same (%d patients due); %d tests, %d packages, %d lines of the Estimate and all %d packages and %d rates asked of Labmate as before; second entries no longer rows of their own %d; rates added to the list %s; report times to type %d; DTH printed today %s; the list read in %d ms, before %d" % (
        len(n["model"]), n["ems"][0], n["ems"][1], o["ems"][1], n["money"][1], len(n["tests"]), len(n["packs"]), len(n["est"]), len(n["lm_packs"]), len(o["lm_rates"]), len(o["old"]) + len(o["tests"]) - len(n["old"]) - len(n["tests"]), ", ".join(sorted(set(n["lm_rates"]) - set(o["lm_rates"]))) or "none",
        n["ask"], n["dth"], n["ms"], o["ms"]))
    sys.exit(0)
NEW, FIN = sys.argv[1:3]
sys.path.insert(0, FIN)
sys.path.insert(0, NEW)
f = sqlite3.connect("file:%s?mode=ro" % os.environ["FIN_DB"], uri=True, timeout=10, check_same_thread=False)
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402

lab_door.init(Flask("same"), lambda: f)
import lab_journey as J                                                   # noqa: E402
import lab_labmate as LB                                                  # noqa: E402
import lab_master as LM                                                   # noqa: E402
import lab_masters_page as P                                              # noqa: E402
import lab_test_list as TL                                                # noqa: E402

c = P.con_ro()
LM.master(c)
t0 = time.time()
M = LM.master(c)
ms = round((time.time() - t0) * 1000)
d = LB.read(c)
res = {"twins": [k for v in getattr(TL, "TWINS", {}).values() for k in v], "ms": ms, "ask": sum(1 for t in M["tests"] if not t["ok"] and not t["old"]),
       "tests": dict((t["id"], [t["name"], t["rate"], t["h"], t["on"], t["pan"], t["w"], t["cost"]["now"], t["cost"]["em"]]) for t in M["tests"] if not t["old"]), "old": [t["id"] for t in M["tests"] if t["old"]],
       "packs": dict((p["kind"] + ":" + p["key"], [p["tests"], p["price"], p["mrp"], LM.total(p["tests"], M["by"])[0]]) for p in M["packs"]), "est": dict((e["code"], [e["name"], e["rate"]]) for e in LM.estimate_rates(c)),
       "lm_packs": dict((p["code"], [p["new"], sorted(k for k, _n in p["out"]), sorted(k for k, _n in p["in"])]) for p in d["packs"]), "lm_rates": dict((r[0], [r[2], r[3]]) for r in d["rates"])}
try:
    import lab_ps
    res["dth"] = lab_ps.day(J.today())
except ImportError:
    res["dth"] = None
import lab_journey_web as W                                               # noqa: E402 -- S1480
one = lambda: dict((x["c"], json.dumps(x, sort_keys=True)) for x in W.est_model(c)[0])      # noqa: E731
ems = []
for k_ in ("model", "again", "third"):
    t0 = time.time()
    res[k_] = one()
    ems.append(round((time.time() - t0) * 1000))
res["ems"] = [ems[0], ems[2]]
c.close()
c = J.con()                                                               # S1498: the copy, open to write: the day's own matcher may have an entry to meet with its bill
L_ = J.ledger(c)
res["money"] = [L_["total"], L_["n"], W.statement_data(c, J.today())["cash"], len(J.part_waits(c))]
c.close()
print(json.dumps(res))
