#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pack_edit.py -- S1186_PACK_EDITED (08-Dec-2026, Sanjeevni session 655; S653_PACK_STRENGTH_PLAN kit E3 as amended by the owner's rulings
of 08-Dec 06:42-06:48 IST, S654_PACK_EDIT_RULINGS, A-D255; mock-up v1.1 https://claude.ai/artifact/PzM685iq93kSFB5g6ks6Zg).

A MEDICINE'S PACK EDITED IN MARG UNDER THE SAME NAME. Marg's daily stock export (stock_snapshot) gives every item's pack each day; when an
item's pack count changes from one export to the next (a label-only change such as '200ML' / '200ML.' is not a change), it is one case,
judged once and raised once on the alert road (pharm_alert.py, S1185):

  1. A NEW MEDICINE'S FIRST ENTRY CORRECTED -- the item's first purchase bill in Marg is at most pack_edit.new_days (30) days before the
     edit (Amir added it, sale began, the pack was put right afterwards -- the owner's 06:42). Accepted: one information line to him (his
     three places; no phone push, no staff step); a Marg stock jump of the same item over the same days (marg_hand_change, kind 'hand',
     open) is closed as this correction, not a loss -- through the Marg watch's own close (billwatch_act 'hand:<id>' 'close').
  2. AN ESTABLISHED MEDICINE'S PACK EDITED IN PLACE -- the item was bought in Marg earlier than that. The LINVIZ way: him + Amir. Amir's
     step (no button) closes only when Marg's export shows the old item back at its old pack and a new item of the same medicine at the
     new pack.
  3. AN EDIT NO PURCHASE BILL STANDS BEHIND -- the item was never bought in Marg. Him only: Accept, or Ask Amir to check (Amir hears of
     it only on that tap).

The scanned dealer bills carry no pack column (B-0118, JP21965: Pack '—'), so 'on a dealer's bill' is read from Marg's own purchase bills
of the item. The old pack put back after a case 2 or 3 is recorded (case 0), never raised. Orders already count in Marg's current pack. Nothing here edits Marg, orders, returns or touches the order book.

Switch: setting pack_edit.on ('1' on). Off-switch files /root/finance/_off/ALL_OFF and PACK_EDIT_OFF stop the scan. pack_edit.since: edits
before this day are not raised. Writes its own table pack_edit_case, its settings, the alert road's rows through pharm_alert, and (case 1
only) one billwatch_act row per stock jump it explains.
"""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

KIT = "S1186_PACK_EDITED"
KIND = "pack_edit"
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import pharm_alert as PA                                           # noqa: E402 -- the road (S1185), beside this file

LIVE_DB = os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db"))
OFF_DIR = os.environ.get("PACK_EDIT_OFF_DIR", os.path.join(HERE, "_off"))
WHO = "system:S1186"

SCHEMA = (
    "CREATE TABLE IF NOT EXISTS pack_edit_case (id INTEGER PRIMARY KEY, item TEXT NOT NULL, old_pack TEXT, old_n INTEGER NOT NULL, "
    "new_pack TEXT, new_n INTEGER NOT NULL, day_from TEXT NOT NULL, day_to TEXT NOT NULL, first_buy TEXT, last_dealer TEXT, "
    "case_no INTEGER NOT NULL, alert_id INTEGER, hand_ids TEXT NOT NULL DEFAULT '', found_at TEXT NOT NULL, "
    "UNIQUE (item, old_n, new_n, day_to))",
)
SETTINGS = (
    ("pack_edit.on", "1", "S1186: a pack edited in Marg under the same name raised on the alert road -- '1' on, '0' off"),
    ("pack_edit.since", "2026-10-01", "S1186: a pack edit whose new pack first shows before this day is not raised"),
    ("pack_edit.new_days", "30", "S1186: a pack edit within this many days of the item's first purchase bill is a first-entry correction"),
)
CLOCK = None


def now():
    return (CLOCK or dt.datetime.now()).replace(microsecond=0)


def stamp(t=None):
    return (t or now()).isoformat(timespec="seconds")


def iso(d):
    """'dd-mm-yyyy' (stock_snapshot) or 'yyyy-mm-dd' -> 'yyyy-mm-dd'; anything else ''."""
    s = str(d or "").strip()
    if re.match(r"^\d{2}-\d{2}-\d{4}$", s):
        return "%s-%s-%s" % (s[6:10], s[3:5], s[0:2])
    if re.match(r"^\d{4}-\d{2}-\d{2}", s):
        return s[:10]
    return ""


def dmy(s):
    s = iso(s)
    return "%s-%s" % (s[8:10], s[5:7]) if s else ""


def ensure(con):
    for s in SCHEMA:
        con.execute(s)
    for k, v, n in SETTINGS:
        con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, n))
    con.commit()


def setting(con, key, default=""):
    return PA.setting(con, key, default)


def on(con):
    return setting(con, "pack_edit.on", "0").strip() == "1" and PA.on(con)


def _off():
    for name in ("ALL_OFF", "PACK_EDIT_OFF"):
        if os.path.exists(os.path.join(OFF_DIR, name)):
            return name
    return ""


def dealer_word(s):
    w = str(s or "").strip().split()
    return w[0].title() if w else ""


def stem(item):
    """The medicine's name without its pack words: the first two words ('LINVIZ 600 6T' -> 'LINVIZ 600')."""
    return " ".join(str(item or "").upper().split()[:2])


# ====================================================================== what Marg's exports say
def events(con):
    """Every change of an item's pack count between two consecutive stock exports -> [dict(item, old_pack, old_n, new_pack, new_n,
    day_from, day_to)], oldest first. A label change with the same count is not a change."""
    hist = {}
    for as_on, item, pk, n in con.execute("SELECT as_on, item, packing, pack_size FROM stock_snapshot"):
        d = iso(as_on)
        if d and item:
            hist.setdefault(item, []).append((d, pk or "", int(n or 1)))
    out = []
    for item, h in hist.items():
        h.sort()
        for a, b in zip(h, h[1:]):
            if a[2] != b[2]:
                out.append(dict(item=item, old_pack=a[1], old_n=a[2], new_pack=b[1], new_n=b[2], day_from=a[0], day_to=b[0]))
    out.sort(key=lambda e: (e["day_to"], e["item"]))
    return out


def bills_of(con, item, upto):
    """The item's purchase bills in Marg dated on/before `upto` -> [(bill_date, supplier_norm, bill_no)], oldest first, one per bill."""
    return sorted({(r[0], r[1] or "", r[2] or "") for r in con.execute(
        "SELECT bill_date, supplier_norm, bill_no FROM purchase_line WHERE item=? AND bill_date IS NOT NULL AND bill_date<=? "
        "AND COALESCE(direction,'in') <> 'out'", (item, upto))})


def classify(con, ev):
    """-> (case_no, first_buy, last_dealer). 1 = a new medicine's first entry corrected; 2 = an established medicine edited in place;
    3 = no purchase bill stands behind it. (0, recorded by scan: the old pack put back after a case 2 or 3.)"""
    bills = bills_of(con, ev["item"], ev["day_to"])
    if not bills:
        return 3, "", ""
    first = bills[0][0]
    try:
        days = int(setting(con, "pack_edit.new_days", "30") or 30)
    except ValueError:
        days = 30
    young = (dt.date.fromisoformat(ev["day_to"]) - dt.date.fromisoformat(first)).days <= days
    return (1 if young else 2), first, bills[-1][1]


def hand_moves(con, ev):
    """The open, counted Marg stock jumps of this item over the edit's days (a day either side) -> rows."""
    if not PA._table(con, "marg_hand_change"):
        return []
    lo = (dt.date.fromisoformat(ev["day_from"]) - dt.timedelta(days=1)).isoformat()
    hi = (dt.date.fromisoformat(ev["day_to"]) + dt.timedelta(days=2)).isoformat()
    rows = PA._rows(con, "SELECT id, item, day_from, day_to, shift, value_p FROM marg_hand_change WHERE item=? AND kind='hand' "
                         "AND status='open' AND day_to>=? AND day_from<=? ORDER BY id", (ev["item"], lo, hi))
    shut = set()
    if PA._table(con, "billwatch_act"):
        for fk, act in con.execute("SELECT fkey, action FROM billwatch_act WHERE fkey LIKE 'hand:%' ORDER BY id"):
            try:
                rid = int(fk[5:])
            except ValueError:
                continue
            (shut.add if act == "close" else shut.discard)(rid)
    return [r for r in rows if r["id"] not in shut]


MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def span(a, b):
    """'2026-10-05', '2026-10-07' -> '05–07 Oct'; across months '30 Sep–02 Oct'."""
    a, b = iso(a), iso(b)
    if not (a and b):
        return ""
    if a[:7] == b[:7]:
        return "%s–%s %s" % (a[8:10], b[8:10], MON[int(a[5:7]) - 1])
    return "%s %s–%s %s" % (a[8:10], MON[int(a[5:7]) - 1], b[8:10], MON[int(b[5:7]) - 1])


def rs(p):
    try:
        return "Rs %s" % format(abs(int(p)) / 100.0, ",.2f")
    except (TypeError, ValueError):
        return ""


# ====================================================================== raising
def _words(ev, case_no, first_buy, dealer, moves):
    it, o, n = ev["item"], ev["old_n"], ev["new_n"]
    who = (" · %s" % dealer_word(dealer)) if dealer else ""
    if case_no == 1:
        head = "%s%s — first entry in Marg corrected from %d to %d" % (it, who, o, n)
        body = "Accepted: a new medicine (first bill %s) put right in Marg on %s." % (dmy(first_buy), dmy(ev["day_to"]))
        if moves:
            v = sum(int(m["value_p"] or 0) for m in moves)
            body += " The stock jump of %s (%s) was this correction, not a loss." % (
                ", ".join(span(m["day_from"], m["day_to"]) for m in moves), rs(v))
        body += " Orders count it in packs of %d · Amir: nothing to do." % n
        return head, body, [], []
    if case_no == 2:
        head = "%s%s — an established medicine's pack was edited in Marg: %d → %d" % (it, who, o, n)
        body = ("Bought since %s in packs of %d. Amir: put the old medicine back to %d and make the %d-pack a new medicine."
                % (dmy(first_buy), o, o, n))
        step = dict(person="amir", need="marg", title_hi="Marg mein theek kijiye: %s" % it,
                    body_hi="%s%s\nPack %d se %d badla gaya.\nPurani dawa ka pack wapas %d kijiye.\n%d wala pack nayi dawa banaiye."
                            % (it, who, o, n, o, n), buttons=[])
        return head, body, [step], []
    head = "%s — pack changed in Marg %d → %d; no purchase bill stands behind it" % (it, o, n)
    body = "Never bought in Marg, so there is no dealer's bill to check it against."
    return head, body, [], [["accept", "Accept", "main"], ["ask_amir", "Ask Amir to check", "plain"]]


def scan(con, dry=False):
    """Judge every pack edit not yet judged (on/after pack_edit.since) and raise it once -> dict of counts and the cases."""
    out = dict(seen=0, raised=0, held=0, closed_moves=0, cases=[])
    if not on(con):
        return out
    since = iso(setting(con, "pack_edit.since", "2026-10-01")) or "2026-10-01"
    done = {(r[0], r[1], r[2], r[3]) for r in con.execute("SELECT item, old_n, new_n, day_to FROM pack_edit_case")}
    for ev in events(con):
        if ev["day_to"] < since:
            continue
        out["seen"] += 1
        if (ev["item"], ev["old_n"], ev["new_n"], ev["day_to"]) in done:
            continue
        back = con.execute("SELECT id FROM pack_edit_case WHERE item=? AND old_n=? AND new_n=? AND day_to<? AND case_no IN (2, 3) "
                           "ORDER BY id DESC LIMIT 1", (ev["item"], ev["new_n"], ev["old_n"], ev["day_to"])).fetchone()
        if back:                                                   # the old pack put back after a case 2 / 3: the right step, never a new alert
            out["cases"].append(dict(item=ev["item"], case=0, old=ev["old_n"], new=ev["new_n"], day=ev["day_to"], moves=[]))
            if not dry:
                con.execute("INSERT OR IGNORE INTO pack_edit_case (item, old_pack, old_n, new_pack, new_n, day_from, day_to, case_no, found_at) "
                            "VALUES (?,?,?,?,?,?,?,0,?)", (ev["item"], ev["old_pack"], ev["old_n"], ev["new_pack"], ev["new_n"], ev["day_from"],
                                                         ev["day_to"], stamp()))
                con.commit()
            continue
        case_no, first, dealer = classify(con, ev)
        moves = hand_moves(con, ev) if case_no == 1 else []
        head, body, steps, buttons = _words(ev, case_no, first, dealer, moves)
        out["cases"].append(dict(item=ev["item"], case=case_no, old=ev["old_n"], new=ev["new_n"], day=ev["day_to"],
                                 moves=[m["id"] for m in moves]))
        if dry:
            continue
        key = "pack_edit:%s:%d>%d:%s" % (ev["item"], ev["old_n"], ev["new_n"], ev["day_to"])
        data = dict(kit=KIT, case=case_no, old_n=ev["old_n"], new_n=ev["new_n"], old_pack=ev["old_pack"], new_pack=ev["new_pack"],
                    day_from=ev["day_from"], day_to=ev["day_to"], first_buy=first, moves=[m["id"] for m in moves])
        aid, new = PA.raise_alert(con, KIND, key, head, body, item=ev["item"], dealer=dealer, steps=steps, owner_buttons=buttons,
                                  data=data, push=(case_no != 1))
        if aid is None:
            out["held"] += 1
            continue
        t = stamp()
        for m in moves:
            con.execute("INSERT INTO billwatch_act (fkey, action, decision, reason, by_user, at) VALUES (?,?,?,?,?,?)",
                        ("hand:%d" % m["id"], "close", "pack_correction",
                         "S1186: %s pack corrected in Marg %d -> %d (a new medicine's first entry) -- not a loss"
                         % (ev["item"], ev["old_n"], ev["new_n"]), WHO, t))
            out["closed_moves"] += 1
        con.execute("INSERT OR IGNORE INTO pack_edit_case (item, old_pack, old_n, new_pack, new_n, day_from, day_to, first_buy, last_dealer, "
                    "case_no, alert_id, hand_ids, found_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (ev["item"], ev["old_pack"], ev["old_n"], ev["new_pack"], ev["new_n"], ev["day_from"], ev["day_to"], first, dealer,
                     case_no, aid, ",".join(str(m["id"]) for m in moves), t))
        PA._log(con, WHO, aid, None, "pack_edit", "case %d" % case_no)
        con.commit()
        out["raised"] += 1 if new else 0
    return out


# ====================================================================== the road's hooks
def _data(alert):
    return PA._jl(alert.get("data"), {})


def check(con, alert, step):
    """Amir's step (case 2) is right when Marg's newest export shows the item back at its old pack and another item of the same medicine
    at the new pack."""
    d = _data(alert)
    o, n, item = int(d.get("old_n") or 0), int(d.get("new_n") or 0), alert.get("item") or ""
    if not (o and n and item):
        return False
    days = {}
    for as_on, it, pk in con.execute("SELECT as_on, item, pack_size FROM stock_snapshot WHERE item=? OR item LIKE ?",
                                     (item, stem(item) + "%")):
        days.setdefault(iso(as_on), {})[it] = int(pk or 1)
    if not days:
        return False
    last = days[max(days)]
    return last.get(item) == o and any(it != item and stem(it) == stem(item) and k == n for it, k in last.items())


def on_owner(con, alert, code, who):
    if code == "accept":
        PA.note(con, alert["id"], who)
        return "Accepted."
    if code == "ask_amir":
        if con.execute("SELECT 1 FROM pharm_alert_step WHERE alert_id=? AND person='amir'", (alert["id"],)).fetchone():
            return "Amir has it already."
        d = _data(alert)
        con.execute("INSERT INTO pharm_alert_step (alert_id, person, need, title_hi, body_hi, buttons, made_at) VALUES (?,?,?,?,?,?,?)",
                    (alert["id"], "amir", "tap", "Marg mein pack dekhiye: %s" % alert["item"],
                     "Pack %s se %s badla gaya, koi purchase bill nahi.\nDawa dekh kar Marg ka pack sahi kijiye."
                     % (d.get("old_n"), d.get("new_n")), json.dumps([["checked", "Dekh liya, Marg sahi hai", "main"]], ensure_ascii=False),
                     stamp()))
        return "Sent to Amir."
    return "No such button."


PA.register(KIND, check=check, on_owner=on_owner)


# ====================================================================== command line
def main(argv=None):
    import argparse                                                # noqa: PLC0415
    ap = argparse.ArgumentParser(description="a pack edited in Marg under the same name (S1186)")
    ap.add_argument("--db", default=LIVE_DB)
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--ensure", action="store_true")
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db, timeout=30)
    if a.ensure:
        ensure(con)
        print("%s: table and settings there; pack_edit.on=%s since=%s" % (KIT, setting(con, "pack_edit.on"), setting(con, "pack_edit.since")))
        return 0
    if a.scan or a.dry:
        off = _off()
        if off and not a.dry:
            print("%s %s: off (%s)" % (stamp(), KIT, off))
            return 0
        if not PA._table(con, "pack_edit_case"):
            print("%s %s: no table yet" % (stamp(), KIT))
            return 0
        r = scan(con, dry=a.dry)
        if a.dry or r["raised"] or r["held"]:
            print("%s %s scan: %s" % (stamp(), KIT, json.dumps(r, ensure_ascii=False)))
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
