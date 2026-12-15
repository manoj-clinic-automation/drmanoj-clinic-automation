#!/usr/bin/env python3
"""make_s1358.py <from dir> <to dir> -- S1358: each edit an exact, once-only replacement on the live bytes (a count other than 1 stops)."""
import os, sys
F, T = sys.argv[1], sys.argv[2]

def edit(name, pairs):
    s = open(os.path.join(F, name), encoding="utf-8").read()
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            sys.exit("!! %s: %d hits for %r" % (name, n, old[:90]))
        s = s.replace(old, new)
    open(os.path.join(T, name), "w", encoding="utf-8").write(s)

# ------------------------------------------------------------------------------------------------ slip_adjust.py (D1441)
OWN = '''def owner_logins(con):
    """S1358 (D1441, the owner, 15-Dec-2026 08:08: "his own entries never wait for approval"): the logins whose own entry is its
    own approval at any amount -- the setting the parchi desk already reads (slips.money_owner, default manoj)."""
    try:
        r = con.execute("SELECT value FROM setting WHERE key='slips.money_owner'").fetchone()
        v = (r[0] if r and (r[0] or "").strip() else OWNER_DEFAULT)
    except Exception:                                      # noqa: BLE001
        v = OWNER_DEFAULT
    return [x.strip().lower() for x in v.replace(";", ",").split(",") if x.strip()]


def is_owner(con, who):
    return (who or "").strip().lower() in owner_logins(con)


def _owner_settle(con, who, adj_id, note=OWN_NOTE):
    """S1358: the owner's own entry approved in the same transaction that wrote it (made_by = checked_by, audited); a radd
    takes its slip out as decide() does. Anybody else's entry: nothing happens, it waits as before. The caller commits."""
    if not is_owner(con, who):
        return False
    a = con.execute("SELECT * FROM slip_adjust WHERE id=?", (adj_id,)).fetchone()
    if a is None or a["state"] != "pending" or (a["made_by"] or "").lower() != who.strip().lower():
        return False
    now = _stamp()
    con.execute("UPDATE slip_adjust SET state='approved', checked_by=?, checked_at=?, check_note=? WHERE id=? AND state='pending'",
                (who, now, note[:120], adj_id))
    if a["kind"] == "cancel":
        _take_out(con, a, who, now)
    _audit_safe(con, adj_id, "slip_adjust_own_entry", json.dumps({"state": "pending"}), json.dumps({"state": "approved", "note": note}), who)
    return True


def _take_out(con, a, who, now):
    s = con.execute("SELECT state FROM slip WHERE id=?", (a["slip_id"],)).fetchone()
    if s is not None and s["state"] == "ok":
        con.execute("UPDATE slip SET state='cancelled', note=?, updated_by=?, updated_at=? WHERE id=?",
                    ("radd after billing (%s)" % CANCEL_HOW[a["cancel_how"]][1], who, now, a["slip_id"]))


def settle_owner_waiting(con):
    """S1358's one-time step (the installer runs it): the owner's own entries still waiting from before are approved in his name. -> ids"""
    ensure(con)
    out = []
    for r in con.execute("SELECT id, made_by FROM slip_adjust WHERE state='pending' ORDER BY id").fetchall():
        if _owner_settle(con, r["made_by"], r["id"], note="own entry (S1358, settled at install)"):
            out.append(r["id"])
    con.commit()
    return out


# ---------------------------------------------------------------- writing
def add_discount('''
edit("slip_adjust.py", [
 ('APPROVERS_DEFAULT = "shavez,manoj,bhawna"\n', 'APPROVERS_DEFAULT = "shavez,manoj,bhawna"\nOWNER_DEFAULT = "manoj"                                    # S1358 (D1441): his own entry is its own approval\nOWN_NOTE = "own entry (S1358)"\n'),
 ("    Bhati) enter it; Shavez or the owner approve; Dr Bhawna also approves. NOBODY APPROVES THEIR OWN ENTRY.\n",
  "    Bhati) enter it; Shavez or the owner approve; Dr Bhawna also approves. NOBODY APPROVES THEIR OWN ENTRY --\n    except the owner: his own discount, free, refund or radd is approved the moment he writes it (D1441, S1358).\n"),
 ("# ---------------------------------------------------------------- writing\ndef add_discount(", OWN),
 ('json.dumps({"kind": kind, "amount_p": int(amount_p), "reason": reason, "item": item_id}), who)\n    if _commit:',
  'json.dumps({"kind": kind, "amount_p": int(amount_p), "reason": reason, "item": item_id}), who)\n    _owner_settle(con, who, cur.lastrowid)                 # S1358\n    if _commit:'),
 ('(slip_id, item_id, kind, int(amount_p), reason if reason in REASON_HI else "other", who, _stamp(), slip_id))\n    return cur.lastrowid',
  '(slip_id, item_id, kind, int(amount_p), reason if reason in REASON_HI else "other", who, _stamp(), slip_id))\n    _owner_settle(con, who, cur.lastrowid)                 # S1358: his own chhoot typed at logging\n    return cur.lastrowid'),
 ('"refund_t": tender}), who)\n    if _commit:                                            # S998\n        con.commit()\n    return cur.lastrowid\n\n\ndef decide(',
  '"refund_t": tender}), who)\n    _owner_settle(con, who, cur.lastrowid)                 # S1358\n    if _commit:                                            # S998\n        con.commit()\n    return cur.lastrowid\n\n\ndef decide('),
 ('    if (a["made_by"] or "").lower() == who.lower():\n        raise AdjustError("Apni likhi',
  '    if (a["made_by"] or "").lower() == who.lower() and not is_owner(con, who):   # S1358: the owner may settle his own\n        raise AdjustError("Apni likhi'),
 ('json.dumps({"slip": slip_id, "amount_p": int(amount_p), "refund_cash": bool(refund_cash)}), who)\n    if _commit:',
  'json.dumps({"slip": slip_id, "amount_p": int(amount_p), "refund_cash": bool(refund_cash)}), who)\n    _owner_settle(con, who, cur.lastrowid)                 # S1358\n    if _commit:'),
 ('    if a is None or a["state"] != "pending":\n        raise AdjustError("Pehle hi tay ho chuka.")\n',
  '    if a is not None and a["state"] == "approved" and is_owner(con, who) and (a["made_by"] or "").lower() == (who or "").lower():\n'
  '        return "approved"                                  # S1358: his own entry was approved as it was written (the desk asks again)\n'
  '    if a is None or a["state"] != "pending":\n        raise AdjustError("Pehle hi tay ho chuka.")\n'),
 ('    return _back(back, ok="Chhoot likh di — manzoori ke liye gayi.")',
  '    if is_owner(con, _who(u)):                             # S1358\n        return _back(back, ok="Discount written — approved (your own entry).")\n    return _back(back, ok="Chhoot likh di — manzoori ke liye gayi.")'),
 ('    if how == "returned":\n        return _back(back, ok="Fee lautai',
  '    if is_owner(con, _who(u)):                             # S1358\n        return _back(back, ok="Cancelled after billing — approved (your own entry).")\n    if how == "returned":\n        return _back(back, ok="Fee lautai'),
 ('        if (r["made_by"] or "").lower() == me or me not in approvers(con):',
  '        if ((r["made_by"] or "").lower() == me and not is_owner(con, me)) or me not in approvers(con):   # S1358'),
])

# ------------------------------------------------------------------------------------------------ clinic_money.py (D1442)
SUMS = '''def _s1358_combo(rows, want, sizes):
    """The first set of 2..n rows whose amounts make exactly `want` -- the fewest rows first, in the day's own order."""
    for k in sizes:
        for c in itertools.combinations(range(len(rows)), k):
            if sum(rows[i]["amount_p"] for i in c) == want:
                return c
    return None


def _s1358_sums(bank, ours, cash):
    """S1358 (D1442, the owner, 15-Dec-2026): one payment is often several entries (two Rs 500 entries = one Rs 1,000 UPI), and one
    entry several payments. After the equal amounts are paired, the rest are paired by sums -> (groups, bank left, ours left);
    a group is (bank rows, our entries, the same patient's cash entries in it). The same patient's entries are tried first."""
    bank, ours, groups = list(bank), list(ours), []
    cash = [dict(c) for c in cash]
    if len(bank) > 40 or len(ours) > 40:                     # a day that odd is read by a person
        return groups, bank, ours

    def take(bi, oi, ci=()):
        groups.append(([bank[i] for i in bi], [ours[i] for i in oi], [cash[i] for i in ci]))
        for lst, ix in ((bank, bi), (ours, oi), (cash, ci)):
            for i in sorted(ix, reverse=True):
                lst.pop(i)

    def ids(rows):
        return sorted({r.get("clinic_id") for r in rows if r.get("clinic_id")})

    moved = True
    while moved:                                             # one bank payment = several online entries
        moved = False
        for bi in sorted(range(len(bank)), key=lambda i: -bank[i]["amount_p"]):
            want, hit, part = bank[bi]["amount_p"], None, ()
            for cid in ids(ours):                            # 1. the same patient's entries
                ix = [i for i, o in enumerate(ours) if o.get("clinic_id") == cid]
                c = _s1358_combo([ours[i] for i in ix], want, (2, 3, 4))
                if c:
                    hit = [ix[i] for i in c]
                    break
            if hit is None:                                  # 2. the same patient's online entries + his entries written as cash
                for cid in ids(ours):
                    ix = [i for i, o in enumerate(ours) if o.get("clinic_id") == cid]
                    left = want - sum(ours[i]["amount_p"] for i in ix)
                    cx = [i for i, c in enumerate(cash) if c.get("clinic_id") == cid]
                    if left > 0 and cx:
                        one = [i for i in cx if cash[i]["amount_p"] == left]
                        c = _s1358_combo([cash[i] for i in cx], left, (2, 3))
                        if one or c:
                            hit, part = ix, ([one[0]] if one else [cx[i] for i in c])
                            break
            if hit is None:                                  # 3. any two to five online entries of the day (a family on one phone)
                c = _s1358_combo(ours, want, (2, 3) if len(ours) > 16 else (2, 3, 4, 5))
                hit = list(c) if c else None
            if hit:
                take([bi], hit, part)
                moved = True
                break
    moved = True
    while moved:                                             # one online entry = several bank payments
        moved = False
        for oi in sorted(range(len(ours)), key=lambda i: -ours[i]["amount_p"]):
            c = _s1358_combo(bank, ours[oi]["amount_p"], (2, 3) if len(bank) > 16 else (2, 3, 4))
            if c:
                take(list(c), [oi])
                moved = True
                break
    return groups, bank, ours


def _s1358_pharmacy(con, d, amount_p):
    """S1358: is a bank payment the pharmacy's? ('told', '') when the owner wrote it on the pharmacy's day (owner_day_entry, money
    paid into another account); ('bill', no) when exactly one pharmacy bill of that day has that amount, written cash. Read only."""
    try:
        if _table(con, "owner_day_entry") and con.execute(
                "SELECT 1 FROM owner_day_entry WHERE unit='medical' AND business_date=? AND kind='other_account' AND amount_p=? AND removed_at IS NULL",
                (d, amount_p)).fetchone():
            return "told", ""
        if _table(con, "sale_bill"):
            r = con.execute("SELECT bill_no FROM sale_bill WHERE unit='medical' AND business_date=? AND net_p=? AND cash_p=? AND is_credit_note=0 LIMIT 2",
                            (d, amount_p, amount_p)).fetchall()
            if len(r) == 1:
                return "bill", str(r[0][0])
    except Exception:                                        # noqa: BLE001 -- the flag stands without the hint
        pass
    return "", ""


def _s1358_name(o):
    return "%s%s" % (o.get("patient") or "entry", (" · ID " + o["clinic_id"]) if o.get("clinic_id") else "")


def _s1358_group_text(g):
    b, o, c = g
    bw = " + ".join("₹%s at %s" % (_r(x["amount_p"]), (x.get("txn_time") or "—")[:5]) for x in b)
    ow = " + ".join("₹%s (%s)" % (_r(x["amount_p"]), _s1358_name(x)) for x in o)
    if c:
        ow += " + ₹%s of the same patient written as cash — that mode is wrong in Docterz" % _r(sum(x["amount_p"] for x in c))
    return "%s in the bank = %s in Docterz. Same money, written in parts." % (bw, ow)


# ---------------------------------------------------------------- THE RECONCILER
def _s846_explained('''
edit("clinic_money.py", [
 ("\nimport datetime as dt\n", "\nimport datetime as dt\nimport itertools\n"),
 ("# ---------------------------------------------------------------- THE RECONCILER\ndef _s846_explained(", SUMS),
 ('''        pairs, bank_only, ours_only = _pairs(bank_rows, ours)
        res["p4"] = dict(pairs=pairs, bank_only=bank_only, ours_only=ours_only)
''', '''        pairs, bank_only, ours_only = _pairs(bank_rows, ours)
        groups, bank_only, ours_only = _s1358_sums(bank_only, ours_only, doc["cash_entries"])    # S1358 (D1442): paid in parts
        for g in groups:
            expl("sum_pair", sum(b["amount_p"] for b in g[0]), _s1358_group_text(g))
        res["p4"] = dict(pairs=pairs, sums=groups, bank_only=bank_only, ours_only=ours_only, bank_open=[])
'''),
 ('''        cash_left = dict(doc["cash_by_amt"])
        still_bank = []
''', '''        cash_left = dict(doc["cash_by_amt"])
        for g in groups:                                     # S1358: a cash entry already read as part of a UPI is not offered twice
            for c in g[2]:
                cash_left[c["amount_p"]] = cash_left.get(c["amount_p"], 0) - 1
        # S1358 (D1442): the counter sheet's own UPI is the second witness. When it is exactly what the bank has, every payment
        # landed and what is left over is only a mode written wrongly in Docterz; otherwise a mode is read as wrong only as
        # far as the counter sheet's own difference goes.
        ctr_upi = r_t["upi"] - other - portal_p
        all_in = bank_p > 0 and ctr_upi == bank_p
        more_upi = max(0, r_t["upi"] - d_t["upi"] - sum(c["amount_p"] for g in groups for c in g[2]))
        more_cash = min(max(0, d_t["upi"] - r_t["upi"]), max(0, r_t["cash"] - d_t["cash"]))
        still_bank = []
'''),
 ('''            if cash_left.get(b["amount_p"], 0) > 0:
                cash_left[b["amount_p"]] -= 1
''', '''            if cash_left.get(b["amount_p"], 0) > 0:
                cash_left[b["amount_p"]] -= 1
                more_upi = max(0, more_upi - b["amount_p"])  # S1358: this much of the counter's extra UPI is told
'''),
 ('''                                                                     (b.get("rrn") or "")[-4:]))
                continue
            flag("bank_extra''', '''                                                                     (b.get("rrn") or "")[-4:]))
                continue
            if all_in or b["amount_p"] <= more_upi:          # S1358: the counter sheet has it as UPI
                more_upi = max(0, more_upi - b["amount_p"])
                expl("mode_differs", b["amount_p"], "₹%s at %s in the bank has no Docterz entry of that amount, but the counter sheet has it under "
                     "UPI%s — %s. No money is missing." % (
                         _r(b["amount_p"]), b.get("txn_time") or "—", (" (its UPI ₹%s is exactly what the bank has)" % _r(ctr_upi)) if all_in else "",
                         "Docterz has it under another mode, or has no bill for it: the day check names that one" if diff1 > 0
                         else "Docterz has it under another mode"))
                continue
            ph, ph_no = _s1358_pharmacy(con, d, b["amount_p"])
            if ph == "told":                                 # S1358: he has already written that a pharmacy customer paid here
                expl("pharmacy_upi", b["amount_p"], "₹%s at %s in the bank is the pharmacy's — Dr Manoj wrote it on the pharmacy's day as money paid "
                     "into this UPI. Nothing to do." % (_r(b["amount_p"]), b.get("txn_time") or "—"))
                continue
            res["p4"]["bank_open"].append(dict(b, pharmacy=ph_no))
            flag("bank_extra'''),
 ('''            if now < deadline:
                notes.append("₹%s (%s, %s) is not in the bank yet''', '''            if all_in or o["amount_p"] <= more_cash:         # S1358 (D1442): Docterz's mode is wrong, not the money
                more_cash = max(0, more_cash - o["amount_p"])
                expl("mode_differs", o["amount_p"], "₹%s (%s, %s) — %s. Docterz's mode is wrong; no money is missing." % (
                    _r(o["amount_p"]), who, o["how"],
                    ("the counter sheet's UPI ₹%s is exactly what the bank has, so this was paid in cash or inside another payment" % _r(ctr_upi))
                    if all_in else "the counter sheet has that much more cash and that much less UPI, so it was paid in cash"))
                res["p4"]["ours_only"] = [x for x in res["p4"]["ours_only"] if x is not o]
                continue
            if now < deadline:
                notes.append("₹%s (%s, %s) is not in the bank yet'''),
 # a bank payment no pass could read reaches him after the same two banking days (money in the bank that nobody billed)
 ('''                 "that was not billed." % (_r(b["amount_p"]), b.get("txn_time") or "—", (b.get("rrn") or "")[-4:]))
''', '''                 "that was not billed.%s" % (_r(b["amount_p"]), b.get("txn_time") or "—", (b.get("rrn") or "")[-4:],
                                             (" The pharmacy has one bill of exactly this amount that day (%s, written cash) — most likely that customer "
                                              "paid into the clinic's UPI." % ph_no) if ph_no else ""),
                 owner=now >= dt.datetime.combine(_banking_days_after(day, 2), dt.time(*_mpr_expect(con))))     # S1358
'''),
 ('''        <p class="mut">Exactly four things reach this page: a flag staff could not explain · a flag where maker and checker
        disagrees · money that never lands'''.replace("disagrees", "disagree"), '''        <p class="mut">Only these reach this page: a flag staff could not explain · a flag where maker and checker
        disagree · money that never lands · money in the bank that no bill explains'''),
 ('''                why = "money that never landed"
''', '''                why = "money that never landed"
            if r["code"] == "bank_extra":                    # S1358
                why = "money in the bank that no bill explains"
'''),
 ('''def day_state(con, d):
''', '''def money_sync(con, days=10, today=None, now=None):
    """S1358 (cron # S1358_MONEY_SYNC, 11:10 daily): the last days' bank part matched again and its flags written -- since the day check
    (S641) took the morning over nobody opens the match card, so money that never landed reached nobody. Also every day that
    still has an open bank flag. A day without its sheet, its Docterz day or its bank file is left alone. -> [(day, open flags)]"""
    _ensure(con)
    t = dt.date.fromisoformat(today) if today else _now().date()
    lst = {(t - dt.timedelta(days=i)).isoformat() for i in range(1, int(days) + 1)}
    lst |= {r[0] for r in con.execute("SELECT DISTINCT business_date FROM clinic_money_flag WHERE code IN ('not_in_bank','bank_extra') "
                                      "AND status NOT IN ('reconciled','cleared')")}
    out = []
    for d in sorted(lst):
        m = match_day(con, d, now=now)
        if m.get("p1") and m.get("bank_known"):
            rows = sync_flags(con, d, m)
            out.append((d, sum(1 for r in rows if r["status"] not in ("reconciled", "cleared"))))
    return out


def day_state(con, d):
'''),
 # his page: a flag heals when he opens the page, and every bank flag has its one-tap answers
 ('''    out.append("""<div class="card"><h2>Clinic money — what needs you</h2>%s''', '''    q = _s1358_heal(con, q)                                             # S1358: read again on today's data; what is answered leaves
    out.append("""<div class="card"><h2>Clinic money — what needs you</h2>%s'''),
 ('''              <form method="post" class="answer"><input type="hidden" name="act" value="reconcile"><input type="hidden" name="flag" value="%d">
              <input name="note" class="note" maxlength="300" placeholder="your note (optional)">''', '''              %s<form method="post" class="answer"><input type="hidden" name="act" value="reconcile"><input type="hidden" name="flag" value="%d">
              <input name="note" class="note" maxlength="300" placeholder="your note (optional)">'''),
 ('''                (" · checker %s" % _esc(r["checker_by"])) if r["checker_by"] else "", r["id"], r["business_date"]))''',
  '''                (" · checker %s" % _esc(r["checker_by"])) if r["checker_by"] else "", _s1358_taps(con, r), r["id"], r["business_date"]))'''),
 ('''                    (who, now, (f.get("note") or "").strip()[:300], fid))
        con.commit()
        _audit_safe(con, "clinic_money_flag", fid, "owner_reconciled", None, dict(by=who), who)
        return "<div class='ok'>Reconciled.</div>"''', '''                    (who, now, (f.get("quick") or f.get("note") or "").strip()[:300], fid))
        con.commit()
        _audit_safe(con, "clinic_money_flag", fid, "owner_reconciled", None, dict(by=who, note=(f.get("quick") or "")[:120]), who)
        return "<div class='ok'>Reconciled%s.</div>" % ((" — " + _esc(f.get("quick"))) if f.get("quick") else "")'''),
 ('''def _owner_html(con, ym, msg, u):
''', '''def _s1358_heal(con, q):
    """The bank flags on his list, their days matched again (a day answered by the data leaves by itself). The other flags as they
    are. Fail-soft: the list as it was."""
    try:
        days = sorted({r["business_date"] for r in q if r["code"] in ("not_in_bank", "bank_extra")}, reverse=True)[:12]
        for d in days:
            m = match_day(con, d)
            if m.get("bank_known"):                          # never on a day whose bank file cannot be read just now
                sync_flags(con, d, m)
        return owner_queue(con) if days else q
    except Exception:                                        # noqa: BLE001
        return q


S1358_TAPS = {"not_in_bank": ("mode was cash", "mode was card", "paid to another phone"),
              "bank_extra": ("Docterz has it as cash", "Docterz has it as card", "not a patient payment")}


def _s1358_taps(con, r):
    """One tap settles: 'settled — mode was ...' / 'paired with ...' (the day's bank payments, or online entries, that no pass used)."""
    if r["code"] not in S1358_TAPS:
        return ""
    opts = ["settled — %s" % w for w in S1358_TAPS[r["code"]]]
    try:
        p4 = match_day(con, r["business_date"]).get("p4") or {}
        ph = next((b["pharmacy"] for b in p4.get("bank_open", []) if r["code"] == "bank_extra" and b.get("pharmacy")
                   and r["key"] == "bank_extra:%s:%d" % ((b.get("rrn") or "")[-4:], b["amount_p"])), "")
        if ph:
            opts.insert(0, "settled — pharmacy bill %s, paid into the clinic UPI" % ph)
        if r["code"] == "not_in_bank":
            opts += ["paired with ₹%s at %s" % (_r(b["amount_p"]), (b.get("txn_time") or "—")[:5]) for b in p4.get("bank_open", [])][:4]
        else:
            opts += ["paired with ₹%s, ID %s" % (_r(o["amount_p"]), o.get("clinic_id") or "—") for o in p4.get("ours_only", [])][:4]
    except Exception:                                        # noqa: BLE001 -- the mode taps stand without the pairs
        pass
    return ("<form method='post' class='answer'><input type='hidden' name='act' value='reconcile'><input type='hidden' name='flag' value='%d'>%s</form>"
            % (r["id"], " ".join("<button type='submit' class='clear' name='quick' value='%s'>%s</button>"
                                 % (_esc(o), _esc(o[0].upper() + o[1:])) for o in opts)))


def _owner_html(con, ym, msg, u):
'''),
])
s = open(os.path.join(T, "clinic_money.py"), encoding="utf-8").read().rstrip("\n")
s += '''


if __name__ == "__main__":                                   # S1358: python3 clinic_money.py --sync [days]
    import sqlite3
    import sys
    if sys.argv[1:2] == ["--sync"]:
        _c = sqlite3.connect(os.environ.get("FINANCE_DB", "/root/finance/finance.db"), timeout=30)
        _c.row_factory = sqlite3.Row
        _res = money_sync(_c, int(sys.argv[2]) if len(sys.argv) > 2 else 10)
        print("%s S1358 money sync: %d day(s) read, %d open flag(s)" % (_stamp(), len(_res), sum(n for _d, n in _res)))
        _c.close()
'''
open(os.path.join(T, "clinic_money.py"), "w", encoding="utf-8").write(s)

# ------------------------------------------------------------------------------------------------ bhawna_home.py (the alert times)
edit("bhawna_home.py", [
 ('VERSION = "S1354"', 'VERSION = "S1358"  # + S1358 (an alert\'s time reads 14-Dec 20:20)\n# S1354'),
 ("if(x.at){var w=el('span',null,String(x.at));", "if(x.at){var w=el('span',null,dm(x.at));"),
 (" /* S1354: NK's alerts (S1348)", " function dm(v){var m=/^(\\d{4})-(\\d\\d)-(\\d\\d)(?:[T ](\\d\\d:\\d\\d))?/.exec(String(v));return m?m[3]+'-'+['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+m[2]-1]+(m[4]?' '+m[4]:''):String(v);} /* S1358 */\n /* S1354: NK's alerts (S1348)"),
])
print("made")
