#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pack_newname.py -- S1187_PACK_NEW_NAME (08-Dec-2026, Sanjeevni session 655; S653_PACK_STRENGTH_PLAN kit E2; the owner's 'All ok' 06:42 on
mock-up v1.1 https://claude.ai/artifact/PzM685iq93kSFB5g6ks6Zg and 'Go' 08:57).

A NEW MARG NAME OF THE SAME MEDICINE AT A NEW PACK (Amir did it the right way: LINVIZ 600, strips of 10 -> LINVIZ 600 6T, strips of 6, Kedar's
bill 216 of 17-10). A pair is linked once, by itself, when ALL hold:
  * the new name is the old name with words added ('LINVIZ 600' -> 'LINVIZ 600 6T'; the old name two words or more);
  * the two packs differ (Marg's newest stock export);
  * the old name was bought in Marg from a dealer, and the new name's first purchase bill -- from that same dealer -- comes after the old
    name's last one (the dealer moved from one to the other).
Then:
  * the cards (order_sheet.entries -- so Darpan's tab, the print, the dealer's WhatsApp and the order made) carry a line of the old name as
    the new name, its quantity turned into the new packs (rounded up: 3 strips of 10 = 30 tablets -> 5 strips of 6), the rate per new pack;
    a quantity Darpan or reception edits on that line is kept under the new name;
  * one information alert to him (the alert road, S1185): his three places, Noted, and 'Undo link' -- the cards go back to the old name.
    Amir: nothing (Marg is not edited). No phone push.
Switch: setting packname.on ('1' on). Off or any fault: the cards exactly as before. Writes its own table pack_link and its settings,
and the alert road's rows through pharm_alert.
"""
import datetime as dt
import json
import math
import os
import re
import sqlite3
import sys

KIT = "S1187_PACK_NEW_NAME"
KIND = "pack_new_name"
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import pharm_alert as PA                                           # noqa: E402 -- the road (S1185), beside this file

LIVE_DB = os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db"))
OFF_DIR = os.environ.get("PACKNAME_OFF_DIR", os.path.join(HERE, "_off"))
WHO = "system:S1187"
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS pack_link (id INTEGER PRIMARY KEY, old_item TEXT NOT NULL, new_item TEXT NOT NULL, old_n INTEGER NOT NULL, "
    "new_n INTEGER NOT NULL, old_pack TEXT, new_pack TEXT, dealer TEXT, bill_no TEXT, bill_date TEXT, old_stock REAL, made_at TEXT NOT NULL, "
    "made_by TEXT NOT NULL, alert_id INTEGER, undone_at TEXT, undone_by TEXT, UNIQUE (old_item, new_item))",
)
SETTINGS = (("packname.on", "1", "S1187: a new Marg name of the same medicine at a new pack linked on the cards -- '1' on, '0' off"),)
CLOCK = None


def now():
    return (CLOCK or dt.datetime.now()).replace(microsecond=0)


def stamp(t=None):
    return (t or now()).isoformat(timespec="seconds")


def iso(d):
    s = str(d or "").strip()
    if re.match(r"^\d{2}-\d{2}-\d{4}$", s):
        return "%s-%s-%s" % (s[6:10], s[3:5], s[0:2])
    return s[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", s) else ""


def dmy(s):
    s = iso(s)
    return "%s-%s" % (s[8:10], s[5:7]) if s else ""


def ensure(con):
    for s in SCHEMA:
        con.execute(s)
    for k, v, n in SETTINGS:
        con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, n))
    con.commit()


def on(con):
    return PA._table(con, "pack_link") and PA.setting(con, "packname.on", "0").strip() == "1"


def _off():
    for name in ("ALL_OFF", "PACKNAME_OFF"):
        if os.path.exists(os.path.join(OFF_DIR, name)):
            return name
    return ""


def dealer_word(s):
    w = str(s or "").strip().split()
    return w[0].title() if w else ""


# ====================================================================== finding the pairs
def packs_now(con):
    """{item: (pack_size, packing, qty)} from Marg's newest stock export of each item."""
    out = {}
    for as_on, it, n, pk, q in con.execute("SELECT as_on, item, pack_size, packing, qty FROM stock_snapshot"):
        d = iso(as_on)
        if it and d and (it not in out or out[it][0] < d):
            out[it] = (d, int(n or 1), pk or "", q)
    return {k: v[1:] for k, v in out.items()}


def pairs(con):
    """-> [dict(old_item, new_item, old_n, new_n, old_pack, new_pack, dealer, bill_no, bill_date, old_stock)] by the rule above."""
    pk = packs_now(con)
    buys = {}
    for it, bd, sn, bn in con.execute("SELECT item, bill_date, supplier_norm, bill_no FROM purchase_line WHERE bill_date IS NOT NULL"):
        buys.setdefault(it, set()).add((bd, sn or "", bn or ""))
    names = sorted(set(pk) | set(buys))
    out = []
    for y in names:
        if len(y.split()) < 2 or y not in buys or y not in pk:
            continue
        for x in names:
            if x == y or not x.startswith(y + " ") or x not in buys or x not in pk or pk[x][0] == pk[y][0]:
                continue
            by, bx = sorted(buys[y]), sorted(buys[x])
            first = bx[0]
            if not any(b[1] == first[1] for b in by) or first[0] <= by[-1][0]:
                continue
            out.append(dict(old_item=y, new_item=x, old_n=pk[y][0], new_n=pk[x][0], old_pack=pk[y][1], new_pack=pk[x][1], dealer=first[1],
                            bill_no=first[2], bill_date=first[0], old_stock=pk[y][2]))
    return out


def links(con):
    """{old_item: row} of the links in force."""
    if not on(con):
        return {}
    return {r["old_item"]: r for r in PA._rows(con, "SELECT * FROM pack_link WHERE undone_at IS NULL")}


def scan(con, dry=False):
    out = dict(found=0, linked=0, held=0, pairs=[])
    if not on(con):
        return out
    known = {(r[0], r[1]) for r in con.execute("SELECT old_item, new_item FROM pack_link")}
    for p in pairs(con):
        out["found"] += 1
        if (p["old_item"], p["new_item"]) in known:
            continue
        out["pairs"].append("%s -> %s" % (p["old_item"], p["new_item"]))
        if dry:
            continue
        who = dealer_word(p["dealer"])
        head = "%s → %s · %s — strip changed %d → %d from bill %s (%s)" % (p["old_item"], p["new_item"], who, p["old_n"], p["new_n"],
                                                                          p["bill_no"], dmy(p["bill_date"]))
        try:
            left = float(p["old_stock"] or 0)
        except (TypeError, ValueError):
            left = 0.0
        body = ("Linked: orders, Darpan's print and dealer messages now use %s. %s · Amir: nothing to do."
                % (p["new_item"], "No old %d-packs left in Marg" % p["old_n"] if left <= 0 else
                   "%g old %d-packs still in Marg under %s" % (left, p["old_n"], p["old_item"])))
        key = "pack_new_name:%s>%s" % (p["old_item"], p["new_item"])
        aid, new = PA.raise_alert(con, KIND, key, head, body, item=p["new_item"], dealer=p["dealer"], steps=[],
                                  owner_buttons=[["undo", "Undo link", "plain"]], data=dict(kit=KIT, **p), push=False)
        if aid is None:
            out["held"] += 1
            continue
        con.execute("INSERT OR IGNORE INTO pack_link (old_item, new_item, old_n, new_n, old_pack, new_pack, dealer, bill_no, bill_date, old_stock, "
                    "made_at, made_by, alert_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (p["old_item"], p["new_item"], p["old_n"], p["new_n"], p["old_pack"], p["new_pack"], p["dealer"], p["bill_no"], p["bill_date"],
                     p["old_stock"], stamp(), WHO, aid))
        PA._log(con, WHO, aid, None, "linked", "%s -> %s" % (p["old_item"], p["new_item"]))
        con.commit()
        out["linked"] += 1 if new else 0
    return out


# ====================================================================== the cards
def convert(con, cards, edits=None):
    """order_sheet.entries' cards with every line of a linked old name turned into the new name and packs (a draft's lines never: they are
    an order already). edits(src, ref) -> {item: {qty, removed}} (order_sheet._edits) for a quantity kept under the new name.
    -> the cards (new dicts where changed)."""
    lk = links(con)
    if not lk:
        return cards
    out = []
    for c in cards:
        if not any(l.get("src") != "draft" and l.get("item") in lk for l in c.get("lines") or []):
            out.append(c)
            continue
        lines = []
        for l in c["lines"]:
            k = lk.get(l.get("item")) if l.get("src") != "draft" else None
            if k is None:
                lines.append(l)
                continue
            on_n, nn = int(l.get("pack_size") or k["old_n"] or 1), int(k["new_n"] or 1)
            packs = int(l.get("qty") or 0) + (1 if (l.get("strip") and int(l.get("loose") or 0)) else 0)
            units = packs * (on_n if l.get("strip") else 1)
            q = int(math.ceil(units / float(nn))) if units > 0 else 0
            e = ((edits(l.get("src"), l.get("ref")) if edits else {}) or {}).get(k["new_item"]) or {}
            if e.get("removed"):
                continue
            if e.get("qty") is not None:
                q = int(e["qty"])
            rate = int(round(int(l.get("rate_p") or 0) * nn / float(on_n))) if on_n else int(l.get("rate_p") or 0)
            n = dict(l, item=k["new_item"], qty=q, loose=0, strip=1 if nn > 1 else 0, pack_size=nn, packing=k["new_pack"] or l.get("packing"),
                     rate_p=rate, s1187_from="%s %dx%d" % (k["old_item"], packs, on_n))
            lines.append(n)
        out.append(dict(c, lines=lines))
    return out


# ====================================================================== the road's hook: his Undo
def on_owner(con, alert, code, who):
    if code != "undo":
        return "No such button."
    d = PA._jl(alert.get("data"), {})
    con.execute("UPDATE pack_link SET undone_at=?, undone_by=? WHERE old_item=? AND new_item=? AND undone_at IS NULL",
                (stamp(), str(who or ""), d.get("old_item"), d.get("new_item")))
    PA.note(con, alert["id"], who)
    return "Link undone: the cards use %s again." % d.get("old_item")


PA.register(KIND, on_owner=on_owner)


def main(argv=None):
    import argparse                                                # noqa: PLC0415
    ap = argparse.ArgumentParser(description="a new Marg name of the same medicine at a new pack (S1187)")
    ap.add_argument("--db", default=LIVE_DB)
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--ensure", action="store_true")
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db, timeout=30)
    if a.ensure:
        ensure(con)
        print("%s: table and settings there; packname.on=%s" % (KIT, PA.setting(con, "packname.on")))
        return 0
    if a.scan or a.dry:
        off = _off()
        if off and not a.dry:
            print("%s %s: off (%s)" % (stamp(), KIT, off))
            return 0
        if not PA._table(con, "pack_link"):
            print("%s %s: no table yet" % (stamp(), KIT))
            return 0
        r = scan(con, dry=a.dry)
        if a.dry or r["linked"] or r["held"]:
            print("%s %s scan: %s" % (stamp(), KIT, json.dumps(r, ensure_ascii=False)))
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
