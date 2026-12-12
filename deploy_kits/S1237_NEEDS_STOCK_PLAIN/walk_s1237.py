"""S1237 walk -- the Needs-you stock lines made plain.  python walk_s1237.py <finance_dir> <db_copy>  (a COPY of the database; nothing live)"""
import os, re, sqlite3, sys
FIN, DB = sys.argv[1], sys.argv[2]
sys.path.insert(0, FIN)
res = []


def ok(name, cond, why=""):
    res.append(bool(cond)); print("%s %s %s" % ("PASS" if cond else "FAIL", name, "" if cond else str(why)[:600]))


import sanjeevni_approvals as SA
con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
S = [dict(cls="warn", target="porders", text="KNEE IMMOBILIZER M TYNOR — the system's stock figure is −1 (Marg 0): not offered for ordering; the count or a sale needs a look"),
     dict(cls="warn", target="porders", text="To order: SINGHAL AGENCIES has no phone number in the phone book"),
     dict(cls="warn", target="porders", text="L S BELT CONT GRAY UNISON L — the system's stock figure is −2 (Marg 2): not offered for ordering; the count or a sale needs a look"),
     dict(cls="warn", target="porders", text="L S BELT CONT GRAY UNISON XXX — the system's family figure is −2 (Marg 0): not offered for ordering; the count or a sale needs a look"),
     dict(cls="info", target="porders", panel="seen", ref="", text="Marg and the shelf figure moved apart on 36 items (closing of 11-12): ARM SLING M UNISON, CHEXID D and 34 more -- they go up Darpan's spot-count list"),
     dict(cls="warn", target="stock", text="Full count is due (from 06-11-2026): Amir picks a Sunday on his board"),
     dict(cls="warn", target="stock", href="/finance/stockcheck/", text="Darpan counted 2 items on 12-12-2026: FLEXURA D 1 strip below the records · XQ10 matches the records"),
     dict(cls="warn", target="stock", href="/finance/stockcheck/", text="Stock self-check: 1 thing to look at -- ROSIKA FORTE"),
     dict(cls="info", target="stock", href="/finance/stockcheck/", panel="seen", ref="", text="Darpan counted 2 items on 09-12-2026: AKLAVE 1000 matches the records · SOLOPOSE 0.25 1 tab above the records"),
     dict(cls="info", target="stock", panel="seen", ref="", text="Count #1: Stage C: lot 3 — 1 voucher(s) do not agree with Marg's closing of 11-12-2026"),
     dict(cls="warn", target="stock", panel="voucher", ref="KT ROS DT", text="Voucher 9 (STOCK ISSUE): KT ROS DT — by Marg's closing of 11-12-2026 Marg moved -7 strips + 11 tabs, the voucher said -6 strips + 11 tabs"),
     dict(cls="warn", target="stock", href="/finance/stockcheck/#dk2", text="Take Marg's Stock Issue + Stock Receive (01-10 → today): 2 corrections Amir made wait for a newer report -- DFO MR, KT ROS DT."),
     dict(cls="warn", target="expiry", text="Expiry watch: 2 stop selling on 1-Jan")]
try:
    out = SA.s1237_plain([dict(x) for x in S])
    T = [l["text"] for l in out]
    print("   " + "\n   ".join(T))
    ok("A1 below-zero items are one line, the family's sizes written once",
       T.count("Below zero: 3 items — not ordered until counted: KNEE IMMOBILIZER M TYNOR · L S BELT CONT GRAY UNISON L, XXX") == 1
       and not any("not offered for ordering" in t for t in T), T)
    ok("A2 Darpan's counts: only the two that differ, one line",
       "Darpan's counts: 2 differ — FLEXURA D 1 strip short (12-Dec) · SOLOPOSE 0.25 1 tab extra (09-Dec)" in T and not any("matches the records" in t for t in T), T)
    v = [l for l in out if l["text"].startswith("Marg entry differs:")]
    ok("A3 the voucher in words, its panel kept", len(v) == 1 and v[0]["text"] == "Marg entry differs: KT ROS DT — Marg took 1 strip more than voucher 9"
       and v[0].get("panel") == "voucher" and v[0].get("ref") == "KT ROS DT", v)
    ok("A4 the Stage summary folded away while the voucher line stands", not any(t.startswith("Count #") for t in T), T)
    ok("A5 the short lines", "Self-check: look at ROSIKA FORTE" in T and "Full count due since 06-Nov — Amir to pick a Sunday" in T
       and "Report needed: Marg Stock Issue + Stock Receive — to confirm Amir's 2 fixes (DFO MR, KT ROS DT)" in T
       and "36 items differ Marg vs shelf — already on Darpan's count list, nothing for you" in T, T)
    ok("A6 every other line untouched and in its order", [t for t in T if t in ("To order: SINGHAL AGENCIES has no phone number in the phone book", "Expiry watch: 2 stop selling on 1-Jan")]
       == ["To order: SINGHAL AGENCIES has no phone number in the phone book", "Expiry watch: 2 stop selling on 1-Jan"] and len(T) == 9, T)
    out2 = SA.s1237_plain([dict(cls="info", target="stock", text="Darpan counted 1 item on 09-12-2026: AKLAVE 1000 matches the records"),
                           dict(cls="info", target="stock", text="Count #1: Stage C: lot 3 — 1 voucher(s) do not agree with Marg's closing of 11-12-2026")])
    ok("A7 all matched: no count line; no voucher line: the Stage line stays", [l["text"] for l in out2] == ["Count #1: Stage C: lot 3 — 1 voucher(s) do not agree with Marg's closing of 11-12-2026"], out2)
    w = SA._s1237_voucher_words("Voucher 4 (STOCK RECEIVE)", "2 strips", "5 strips")
    ok("A8 a receive Marg entered short", w == "Marg added 3 strips less than voucher 4", w)
except Exception as e:
    ok("A plain", False, repr(e))
# B -- the whole answer on the copy: S761's groups still add up; no long stock wording left
try:
    os.environ.pop("NEEDS_YOU_WITHOUT_S1237", None)
    r = SA.needs_you(con)
    T = [str(l.get("text") or "") for l in r.get("lines") or []]
    print("   on the copy: %d lines" % len(T))
    ok("B1 the groups add up (no line lost or doubled)", "groups_error" not in r and sum(g["n"] for g in r.get("groups") or []) == len(T), r.get("groups_error"))
    ok("B2 no long stock wording left", not any(("not offered for ordering" in t) or ("matches the records" in t) or (" the voucher said " in t) for t in T),
       [t for t in T if "records" in t or "voucher said" in t])
    ok("B3 each line has its key", all(l.get("key") for l in r.get("lines") or []))
    os.environ["NEEDS_YOU_WITHOUT_S1237"] = "1"
    r0 = SA.needs_you(con)
    os.environ.pop("NEEDS_YOU_WITHOUT_S1237", None)
    T0 = [str(l.get("text") or "") for l in r0.get("lines") or []]
    keep = [t for t in T0 if not any(p.match(t) for p in (SA._S1237_NEG, SA._S1237_CNT, SA._S1237_VOU, SA._S1237_STAGE, SA._S1237_SELF, SA._S1237_TAKE, SA._S1237_FULL, SA._S1237_SHELF))]
    print("   old answer: %d lines, %d of them stock lines made plain" % (len(T0), len(T0) - len(keep)))
    ok("B4 the switch gives the old answer; every other line the same either way", keep == [t for t in T if t in set(keep)] and len(T) <= len(T0), (len(T0), len(T)))
except Exception as e:
    ok("B answer", False, repr(e))
# C -- a merged line marked Seen stays seen
try:
    import hub_panels as HP
    HP.ensure(con)
    t = "36 items differ Marg vs shelf — already on Darpan's count list, nothing for you"
    con.execute("INSERT INTO hub_seen (key, text, until, by, at) VALUES (?,?,?,?,?)", (HP._key(t), t, "2099-12-31", "walk", "2026-12-12T18:00:00"))
    con.commit()
    lines = [dict(cls="info", target="porders", text="Marg and the shelf figure moved apart on 36 items (closing of 11-12): A, B -- they go up Darpan's spot-count list")]
    real = SA._needs_you_before_s1237
    SA._needs_you_before_s1237 = lambda c: dict(ok=True, lines=[dict(x) for x in lines], count=0)
    rr = SA._needs_you_before_s761(con)
    SA._needs_you_before_s1237 = real
    ok("C1 a merged line marked Seen is not shown", rr["lines"] == [], rr)
except Exception as e:
    ok("C seen", False, repr(e))
n = sum(res)
print("WALK %d/%d %s" % (n, len(res), "GREEN" if n == len(res) else "RED"))
print("FAILS %d" % (len(res) - n))
sys.exit(0 if n == len(res) else 1)
