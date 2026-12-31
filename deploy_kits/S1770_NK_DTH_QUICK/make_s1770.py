#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1770.py <folder of the live files> <to> -- anchored edits of lab_dthlook.py; each anchor exactly once, the FROM pin checked."""
import hashlib
import os
import sys

SRC, TO = sys.argv[1], sys.argv[2]
F, PIN = "lab_dthlook.py", "6f008433"
b = open(os.path.join(SRC, F), "rb").read()
assert hashlib.md5(b).hexdigest()[:8] == PIN, "not at " + PIN
s = b.decode("utf-8")


def rep(a, z):
    global s
    assert s.count(a) == 1, "%d times: %s" % (s.count(a), a[:80])
    s = s.replace(a, z)


def cut(a, e, z):
    global s
    assert s.count(a) == 1 and s.count(e) == 1, (s.count(a), s.count(e), a[:60])
    i, j = s.index(a), s.index(e)
    assert i < j
    s = s[:i] + z + s[j:]


rep('''Two kinds of rows.''', '''S1770: lab.db is written every few seconds, so the rows are kept by what they are made of, not by the file's time: DTH's tables and the register must be the same; new lab bills are taken in behind the page,
ten minutes apart. An answer is put into the kept rows. A row's number is written down (dthlook_no), so the printed paper and the screen agree for good.

Two kinds of rows.''')
rep("import pickle\nimport sys\nimport tempfile\nimport time\n", "import pickle\nimport sys\nimport tempfile\nimport threading\nimport time\n")
rep('''who TEXT, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)"
''', '''who TEXT, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)"
NUMBERS = "CREATE TABLE IF NOT EXISTS dthlook_no (k TEXT PRIMARY KEY, a TEXT NOT NULL, n INTEGER NOT NULL)"
''')
rep('''    c.execute(SCHEMA)
''', '''    c.execute(SCHEMA)
    c.execute(NUMBERS)
''')
rep('''_kept = {}
''', '''_kept, _busy = {}, threading.Lock()
''')
cut("def signs(c):", "def keep(f, d):", '''def signs(c):
    """(where the rows are kept, what they are made of: another = made again; the day and the lab's bills: another = made again behind the page)."""
    p = next((r[2] for r in c.execute("PRAGMA database_list") if r[1] == "main"), "")
    h = hashlib.md5(b"S1770")
    for t in ("admissions", "stmt_lines", "dthpay_in", "dthpay_read", "dthpay_line", "dthpay_stmt"):
        if J.has(c, t):
            h.update(t.encode())
            for r in c.execute("SELECT * FROM " + t):
                h.update(repr(r).encode())
    s2 = [J.today()] + [c.execute(q).fetchone() for t, q in (("bills", "SELECT COUNT(*), SUM(net), SUM(COALESCE(cancelled,0)) FROM bills"), ("admissions_labmate", "SELECT COUNT(*), MAX(last_bill) FROM admissions_labmate")) if J.has(c, t)]
    return os.path.join(os.path.dirname(os.path.abspath(p)), "cache", "dthlook.pkl"), h.hexdigest(), repr(s2)


''')
cut("def data(c):", "def answers(c):", '''def made(c):
    f, s1, s2 = signs(c)
    d = {"d": X.lookup(c), "s1": s1, "s2": s2, "t": time.time()}
    keep(f, d)
    return d


def behind():
    """The rows made again while the page is already shown; left out if an answer or a statement came in between."""
    global _kept
    try:
        c = J.con()
        try:
            d = {"d": X.lookup(c), "t": time.time()}
            f, d["s1"], d["s2"] = signs(c)
            if d["s1"] == _kept.get("s1"):
                keep(f, d)
                _kept = d
        finally:
            c.close()
    except Exception as ex:                                                # noqa: BLE001 -- the kept rows stand; the next look tries again
        print("lab_dthlook: not made again: %s" % type(ex).__name__, file=sys.stderr)
    finally:
        _busy.release()


def data(c):
    """X.lookup, kept: made again at once when DTH's tables or the register change, behind the page when only lab bills came."""
    global _kept
    f, s1, s2 = signs(c)
    if _kept.get("s1") != s1:
        d = {}
        try:
            with open(f, "rb") as h:
                d = pickle.load(h)
        except Exception:                                                  # noqa: BLE001 -- none kept yet, or of another shape: made again
            d = {}
        _kept = d if d.get("s1") == s1 else made(c)
    if _kept["s2"] != s2 and not 0 <= time.time() - _kept["t"] < 600 and not c.in_transaction and _busy.acquire(False):
        threading.Thread(target=behind, daemon=True).start()
    return _kept["d"]


def numbers(c, letter, ks):
    """{row: its number}, given once and never again to another."""
    N = dict(c.execute("SELECT k, n FROM dthlook_no WHERE a=?", (letter,)))
    new, tx = [k for k in ks if k not in N], c.in_transaction
    top = max(N.values(), default=0)
    for k in new:
        top += 1
        N[k] = top
        c.execute("INSERT OR IGNORE INTO dthlook_no (k, a, n) VALUES (?,?,?)", (k, letter, top))
    if new and not tx:
        c.commit()
    return N


''')
rep('''    out = []
    for n, s in enumerate(d["stays"], 1):
        a = A.get(key_of(s))
''', '''    out, NA, NB = [], numbers(c, "A", [key_of(s) for s in d["stays"]]), numbers(c, "B", ["l%d.%d" % (o["i"], o["r"]["n"]) for o in d["lines"]])
    held = set(x["key"] for o in d["lines"] if o["r"]["how"] == "said" and o["r"]["x"] for x in [o["r"]["x"]] + list(o["r"].get("also") or ()))
    for s in d["stays"]:
        a = A.get(key_of(s))
''')
rep('k=key_of(s), no="A%d" % n,', 'k=key_of(s), no="A%d" % NA[key_of(s)],')
rep('''    for n, o in enumerate(d["lines"], 1):
''', '''    for o in d["lines"]:
''')
rep('''        a = A.get(k)
        said = r["how"] in ("said", "not")
''', '''        a, of = A.get(k), [q for q in o["offers"] if not any(x["key"] in held for x in q)]                     # a case another line was given is not asked again
        said = r["how"] in ("said", "not")
''')
rep('k=k, no="B%d" % n,', 'k=k, no="B%d" % NB[k],')
rep('ipd="", src="", offers=o["offers"], ans=a,', 'ipd="", src="", offers=of, ans=a, asked=bool(o["offers"] or o["listed"] or r.get("known")),')
rep('else "tap" if o["offers"] or o["listed"] else "paper", listed=', 'else "tap" if of or o["listed"] else "paper", listed=')
rep('''            X.act(c, u, {"a": "pick", "id": r["i"], "n": r["r"]["n"], "key": ""})
''', '''            X.act(c, u, {"a": "pick", "id": r["i"], "n": r["r"]["n"], "key": ""})
            r["r"].update(how="ask", x=None, also=None)
            if not r["asked"]:                                             # what to ask was not looked for when it was answered: the rows are made again
                _kept["s1"] = None
''')
rep('''            of = by_ipd(c, r, j.get("ipd"))
''', '''            x = [by_ipd(c, r, j.get("ipd"))]
            of = x[0]["key"]
''')
rep('''    v, of, month, note =''', '''    x = []
    v, of, month, note =''')
rep('''"key": "none" if v == "none" else of})
''', '''"key": "none" if v == "none" else of})
            x = x or next((o for o in r["offers"] if code(o) == of), []) if v != "none" else []
            r["r"].update(how="said" if x else "not", x=x[0] if x else None, also=x[1:], known=1)
''')
rep('''    return free[0]["key"]
''', '''    return free[0]
''')
rep('''    en = P.eng(u) if u else True
''', '''    en, was = P.eng(u) if u else True, None
''')
cut('''        stay = str(j.get("k") or "").startswith("s")
''', '''        return jsonify(r)
''', '''        was = data(c)
        r = act(c, u, j)
        c.commit()
        if _kept.get("s1") and _kept["d"] is was:                          # the answer is in the kept rows: they stand for the new state
            f, _kept["s1"], _ = signs(c)
            keep(f, _kept)
''')
rep('''        c.execute("BEGIN IMMEDIATE") if not c.in_transaction else None
''', '''        was = data(c)                                                      # before the book is locked: it may take seconds
        c.execute("BEGIN IMMEDIATE") if not c.in_transaction else None
''')
rep('''        return jsonify(ok=False, error=ex.args[1 if en else 0]), 400
''', '''        return jsonify(ok=False, error=ex.args[1 if en else 0]), 400
    except Exception:
        _kept["s1"] = None                                                 # what is kept may hold an answer that was not written
        raise
''')
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, F), "wb").write(s.encode("utf-8"))
print(F, PIN, "->", hashlib.md5(s.encode("utf-8")).hexdigest()[:8])
