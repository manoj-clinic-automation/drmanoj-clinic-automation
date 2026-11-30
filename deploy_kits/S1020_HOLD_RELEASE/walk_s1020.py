#!/usr/bin/env python3
"""walk_s1020.py -- kit S1020_HOLD_RELEASE: the walk on its OWN copy of finance.db.
    python3 -B walk_s1020.py <app dir: the finance folder's files> <finance.db copy> [--control]
Prints counts and dealer names only -- no person, no number. Last line: S1020 walk N/N (or FAILED ...).
--control: run on the FROM files -- must go red at A0. Never imports from its own folder (F-1756)."""
import datetime as dt, os, re, shutil, sqlite3, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") not in (HERE, os.path.abspath("."))]
args = [a for a in sys.argv[1:] if not a.startswith("--")]
APP, DBSRC = args[0], args[1]
TMP = tempfile.mkdtemp(prefix="s1020walk_")
DB = os.path.join(TMP, "finance.db")
shutil.copy2(DBSRC, DB)
os.environ.update(FINANCE_DB=DB, PYTHONDONTWRITEBYTECODE="1", ORDER_PUSH_STUB=os.path.join(TMP, "push.jsonl"))
sys.path.insert(0, os.path.abspath(APP))
RES = []


def ck(name, ok, info=""):
    RES.append((name, bool(ok)))
    print("%s %-4s %s" % ("PASS" if ok else "FAIL", name, info))


def done():
    n, ok = len(RES), sum(1 for _n, o in RES if o)
    shutil.rmtree(TMP, ignore_errors=True)
    print("S1020 walk %d/%d" % (ok, n) if ok == n else "S1020 walk FAILED %d/%d" % (ok, n))
    sys.exit(0)


try:
    import purchase_return as R
    import scan_register as SR
    import purchase_app as PA
    ok = (getattr(SR, "KIT_S1020", "") == "S1020_HOLD_RELEASE" and getattr(SR, "S1020_READY", False) and getattr(PA, "KIT_S1020", "")
          and getattr(SR, "S1017_READY", False))
    ck("A0", ok, "scan_register (the two hold counts found) and purchase_app carry S1020")
    if not ok:
        done()
except Exception as e:                                         # noqa: BLE001
    ck("A0", False, "import: %r" % (e,))
    done()

con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
con.execute("DROP TABLE IF EXISTS s1020_release")
con.commit()
R.ensure(con)
R.ensure_s1017(con)
con.execute("UPDATE setting SET value='A' WHERE key='preturn.month_rule'")          # his server line of 30-Nov evening (D1178)
con.commit()
ck("A1", SR.s1017_rule_b(con, "2026-11") is False and not SR.s1020_rows(con),
   "rule A set as on the box; no release table yet, and reading never makes one")
ck("A2", con.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='s1020_release'").fetchone()[0] == 0, "readers created no table")

aw_all = [] if "--make" in sys.argv else SR.s1017_awaited_list(con, None)
if not aw_all:                                                # the copy holds no awaited credit: make one on the copy, as S1017's walk did --
    made = False                                              # his "Record a return", then Marg's purchase return of it (stage 'paper')
    for ch in SR.s740_choices(con)[:40]:
        its = SR.s740_choices(con, ch["sup"])
        if not its:
            continue
        it = its[0]
        ok_r, _m = SR.s740_record(con, "walk", ch["sup"], it["item"], 1)
        if not ok_r:
            continue
        own = con.execute("SELECT * FROM s740_own WHERE by='walk' ORDER BY id DESC LIMIT 1").fetchone()
        md5 = con.execute("SELECT md5 FROM purchase_export WHERE superseded_by IS NULL ORDER BY rowid DESC LIMIT 1").fetchone()[0]
        d = str(own["at"])[:10]
        size = int(own["est_p"])
        con.execute("INSERT INTO purchase_bill (supplier_norm, supplier, bill_no, bill_date, month, amount_p, bw_md5, source_md5, first_seen_day) "
                    "VALUES (?,?,?,?,?,?,?,?,?)", (own["sup"], own["supplier"], "PRS1020", d, d[:7], -size, md5, md5, d))
        con.execute("INSERT INTO purchase_line (supplier_norm, bill_no, bill_date, month, item, qty, amount_p, source_md5, cur, direction) "
                    "VALUES (?,?,?,?,?,?,?,?,1,'PURCHASE')", (own["sup"], "PRS1020", d, d[:7], own["item"], -1.0, -size, md5))
        con.commit()
        aw_all = SR.s1017_awaited_list(con, None)
        made = bool(aw_all)
        break
    print("note: no awaited credit in the copy -- %s" % ("one made on the copy (a recorded return + Marg's purchase return of it)" if made else "none could be made"))
    if not made:
        ck("A3", False, "an awaited credit to walk with")
        done()
x0 = sorted(aw_all, key=lambda x: str(x["month"]))[0]
SUP, XM, KEY = str(x0["sup"]), str(x0["month"]), str(x0["key"])
NOV, DEC = "2026-11", "2026-12"
M = max(NOV, XM)
NX = SR._s1020_next(M)
print("the awaited credit: %s, from %s, stage %s" % (SUP, XM, x0["stage"]))


def strip_open(h):
    m = re.search(r'id="s726strip">(?:<summary>)?([^<]*)<', h)
    t = m.group(1) if m else ""
    n = re.search(r"(\d+) open", t)
    return (int(n.group(1)) if n else 0), t


n0 = SR.s749_month_open(con, M)
h0 = SR.check_body(con, M, "/finance/purchase", [M])
o0, t0 = strip_open(h0)
ck("B1", int(n0["returns"]) >= 1 and 'id="s1020"' in h0 and ('data-sup="%s"' % SR.esc(SUP)) in h0 and "Release</button>" in h0
   and "holding this month" in h0 and h0.count("function s1020tap") == 1,
   "rule A: %s holds %s (%d return(s), strip '%s'); his box under the strip names the dealer with Release" % (SUP, M, n0["returns"], t0))
b_ok, b_msg = SR.s1020_release(con, "manoj", M, SUP)
rows = SR.s1020_rows(con, M)
aud = con.execute("SELECT COUNT(*) FROM purchase_audit WHERE action='s1020_release'").fetchone()[0]
ck("B2", b_ok and len(rows) >= 1 and all(r["sup"] == SUP and r["by"] == "manoj" for r in rows) and aud == 1 and not con.in_transaction,
   "released: %d row(s), audited once, committed" % len(rows))
n1 = SR.s749_month_open(con, M)
h1 = SR.check_body(con, M, "/finance/purchase", [M])
o1, t1 = strip_open(h1)
ck("B3", int(n1["returns"]) == int(n0["returns"]) - len(rows) and "released by you (carried to %s)" % SR._s1020_mname(NX) in n1["words"]
   and (o1 == o0 - len(rows) or (o0 == len(rows) and "All clear" in t1)),
   "%s: returns %d -> %d; strip '%s' -> '%s'; words name the release" % (M, n0["returns"], n1["returns"], t0, t1))
ck("B4", "released by you" in h1 and 'data-undo="1"' in h1 and "Not deducted" in h1 and "Carried into %s" % SR._s1020_mname(NX) in h1,
   "his box: released by you, carried into %s, Undo" % SR._s1020_mname(NX))
ok2, msg2 = SR.s1020_release(con, "manoj", M, SUP)
ck("B5", not ok2 and "Nothing to release" in msg2 and len(SR.s1020_rows(con, M)) == len(rows), "a second release: refused, nothing written")
try:
    con.execute("INSERT INTO s1020_release (rkey, sup, month) VALUES (?,?,?)", (KEY, SUP, M))
    dup = False
except sqlite3.IntegrityError:
    dup = True
con.rollback()
ck("B6", dup, "two live releases of one credit for one month cannot exist (the index refuses the second)")
ck("B7", any(str(x["key"]) == KEY for x in SR.s740_pending(con)) and any(str(x["key"]) == KEY for x in SR.s1017_awaited_list(con, M)),
   "every other reader (Amir's card, row 6, the summaries) still sees the credit pending")
nn = SR.s749_month_open(con, NX)
hn = SR.check_body(con, NX, "/finance/purchase", [NX])
ck("B8", int(nn["returns"]) >= 1 and "released by you" not in nn["words"] and "carried from %s" % SR._s1020_mname(M) in hn
   and "Release</button>" in hn, "%s: the carried credit holds again (%d return(s)); his box: carried from %s, Release" % (NX, nn["returns"], SR._s1020_mname(M)))
w_m = SR.s1020_sheet_words(con, M).get(SUP) or []
w_n = SR.s1020_sheet_words(con, NX).get(SUP) or []
ck("B9", any("released by you" in w and "carried into %s's settlement" % SR._s1020_mname(NX) in w for w in w_m)
   and any("carried from %s, holding this month" % SR._s1020_mname(M) in w for w in w_n),
   "payment-sheet words: %s 'released ... carried into %s'; %s 'carried from %s, holding'" % (M, SR._s1020_mname(NX), NX, SR._s1020_mname(M)))
s, groups = PA._pay_rows(con, M)
g = next((g for g in groups if g.get("norm") == SUP), None)
html = PA._pay_sheet_table(groups, "/finance/purchase", M, True)
ck("B10", (g is None) or (any("released by you" in w for w in (g.get("s1017_aw") or [])) and "Credit awaited from this dealer" in html
                           and "released by you" in html),
   "the payment sheet: the line under %s" % SUP if g else "%s has no bill in %s: no line (it rides the next)" % (SUP, M))
# a second release of the carried credit for the next month, then undo both
ok3, _m3 = SR.s1020_release(con, "manoj", NX, SUP)
nn2 = SR.s749_month_open(con, NX)
ck("B11", ok3 and int(nn2["returns"]) == int(nn["returns"]) - len(SR.s1020_rows(con, NX)), "released again for %s: holds no more" % NX)
u1, _u = SR.s1020_release(con, "manoj", NX, SUP, undo=True)
u2, _u = SR.s1020_release(con, "manoj", M, SUP, undo=True)
n3 = SR.s749_month_open(con, M)
h3 = SR.check_body(con, M, "/finance/purchase", [M])
ua = con.execute("SELECT COUNT(*) FROM purchase_audit WHERE action='s1020_release_undo'").fetchone()[0]
ck("B12", u1 and u2 and int(n3["returns"]) == int(n0["returns"]) and strip_open(h3) == (o0, t0) and "Release</button>" in h3 and ua == 2
   and not SR.s1020_rows(con), "Undo: %s holds as before ('%s'), Release back, both undos audited" % (M, t0))
u3, m3 = SR.s1020_release(con, "manoj", M, SUP, undo=True)
ck("B13", not u3 and "Nothing is released" in m3, "an Undo with nothing released: refused")
bad = [SR.s1020_release(con, "manoj", "2026-1", SUP), SR.s1020_release(con, "manoj", M, ""), SR.s1020_release(con, "manoj", M, "NO SUCH DEALER")]
ck("B14", all(not b[0] for b in bad) and not SR.s1020_rows(con), "a bad month, no dealer, an unknown dealer: refused, nothing written")

fin = [r[0] for r in con.execute("SELECT month FROM purchase_month WHERE status='final' ORDER BY month DESC")] if con.execute(
    "SELECT COUNT(*) FROM sqlite_master WHERE name='purchase_month'").fetchone()[0] else []
if fin:
    F = fin[0]
    hf = SR.check_body(con, F, "/finance/purchase", [F])
    okf, msgf = SR.s1020_release(con, "manoj", F, SUP)
    ck("B15", 'id="s1020"' not in hf and not okf and "finalised" in msgf and not SR.s1020_rows(con),
       "a finalised month (%s): no box, a release refused, nothing written" % F)
else:
    ck("B15", True, "no finalised month in the copy: skipped")

hs = SR.check_body(con, "2026-09", "/finance/purchase", ["2026-09"])
oks, msgs = SR.s1020_release(con, "manoj", "2026-09", SUP)
ck("B16", 'id="s1020"' not in hs and not oks and SR.month_class(con, "2026-09") != "counted" and ("not a counted month" in msgs or "finalised" in msgs),
   "a month before the register (2026-09, %s): no box, a release refused" % SR.month_class(con, "2026-09"))

# ---------------------------------------------------------------- C: rule B as S1017 had it -- through the new s740_pending
con.execute("UPDATE setting SET value='B' WHERE key='preturn.month_rule'")
con.commit()
nb = SR.s749_month_open(con, M)
hb = SR.check_body(con, M, "/finance/purchase", [M])
okb, msgb = SR.s1020_release(con, "manoj", M, SUP)
ck("C1", int(nb["returns"]) == int(n0["returns"]) - len([1 for x in SR.s1017_awaited_list(con, M)]) and "not holding" in nb["words"]
   and 'id="s1020"' not in hb and not okb and "rule B" in msgb,
   "rule B: S1017's filter still runs (%d return(s), 'not holding'), no Release box, a release refused" % nb["returns"])
con.execute("UPDATE setting SET value='2026-12' WHERE key='preturn.month_rule_from'")
con.commit()
ho = SR.check_body(con, M, "/finance/purchase", [M])
oko, _mo = SR.s1020_release(con, "manoj", M, SUP)
con.execute("UPDATE setting SET value='2026-11' WHERE key='preturn.month_rule_from'")
con.commit()
ck("C1b", 'id="s1020"' not in ho and not oko and not SR.s1020_rows(con),
   "setting B with %s before rule B's first month: still no box, no release (the setting itself decides)" % M)
con.execute("UPDATE setting SET value='A' WHERE key='preturn.month_rule'")
con.commit()
codes = set(SR._S1017_HOLD_CODES)
SR.s1020_release(con, "manoj", M, SUP)
SR._S1017_HOLD_CODES.clear()
nx = SR.s749_month_open(con, M)
SR._S1017_HOLD_CODES.update(codes)
ck("C2", int(nx["returns"]) == int(n0["returns"]), "if the hold counts are ever not where they were: the month holds as before, release or not")
SR.s1020_release(con, "manoj", M, SUP, undo=True)

# ---------------------------------------------------------------- D: the door
try:
    from flask import Flask
    app = Flask("s1020walk")
    app.secret_key = "walk-only"
    app.register_blueprint(PA.bp, url_prefix="/finance/purchase")
    rules = {r.rule: r for r in app.url_map.iter_rules()}
    rr = rules.get("/finance/purchase/api/s1020/release")
    import inspect
    src = inspect.getsource(PA.api_s1020_release)
    gate = src.find('_person("checker")') < src.find("_is_doctor(u)") < src.find("_s454_sr().s1020_release(") and src.find('_person("checker")') > 0
    ck("D1", rr is not None and "POST" in rr.methods and gate and not SR.s1020_rows(con),
       "the door /api/s1020/release (POST only): the checker's sign-in, then the doctor, before any write -- as /page/check")
    h5 = SR.check_body(con, M, "/finance/purchase", [M])
    e5 = SR._s1020_strip_end(h5)
    ck("D2", e5 > 0 and h5[e5:].startswith("<style>") and h5.count('id="s726strip"') == 1 and h5.count('id="s1020"') == 1
       and h5.count("<details") == h5.count("</details>"), "the box sits right after the strip (S857's folded <details>), once, the page whole")
except Exception as e:                                        # noqa: BLE001
    ck("D1", False, "the door: %r" % (e,))
done()
