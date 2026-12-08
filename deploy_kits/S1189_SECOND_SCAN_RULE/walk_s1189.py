#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1189.py -- S1189_SECOND_SCAN_RULE, proven on COPIES (the live files are never opened for writing).
  python3 walk_s1189.py FINANCE_DB_COPY ASSETS_DB_COPY KIT_TO_DIR LIVE_FINANCE_DIR [MUTANT]
A side by side of the pass before and after on the copy (each change explained by the walk's own reading of the owner's rule), then
made-up papers in every shape the rule must judge (ids from 990001; they live in the copies only). Last line: WALK ok/total.
MUTANT (the control): total | exactdate | noask | older -- one rule made wrong in the subprocess; its cases must go red."""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile

FIN, ASSETS, KTO, LIVE = sys.argv[1:5]
MUT = sys.argv[5] if len(sys.argv) > 5 else ""
W = tempfile.mkdtemp(prefix="w1189_")
OK, ALL = [0], [0]


def check(name, cond, note=""):
    ALL[0] += 1
    if cond:
        OK[0] += 1
        print("ok   %s %s" % (name, note))
    else:
        print("RED  %s %s" % (name, note))


def code_dir(kind):
    d = os.path.join(W, "code_" + kind)
    if os.path.isdir(d):
        return d
    os.makedirs(d)
    for f in os.listdir(LIVE):
        fp = os.path.join(LIVE, f)
        if os.path.isfile(fp) and os.path.splitext(f)[1] in (".py", ".json", ".sql", ".html", ".css", ".js", ".txt"):
            shutil.copy2(fp, d)
    if kind == "new":
        for f in os.listdir(KTO):
            shutil.copy2(os.path.join(KTO, f), d)
    return d


PASS = r'''
import json, os, sqlite3, sys
sys.path.insert(0, sys.argv[1])
import purchase_app as pa
mut = os.environ.get("W1189_MUT", "")
if mut and hasattr(pa, "s1189_same_bill"):
    if mut == "total":
        _o = pa.s1189_same_bill
        def _m(cx, s, f, b):
            r = _o(cx, s, f, b)
            return (r[0] and pa.s1189_total_same(s, f)), r[1]
        pa.s1189_same_bill = _m
    elif mut == "exactdate":
        pa._s1189_day = lambda s, ref: s.get("_date")
    elif mut == "noask":
        pa._why_s439 = pa._why_before_s1189
    elif mut == "older":
        pa.s1189_newer = lambda s, f: True
pa._assets_db = sys.argv[3]
os.environ["ASSETS_DB"] = sys.argv[3]
con = sqlite3.connect(sys.argv[2], timeout=30)
con.row_factory = sqlite3.Row
pa._ensure(con)
out = pa._rematch(con, "walk")
print("PASSJSON " + json.dumps(dict(acts=(out or {}).get("s1189", []), new=(out or {}).get("new"), dups=(out or {}).get("dups"))))
'''


def run_pass(kind, db, adb, mut=""):
    env = dict(os.environ, W1189_MUT=mut, PYTHONHASHSEED="0", TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PASS, code_dir(kind), db, adb], capture_output=True, text=True, env=env,
                       cwd=W, timeout=400)
    line = [x for x in p.stdout.splitlines() if x.startswith("PASSJSON ")]
    if not line:
        print("   pass failed:", (p.stderr or p.stdout)[-600:])
        return None
    return json.loads(line[-1][9:])


def run_cli(kind, db, adb, args):
    env = dict(os.environ, FINANCE_DB=db, ASSETS_DB=adb, PYTHONHASHSEED="0", TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1", REMATCH_WHO="walk")
    p = subprocess.run([sys.executable, "-W", "ignore", "-B"] + args, capture_output=True, text=True, env=env, cwd=code_dir(kind), timeout=400)
    return p.stdout + p.stderr


def copy(src, name):
    d = os.path.join(W, name)
    s = sqlite3.connect("file:%s?mode=ro" % src, uri=True)
    t = sqlite3.connect(d)
    s.backup(t)
    t.close()
    s.close()
    return d


def setv(db, k, v):
    c = sqlite3.connect(db)
    c.execute("INSERT OR REPLACE INTO setting (key, value) VALUES (?,?)", (k, v))
    c.commit()
    c.close()


def dump(db):
    c = sqlite3.connect(db)
    st = {int(r[0]): tuple(r[1:]) for r in c.execute("SELECT asset_bill_id, why, dup_cand, dup_bill, likely_bill, dup_ok, hint_no FROM purchase_scan_state")}
    ln = {int(r[0]): int(r[1]) for r in c.execute("SELECT bill_id, asset_bill_id FROM purchase_scan_link")}
    c.close()
    return st, ln


# ---- the walk's own reading of the owner's rule (written here, not imported): number runs, dealer, date
FY = re.compile(r"(?<!\d)20\d\d\s*[-/]\s*(?:20)?\d\d(?!\d)")


def onum(x):
    runs = [r for r in (y.lstrip("0") for y in re.findall(r"\d+", FY.sub(" ", str(x or "")))) if r]
    big = [r for r in runs if len(r) >= 3]
    return tuple(big or runs)


def reads(adb):
    c = sqlite3.connect(adb)
    out = {int(r[0]): dict(vendor=r[1], no=r[2], date=r[3], total=r[4], at=r[5]) for r in
           c.execute("SELECT id, vendor, bill_no, bill_date, total_amount, created_at FROM bills WHERE kind='Pharmacy'")}
    c.close()
    return out


def oracle_same(a, b):
    na, nb = onum(a["no"]), onum(b["no"])
    return bool(na) and na == nb


# ============================================================ A · the side by side on the copy
fa, fb = copy(FIN, "a.db"), copy(FIN, "b.db")
aa = copy(ASSETS, "a_assets.db")
setv(fb, "purchase.second_scan_rule", "1")
ra, rb = run_pass("old", fa, aa), run_pass("new", fb, aa, MUT)
check("A1 the old and the new pass both run on the copy", ra is not None and rb is not None)
sa, la = dump(fa)
sb, lb = dump(fb)
rd = reads(aa)
chg = sorted(k for k in set(sa) | set(sb) if (sa.get(k) or ())[:5] != (sb.get(k) or ())[:5])
moved = sorted(b for b in set(la) | set(lb) if la.get(b) != lb.get(b))
bad = []
for k in chg:
    o, n = sa.get(k) or (None,) * 6, sb.get(k) or (None,) * 6
    if o[0] == "dup" and n[0] != "dup":
        first = o[1]
        if first in rd and k in rd and oracle_same(rd[k], rd[first]):
            bad.append("B-%04d released though its number agrees with B-%04d" % (k, first))
    elif o[0] in ("number_differs", "amount_differs", "no_digits") and n[0] == "no_bill_yet":
        lk = o[3]
        f = la.get(lk) if lk else None
        if f is None:
            bad.append("B-%04d: no longer asked, but its likely bill had no paper" % k)
    elif n[0] == "dup" or n[4] is not None:
        pass                                                           # a repeat / an earlier copy settled by the rule; read below
    elif o[0] == "linked" or n[0] == "linked":
        pass                                                           # a link moved: read below
    else:
        bad.append("B-%04d: %s -> %s" % (k, o[0], n[0]))
for b in moved:
    if la.get(b) is None or lb.get(b) is None:
        continue
    o, n = la[b], lb[b]
    if not (o in rd and n in rd and oracle_same(rd[o], rd[n]) and (rd[n]["at"] or "", n) > (rd[o]["at"] or "", o)):
        bad.append("bill %d: paper B-%04d -> B-%04d not a newer paper of the same number" % (b, o, n))
print("   side by side: %d scan states differ, %d bills changed paper; acts %s" % (len(chg), len(moved), (rb or {}).get("acts")))
for k in chg[:12]:
    print("     B-%04d %s -> %s" % (k, (sa.get(k) or ("-",))[0], (sb.get(k) or ("-",))[0]))
check("A2 every difference is the owner's rule (the walk's own reading)", not bad, "; ".join(bad[:4]))
pk = [k for k, v in sa.items() if v[4] is not None]
check("A3 a person's answer (dup_ok) is never undone", all((sb.get(k) or (None,) * 6)[4] == sa[k][4] for k in pk), "(%d answers)" % len(pk))
fc = copy(FIN, "c.db")
setv(fc, "purchase.second_scan_rule", "0")
run_pass("new", fc, aa)
check("A4 switched off: the new file's pass = the old pass, to the row", dump(fc) == dump(fa))
fd = copy(FIN, "d.db")
setv(fd, "purchase.second_scan_rule", "1")
o1 = run_cli("new", fd, aa, ["s1189_rematch.py", "rematch"])
check("A5 the cron way (s1189_rematch.py) loads the rule: the same tables as the app's pass", dump(fd) == dump(fb), o1.strip().splitlines()[-1][:160] if o1.strip() else "")
o2 = run_cli("new", fb, aa, ["s1189_rematch.py", "--review"])
print("   review:")
for ln_ in o2.strip().splitlines()[:12]:
    print("     " + ln_[:230])
check("A6 --review names every paper set aside", len(o2.strip().splitlines()) == sum(1 for v in sb.values() if v[0] == "dup"),
      "(%d set aside)" % sum(1 for v in sb.values() if v[0] == "dup"))
o3 = run_cli("old", copy(FIN, "e.db"), aa, ["purchase_app.py", "rematch"])
check("A7 the old cron way still runs (the line it printed)", "S439 rematch" in o3, o3.strip()[:120])

# ============================================================ B · made-up papers
fm = copy(FIN, "m.db")
am = copy(ASSETS, "m_assets.db")
setv(fm, "purchase.second_scan_rule", "1")
c = sqlite3.connect(fm)
c.row_factory = sqlite3.Row
sys.path.insert(0, code_dir("new"))
cands = []
cols = [r[1] for r in sqlite3.connect(am).execute("PRAGMA table_info(bills)")]
rdm = reads(am)
for bid, sid in c.execute("SELECT bill_id, asset_bill_id FROM purchase_scan_link ORDER BY bill_id DESC"):
    b = c.execute("SELECT supplier, bill_no, bill_date, amount_p, verdict, month FROM purchase_bill WHERE id=?", (bid,)).fetchone()
    r = rdm.get(int(sid))
    if not b or not r or not r["no"] or not r["date"] or r["total"] is None:
        continue
    if onum(r["no"]) != onum(b["bill_no"]) or str(r["date"])[:10] != str(b["bill_date"])[:10] or abs(round(r["total"] * 100) - b["amount_p"]) >= 100:
        continue
    if str(b["month"] or "")[:7] < "2026-11":
        continue
    cands.append((int(bid), int(sid), dict(b)))
c.close()
check("B0 the copy holds linked bills of a counted month whose paper reads like Marg (eight needed)", len(cands) >= 8, "(%d)" % len(cands))
if len(cands) >= 8:
    a = sqlite3.connect(am)
    tpl = {}

    def add(nid, base_sid, **kw):
        row = a.execute("SELECT * FROM bills WHERE id=?", (base_sid,)).fetchone()
        d = dict(zip(cols, row))
        d.update(id=nid, status="captured")
        if "stamp_no" in d:
            d["stamp_no"] = "B-%d" % nid
        for k_, v_ in kw.items():
            d[k_] = v_
        a.execute("INSERT INTO bills (%s) VALUES (%s)" % (",".join(d), ",".join("?" * len(d))), list(d.values()))
        tpl[nid] = d

    LATE, EARLY = "2026-12-08 11:00:00", "2000-01-01 00:00:00"
    (b1, f1, B1), (b2, f2, B2), (b3, f3, B3), (b4, f4, B4), (b5, f5, B5), (b6, f6, B6) = cands[:6]
    (b7, f7, B7), (b8, f8, B8) = cands[6:8]
    r1, r2, r3, r4, r5, r6, r7, r8 = (rdm[x] for x in (f1, f2, f3, f4, f5, f6, f7, f8))
    import datetime as _dtw
    add(990001, f1, total_amount=r1["total"] + 30, created_at=LATE)                                   # C1 the re-issue, newer
    add(990002, f2, created_at=LATE)                                                                  # C2 a repeat
    add(990003, f3, bill_no=str(r3["no"]) + "7", created_at=LATE)                                     # C3 the Saisun shape: another number, the same total
    other = sqlite3.connect(fm).execute("SELECT supplier FROM purchase_bill WHERE supplier<>? LIMIT 1", (B4["supplier"],)).fetchone()[0]
    add(990004, f4, vendor=other, created_at=LATE)                                                    # C4 the number of B4 under another dealer
    d5 = str(r5["date"])[:10]
    add(990005, f5, bill_date=("%04d%s" % (int(d5[:4]) - 2, d5[4:])), created_at=LATE)                # C6 a year misread, the same day and month
    add(990006, f6, total_amount=r6["total"] + 50, created_at=EARLY)                                  # C7 a re-issue scanned BEFORE the bill's paper
    d7 = _dtw.date.fromisoformat(str(r7["date"])[:10]) + _dtw.timedelta(days=40)
    add(990008, f7, bill_date=d7.isoformat(), created_at=LATE)                                        # C5 the same number and dealer, 40 days on
    d8 = _dtw.date.fromisoformat(str(r8["date"])[:10]) + _dtw.timedelta(days=61)
    add(990009, f8, bill_date="%04d%s" % (d8.year - 2, d8.isoformat()[4:]), created_at=LATE)          # C6b a year misread AND two months on
    a.commit()
    a.close()
    cm = sqlite3.connect(fm)
    cm.execute("UPDATE purchase_bill SET verdict='CORRECT' WHERE id=?", (b2,))                         # B2's bill with a verdict (the repeat is untouched by it)
    cm.commit()
    cm.close()
    o_old = None
    if not MUT:
        fo = copy(fm, "mo.db")
        setv(fo, "purchase.second_scan_rule", "0")
        run_pass("new", fo, am)
        o_old = dump(fo)
    out = run_pass("new", fm, am, MUT)
    st, ln = dump(fm)
    acts = (out or {}).get("acts") or []
    print("   made-up acts:", acts)
    check("C1 a corrected re-issue (same dealer, number, date; total +Rs 30), newer: it takes the bill", ln.get(b1) == 990001,
          "(bill %d -> B-%s)" % (b1, ln.get(b1)))
    check("C1b ... and the older paper is its earlier copy (dup of the new, never asked again)", (st.get(f1) or ("",))[0] == "dup" and (st.get(f1) or (None,) * 6)[4] == 990001)
    cc = sqlite3.connect(fm)
    acts1 = cc.execute("SELECT kind, scan, by FROM s749_act WHERE bill_id=? AND undone_at IS NULL ORDER BY id", (b1,)).fetchall()
    ri = cc.execute("SELECT what, act_unpair, act_pair FROM s1189_reissue WHERE bill_id=?", (b1,)).fetchone() if \
        cc.execute("SELECT 1 FROM sqlite_master WHERE name='s1189_reissue'").fetchone() else None
    check("C1c recorded as the owner's pair door records it (s749_act unpair + pair, his Undo)", [(x[0], x[1]) for x in acts1] == [("unpair", f1), ("pair", 990001)] and ri and ri[0] == "moved")
    au = cc.execute("SELECT COUNT(*) FROM purchase_audit WHERE action='scan_reissue' AND ref=?", (str(b1),)).fetchone()[0]
    check("C1d audited once (scan_reissue)", au == 1, "(%d)" % au)
    check("C2 a repeat (all four agree): set aside quietly, the bill keeps its paper", (st.get(990002) or ("",))[0] == "dup" and ln.get(b2) == f2)
    s3 = st.get(990003) or (None,) * 6
    check("C3 another number, the same dealer and total (Saisun): never a second scan, never 'Yahi bill hai?' about B3",
          s3[0] != "dup" and not (s3[0] in ("number_differs", "amount_differs", "no_digits") and s3[3] == b3) and ln.get(b3) == f3, "(%s, likely %s)" % (s3[0], s3[3]))
    s4 = st.get(990004) or (None,) * 6
    check("C4 the same number under another dealer: not B4's second scan", not (s4[0] == "dup" and s4[2] == b4) and ln.get(b4) == f4, "(%s)" % s4[0])
    check("C6 a year the reader got wrong (day and month agree): a repeat, set aside", (st.get(990005) or ("",))[0] == "dup" and ln.get(b5) == f5,
          "(%s)" % (st.get(990005) or ("-",))[0])
    s8 = st.get(990008) or (None,) * 6
    check("C5 the same number and dealer, dated 40 days on: not B7's second scan", not (s8[0] == "dup" and s8[2] == b7) and ln.get(b7) == f7, "(%s)" % s8[0])
    s9 = st.get(990009) or (None,) * 6
    check("C6b a year misread and the day and month two months on: not B8's second scan", not (s9[0] == "dup" and s9[2] == b8) and ln.get(b8) == f8, "(%s)" % s9[0])
    check("C7 a re-issue scanned before the bill's paper: the bill keeps the newer paper", ln.get(b6) == f6 and (st.get(990006) or ("",))[0] == "dup")
    if o_old is not None:
        ost, oln = o_old
        check("C8 the same made-up world with the rule off: the old shapes (C1 set aside, C3 asked or set aside)",
              (ost.get(990001) or ("",))[0] == "dup" and oln.get(b1) == f1, "(old: C1 %s, C3 %s)" % ((ost.get(990001) or ("-",))[0], (ost.get(990003) or ("-",))[0]))
    cc.execute("UPDATE purchase_bill SET verdict='WRONG' WHERE id=?", (b6,))
    cc.commit()
    cc.close()
    if not MUT:
        # C9 a held re-issue: a NEW newer paper on a bill with a verdict -> not moved, told once
        a = sqlite3.connect(am)
        add(990007, f6, total_amount=r6["total"] + 70, created_at=LATE)
        a.commit()
        a.close()
        run_pass("new", fm, am)
        st, ln = dump(fm)
        cc = sqlite3.connect(fm)
        h = cc.execute("SELECT what FROM s1189_reissue WHERE bill_id=? AND new_scan=990007", (b6,)).fetchone()
        check("C9 a re-issue on a bill with a verdict: not moved, held and told once", ln.get(b6) == f6 and h and h[0].startswith("held"), "(%s)" % (h[0] if h else None))
        # C10 his Undo on the Purchase check page (pair first, then unpair) stands; the next passes never move it again
        sys.path.insert(0, code_dir("new"))
        import importlib
        os.environ["ASSETS_DB"] = am
        pa = importlib.import_module("purchase_app")
        pa._assets_db = am
        SR = importlib.import_module("scan_register")
        cc.row_factory = sqlite3.Row
        ids = [r[0] for r in cc.execute("SELECT id FROM s749_act WHERE bill_id=? AND by='system:S1189' AND undone_at IS NULL ORDER BY id DESC", (b1,))]
        res = [SR.s749_undo_act(cc, "manoj", i) for i in ids]
        cc.close()
        run_pass("new", fm, am)
        run_pass("new", fm, am)
        st, ln = dump(fm)
        check("C10 his Undo stands over two more passes (the bill back on its first paper)", ln.get(b1) == f1 and all(r[0] for r in res), "(%s; bill -> B-%s)" % (res, ln.get(b1)))
        # C11 a second run of the pass changes nothing
        s_before = dump(fm)
        out2 = run_pass("new", fm, am)
        check("C11 a further pass moves nothing", dump(fm) == s_before and not (out2 or {}).get("acts"), "(acts %s)" % (out2 or {}).get("acts"))
        ca = sqlite3.connect(fm)
        n_al = ca.execute("SELECT COUNT(*) FROM pharm_alert WHERE kind='second_scan'").fetchone()[0] if ca.execute(
            "SELECT 1 FROM sqlite_master WHERE name='pharm_alert'").fetchone() else -1
        ca.close()
        print("   alerts to him on the copy (kind second_scan): %s" % n_al)
shutil.rmtree(W, ignore_errors=True)
print("WALK %d/%d" % (OK[0], ALL[0]))
