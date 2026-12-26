#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""urine_lookback_s1640.py <lab.db> [<finance dir>] -- S1640_LAB_URINE_LOOKBACK (NK Pathology, session 771, 26-Dec-2026; his 06:51-07:02).
READ ONLY. Labmate's bills as lab.db holds them (the lab PC), every month it has: DTH indoor bills (IPD paid, Ayushman, TPA -- a DTH company and an
IPD number) that BOOK a urine test, and whether its values came on that same bill or on a LATER Lab No. of the same IPD -- the gap in days, the later
bill urine-only or not, its amount. Counts only: no patient name; an IPD by its last 4. Nothing is written anywhere; no service is touched."""
import collections
import datetime as dt
import os
import re
import sqlite3
import sys

DB = sys.argv[1]
FIN = sys.argv[2] if len(sys.argv) > 2 else "/root/finance"
URX = re.compile(r"URIN|\bURINE\b|\bR/?M\b.*URIN|\bU\.?R\.?E\b", re.I)
WINDOW = 14


def norm(v):
    s = re.sub(r"\D", "", "%s" % (v or ""))
    return s.lstrip("0") or None


def ipd_key(ipd_no, oth):
    k = norm(ipd_no)
    if k:
        return k
    m = re.search(r"IPD\s*-?\s*(\d+)", "%s" % (oth or ""), re.I)
    return norm(m.group(1)) if m else None


def kind(co):
    co = ("%s" % (co or "")).upper()
    if "AYUSH" in co:
        return "Ayushman"
    if "TPA" in co or "CASHLESS" in co:
        return "TPA"
    if "DTH" in co:
        return "IPD paid"
    return None


def last4(k):
    return "…" + k[-4:] if k else "?"


def main():
    c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=30)
    names = {}
    try:
        sys.path.insert(0, FIN)
        os.environ.setdefault("LAB_DB", DB)
        import lab_journey as J                                            # noqa: PLC0415 -- the test names, as the app reads them
        names = {k: ("%s" % v[0] if isinstance(v, (tuple, list)) else "%s" % v) for k, v in J.test_master(c)[0].items()}
    except Exception as ex:                                                # noqa: BLE001
        print("NOTE the test names could not be read through lab_journey (%s); Labmate's own codes are used" % type(ex).__name__)
    bc = [r[1] for r in c.execute("PRAGMA table_info(bills)")]
    need = {"source", "refno", "bill_date", "srlno", "company", "net", "cancelled"}
    if need - set(bc):
        print("STOP bills has no column %s" % ", ".join(sorted(need - set(bc))))
        return 1
    ipdc = "ipd_no" if "ipd_no" in bc else "NULL"
    othc = "oth_refno" if "oth_refno" in bc else "NULL"
    bills = {}
    for src, ref, bd, srl, co, net, ipd, oth in c.execute(
            "SELECT source, refno, bill_date, srlno, company, net, %s, %s FROM bills WHERE COALESCE(cancelled,0)=0" % (ipdc, othc)):
        k, kd = ipd_key(ipd, oth), kind(co)
        if not k or not kd or not bd:
            continue
        bills[(src, ref)] = {"day": str(bd)[:10], "lab": "%s" % (srl or ""), "kind": kd, "ipd": k, "net": float(net or 0), "codes": set(), "done": set()}
    for src, ref, code in c.execute("SELECT source, refno, code FROM bill_tests"):
        b = bills.get((src, ref))
        if b is not None and code:
            b["codes"].add(code)
    rc = [r[1] for r in c.execute("PRAGMA table_info(lm_results)")]
    if "value" in rc:
        for src, ref, code in c.execute("SELECT source, refno, code FROM lm_results WHERE TRIM(COALESCE(value,''))<>''"):
            b = bills.get((src, ref))
            if b is not None and code:
                b["done"].add(code)
    is_ur = lambda code: bool(URX.search(names.get(code, "")))            # noqa: E731
    def ur_booked(b):
        return [x for x in b["codes"] if is_ur(x)]
    def ur_done(b):
        return any(any(d == x or d.startswith(x) for d in b["done"]) for x in ur_booked(b))
    days = sorted(b["day"] for b in bills.values())
    print("LOOKBACK indoor DTH bills (IPD paid, Ayushman, TPA) on the lab PC: %d, from %s to %s" % (len(bills), days[0] if days else "-", days[-1] if days else "-"))
    if not names:
        print("STOP without the test names a urine test cannot be told; nothing more")
        return 1
    print("URINE TESTS as Labmate names them: %s" % (", ".join(sorted({names[x] for b in bills.values() for x in ur_booked(b)})) or "none"))
    by_ipd = collections.defaultdict(list)
    for key, b in bills.items():
        by_ipd[b["ipd"]].append((b["day"], b["lab"], key))
    for v in by_ipd.values():
        v.sort()
    kinds = collections.Counter(b["kind"] for b in bills.values())
    print("BY KIND %s" % " . ".join("%s %d" % kv for kv in sorted(kinds.items())))
    booked = [(k, b) for k, b in bills.items() if ur_booked(b)]
    same = [x for x in booked if ur_done(x[1])]
    pend = [x for x in booked if not ur_done(x[1])]
    gaps, only, amt, kmatch, follow, used = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), [], set()
    never = 0
    for key, b in pend:
        d0 = dt.date.fromisoformat(b["day"])
        hit = None
        for day, lab, k2 in by_ipd[b["ipd"]]:
            if k2 == key or k2 in used:
                continue
            g = (dt.date.fromisoformat(day) - d0).days
            b2 = bills[k2]
            if 0 <= g <= WINDOW and ur_booked(b2) and (day, lab) > (b["day"], b["lab"]):
                hit = (g, k2)
                break
        if hit is None:
            never += 1
            continue
        g, k2 = hit
        used.add(k2)
        b2 = bills[k2]
        gaps[g if g <= 3 else ("4-7" if g <= 7 else "8-14")] += 1
        only["urine only" if all(is_ur(x) for x in b2["codes"]) else "with other tests"] += 1
        amt["amount 0" if b2["net"] == 0 else "amount > 0"] += 1
        kmatch["same kind" if b2["kind"] == b["kind"] else "kind differs"] += 1
        follow.append((b, b2, g))
    print("URINE BOOKED on an indoor bill (a later urine Lab No. itself not counted): %d . done on that same bill: %d . NOT on that bill: %d"
          % (len(booked) - len(used), len([x for x in same if x[0] not in used]), len(pend)))
    print("  of those, a LATER Lab No. of the same IPD within %d days has urine: %d . none found: %d" % (WINDOW, len(follow), never))
    print("  the gap in days: %s" % " . ".join("%s: %d" % (k, gaps[k]) for k in (0, 1, 2, 3, "4-7", "8-14") if gaps[k]))
    print("  the later bill: %s . %s . %s" % (" / ".join("%s %d" % kv for kv in only.items()), " / ".join("%s %d" % kv for kv in amt.items()),
                                             " / ".join("%s %d" % kv for kv in kmatch.items())))
    pend_keys = {k for k, _b in pend}
    orphan = [b for k, b in bills.items() if k not in used and k not in pend_keys and ur_booked(b) and all(is_ur(x) for x in b["codes"])
              and any(o[2] != k and (o[0], o[1]) < (b["day"], b["lab"]) for o in by_ipd[b["ipd"]])]
    print("URINE-ONLY indoor bills after an earlier bill of the same IPD whose own urine was done or not booked: %d" % len(orphan))
    by_m = collections.Counter(b["day"][:7] for b, _b2, _g in follow)
    print("BY MONTH (later urine Lab Nos): %s" % " . ".join("%s %d" % kv for kv in sorted(by_m.items())))
    print("EXAMPLES (IPD last 4 . kind . booked day, Lab No -> later day, Lab No . gap . later bill)")
    for b, b2, g in sorted(follow, key=lambda x: x[0]["day"], reverse=True)[:12]:
        print("  %s . %s . %s #%s -> %s #%s . %d d . %s, %s" % (last4(b["ipd"]), b["kind"], b["day"], b["lab"], b2["day"], b2["lab"], g,
                                                         "urine only" if all(is_ur(x) for x in b2["codes"]) else "with other tests",
                                                         "Rs 0" if b2["net"] == 0 else "Rs %d" % b2["net"]))
    print("DONE read only -- nothing written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
