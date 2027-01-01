#!/usr/bin/env python3
"""look_s1789.py <old folder> <new folder> <a COPY of finance.db> -- on the live data's copy: a one-list month answers the same with both files; then where
the newest month stands with the new one. Prints OK ... or RED ... Counts and stages only."""
import importlib.util, json, os, sqlite3, sys
sys.dont_write_bytecode = True
old, new, db = sys.argv[1:4]
def load(name, d):
    s = importlib.util.spec_from_file_location(name, os.path.join(d, "purchase_statement.py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
sys.path.insert(0, new); O, N = load("ps_old", old), load("ps_new", new)
def copy():
    a, b = sqlite3.connect("file:%s?mode=ro" % db, uri=True), sqlite3.connect(":memory:"); a.backup(b); a.close(); return b
def say(P, c):
    c.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('bws.two_from', '2099-01')"); c.commit(); out = {}
    for m in P.checked_months(c):
        p = P.payload(c, m, "owner", "x"); out[m] = [p[k] for k in ("stage", "ver", "n_bills", "n_returns", "n_open", "marks", "rec_done", "darpan_ok")] + [P.gate_reason(c, m), P.owner_card(c, m)]
        out[m].append([[r[k] for k in ("id", "date", "bill_no", "supplier", "amount", "mark", "again")] for r in p["rows"]])
    for w in ("shivani", "shavez", "darpan", "amir"):
        out[w] = P.s1041_line(c, w)
    return json.loads(json.dumps(out, default=str))
a, b = say(O, copy()), say(N, copy())
bad = [k for k in a if a[k] != b.get(k)]
if bad:
    print("RED the one-list answers differ: %s" % ", ".join(bad)); sys.exit(1)
c = copy(); N.ensure(c); m = N.checked_months(c)[0]; s = N.summary(c, m); r = N.summary(c, N.checked_months(c)[-1])
print("OK one-list answers equal (%d months); %s: %s, list %d, %d bills; to verify %d; waits: %s" % (
    len([k for k in a if k[:2] == "20"]), m, s["stage"], s["list"], len(s["rows"]), len(s["flags"]), ", ".join(N.waits_text(s["waits"], m)) if s["waits"] else "-"))
