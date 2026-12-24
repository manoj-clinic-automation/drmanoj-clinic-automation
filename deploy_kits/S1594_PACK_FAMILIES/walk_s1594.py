#!/usr/bin/env python3
# walk_s1594.py -- S1594_PACK_FAMILIES. usage: walk_s1594.py NEWDIR CTLDIR DB
#   NEWDIR: a copy of /root/finance with the files under test; CTLDIR: the same with the live (old) files; DB: a copy of finance.db
#   (never written: every check works on its own fresh copy in a temporary folder, removed at the end). Prints ok / RED per check and
#   'WALK passed/total'. The old files are the control: they must fail the checks that need the new code.
import datetime as dt, importlib.util, json, os, shutil, sqlite3, sys, tempfile

NEW, CTL, DB = sys.argv[1], sys.argv[2], sys.argv[3]
TMP = tempfile.mkdtemp(prefix="w1594_")
os.environ["SPINE_DB"] = os.path.join(TMP, "no_spine.db")         # no spine: learn() must still ask the families (before the spine)
R = []


def load(d, name, tag):
    if d not in sys.path:
        sys.path.insert(0, d)
    spec = importlib.util.spec_from_file_location("%s_%s" % (name, tag), os.path.join(d, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def fresh(tag):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    d = sqlite3.connect(p)
    s.backup(d)
    s.close()
    return d


def check(code, ok, why=""):
    R.append(bool(ok))
    print("%s %s %s" % ("ok " if ok else "RED", code, why))


def guard(code, fn):
    try:
        fn()
    except Exception as e:                                        # noqa: BLE001
        check(code, False, "raised %r" % (e,))


MO = load(CTL, "med_names", "ctl")
MN = load(NEW, "med_names", "new")
sys.path.remove(NEW)
sys.path.insert(0, NEW)           # data_doctor's own "import med_names" finds the files under test
GROUPS = (("ONKET DT", "ONKET DT 15T"), ("LINVIZ 600", "LINVIZ 600 6T"), ("TRAMATEE P TAB", "TRAMATEE P TAB 15T"), ("CORCIUM K2", "CORCIUM K2 15T"))


def oracle(c, names):
    """The current member worked out here, apart from the code under test: the newest purchase, then stock, then pack, then name."""
    def rank(n):
        d = c.execute("SELECT MAX(bill_date) FROM purchase_line WHERE item=? AND cur=1 AND COALESCE(direction,'PURCHASE')='PURCHASE' "
                      "AND COALESCE(qty,0)+COALESCE(free,0)>0", (n,)).fetchone()[0]
        r = c.execute("SELECT marg_units, pack FROM stock_of_record WHERE item=?", (n,)).fetchone() or (0, 0)
        return (str(d or "")[:10], 1 if float(r[0] or 0) > 0 else 0, int(r[1] or 0), n)
    return max(names, key=rank)


FOUR = {}
_c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
for _g in GROUPS:
    _cur = oracle(_c, _g)
    FOUR[_cur] = [x for x in _g if x != _cur]
RETIRED = {x for v in FOUR.values() for x in v}
_c.close()


def uniq(fams):
    return {f["current"]: sorted(f["retired"]) for f in fams.values()}


def seed(c):
    return MN.learn_families(c, seed=True)


def w1():
    c = fresh("w1")
    n = seed(c)
    got = uniq(MN.families(c))
    check("W1", got == FOUR and n == 3, "the seed: %d written; families %s" % (n, got))
    check("W1b", seed(c) == 0 and uniq(MN.families(c)) == FOUR, "the seed again writes nothing")
    f = MN.family(c, "ONKET DT")
    check("W1c", f["current"] == [k for k in FOUR if k.startswith("ONKET")][0] and f["packs"] == {"ONKET DT": 10, "ONKET DT 15T": 15}
          and f["last_buy"]["ONKET DT 15T"] >= f["last_buy"]["ONKET DT"] and MN.current_of(c, "LINVIZ 600 6T") == [k for k in FOUR if k.startswith("LINVIZ")][0],
          "family(ONKET DT) current %s; current_of(LINVIZ 600 6T) %s" % (f["current"], MN.current_of(c, "LINVIZ 600 6T")))
    s = MN.family(c, "POWERGESIC 100 PATCH")
    check("W1d", s["members"] == ["POWERGESIC 100 PATCH"] and s["retired"] == [] and MN.current_of(c, "POWERGESIC 200 PATCH") == "POWERGESIC 200 PATCH",
          "two strengths: each its own medicine")


def w2():
    c0 = fresh("w2a")
    c1 = fresh("w2b")
    seed(c1)
    items = [r[0] for r in c0.execute("SELECT item FROM stock_of_record")] + [r[0] for r in c0.execute("SELECT DISTINCT item FROM purchase_order_line")]
    diff = [i for i in items if MO.same_items(c0, i) != MN.same_items(c1, i) or MO.forms(c0, i) != MN.forms(c1, i)]
    sn = [r[0] for r in c0.execute("SELECT DISTINCT supplier_norm FROM med_name WHERE kind='scan'")][:5]
    diff += [(i, s) for i in items[:120] for s in sn if MO.forms(c0, i, s) != MN.forms(c1, i, s)]
    OFo, OFn = load(CTL, "order_flow", "ctl"), load(NEW, "order_flow", "new")
    sys.path.remove(NEW)
    sys.path.insert(0, NEW)
    c0.row_factory = c1.row_factory = sqlite3.Row                # as the app's own connection
    io, inn = OFo.identity(c0), OFn.identity(c1)
    do, dn = OFo.dead_norms(c0), OFn.dead_norms(c1)
    c0.row_factory = c1.row_factory = None
    check("W2b", io["partner"] == inn["partner"] and io["dead"] == inn["dead"] and do == dn and len(io["live"]) > 300,
          "order_flow.identity() partners and dead names unchanged after the seed (%d partners)" % len(io["partner"]))
    check("W2", not diff and len(items) > 300, "same_items / forms of %d names unchanged after the seed (old file on the old data, new on the seeded): %s"
          % (len(items), diff[:4]))


def w3():
    c = fresh("w3")
    seed(c)
    cand = [(a, b) for a, b in MN.candidates(c)]
    pw = [r[0] for r in c.execute("SELECT item FROM stock_of_record WHERE item LIKE 'POWERGESIC%'")]
    check("W3", cand == [] and len(pw) >= 2 and all(MN.family(c, p)["retired"] == [] for p in pw),
          "after the seed no candidate is left; %s stay apart" % pw)


def add_item(c, name, pack, units=0):
    c.execute("INSERT INTO stock_of_record (item, pack, marg_units, shelf_units) VALUES (?,?,?,NULL)", (name, pack, units))
    c.commit()


def w4():
    c = fresh("w4")
    seed(c)
    add_item(c, "TRAMATEE P TAB 6T", 6, 60)                    # a third pack of a known family
    add_item(c, "ZIBON EXTRA 15T", 15, 0)                     # a new pack of ZIBON EXTRA (one pack today)
    zb = c.execute("SELECT pack FROM stock_of_record WHERE item='ZIBON EXTRA'").fetchone()
    now = dt.datetime.now()
    n = MN.learn_families(c, now)
    qs = [q for q in MN.questions(c) if "family" in (q.get("why") or "")]
    txt = [MN.question_text(q) for q in qs]
    check("W4", zb is not None and n == 3 and len(qs) == 3, "a new pack asked: %d asks %s" % (n, txt))
    check("W4b", any(t.startswith("Same medicine in a new pack? ZIBON EXTRA (pack of %s) and ZIBON EXTRA 15T (pack of 15)." % zb[0]) and "order only ZIBON EXTRA;" in t
                     for t in txt), "the ask's words: %s" % [t for t in txt if "ZIBON" in t])
    check("W4c", MN.family(c, "ZIBON EXTRA 15T")["retired"] == [] and MN.family(c, "ZIBON EXTRA")["retired"] == [],
          "until answered the two stay apart")
    check("W4d", MN.learn_families(c, now) == 0, "asked once only")
    q = [q for q in qs if "ZIBON" in q["form"] + q["item"]][0]
    ok, st = MN.answer(c, q["id"], True, "manoj")
    f = MN.family(c, "ZIBON EXTRA 15T")
    check("W4e", ok and st == "yes" and f["current"] == "ZIBON EXTRA" and f["retired"] == ["ZIBON EXTRA 15T"] and MN.same_items(c, "ZIBON EXTRA") == [],
          "his Yes joins them (current = the pack bought: %s); same_items untouched" % f["current"])
    q2 = [x for x in qs if "ZIBON" not in x["form"] + x["item"]]
    for x in q2:
        MN.answer(c, x["id"], False, "manoj")
    check("W4f", MN.learn_families(c, now) == 0 and "TRAMATEE P TAB 6T" not in MN.family(c, "TRAMATEE P TAB 15T")["members"],
          "his No is kept: never asked again, never joined")
    c.execute("UPDATE med_name SET learnt_at=? WHERE id=?", ((now - dt.timedelta(days=1)).replace(microsecond=0).isoformat(), q2[0]["id"]))
    c.execute("UPDATE med_name SET state='ask' WHERE id=?", (q2[0]["id"],))
    c.commit()
    add_item(c, "ONKET DT 6T", 6, 0)                           # asked today: not yet older than its morning
    made_today = MN.learn_families(c, now)
    fa = [f for f in MN.doctor_checks(c) if f[0] == "FAMILY_ASK"]
    check("W4g", made_today >= 1 and len(fa) == 1 and fa[0][1] == "amber" and fa[0][2] == "TRAMATEE P TAB 6T / TRAMATEE P TAB",
          "an ask older than its morning counts; %d asked today do not: %s" % (made_today, fa))


def w5():
    c = fresh("w5")
    seed(c)
    add_item(c, "ZIBON EXTRA TAB", c.execute("SELECT pack FROM stock_of_record WHERE item='ZIBON EXTRA'").fetchone()[0], 5)   # the same pack: a rename
    pw = c.execute("SELECT item, pack FROM stock_of_record WHERE item LIKE 'NEWTEL 40%' OR item LIKE 'NEWTEL 80%'").fetchall()
    c.execute("INSERT INTO stock_of_record (item, pack, marg_units) VALUES ('WALKZOL 50', 10, 0)")       # made-up names, joined only by
    c.execute("INSERT INTO stock_of_record (item, pack, marg_units) VALUES ('WALKZOL 50 15T', 15, 0)")   # the rename memory
    c.execute("INSERT INTO marg_item_rename (old_name, new_name, old20, old27, new20, new27, planned_at) VALUES "
              "('WALKZOL 50', 'WALKZOL 50 15T', 'a', 'b', 'c', 'd', '2026-12-24T10:00:00')")
    c.commit()
    cand = MN.candidates(c)
    check("W5", cand == [], "a same-pack pair, a rename-memory pair, two strengths are never asked: %s (strengths %s)" % (cand, pw))


def w6():
    c = fresh("w6")
    c.execute("INSERT INTO setting (key, value) VALUES ('names.families_on', '0') ON CONFLICT(key) DO UPDATE SET value='0'")
    c.commit()
    check("W6", MN.learn_families(c) == 0 and MN.learn_families(c, seed=True) == 0, "names.families_on 0: nothing written")


def w7():
    c = fresh("w7")
    c.execute("DELETE FROM setting WHERE key='names.last_learn'")
    c.commit()
    r = MN.learn(c, force=True)
    n = c.execute("SELECT COUNT(*) FROM med_name WHERE state='ask' AND why LIKE '%\"how\": \"family\"%'").fetchone()[0]
    check("W7", n == 3, "learn() asks the families before the spine (spine unread here: %s); %d asks" % (r.get("why") or r.get("ok"), n))
    w = seed(c)
    st = [r[0] for r in c.execute("SELECT state FROM med_name WHERE why LIKE '%\"how\": \"family\"%'")]
    check("W7b", w == 3 and st == ["sure"] * 3 and uniq(MN.families(c)) == FOUR,
          "the installer's seed after a tick has asked them: the asks become sure (%s)" % st)


def known_list(c, lines):
    day = c.execute("SELECT MAX(day) FROM order_proposal").fetchone()[0]
    c.execute("UPDATE order_proposal SET lines='[]' WHERE day=?", (day,))
    c.execute("UPDATE order_proposal SET lines=? WHERE id=(SELECT MIN(id) FROM order_proposal WHERE day=?)", (json.dumps(lines), day))
    c.commit()


def w8(DD, tag):
    c = fresh("w8" + tag)
    seed(c)
    print("    the real newest list reads: %s" % [(f[1], f[2]) for f in MN.doctor_checks(c) if f[0] == "FAMILY_ORDER"])
    known_list(c, [dict(item="ONKET DT", qty=25, unit="strip"), dict(item="LINVIZ 600 6T", qty=8, unit="strip"),
                   dict(item="POWERGESIC 100 PATCH", qty=5, unit="unit")])
    out = DD.run(c)
    rows = c.execute("SELECT code, sev, item FROM doctor_finding WHERE run_id=? AND code LIKE 'FAMILY%'", (out["run_id"],)).fetchall()
    want = sorted(("FAMILY_ORDER", "amber", x) for x in ("ONKET DT", "LINVIZ 600 6T") if x in RETIRED)
    check("W8" + tag, len(want) == 2 and sorted(rows) == want,
          "the nightly check on a list with two retired packs and a strength (held): %s; version %s" % (rows, c.execute("SELECT version FROM doctor_run WHERE id=?", (out["run_id"],)).fetchone()))
    c.execute("UPDATE setting SET value='1' WHERE key='sysorder.on'")
    c.commit()
    out = DD.run(c)
    rows = c.execute("SELECT code, sev FROM doctor_finding WHERE run_id=? AND code='FAMILY_ORDER'", (out["run_id"],)).fetchall()
    check("W8b" + tag, len(rows) == 2 and all(r[1] == "red" for r in rows) and out["n_red"] >= 2, "with the order on: red %s" % rows)
    c2 = fresh("w8c" + tag)
    seed(c2)
    lines = json.dumps([dict(item=k, qty=2, unit="strip") for k in FOUR])
    known_list(c2, json.loads(lines))
    check("W8c" + tag, [f for f in MN.doctor_checks(c2) if f[0] == "FAMILY_ORDER"] == [], "a list on the current packs reads 0")


for code, fn in (("W1", w1), ("W2", w2), ("W3", w3), ("W4", w4), ("W5", w5), ("W6", w6), ("W7", w7)):
    guard(code, fn)
guard("W8", lambda: w8(load(NEW, "data_doctor", "new"), ""))
try:
    print("WALK %d/%d" % (sum(R), len(R)))
finally:
    shutil.rmtree(TMP, ignore_errors=True)
