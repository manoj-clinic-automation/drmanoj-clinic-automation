#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_master.py -- S1445_LAB_TESTS_PACKAGES (NK Pathology, session 732, 18-Dec-2026; his 07:19 "proceed with the build in a way you have suggested" on the
canvas 'Tests and packages', QCLs37HnppmLXpRdS7Am15, screens 1, 1b, 1c). First made as S1432, withdrawn and never installed: a package's MRP charged a
group of tests again when its tests stood beside it (F-2280). Here one test is charged and counted once.

ONE page, /finance/lab/tests: every test with its rate, its cost, sample and report time, and every package beside them. A package's MRP is the total of
its tests' rates -- worked out here, never typed. The two old short addresses (/finance/lab/rates, /finance/lab/packages) open it too; their old pages
stand at ?old=1, and the full page /finance/lab/masters as it was.

THE STORE is the one that was there: lab.db's lab_answer, one row a save with who, when and the old value; nothing is ever overwritten.
  m_rate  the rate, on every key the test has (so the Estimate, the test search, Labmate's and the website's lists follow by themselves)
  m_test  NEW: a test's card {v, q, k, f, w, no, h, how, tell, back, n, mem, on, pan, free, ok}; on 0 = not in use, pan 1 = only inside a panel, no rate
  m_cost  NEW: what a test costs NK, field now (today's machines) / em (with the EM200). For him and Dr Bhawna alone
  m_sw    NEW: a package not in use, key pkg:<name> / mka:<name>
  m_tat   the report time under Labmate's name of the test (the journey's and the Estimate's own rule reads it)
  m_pkg / m_mka  a package / a set, as before; m_pkg's mrp is written by sync() alone
lab_costs.py holds the costs page and the monthly expenses. lab_masters_page stays the engine (Labmate's charges, the card, the website, the outputs); this file
must be mounted BEFORE it. If this file does not mount, the old pages stand as they were. Labmate is never written.
S1478 (18-Dec-2026, his 20:09): a test that Labmate has under a second name stands here once (TL.TWINS, t['twin']); the report times nobody has given are
asked for in the list itself; the page is kept ready while nothing it shows has changed."""
import datetime as dt
import functools
import json
import os
import re
import sys

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_masters_page as P                                               # noqa: E402
import lab_test_list as TL                                                 # noqa: E402

KIT = "S1445_LAB_TESTS_PACKAGES"
PAGE = "/finance/lab/tests"
OTHER, OLD = "Others", "In Labmate, not used in two years"
VIALS = ("EDTA", "Plain", "Fluoride", "Citrate", "Serum", "Urine cup", "Other")
KEEP = ("Room", "Fridge", "Frozen")
LABS = ("NK", "Agilus", "MDC", "Charak")
IMAGING = ("G15", "G16", "G22", "G26", "G29")                                                         # X-ray, ultrasound, CT ... templates (S668): not the lab's
SYNC = "MRP = the total of the rates"
P.KINDS = tuple(P.KINDS) + ("m_test", "m_cost", "m_sw")
CARD = ("v", "q", "k", "f", "w", "no", "h", "ok", "how", "tell", "back", "n", "mem", "on", "pan")
MODES = ("now", "em")


def _js(v):
    try:
        x = json.loads(v) if v else None
    except (TypeError, ValueError):
        return None
    return x if isinstance(x, dict) else None


def _journey():
    import lab_journey as J
    return J


def _clean(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def _day(at):
    try:
        d = dt.date.fromisoformat(str(at)[:10])
        return "%d %s" % (d.day, d.strftime("%b"))
    except ValueError:
        return str(at)[:10]


# ------------------------------------------------------------------------------------------------------------- the list
def master(c, m5=None):
    """{"tests": [...], "packs": [...], "by": id -> test, "names": a name -> test ids, "ver": the newest save}. A test:
    id, name, group, words, rate (None = no rate, 0 = no charge), hint, v q k f w no h, ok, keys (where its rate is written), lm (Labmate's names)."""
    m5, ans = m5 or P.model5(c), P.answers(c)
    m, rows = m5["m"], m5["by_key"]
    other = dict((t["key"], t) for t in m["tests"])
    try:
        J = _journey()
        lm_names, days = J.test_master(c)
        agreed = J.tat_rules(c)[0]
    except Exception:                                                      # noqa: BLE001 -- the page stands without the journey
        J, lm_names, days, agreed = None, {}, {}, {}
    tests, by, names, took = [], {}, {}, set()
    rate_of = lambda k: P.num((ans.get(("m_rate", k, "rate")) or {}).get("value"))                        # noqa: E731

    def now(keys):
        for k in keys:                                                     # a decided rate, the first key leads
            v = rate_of(k)
            if v:
                return v
        for k in keys:
            r = rows.get(k)
            v = (r or {}).get("rate") or (r or {}).get("lm")
            if v:
                return v
        for k in keys:
            t = other.get(k) or {}
            v = t.get("card") or t.get("web")
            if v and v > 1:
                return v
        return None

    def add(name, group, words, keys, hint, smp, w, no, h, ok, old=0):
        lms = []
        for k in keys:
            r = rows.get(k) or {}
            code = r.get("code5") or (k[3:] if k.startswith("lm:") else "")
            nm = r.get("lm_name") or lm_names.get(code) or (m5["by_code"].get(code) or {}).get("name")
            if nm and code and _clean(nm) not in [x[1] for x in lms]:
                lms.append((code, _clean(nm)))
        d = _js((ans.get(("m_test", keys[0], "card")) or {}).get("value")) or {}
        rate = 0 if d.get("free") else now(keys)
        t = {"id": keys[0], "name": name, "group": group, "words": words, "keys": keys, "rate": rate, "hint": hint if rate is None else None, "lm": lms,
             "v": d.get("v", smp[0]), "q": d.get("q", smp[1]), "k": d.get("k", smp[2]), "f": int(d.get("f", smp[3]) or 0), "w": d.get("w", w), "no": d.get("no", no),
             "ok": int(d.get("ok", ok) or 0), "old": old, "on": int(d.get("on", 1)), "pan": int(d.get("pan", 1 if keys[0] in TL.PANEL_ONLY else 0)),
             "n": int(P.num(d.get("n")) or TL.COUNT.get(keys[0], 1)), "mem": d.get("mem", TL.INSIDE.get(keys[0], "")), "store": lms[0][1] if lms else name}
        t.update((x, d.get(x, (TL.NOTES.get(keys[0]) or {}).get(x, ""))) for x in ("how", "tell", "back"))
        if t["pan"]:
            t["hint"] = None
        t["cost"] = {}
        for md, start in zip(MODES, (TL.COST_NOW, TL.COST_EM200)):
            o = ans.get(("m_cost", keys[0], md))
            v = P.num(o["value"]) if o else None                           # cleared: the starting figure again
            t["cost"][md] = start.get(keys[0]) if v is None else v
            t["cost"][md + "_by"] = None if v is None else o.get("note") or "Typed on %s." % _day(o["at"])      # S1723: its own source
        hh = P.num(d.get("h"))
        if hh is None and h is None and J is not None:
            hh = J.hours_of(lms[0][1] if lms else name, days.get(lms[0][0]) if lms else None, agreed)
        t["h"] = hh if hh is not None else (h if h is not None else 3.0)
        tests.append(t)
        by[t["id"]] = t
        return t

    claimed = set(k for x in TL.LIST for k in x[3].split("|"))
    words_of, more = {}, {}                                                # a row of the rates page whose key is not in the list, but whose name is
    for x in TL.LIST:
        for n in [x[0]] + x[4].split("|") + [k for k in x[3].split("|") if ":" not in k]:
            if n:
                words_of.setdefault(P.norm(n), x[3].split("|")[0])
    for r in m5["rows"] + m5["profs"]:
        if r["key"] not in claimed:
            i = next((words_of[P.norm(n)] for n in (r.get("lm_name"), r["name"]) if n and P.norm(n) in words_of), None)
            if i:
                more.setdefault(i, []).append(r["key"])
    for name, group, words, ks, _o, hint, smp, w, no, h, ok in TL.LIST:
        keys = ks.split("|")
        keys = keys[:1] + more.get(keys[0], []) + keys[1:]
        took.update(keys)
        add(name, group, words, keys, hint, smp, w, no, h, ok)
    for t in tests:                                                        # S1478: Labmate's second entries of the same test
        t["twin"] = [(k, _clean((m5["by_code"].get(k) or {}).get("name") or lm_names.get(k))) for k in TL.TWINS.get(t["id"], ()) if k in m5["by_code"] or k in lm_names]
        took.update("lm:" + k for k, _n in t["twin"])
    sets = set(P.MKA_LABMATE.values()) | set(x["code"] for x in m5.get("lm_mka") or [] if x["code"] not in P.NOT_SETS)
    for r in m5["rows"] + m5["profs"]:                                     # nothing of the rates page is ever left out
        if r["key"] not in took and r["key"] not in TL.SKIP and r["code5"] not in sets:
            took.add(r["key"])
            add(_clean(r.get("lm_name") or r["name"]), OTHER, "", [r["key"]], None, ("Other", "", "Room", 0), "NK", "", None, 0)
    for t in m["tests"]:
        if t["key"] not in took and t["key"] not in TL.SKIP and t.get("lm_code") not in P.NOT_DONE and (t.get("card") or (t.get("web") or 0) > 1 or t.get("agreed")):
            took.add(t["key"])
            add(_clean(t["name"]), OTHER, "", [t["key"]], None, ("Other", "", "Room", 0), "NK", "", None, 0)
    # the names a package may call a test by: the list's own word first, then its name, Labmate's, the card's and the website's
    for x in TL.LIST:
        for n in x[4].split("|"):
            if n:
                names.setdefault(P.norm(n), x[3].split("|")[0])
    for t in tests:
        names.setdefault(P.norm(t["name"]), t["id"])
    for t in tests:
        for k in t["keys"]:
            for n in (k if not k.startswith(("lm:", "x:")) else "", (other.get(k) or {}).get("name"), (other.get(k) or {}).get("web_name"), (rows.get(k) or {}).get("name")):
                if n:
                    names.setdefault(P.norm(n), t["id"])
        for _c, n in t["lm"] + t.get("twin", []):
            names.setdefault(P.norm(n), t["id"])
    for code, x in sorted(m5["by_code"].items()):                          # Labmate's other priced tests: found by the search box alone
        k = "lm:" + code
        if k in by or k in took or x["kind"] == "package" or x.get("off") or not x.get("rate") or code[:3] in IMAGING or code in P.NOT_DONE or P.norm(x["name"]) in names:
            continue
        t = add(_clean(x["name"]), OLD, "", [k], None, ("Other", "", "Room", 0), "NK", "", None, 0, 1)
        if rate_of(k) is None and t["rate"] is None:
            t["rate"] = x["rate"]
        names.setdefault(P.norm(x["name"]), k)
    both = dict((P.norm(k), [names[P.norm(n)] for n in v]) for k, v in TL.BOTH.items())

    def ids(tests_):
        out = []
        for n in tests_ or []:
            n = lm_names.get(str(n).strip(), n) if re.match(r"^G\d\d", str(n).strip()) else n
            k = P.norm(n)
            xs = both.get(k) or ([names[k]] if k in names else None)
            if xs is None:                                                 # a word nobody knows: kept, shown, without a rate
                t = add(_clean(n), OTHER, "", ["n:" + k], None, ("Other", "", "Room", 0), "NK", "", None, 0)
                names[k] = t["id"]
                xs = [t["id"]]
            out += [x for x in xs if x not in out]
        return out

    packs = []
    for d in m["pkgs"]:
        v = d.get("now") or {}
        packs.append({"kind": "pkg", "key": d["key"], "name": P._p_name(d["key"]), "section": d.get("section") or "", "tests": ids(v.get("tests")), "price": P.num(v.get("offer")),
                      "mrp": P.num(v.get("mrp")), "ok": bool(d.get("agreed")), "added": bool(d.get("added"))})
    for d in m5["mka"]:
        v = d.get("v") or {}
        packs.append({"kind": "mka", "key": d["key"], "name": P._p_name(d["key"]), "section": "", "tests": ids(v.get("tests")), "price": P.num(v.get("rate")), "mrp": None,
                      "ok": bool(d.get("verified")), "added": bool(v.get("added")), "from": v.get("from") or d.get("from_lm")})
    for p in packs:
        p["on"] = 0 if (ans.get(("m_sw", p["kind"] + ":" + p["key"], "on")) or {}).get("value") == "0" else 1
    line = dict((P._sq(x[0]), i) for i, x in enumerate(TL.SEED_PACKS))         # the drawing's order: the Screens first; what came later stands after
    packs.sort(key=lambda p: line.get(P._sq(p["key"]), 999))
    ver = c.execute("SELECT COALESCE(MAX(id),0) FROM lab_answer").fetchone()[0] if P._has(c, "lab_answer") else 0
    return {"tests": tests, "packs": packs, "by": by, "names": names, "ver": ver, "ans": ans, "m5": m5}


# one test is charged, counted and paid for once. The page's own script has the same four rules (incl, sum, count, cost); walk_s1445 holds the two equal.
def incl(ids, by):
    """({test: why it is not charged by itself}, the panels that are charged, the panels charged because all their tests stand there one by one, the
    tests that are part of another test's rate but are still tests of their own)"""
    out, cov = {}, set()
    ps = [x for x in ids if x in TL.PANELS]
    act = []
    for i, p in enumerate(ps):
        mine = set(TL.PANELS[p])
        q = next((q for j, q in enumerate(ps) if q != p and mine <= set(TL.PANELS[q]) and (len(TL.PANELS[q]) > len(mine) or j < i)), None)
        if q:
            out[p] = q
        else:
            act.append(p)
    for p in act:
        for x in TL.PANELS[p]:
            if x in ids:
                out.setdefault(x, p)
    for a, xs in TL.COVER.items():
        if a in ids:
            for x in xs:
                if x in ids and x not in out:
                    out[x] = a
                    cov.add(x)
    ex = []
    for p in TL.WHOLE:
        if p in by and p not in ids and all(x in ids for x in TL.PANELS[p] if x in by and not by[x]["pan"]):
            ex.append(p)
            for x in TL.PANELS[p]:
                if x in ids:
                    out.setdefault(x, p)
    return out, act, ex, cov


def twice(act):
    """{test: how many times too often} of the tests that stand in two charged panels"""
    n = {}
    for p in act:
        for x in TL.PANELS[p]:
            n[x] = n.get(x, 0) + 1
    return dict((x, k - 1) for x, k in n.items() if k > 1)


def total(ids, by):
    """(the total of the rates, how many have none)"""
    out, act, ex, _cov = incl(ids, by)
    s = miss = 0
    for x in [x for x in ids if x not in out and not by[x]["pan"]] + ex:
        r = by[x]["rate"]
        miss += r is None
        s += r or 0
    dup = twice(act)
    part = set(x for a in dup for x in TL.COVER.get(a, ()))
    for x, k in dup.items():
        if x in by and x not in part and not by[x]["pan"]:
            s -= k * (by[x]["rate"] or 0)
    return s, miss


def _left(ids, by):
    """the tests to count or to pay for: what stands inside a panel goes out, four lipids one by one become the profile"""
    out, _act, ex, cov = incl(ids, by)
    return [x for x in ids if x not in out or x in cov] + ex


def count(ids, by):
    """how many tests, as a patient counts them"""
    u = set()
    for x in _left(ids, by):
        if x in TL.PANELS and x not in TL.COUNT:
            u.update(TL.PANELS[x])
        elif by[x]["n"] > 1:
            u.update("%s#%d" % (x, i) for i in range(by[x]["n"]))
        else:
            u.add(x)
    return len(u)


def cost(ids, by, mode="now"):
    """(what the tests cost NK, [tests without a cost], [tests whose cost is still to be confirmed])"""
    u = []
    for x in _left(ids, by):
        for y in TL.PANELS[x] if x in TL.PANELS and by[x]["cost"][mode] is None else [x]:
            if y not in u:
                u.append(y)
    ask = TL.COST_ASK if mode == "now" else TL.COST_ASK_EM200
    val = lambda y: by[y]["cost"][mode] if y in by else None                                              # noqa: E731
    return sum(val(y) or 0 for y in u), [y for y in u if val(y) is None], [y for y in u if y in ask and y in by and not by[y]["cost"][mode + "_by"]]


def estimate_rates(c=None):
    """The Estimate's list: as it was, and every test of the master that has a rate and was not on it (a biopsy, LDH, the tests that go out)."""
    own = c is None
    c = P.con_ro() if own else c
    try:
        m5 = P.model5(c)
        est = list(m5["est"])
        try:
            have, nm = set(e["code"] for e in est), set(P.norm(e["name"]) for e in est)
            rows, M = m5["by_key"], master(c, m5)
            no = set("%s:%s" % (p["kind"].upper(), p["key"]) for p in M["packs"] if not p["on"])
            for t in M["tests"]:                                           # not in use, or only inside a panel: never offered by itself
                if t["pan"] or not t["on"]:
                    no.update([rows[k]["code5"] for k in t["keys"] if k in rows] + [k[3:] for k in t["keys"] if k.startswith("lm:")])
                no.update(k for k, _n in t.get("twin", []) if t["rate"])     # S1478: offered once, at the rate of the list
            est = [e for e in est if e["code"] not in no]
            for t in M["tests"]:
                codes = [rows[k]["code5"] for k in t["keys"] if k in rows] + [k[3:] for k in t["keys"] if k.startswith("lm:")]
                if t["old"] or t["pan"] or not t["on"] or not t["rate"] or t["id"].startswith("n:") or any(x in have for x in codes) or P.norm(t["name"]) in nm:
                    continue
                est.append({"code": "T:" + t["id"], "name": t["name"], "rate": t["rate"], "kind": "test", "how": "the test master", "fasting": bool(t["f"])})
        except Exception:                                                  # noqa: BLE001 -- the Estimate never falls with this page
            pass
        return est
    finally:
        if own:
            c.close()


# ------------------------------------------------------------------------------------------------------------- saving
def _put(c, kind, key, field, value, old, who, note, via="master"):
    c.execute("INSERT INTO lab_answer (kind, key, field, value, old, who, at, via, status, note) VALUES (?,?,?,?,?,?,?,?,?,?)",
              (kind, key, field, value, old, who, P.stamp(), via, None, note))


def _pkg_rows(M, who_note=SYNC):
    """[(key, new value, old value)] of the confirmed packages whose stored MRP (or a name that means two tests) is not what the list says."""
    out = []
    for p in M["packs"]:
        a = M["ans"].get(("m_pkg", p["key"], "all")) if p["kind"] == "pkg" else None
        v = _js((a or {}).get("value"))
        if not v or not v.get("tests"):
            continue
        s, miss = total(p["tests"], M["by"])
        new = dict(v)
        if any(P.norm(n) in [P.norm(x) for x in TL.BOTH] for n in v["tests"]):
            new["tests"] = [M["by"][i]["store"] for i in p["tests"]]
        if not miss:
            new["mrp"] = s if s >= (P.num(v.get("offer")) or 0) else None
        if new != v:
            out.append((p["key"], json.dumps(new, ensure_ascii=False), a["value"]))
    return out


def sync(who, note=SYNC):
    """Every confirmed package's MRP = the total of its tests' rates. A package with a test without a rate keeps the MRP it has."""
    c = P.con_rw()
    try:
        rows = _pkg_rows(master(c))
        for k, v, old in rows:
            _put(c, "m_pkg", k, "all", v, old, who, note)
        c.commit()
        return len(rows)
    finally:
        c.close()


def _rate(v):
    x = P.num(v)
    return x if x is not None and (x == 0 or 1 <= x <= 200000) else None


def _card(j):
    """A test's card as the page sends it -> (card, what is wrong)."""
    v, k, w = str(j.get("v") or ""), str(j.get("k") or ""), str(j.get("w") or "")
    if v not in VIALS or k not in KEEP or w not in LABS:
        return None, "the sample or the place"
    h = P.num(j.get("h"))
    if h is None or not (0 < h <= 24 * 60):
        return None, "the report time"
    return {"v": v, "q": _clean(j.get("q"))[:40], "k": k, "f": 1 if j.get("f") else 0, "w": w, "no": _clean(j.get("no"))[:20] if w != "NK" else "", "h": h, "ok": 1 if j.get("ok") else 0,
            "how": _clean(j.get("how"))[:300], "tell": _clean(j.get("tell"))[:300], "back": _clean(j.get("back"))[:80], "mem": _clean(j.get("mem"))[:600],
            "n": max(1, min(99, int(P.num(j.get("n")) or 1))), "on": 1 if j.get("on") else 0, "pan": 1 if j.get("pan") else 0}, None


def save(j, who):
    """All or nothing. {ver, rates: {id: '350'}, cards: {id: {...}}, costs: {id: {now, em}}, packs: [{kind, key, new, name, tests, price, on}]} -> (answer, code)"""
    rates, cards, packs, costs = (j.get(k) for k in ("rates", "cards", "packs", "costs"))
    costs = {} if costs is None else costs
    if (not isinstance(rates, dict) or not isinstance(cards, dict) or not isinstance(packs, list) or not isinstance(costs, dict) or len(packs) > 200 or
            len(rates) + len(cards) + len(packs) + len(costs) == 0):
        return P._bad("Nothing to save.")
    c = P.con_rw()
    try:
        c.execute("BEGIN IMMEDIATE")
        M = master(c)
        by, ans = M["by"], M["ans"]
        ver = int(P.num(j.get("ver")) or 0)
        newer = lambda kind, k, f: (ans.get((kind, k, f)) or {}).get("id", 0) > ver                       # noqa: E731
        stale = "This was changed by someone else a moment ago. Open the page again; nothing is saved."
        todo, n_r = [], 0
        for i, v in rates.items():
            t, x = by.get(i), _rate(v)
            if t is None or x is None:
                return P._bad("%s: type the rate in rupees." % (t["name"] if t else "A test"))
            if any(newer("m_rate", k, "rate") for k in t["keys"]):
                return P._bad(stale, 409)
            free = ans.get(("m_test", t["id"], "card"))
            fv = _js((free or {}).get("value")) or {}
            if x == 0 or fv.get("free"):
                cards.setdefault(i, None)
            if x:
                for k in _known(t, M["m5"]):
                    o = ans.get(("m_rate", k, "rate"))
                    todo.append(("m_rate", k, "rate", ("%.2f" % x).rstrip("0").rstrip("."), o["value"] if o else None, "typed"))
            t["rate"] = x
            n_r += 1
        for i, d in cards.items():
            t = by.get(i)
            if t is None:
                return P._bad("Unknown test.")
            o = ans.get(("m_test", i, "card"))
            if newer("m_test", i, "card"):
                return P._bad(stale, 409)
            was = dict((k, t[k]) for k in CARD)
            if d is None:
                d = dict(was)
            else:
                d, bad = _card(d if isinstance(d, dict) else {})
                if bad:
                    return P._bad("%s: %s is not complete." % (t["name"], bad))
            if t["rate"] == 0:
                d["free"] = 1
            todo.append(("m_test", i, "card", json.dumps(d, ensure_ascii=False), o["value"] if o else None, None))
            if d["h"] != was["h"]:
                J = _journey()
                for _code, nm in t["lm"] or [("", t["name"])]:
                    kk = J.norm_name(nm)
                    oo = c.execute("SELECT value FROM lab_answer WHERE kind='m_tat' AND key=? AND field='time' AND status IS NULL ORDER BY id DESC LIMIT 1", (kk,)).fetchone()
                    todo.append(("m_tat", kk, "time", "%g h" % d["h"], oo[0] if oo else None, "from the test master"))
        for i, d in costs.items():
            t = by.get(i)
            if t is None or not isinstance(d, dict) or not set(d) <= set(MODES):
                return P._bad("Unknown test.")
            for md, v in d.items():
                x = P.num(v) if str(v or "").strip() else None
                if (x is None and str(v or "").strip()) or (x is not None and not 0 <= x <= 50000):
                    return P._bad("%s: type its cost in rupees." % t["name"])
                if newer("m_cost", i, md):
                    return P._bad(stale, 409)
                o = ans.get(("m_cost", i, md))
                todo.append(("m_cost", i, md, "" if x is None else ("%.2f" % x).rstrip("0").rstrip("."), o["value"] if o else None, None))
        taken, at = P._taken_names(M["m5"]), dict(((p["kind"], p["key"]), p) for p in M["packs"])
        for q in packs:
            q = q if isinstance(q, dict) else {}
            ts, price = list(dict.fromkeys(str(x) for x in q.get("tests") or [])), P.num(q.get("price"))
            if q.get("new"):
                name = _clean(q.get("name"))[:80]
                if len(name) < 3:
                    return P._bad("Type the new package's name.")
                if P._sq(name) in taken:
                    return P._bad("%s: a package or set of this name is already there." % name)
                taken.add(P._sq(name))
                kind, key, p = "pkg", name, None
            else:
                kind, key = str(q.get("kind") or ""), str(q.get("key") or "")
                p = at.get((kind, key))
                if p is None:
                    return P._bad("Unknown package.")
                if newer("m_pkg" if kind == "pkg" else "m_mka", key, "all"):
                    return P._bad(stale, 409)
                name = p["name"]
                on, sw = 1 if q.get("on", 1) else 0, "%s:%s" % (kind, key)
                if on != p["on"]:
                    if newer("m_sw", sw, "on"):
                        return P._bad(stale, 409)
                    todo.append(("m_sw", sw, "on", str(on), str(p["on"]), None))
                if ts == p["tests"] and price == p["price"]:               # only its switch was moved
                    continue
            if not ts or any(x not in by for x in ts):
                return P._bad("%s: add at least one test." % name)
            if price is None or not (0 < price <= 200000):
                return P._bad("%s: type your price." % name)
            o = ans.get(("m_pkg" if kind == "pkg" else "m_mka", key, "all"))
            v = {"tests": [by[x]["store"] for x in ts]}
            if kind == "pkg":
                s, miss = total(ts, by)
                v.update(offer=price, mrp=s if not miss and s >= price else None, group=(p or {}).get("section") or P._guess_section(name))
            else:
                v["rate"] = price
                if p.get("from"):
                    v["from"] = p["from"]
            if p is None or p["added"]:
                v["added"] = True
            todo.append(("m_pkg" if kind == "pkg" else "m_mka", key, "all", json.dumps(v, ensure_ascii=False), o["value"] if o else None, "added" if p is None else None))
        for kind, key, field, v, old, note in todo:
            _put(c, kind, key, field, v, old, who, note)
        M = master(c)                                                      # read again, with what was just written (the same transaction)
        more = _pkg_rows(M)
        for k, v, old in more:
            _put(c, "m_pkg", k, "all", v, old, who, SYNC)
        c.commit()
        return jsonify({"ok": True, "rates": n_r, "mrp": len(more)}), 200
    finally:
        c.close()


SEED = "S1445"


def seed(who="S1445 (his 'proceed' of 18-Dec 07:19 on the drawing)"):
    """The install's data step, once: the rates he decided on 17-Dec, a rate for a test that has none, and the 53 packages as he passed them on the drawing --
    all or nothing. Every row keeps the old value; unseed() takes them all back. -> {"rates", "packs", "left": packages here that the drawing does not have}"""
    c = P.con_rw()
    try:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT 1 FROM lab_answer WHERE via=? AND status IS NULL LIMIT 1", (SEED,)).fetchone():
            c.rollback()
            return {"rates": 0, "packs": 0, "left": [], "again": True}
        M = master(c)
        by, ans = M["by"], M["ans"]
        want = dict((i, v) for i, v in TL.SEED_FILL.items() if by[i]["rate"] is None)
        want.update((i, v) for i, v in TL.SEED_RATES.items() if by[i]["rate"] != v)
        for i, v in want.items():
            for k in _known(by[i], M["m5"]):
                o = ans.get(("m_rate", k, "rate"))
                _put(c, "m_rate", k, "rate", "%g" % v, o["value"] if o else None, who, "decided", SEED)
        at, n = dict((P._sq(p["key"]), p) for p in M["packs"]), 0
        for name, price, tests in TL.SEED_PACKS:
            p = at.pop(P._sq(name), None)
            if p is None:
                raise ValueError("the package %s is not on this server" % name)
            if p["ok"] and p["tests"] == tests and p["price"] == price:
                continue
            kind = "m_pkg" if p["kind"] == "pkg" else "m_mka"
            v = {"tests": [by[x]["store"] for x in tests]}
            if kind == "m_pkg":
                v.update(offer=price, mrp=None, group=p["section"])
            else:
                v["rate"] = price
                if p.get("from"):
                    v["from"] = p["from"]
            if p["added"]:
                v["added"] = True
            o = ans.get((kind, p["key"], "all"))
            _put(c, kind, p["key"], "all", json.dumps(v, ensure_ascii=False), o["value"] if o else None, who, "the drawing", SEED)
            n += 1
        M = master(c)
        for k, v, old in _pkg_rows(M):
            _put(c, "m_pkg", k, "all", v, old, who, SYNC, SEED)
        M = master(c)                                                      # read back: each must now be the drawing's, or nothing is kept
        at2 = dict((P._sq(p["key"]), p) for p in M["packs"])
        for name, price, tests in TL.SEED_PACKS:
            p = at2[P._sq(name)]
            if p["tests"] != tests or p["price"] != price or not p["ok"] or total(tests, M["by"])[1]:
                raise ValueError("the package %s does not read back as it was drawn" % name)
        c.commit()
        return {"rates": len(want), "packs": n, "left": [p["name"] for p in at.values()]}
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


def unseed():
    c = P.con_rw()
    try:
        n = c.execute("UPDATE lab_answer SET status='undone' WHERE via=? AND status IS NULL", (SEED,)).rowcount
        c.commit()
        return n
    finally:
        c.close()


def _known(t, m5):
    """the keys of a test that the engine itself knows: where its rate is written"""
    return [k for k in t["keys"] if k in m5["by_key"] or any(k == z["key"] for z in m5["m"]["tests"])] or t["keys"][:1]


def _sec(at):
    try:
        return dt.datetime.strptime(str(at)[:19], "%Y-%m-%d %H:%M:%S").timestamp()
    except ValueError:
        return 0.0


def _undo_follow(rid):
    c = P.con_rw()
    try:
        r = c.execute("SELECT key, note, at FROM lab_answer WHERE id=? AND kind='m_pkg'", (int(rid or 0),)).fetchone()
        if r and str(r[1] or "").endswith(SYNC):                           # the MRP's own row was undone: the save it belongs to goes with it
            b = c.execute("SELECT id, at FROM lab_answer WHERE kind='m_pkg' AND key=? AND id<? AND status IS NULL ORDER BY id DESC LIMIT 1", (r[0], int(rid))).fetchone()
            if b and abs(_sec(b[1]) - _sec(r[2])) <= 5:
                c.execute("UPDATE lab_answer SET status='undone' WHERE id=?", (b[0],))
        for i, note in c.execute("SELECT id, note FROM lab_answer WHERE kind='m_pkg' AND key=? AND id>? AND status IS NULL ORDER BY id", (r[0], int(rid))).fetchall() if r else []:
            if not str(note or "").endswith(SYNC):
                break                                                      # a later save of his own stands
            c.execute("UPDATE lab_answer SET status='undone' WHERE id=?", (i,))
        c.commit()
    finally:
        c.close()


_api_old = P.api


def api():
    u = P.user()
    j = request.get_json(silent=True) if request.is_json else None
    a = str(j.get("a") or "") if isinstance(j, dict) else ""
    if a == "ms_save":
        return save(j, u) if P.may(u) else P._bad("Not permitted.", 403)
    r = _api_old()
    if a == "undo" and getattr(r, "status_code", 0) == 200:
        _undo_follow(P.num(j.get("id")))                                   # the MRP written after the save that is undone goes with it
    if a in ("rate", "bulk", "undo", "bulk_undo", "pkg", "pkg_ok", "pk_all", "pkg_add") and getattr(r, "status_code", 0) == 200:
        sync(u)                                                            # the full page's own saves: the MRPs follow there too
    return r


# ------------------------------------------------------------------------------------------------------------- the page
def why(t, mode):
    """where a test's cost comes from, in one line"""
    i, own = t["id"], t["cost"][mode + "_by"]
    if own:
        return own
    if mode == "now" and i in TL.COST_ASK:
        return TL.COST_ASK[i]
    if mode == "em":
        return TL.COST_ASK_EM200.get(i, "From your June 2026 sheet.") if i in TL.COST_EM200 else ""
    return "" if i not in TL.COST_NOW else "From your October 2022 sheet." if i in TL.COST_2022 else "From your 2021 sheet." if i in TL.COST_2021 else "From your June 2026 sheet."


_in_old, _IN = P._in_packages, [None]


def _in_once(c, lm):
    """S1478: the tests inside packages, worked out once for a reading of Labmate's list (it was worked out again for each of its thousand tests)."""
    k = _IN[0]
    if k is None or k[0] is not lm:
        k = _IN[0] = (lm, _in_old(c, lm))
    return k[1]


if not hasattr(P.norm, "cache_info"):
    P._in_packages, P.norm = _in_once, functools.lru_cache(maxsize=20000)(P.norm)
_KEPT = {}


def _sig(c):
    """All that the page is made of: what was saved, Labmate's lists, the tests billed, the sources, the day."""
    one = lambda t, q: c.execute(q).fetchone() if P._has(c, t) else None   # noqa: E731
    try:
        src = os.stat(P.SOURCES).st_mtime_ns
    except OSError:
        src = 0
    return (c.execute("PRAGMA database_list").fetchone()[2], one("lab_answer", "SELECT MAX(id), COUNT(status) FROM lab_answer"), one("lm_master", "SELECT COUNT(*), SUM(LENGTH(row)) FROM lm_master"),
            one("bill_tests", "SELECT COUNT(*) FROM bill_tests"), src, P.stamp()[:10])


def feed(c):
    k = _sig(c)
    d = _KEPT.get(k)
    if d is None:
        d = _feed(c)
        _KEPT.clear()
        _KEPT[k] = d
    try:
        import lab_costs as C
        return dict(d, money=C.short(c))
    except Exception:                                                      # noqa: BLE001 -- the page stands without the costs
        return dict(d, money=None)


def _feed(c):
    M = master(c)
    g = list(TL.GROUPS) + [OTHER, OLD]
    return {"ver": M["ver"], "groups": g, "vials": VIALS, "keep": KEEP, "labs": LABS, "money": None,
            "panels": dict((k, [x for x in v if x in M["by"]]) for k, v in TL.PANELS.items() if k in M["by"]), "cover": TL.COVER, "whole": [x for x in TL.WHOLE if x in M["by"]], "fixed": TL.COUNT,
            "tests": [[t["id"], t["name"], g.index(t["group"]), " ".join([t["words"]] + [n for _k, n in t["lm"] + t.get("twin", [])]), t["rate"], list(t["hint"]) if t["hint"] else None,
                       dict((k, t[k]) for k in CARD), [t["cost"]["now"], t["cost"]["em"], why(t, "now"), why(t, "em"), 1 if t["id"] in TL.COST_ASK and not t["cost"]["now_by"] else 0,
                                                       1 if t["id"] in TL.COST_ASK_EM200 and not t["cost"]["em_by"] else 0]] for t in M["tests"]],
            "packs": [[p["kind"], p["key"], p["name"], p["tests"], p["price"], p["mrp"], 1 if p["ok"] else 0, p["section"], p["on"]] for p in M["packs"]]}


CSS = """*{box-sizing:border-box}body{margin:0;background:#E3EBE8;color:#101C19;font-family:Inter,system-ui,sans-serif;font-size:15px}button,input,select{font:inherit;color:inherit}
h1{margin:0;font-size:18px}h2{margin:0;font-size:18px;color:#073F3F}.hd{background:#0B5F5F;color:#fff;min-height:48px;padding:0 14px;display:flex;align-items:center;justify-content:space-between;gap:10px}
.hd a{color:#fff;font-size:14px;font-weight:600}.two{max-width:1240px;margin:0 auto;display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1fr);gap:20px;padding:14px 14px 110px;align-items:start}
.col{display:flex;flex-direction:column;gap:10px;min-width:0}.tabs{display:none}.top{display:flex;align-items:center;justify-content:space-between;gap:10px;min-height:44px}
.b{min-height:44px;border-radius:9px;font-weight:700;cursor:pointer;padding:0 14px;border:1px solid #7C8F88;background:#fff;white-space:nowrap}.b.g{background:#1B5E38;border-color:#1B5E38;color:#fff}
.b.w{white-space:normal;text-align:left;border-width:2px;padding:8px 14px}.b.am{border-color:#7A4510;background:#FFF4E5;color:#6B3A0A}.b.am.on{background:#7A4510;color:#fff}.b.te{border-color:#0B5F5F;color:#0B5F5F}.b.te.on{background:#0B5F5F;color:#fff}
.f{width:100%;height:48px;border:2px solid #0B5F5F;border-radius:10px;padding:0 12px;font-size:16px;background:#fff}.li{background:#fff;border:1px solid #A9BAB3;border-radius:10px;overflow:hidden}
.p{border-bottom:1px solid #C5D2CD}.p:last-child{border:0}.p.on{background:#F7FBFA}.ph{width:100%;min-height:60px;border:0;background:none;text-align:left;cursor:pointer;padding:8px 12px;display:flex;align-items:center;gap:12px}
.ph>span:first-child{flex:1;min-width:0}.n{display:block;font-size:16px;font-weight:700}.s{display:block;font-size:13px;color:#2C3A36}.s.bad{color:#7A4510;font-weight:600}.m{flex:none;width:78px;text-align:right;font-weight:700;font-size:16px}
.m i{display:block;font-style:normal;font-weight:500;font-size:12px;color:#2C3A36}.ch{color:#0B5F5F}.pb{padding:0 12px 14px;display:flex;flex-direction:column;gap:10px}.ts{border-top:1px solid #C5D2CD}
.t{display:flex;align-items:center;gap:8px;min-height:52px;border-bottom:1px solid #C5D2CD;padding:4px 0;flex-wrap:wrap}.t>b{flex:1 1 72px;min-width:0;font-weight:600;overflow-wrap:anywhere}
.li>.t{padding:5px 12px}.li>.t:last-child{border:0}.r{display:flex;align-items:center;gap:4px;flex:none;font-weight:700}.r input{width:88px;min-height:44px;border-radius:9px;border:1px solid #7C8F88;padding:0 10px;font-size:17px;font-weight:700;text-align:right;background:#fff}
.r input.no{border:2px solid #7A4510;background:#FFF4E5}.r input.ed{border:2px solid #0B5F5F;background:#E2F1F0}.x{width:44px;height:44px;flex:none;border:1px solid #7C8F88;background:#fff;border-radius:9px;cursor:pointer;color:#9B1C1C;font-size:20px;line-height:1}
label.l{font-size:13px;font-weight:600;display:flex;flex-direction:column;gap:4px;min-width:0}.l input,.l select{min-height:44px;border-radius:9px;border:1px solid #7C8F88;background:#fff;padding:0 8px;font-size:15px;width:100%;min-width:0}
.sg{border:1px solid #0B5F5F;border-radius:10px;overflow:hidden}.sg button{width:100%;min-height:46px;border:0;border-bottom:1px solid #C5D2CD;background:#F0F7F5;cursor:pointer;padding:6px 12px;display:flex;justify-content:space-between;align-items:center;gap:10px;text-align:left;font-weight:600}
.sg button:last-child{border:0}.sg b{white-space:nowrap}.tk{display:grid;grid-template-columns:1fr 1fr;gap:8px 12px;border:1px solid #C5D2CD;border-radius:10px;padding:10px 12px;font-weight:600}.tk div:first-child{grid-column:1/-1}
.tot{display:flex;align-items:flex-end;justify-content:space-between;gap:12px;background:#E9F3EF;border-radius:10px;padding:12px}.tot strong{display:block;font-size:26px;line-height:1.2}.tot .l input{width:108px;font-size:20px;font-weight:700;text-align:right}.tot .l input.hi{border:2px solid #9B1C1C}
.o{flex:1 1 100px;min-width:0;min-height:48px;border:0;background:none;text-align:left;cursor:pointer;padding:0;display:flex;align-items:center;gap:8px}.o>span{min-width:0}.o b{display:block;font-weight:600;overflow-wrap:anywhere}.o:before{content:"";flex:none;width:8px;height:8px;border-right:2px solid #0B5F5F;border-bottom:2px solid #0B5F5F;transform:rotate(-45deg)}.o.on:before{transform:rotate(45deg)}
.dt{flex:1 1 100%;background:#F0F7F5;border-radius:10px;padding:12px;margin:4px 0 8px;display:flex;flex-direction:column;gap:10px}.dg{display:grid;grid-template-columns:1fr 1fr;gap:10px}.gh{background:#D3E2DD;font-weight:700;padding:8px 12px;font-size:14px}
.bar{position:fixed;left:0;right:0;bottom:0;background:#073F3F;color:#fff;padding:10px 14px;display:none;align-items:center;gap:10px;z-index:5}.bar.on{display:flex}.bar div{flex:1;min-width:0}.bar .s{color:#fff}.bar .b{border-color:#fff}.bar .u{background:none;color:#fff}.bar .v{color:#073F3F}
.bar.ok{background:#1B5E38;font-weight:700}.mu{font-size:14px;color:#2C3A36}.od{text-align:center;font-size:14px}.od a{color:#0B5F5F}:focus-visible{outline:3px solid #E39A2D;outline-offset:1px}
.hd nav{display:flex;align-items:center;gap:2px}.hd nav a{display:inline-flex;align-items:center;min-height:44px;padding:0 10px;text-underline-offset:3px;white-space:nowrap}.hd button{min-height:40px;border-radius:9px;border:1px solid #fff;background:#5B2C83;color:#fff;font-size:14px;font-weight:700;padding:0 12px;cursor:pointer;white-space:nowrap}
.m.co,.cb{display:none}.cost .m.co{display:block;color:#1B5E38}.cost .m.co i{color:#5B2C83}.cost .m.co.neg{color:#9B1C1C}.cost .cb{display:flex}.cb{border:1px solid #B79BC9;background:#FAF6FD;border-radius:10px;padding:12px;flex-direction:column;gap:6px;font-weight:600}
.cb h3{margin:0;font-size:13px;color:#5B2C83}.cb p{margin:0;font-size:13px;font-weight:500;color:#2C3A36}.cb .ln{display:flex;justify-content:space-between;gap:12px}.cb .ln span:last-child{white-space:nowrap}.cb .ln.up{border-top:1px solid #B79BC9;padding-top:6px;font-weight:700}.cb .ln.pr{font-size:17px;color:#1B5E38}.cb .ln.pr.neg{color:#9B1C1C}
.seg{display:grid;grid-template-columns:1fr 1fr;gap:6px}.seg button{min-height:44px;border-radius:9px;border:1px solid #5B2C83;background:#fff;color:#5B2C83;font-size:14px;font-weight:700;cursor:pointer}.seg button.on{background:#5B2C83;color:#fff}.cb .l input{text-align:right;font-weight:700;font-size:17px;border-color:#B79BC9}.cb .l input:disabled{background:#F1EBF6}
.dy{flex:1 1 100%;display:flex;align-items:center;justify-content:flex-end;gap:8px;font-weight:600;font-size:15px}.dy input{width:64px;min-height:44px;border:2px solid #7A4510;background:#FFF4E5;border-radius:9px;font-size:17px;font-weight:700;text-align:center}.in{flex:none;font-size:13px;font-weight:600;color:#1B5E38}.mem{flex:1 1 100%;font-size:14px;line-height:1.45;color:#2C3A36;padding:0 0 8px}.l textarea{font:inherit;font-size:15px;line-height:1.4;border:1px solid #7C8F88;border-radius:9px;padding:8px;width:100%;min-height:66px;resize:vertical}.l input:disabled{background:#E9EFEC;color:#2C3A36}
.sw{min-height:44px;border-radius:9px;font-size:14px;font-weight:700;cursor:pointer;padding:0 12px;display:inline-flex;align-items:center;gap:8px;border:1px solid #7C8F88;background:#fff;text-align:left}.sw:before{content:"";flex:none;width:34px;height:20px;border-radius:10px;background:radial-gradient(circle at 10px 10px,#fff 7px,transparent 8px) #7C8F88}.sw.on:before{background:radial-gradient(circle at 24px 10px,#fff 7px,transparent 8px) #1B5E38}
.sws{display:flex;flex-wrap:wrap;gap:8px}.tk .big{font-size:20px;font-weight:700}.p.off .n,.p.off .m{color:#5B6A65}
#un:empty,#bd:empty{display:none}.l textarea[data-c=mem]{min-height:108px}.tot>div{min-width:0}.tot .l{flex:none;width:112px}
@media(max-width:820px){.tabs{display:flex;position:sticky;top:0;z-index:4;background:#fff;border-bottom:1px solid #A9BAB3}.tabs button{flex:1;min-height:48px;border:0;background:#fff;color:#073F3F;font-weight:700;font-size:16px;cursor:pointer}.tabs button.on{background:#073F3F;color:#fff}
.hd{flex-wrap:wrap;padding:4px 10px}.hd nav{flex-wrap:wrap}.cost .m{width:62px;font-size:15px}.two{display:block;padding:12px 10px 120px}.col.off{display:none}.m{width:70px}.ph{gap:8px}}
"""
JS = r"""(function(){
var D=window.DATA,T=D.tests,BY={},S,B,open='',tOpen='',pq='',tq='',aq='',miss=0,ask=0,said='',busy=0,mode=D.money?D.money.mode:'now',PN=D.panels;
T.forEach(function(t){BY[t[0]]=t});
function clone(x){return JSON.parse(JSON.stringify(x))}
function start(){var r={},c={},k={now:{},em:{}};T.forEach(function(t){r[t[0]]=t[4]==null?'':String(t[4]);c[t[0]]=t[6];k.now[t[0]]=t[7][0]==null?'':String(t[7][0]);k.em[t[0]]=t[7][1]==null?'':String(t[7][1])});
 S={r:r,c:c,k:k,p:D.packs.map(function(p,i){return {i:'p'+i,kind:p[0],key:p[1],name:p[2],t:p[3],price:p[4]==null?'':String(p[4]),mrp:p[5],ok:p[6],sec:p[7],on:p[8]}})};S=clone(S);B=clone(S)}
start();
function $(i){return document.getElementById(i)}
function E(s){return String(s==null?'':s).replace(/[&<>"']/g,function(m){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]})}
function inr(n){return '₹'+Number(n).toLocaleString('en-IN')}
function key(s){return String(s).toLowerCase().replace(/[^a-z0-9]+/g,' ').trim()}
function pk(i){return S.p.filter(function(p){return p.i===i})[0]}
function bk(i){return B.p.filter(function(p){return p.i===i})[0]}
function has(a,x){return a.indexOf(x)>=0}
function sn(x){return BY[x][1].replace(/ \(.*$/,'')}
/* the same four rules as lab_master.py: incl, total, count, cost */
function incl(t){var o={},cv={},act=[],ex=[],ps=t.filter(function(x){return PN[x]});
 ps.forEach(function(p,i){var m=PN[p],q=ps.filter(function(q,j){return q!==p&&m.every(function(x){return has(PN[q],x)})&&(PN[q].length>m.length||j<i)})[0];if(q)o[p]=q;else act.push(p)});
 act.forEach(function(p){PN[p].forEach(function(x){if(has(t,x)&&!o[x])o[x]=p})});
 Object.keys(D.cover).forEach(function(a){if(has(t,a))D.cover[a].forEach(function(x){if(has(t,x)&&!o[x]){o[x]=a;cv[x]=1}})});
 D.whole.forEach(function(p){if(!has(t,p)&&PN[p].every(function(x){return has(t,x)||Number(S.c[x].pan)})){ex.push(p);PN[p].forEach(function(x){if(has(t,x)&&!o[x])o[x]=p})}});
 return {o:o,act:act,ex:ex,cv:cv}}
function sum(t,st){var i=incl(t),s=0,m=0,n={},d;t.filter(function(x){return !i.o[x]&&!Number(st.c[x].pan)}).concat(i.ex).forEach(function(x){var v=st.r[x];if(v===''||v==null)m++;else s+=Number(v)});
 i.act.forEach(function(p){PN[p].forEach(function(x){n[x]=(n[x]||0)+1})});d=Object.keys(n).filter(function(x){return n[x]>1});
 d.forEach(function(x){if(d.some(function(a){return D.cover[a]&&has(D.cover[a],x)})||Number(st.c[x].pan))return;s-=(n[x]-1)*(Number(st.r[x])||0)});return {s:s,m:m,two:d.length,act:i.act.filter(function(p){return PN[p].some(function(x){return n[x]>1})})}}
function left(t){var i=incl(t);return t.filter(function(x){return !i.o[x]||i.cv[x]}).concat(i.ex)}
function size(x){return PN[x]&&!D.fixed[x]?PN[x].length:Number(S.c[x].n)||1}
function cnt(t){var u={};left(t).forEach(function(x){var i;if(PN[x]&&!D.fixed[x])PN[x].forEach(function(y){u[y]=1});else if(size(x)>1)for(i=0;i<size(x);i++)u[x+'#'+i]=1;else u[x]=1});return Object.keys(u).length}
function say(t){var l=left(t),a=l.filter(function(x){return size(x)>1}),o=l.filter(function(x){return size(x)===1}),q=sum(t,S);if(!a.length)return '';
 return a.map(function(x){return sn(x)+' '+size(x)}).join(', ')+(o.length?', others '+o.length:'')+(q.two?'. The '+q.two+' tests that are in two of these are counted once':'')}
function cost(t){var u=[],k=S.k[mode],s=0,no=[],ask=[];left(t).forEach(function(x){(PN[x]&&k[x]===''?PN[x]:[x]).forEach(function(y){if(!has(u,y))u.push(y)})});
 u.forEach(function(y){if(k[y]===''||k[y]==null)no.push(y);else s+=Number(k[y]);if(k[y]!==''&&BY[y][7][mode==='now'?4:5]&&k[y]===B.k[mode][y])ask.push(y)});return {s:s,no:no,ask:ask}}
function rs(n){return (n<0?'−':'')+inr(Math.abs(Math.round(n)))}
function money(p){if(!D.money||!p.t.length)return null;var c=cost(p.t),pr=Number(p.price)||0,t=Math.floor(c.s+.5),l=pr-t-D.money.vials,sh=Math.floor(D.money.share+.5);return {c:c,t:t,l:l,sh:sh,p:l-sh,pc:pr?Math.round((l-sh)*100/pr):0}}
function find(q,all){var w=key(q).split(' ').filter(Boolean),j=w.join('');if(!w.length)return [];
 return T.map(function(t){var n=key(t[1]),a=n+' '+key(t[3]),ws=a.split(' '),ok=w.every(function(x){return ws.some(function(y){return y.indexOf(x)===0})}),sq=j.length>3&&a.replace(/ /g,'').indexOf(j)>=0;
  return [(ok?(n.indexOf(w[0])===0?0:ws.indexOf(w[0])>=0?1:2):sq?3:9)+(t[2]===D.groups.length-1?4:0),t]}).filter(function(x){return x[0]<9}).sort(function(a,b){return a[0]-b[0]||a[1][1].localeCompare(b[1][1])}).map(function(x){return x[1]})}
function time(h){h=Number(h);if(h>=24&&h%24===0)return h/24+(h===24?' day':' days');if(h<1)return Math.round(h*60)+' min';return (Math.round(h*100)/100)+' h'}
var used={};function count(){used={};S.p.forEach(function(p){p.t.forEach(function(x){used[x]=(used[x]||0)+1})})}
function line(id){var c=S.c[id],v=S.r[id],b=B.r[id];return (Number(c.on)?'':'Off · ')+(Number(c.pan)?'':(v!==b&&b!==''?'Was '+inr(b)+' · ':'')+(v===''?'No rate yet · '+(BY[id][5]?(BY[id][5][0]?inr(BY[id][5][0]):'no charge')+' in the '+BY[id][5][1]+' · ':''):v==='0'?'No charge · ':''))+(c.w==='NK'?'':'Outsourced: '+c.w+(c.no?' '+c.no:'')+' · ')+(c.v==='Other'?(c.q||'Other sample'):c.v)+' · '+(Number(c.ok)||BY[id][2]===D.groups.length-1?time(c.h):'report time not given')+(Number(c.f)?' · fasting':'')}
function pinfo(p){var a=sum(p.t,S),b=bk(p.i),o=b?sum(b.t,B):null,n=cnt(p.t),$m=money(p),pr=Number(p.price)||0,off=a.s&&pr&&pr<a.s?Math.round(100-pr*100/a.s):0,mv=o&&!a.m&&!o.m&&o.s!==a.s,hi=pr>a.s&&!a.m&&p.t.length;
 return {a:a,mv:mv,hi:hi,$:$m,n:n,sub:(p.on?'':'Off, hidden from staff · ')+n+' test'+(n===1?'':'s')+' in all'+(a.m?' · '+a.m+' without a rate':mv?' · MRP was '+inr(o.s):off?' · '+off+'% off':'')+(p.ok?'':' · not confirmed'),
  note:(a.act.length>1?'The '+a.two+' tests in both '+a.act.map(sn).join(' and ')+' are charged once. ':'')+(!p.t.length?'Add its tests first':a.m?a.m+' test'+(a.m>1?'s':'')+' still without a rate':hi?'Your price is above the MRP':off?'The patient saves '+inr(a.s-pr)+', '+off+'%':'Same as the MRP')}}
function take(p){var v=[],far=[],h=0,f=0;left(p.t).forEach(function(x){var c=S.c[x],n=c.v==='Serum'?'Plain':c.v;n=n==='Other'?(c.q||'other sample'):n==='Urine cup'?n:n+' vial';if(v.indexOf(n)<0)v.push(n);if(c.w!=='NK'&&far.indexOf(c.w)<0)far.push(c.w);h=Math.max(h,Number(c.h));if(Number(c.f))f=1});
 return "<div><span class='s'>Total tests, as patients count them</span><span class='big'>"+cnt(p.t)+"</span> <span class='s' style='display:inline'>"+E(say(p.t))+"</span></div><div style='grid-column:1/-1'><span class='s'>Samples to take</span>"+E(v.join(', ')||'None yet')+"</div><div><span class='s'>Report in</span>"+(h?time(h)+(far.length?', '+E(far.join(' and ')):''):'—')+"</div><div><span class='s'>Fasting</span>"+(f?'Yes':'No')+"</div>"}
function rbox(id){var v=S.r[id];if(Number(S.c[id].pan))return "<span class='in'>Only inside a panel</span>";return "<span class='r'>₹<input inputmode='numeric' placeholder='Rate' data-r='"+E(id)+"' value='"+E(v)+"' class='"+(v!==B.r[id]?'ed':v===''?'no':'')+"' aria-label='Rate of "+E(BY[id][1])+"'></span>"}
function hint(id){var h=BY[id][5];return S.r[id]===''&&h&&!Number(S.c[id].pan)?"<button class='b g' data-hint='"+E(id)+"' title='From the "+E(h[1])+"'>"+(h[0]?inr(h[0]):'No charge')+" ✓</button>":''}
function packs(){var w=key(pq).split(' ').filter(Boolean);
 var xs=S.p.filter(function(p){return (p.nw&&p.i===open)||w.every(function(x){return key(p.name).split(' ').some(function(y){return y.indexOf(x)===0})})});
 $('pl').innerHTML=xs.map(function(p){var q=pinfo(p),on=p.i===open;
  return "<div class='p"+(on?' on':'')+(p.on?'':' off')+"' data-p='"+p.i+"'><button class='ph' data-open='"+p.i+"' aria-expanded='"+on+"'><span><span class='n'>"+E(p.name||'New package')+"</span><span class='s"+(q.a.m||q.hi?' bad':'')+"' data-sub>"+E(q.sub)+"</span></span><span class='m co"+(q.$&&q.$.p<0?' neg':'')+"' data-prof>"+prof(q)+"</span><span class='m"+(q.mv?' ch':'')+"' data-mrp><i>MRP</i>"+(q.a.s?inr(q.a.s):'—')+"</span><span class='m' data-price><i>Price</i>"+(p.price?inr(p.price):'—')+"</span></button>"+(on?body(p,q):'')+"</div>"}).join('')||"<div class='t'><b>No package of this name.</b></div>"}
function prof(q){return '<i>Profit</i>'+(q.$&&q.$.c.no.length<1?rs(q.$.p):'—')}
function li(p,x,i){var o=i.o[x],mem=S.c[x].mem;return "<div class='t'><b>"+E(BY[x][1])+"</b>"+(o?"<span class='in'>in "+E(sn(o))+"</span>":hint(x)+rbox(x))+"<button class='x' data-rm='"+E(x)+"' aria-label='Remove "+E(BY[x][1])+"'>×</button>"+(mem&&!o?"<span class='mem'>"+E(mem)+' · '+size(x)+" tests</span>":'')+"</div>"}
function names(a){return a.map(sn).join(', ')}
function seg(){return "<div class='seg' role='group' aria-label='Biochemistry machine'><button data-mode='now' class='"+(mode==='now'?'on':'')+"'>Now, semi-automatic</button><button data-mode='em' class='"+(mode==='em'?'on':'')+"'>Later, with the EM200</button></div>"}
function cbox(q){var m=q.$;if(!m)return '';var l=function(a,b,c){return "<div class='ln "+(c||'')+"'><span>"+a+"</span><span>"+b+"</span></div>"};
 return "<h3>What it costs us. Only you and Dr Bhawna see this</h3>"+seg()+l('Tests',inr(m.t))+l('Vials, needle, printing',inr(D.money.vials))+l('Left from your price',rs(m.l),'up')+l('Share of salary, electricity and other fixed costs',inr(m.sh))+l(m.p<0?'Loss':'Profit',rs(m.p),'up pr'+(m.p<0?' neg':''))+
 "<p>"+E((m.p>0?m.pc+'% of your price. ':'')+(m.c.no.length?'No cost yet for '+names(m.c.no)+'. ':'')+(m.c.ask.length?'Cost to confirm: '+names(m.c.ask)+'. ':'')+'A home visit costs '+inr(D.money.visit)+' more.')+"</p>"}
function body(p,q){var i=incl(p.t);return "<div class='pb'>"+(p.nw?"<label class='l'>Package name<input data-nm value='"+E(p.name)+"' placeholder='Like Screen 5'></label>":'')+"<div class='ts'>"+p.t.map(function(x){return li(p,x,i)}).join('')+
 "</div><label class='l'>Add a test<input class='f' id='aq' type='search' autocomplete='off' placeholder='Type a few letters, like cal or b12' value='"+E(aq)+"'></label><div id='sg'></div><div class='tk' id='tk'>"+take(p)+"</div><div class='tot'><div><span class='s'>MRP, the total of the rates</span><strong id='tm'>"+(q.a.s?inr(q.a.s):'—')+"</strong><span class='s"+(q.a.m||q.hi?' bad':'')+"' id='tn'>"+E(q.note)+"</span></div><label class='l'>Your price ₹<input inputmode='numeric' data-price-in value='"+E(p.price)+"' class='"+(q.hi?'hi':'')+"'></label></div><div class='cb' id='cb'>"+cbox(q)+"</div>"+(p.nw?'':"<div class='sws'><button class='sw"+(p.on?' on':'')+"' data-pon aria-pressed='"+!!p.on+"'>"+(p.on?'In use':'Off, hidden from staff')+"</button></div>")+"</div>"}
function sug(){var el=$('sg'),p=pk(open);if(!el||!p)return;var h=aq?find(aq):[],f=h.filter(function(t){return p.t.indexOf(t[0])<0}).slice(0,8);
 el.innerHTML=f.length?"<div class='sg'>"+f.map(function(t){var v=S.r[t[0]];return "<button data-add='"+E(t[0])+"'><span>"+E(t[1])+"</span><b>"+(Number(S.c[t[0]].pan)?'Only inside a panel':v===''?'No rate yet':v==='0'?'No charge':inr(v))+"</b></button>"}).join('')+"</div>":key(aq)?"<div class='mu'>"+(h.length?'Already in this package.':'No test of this name.')+"</div>":''}
function none(t,st){return st.r[t[0]]===''&&!Number(st.c[t[0]].pan)&&Number(st.c[t[0]].on)}
function tests(){count();var last=D.groups.length-1,xs,head=1;
 if(key(tq)){xs=find(tq);head=0}else if(miss){xs=T.filter(function(t){return none(t,B)});head=0}else if(ask){xs=T.filter(function(t){return !B.c[t[0]].ok&&t[2]!==last})}else xs=T.filter(function(t){return t[2]!==last});
 if(head)xs=xs.slice().sort(function(a,b){return a[2]-b[2]});
 var g=-1,n={};xs.forEach(function(t){n[t[2]]=(n[t[2]]||0)+1});
 $('tl').innerHTML=xs.map(function(t){var id=t[0],h='';if(head&&t[2]!==g){g=t[2];h="<div class='gh'>"+E(D.groups[g])+' · '+n[g]+"</div>"}
  var on=id===tOpen;return h+"<div class='t' data-t='"+E(id)+"'><button class='o"+(on?' on':'')+"' data-det='"+E(id)+"' aria-expanded='"+on+"'><span><b>"+E(t[1])+"</b><span class='s"+(none(t,S)?' bad':'')+"' data-line>"+E(line(id))+"</span></span></button>"+hint(id)+rbox(id)+(ask&&!on&&!Number(B.c[id].ok)?days(id):'')+(on?det(id):'')+"</div>"}).join('')||"<div class='t'><b>"+(ask?'Every test has its report time.':'No test of this name.')+"</b></div>";
 bands()}
function days(id){var c=S.c[id];return "<label class='dy'>Report in <input inputmode='numeric' data-days value='"+(Number(c.ok)?c.h/24:'')+"' aria-label='Report days of "+E(BY[id][1])+"'> days</label>"}
function sel(id,k,xs,lab){var v=S.c[id][k];return "<label class='l'>"+lab+"<select data-c='"+k+"'>"+xs.map(function(x){var a=Array.isArray(x)?x:[x,x];return "<option value='"+E(a[0])+"'"+(String(a[0])===String(v)?' selected':'')+">"+E(a[1])+"</option>"}).join('')+"</select></label>"}
function inp(id,k,lab,ph){return "<label class='l'>"+lab+"<input data-c='"+k+"' value='"+E(S.c[id][k])+"' placeholder='"+ph+"'></label>"}
function ta(id,k,lab,ph){return "<label class='l'>"+lab+"<textarea data-c='"+k+"' placeholder='"+ph+"'>"+E(S.c[id][k])+"</textarea></label>"}
function kbox(id){var t=BY[id],pn=PN[id]&&S.k.now[id]==='',a=S.k.now[id],b=S.k.em[id],two=pn||t[7][0]!==t[7][1]||a!==b,v=function(m){if(!pn)return S.k[m==='both'?'now':m][id];var s=0;PN[id].forEach(function(x){s+=Number(S.k[m][x])||0});return String(+s.toFixed(2))},
 f=function(m,lab){return "<label class='l'>"+lab+"<input inputmode='decimal' data-k='"+m+"' value='"+E(v(m))+"'"+(pn?' disabled':'')+"></label>"};
 return "<div class='cb'><h3>Cost to us ₹. Only you and Dr Bhawna see this</h3><div class='dg'>"+(two?f('now','Now')+f('em','With the EM200'):f('both','Each test'))+"</div><p>"+E(pn?'The total of the tests in it.':two&&t[7][2]!==t[7][3]?[t[7][2]?'Now: '+t[7][2]:'',t[7][3]?'EM200: '+t[7][3]:''].filter(Boolean).join(' '):t[7][2]||'No cost yet. Type what one test costs us.')+"</p></div>"}
function swc(id,k,a,b){var v=Number(S.c[id][k]);return "<button class='sw"+(v?' on':'')+"' data-sw='"+k+"' data-i='"+E(id)+"' aria-pressed='"+!!v+"'>"+(v?a:b)+"</button>"}
function det(id){var c=S.c[id],d=Number(c.h)>=24&&Number(c.h)%24===0,pn=PN[id]&&!D.fixed[id];return "<div class='dt'><div class='dg'>"+sel(id,'w',D.labs,'Done at')+(c.w==='NK'?"<span></span>":inp(id,'no','Outside lab no.',''))+sel(id,'v',D.vials,'Vial')+inp(id,'q','Quantity','2 ml')+sel(id,'k',D.keep,'Keep it')+sel(id,'f',[[0,'No'],[1,'Yes']],'Fasting')+
 "<label class='l'>Report in<input inputmode='decimal' data-h value='"+(d?c.h/24:c.h)+"'></label><label class='l'>Hours or days<select data-u><option value='1'>hours</option><option value='24'"+(d?' selected':'')+">days</option></select></label></div>"+(D.money?kbox(id):'')+(c.mem||PN[id]||Number(c.n)>1?ta(id,'mem','Tests in it',''):'')+
 ta(id,'how','How to take it','Anything special for the person taking the sample')+ta(id,'tell','Tell the patient','Precautions, in simple words')+"<div class='dg'>"+inp(id,'back','Call the patient back','Not needed')+(pn?"<label class='l'>Tests it counts as<input value='"+PN[id].length+"' disabled></label>":inp(id,'n','Tests it counts as','1'))+"</div><div class='sws'>"+swc(id,'on','In use','Off, hidden from staff')+swc(id,'pan','Only inside a panel, no rate','Only inside a panel')+(Number(c.ok)?'':"<button class='b g' data-ok='"+E(id)+"'>Sample is right</button>")+"</div><span class='mu'>"+(used[id]?'in '+used[id]+' package'+(used[id]>1?'s':''):'in no package')+"</span></div>"}
function bands(){var last=D.groups.length-1,nm=T.filter(function(t){return none(t,S)}).length,na=T.filter(function(t){return !Number(S.c[t[0]].ok)&&t[2]!==last}).length,h='';
 if(nm||miss)h+="<button class='b w am"+(miss?' on':'')+"' data-miss>"+(miss?'Show every test':nm+' test'+(nm>1?'s have':' has')+' no rate. Show them')+"</button>";
 if(na||ask)h+="<button class='b w te"+(ask?' on':'')+"' data-ask>"+(ask?'Show every test':na+(na>1?' tests have':' test has')+' no report time yet. Type it')+"</button>";$('bd').innerHTML=h;
 var un=S.p.filter(function(p){return !p.ok&&p.kind==='mka'});$('un').innerHTML=un.length?"<button class='b w te' data-all>"+un.length+" of your sets are not confirmed. All their prices are right</button>":''}
function ch(){var r=T.filter(function(t){return S.r[t[0]]!==B.r[t[0]]}),c=T.filter(function(t){return JSON.stringify(S.c[t[0]])!==JSON.stringify(B.c[t[0]])}),p=S.p.filter(function(p){var o=bk(p.i);return !o||o.price!==p.price||o.on!==p.on||o.t.join('|')!==p.t.join('|')}),k=T.filter(function(t){return S.k.now[t[0]]!==B.k.now[t[0]]||S.k.em[t[0]]!==B.k.em[t[0]]});
 return {r:r,c:c,p:p,k:k,n:r.length+c.length+p.length+k.length,mv:S.p.filter(function(p){var o=bk(p.i);return o&&sum(o.t,B).s!==sum(p.t,S).s}).length}}
function n(x,a,b){return x?x+' '+(x===1?a:b||a+'s'):''}
function bar(){var k=ch(),b=$('bar'),any=k.n;
 if(!any){b.className='bar'+(said?' on ok':'');b.innerHTML=said?'<div>'+E(said)+'</div>':'';return}
 var t=k.r.length===1&&k.n===1?BY[k.r[0][0]][1]+' '+(B.r[k.r[0][0]]===''?'no rate':inr(B.r[k.r[0][0]]))+' → '+(S.r[k.r[0][0]]===''?'no rate':inr(S.r[k.r[0][0]])):[n(k.r.length,'rate'),n(k.c.length,'test detail'),n(k.k.length,'cost'),n(k.p.length,'package')].filter(Boolean).join(', ')+' changed';
 b.className='bar on';b.innerHTML="<div><b>"+E(t)+"</b><span class='s'>"+(k.mv?'The MRP changes in '+n(k.mv,'package'):'Not saved yet')+"</span></div><button class='b u' data-undo>Undo</button><button class='b v' data-save"+(busy?' disabled':'')+">"+(busy?'Saving…':'Save')+"</button>"}
function soft(skip){S.p.forEach(function(p){var el=document.querySelector("[data-p='"+p.i+"']");if(!el)return;var q=pinfo(p),s=el.querySelector('[data-sub]'),m=el.querySelector('[data-mrp]');s.textContent=q.sub;s.className='s'+(q.a.m||q.hi?' bad':'');m.innerHTML='<i>MRP</i>'+(q.a.s?inr(q.a.s):'—');m.className='m'+(q.mv?' ch':'');var f=el.querySelector('[data-prof]');f.innerHTML=prof(q);f.className='m co'+(q.$&&q.$.p<0?' neg':'');el.querySelector('[data-price]').innerHTML='<i>Price</i>'+(p.price?inr(p.price):'—');
  if(p.i===open){$('tm').textContent=q.a.s?inr(q.a.s):'—';$('tn').textContent=q.note;$('tn').className='s'+(q.a.m||q.hi?' bad':'');$('tk').innerHTML=take(p);$('cb').innerHTML=cbox(q);el.querySelector('[data-price-in]').className=q.hi?'hi':''}});
 [].forEach.call(document.querySelectorAll('[data-r]'),function(i){var id=i.getAttribute('data-r'),v=S.r[id];if(i!==skip&&i.value!==v)i.value=v;i.className=v!==B.r[id]?'ed':v===''?'no':'';var h=i.closest('.t').querySelector('[data-hint]');if(h)h.style.display=v===''?'':'none'});
 [].forEach.call(document.querySelectorAll('#tl [data-t]'),function(e){var id=e.getAttribute('data-t'),l=e.querySelector('[data-line]');l.textContent=line(id);l.className='s'+(none(BY[id],S)?' bad':'')});bands();bar()}
function all(){packs();sug();tests();bar()}
function post(b,then){busy=1;bar();fetch('/finance/lab/masters/api',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){busy=0;if(j.ok)then(j);else{bar();alert(j.error||'Not saved')}}).catch(function(){busy=0;bar();alert('No network. Nothing is lost here; press Save again.')})}
function fetchNew(msg){fetch('/finance/lab/tests?feed=1',{credentials:'same-origin'}).then(function(r){return r.json()}).then(function(d){var k=open&&pk(open)?[pk(open).kind,pk(open).nw?pk(open).name:pk(open).key]:null;D=d;T=d.tests;BY={};T.forEach(function(t){BY[t[0]]=t});start();open='';if(k)S.p.forEach(function(p){if(p.kind===k[0]&&p.key===k[1])open=p.i});said=msg;all();setTimeout(function(){said='';bar()},6000)}).catch(function(){location.reload()})}
function save(){var k=ch(),b={a:'ms_save',ver:D.ver,rates:{},cards:{},costs:{},packs:[]},bad=k.r.filter(function(t){return S.r[t[0]]===''})[0];if(bad){alert('Type the rate of '+bad[1]+'.');return}
 k.r.forEach(function(t){b.rates[t[0]]=S.r[t[0]]});k.c.forEach(function(t){b.cards[t[0]]=S.c[t[0]]});k.k.forEach(function(t){var o={};['now','em'].forEach(function(m){if(S.k[m][t[0]]!==B.k[m][t[0]])o[m]=S.k[m][t[0]]});b.costs[t[0]]=o});k.p.forEach(function(p){b.packs.push({kind:p.kind,key:p.key,'new':p.nw?1:0,name:p.name,tests:p.t,price:p.price,on:p.on?1:0})});
 post(b,function(){fetchNew('Saved.'+(k.mv?' New MRP in '+n(k.mv,'package')+'.':''))})}
function num(v){return v.replace(/[^0-9]/g,'').slice(0,6)}
document.addEventListener('input',function(e){var i=e.target,a=function(x){return i.hasAttribute(x)};said='';
 if(i.id==='pq'){pq=i.value;packs();sug()}else if(i.id==='tq'){tq=i.value;miss=ask=0;tests()}else if(i.id==='aq'){aq=i.value;sug()}
 else if(a('data-r')){var v=num(i.value);if(v!==i.value)i.value=v;S.r[i.getAttribute('data-r')]=v===''?'':String(Number(v));soft(i)}
 else if(a('data-days')){var z=i.closest('[data-t]').getAttribute('data-t'),y=num(i.value).slice(0,2);if(y!==i.value)i.value=y;S.c[z].h=Number(y)?Number(y)*24:B.c[z].h;S.c[z].ok=Number(y)?1:0;soft(i)}
 else if(a('data-price-in')){var w=num(i.value);if(w!==i.value)i.value=w;pk(open).price=w;soft()}else if(a('data-nm')){pk(open).name=i.value;document.querySelector("[data-p='"+open+"'] .n").textContent=i.value||'New package';bar()}
 else if(a('data-k')){var id=i.closest('[data-t]').getAttribute('data-t'),q=i.value.replace(/[^0-9.]/g,'').slice(0,8),m=i.getAttribute('data-k');if(q!==i.value)i.value=q;(m==='both'?['now','em']:[m]).forEach(function(x){S.k[x][id]=q});soft(i)}
 else if(i.tagName!=='SELECT'&&(a('data-c')||a('data-h')))card(i)});
function card(i){var id=i.closest('[data-t]').getAttribute('data-t'),c=S.c[id],k=i.getAttribute('data-c'),box=i.closest('.dt');if(k){if(k==='n')i.value=i.value.replace(/[^0-9]/g,'').slice(0,2);c[k]=k==='f'?Number(i.value):i.value;if(k==='w'&&i.value==='NK')c.no=''}else c.h=(parseFloat(box.querySelector('[data-h]').value)||0)*Number(box.querySelector('[data-u]').value);if(has(['w','no','v','q','k','f'],k)||!k)c.ok=1;soft()}
document.addEventListener('change',function(e){var i=e.target;if(i.tagName==='SELECT'){card(i);if(i.getAttribute('data-c')==='w')tests()}});
document.addEventListener('keydown',function(e){if(e.target.id==='aq'&&e.key==='Enter'){e.preventDefault();var b=document.querySelector('[data-add]');if(b)b.click()}});
document.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;var g=function(x){return b.getAttribute(x)},a=function(x){return b.hasAttribute(x)};
 if(a('data-tab')){var t=g('data-tab');[].forEach.call(document.querySelectorAll('[data-tab]'),function(x){x.className=x===b?'on':''});$('cp').className='col'+(t==='p'?'':' off');$('ct').className='col'+(t==='t'?'':' off');window.scrollTo(0,0)}
 else if(a('data-open')){open=open===g('data-open')?'':g('data-open');aq='';packs()}
 else if(a('data-add')){pk(open).t.push(g('data-add'));aq='';said='';packs();tests();bar();$('aq').focus()}
 else if(a('data-rm')){var p=pk(open);p.t=p.t.filter(function(x){return x!==g('data-rm')});said='';packs();sug();tests();bar()}
 else if(a('data-hint')){var id=g('data-hint');S.r[id]=String(BY[id][5][0]);said='';soft()}
 else if(a('data-det')){tOpen=tOpen===g('data-det')?'':g('data-det');tests()}
 else if(a('data-mode')){mode=g('data-mode');soft()}
 else if(a('data-show')){var on=!document.body.classList.contains('cost');document.body.className=on?'cost':'';b.textContent=on?'Hide costs':'Show costs';b.setAttribute('aria-pressed',on)}
 else if(a('data-pon')){var z=pk(open);z.on=z.on?0:1;said='';packs();sug();bar()}
 else if(a('data-sw')){var y=S.c[g('data-i')],w=g('data-sw');y[w]=Number(y[w])?0:1;said='';packs();sug();tests();bar()}
 else if(a('data-ok')){S.c[g('data-ok')].ok=1;said='';tests();bar()}
 else if(a('data-miss')){miss=miss?0:1;ask=0;tq=$('tq').value='';tests()}else if(a('data-ask')){ask=ask?0:1;miss=0;tq=$('tq').value='';tests()}
 else if(a('data-new')){if(S.p.some(function(p){return p.nw})){alert('Save the new package first.');return}S.p.unshift({i:'new'+Date.now(),kind:'pkg',key:'',name:'',t:[],price:'',mrp:null,ok:1,nw:1,sec:'',on:1});open=S.p[0].i;pq=$('pq').value='';aq='';all();document.querySelector('[data-nm]').focus()}
 else if(a('data-undo')){S=clone(B);if(!pk(open))open='';aq='';all()}else if(a('data-save')){if(!busy)save()}
 else if(a('data-all')){if(!a('data-arm')){b.setAttribute('data-arm','1');b.textContent='Yes, all their prices are right';return}var k=ch();if(k.n){alert('Save or undo your changes first.');return}
  post({a:'pk_all',kind:'mka',keys:S.p.filter(function(p){return !p.ok&&p.kind==='mka'}).map(function(p){return p.key})},function(){fetchNew('Confirmed.')})}});
window.addEventListener('beforeunload',function(e){var k=ch();if(k.n){e.preventDefault();e.returnValue=''}});
if(D.money&&window.innerWidth>820){document.body.className='cost';var sb=document.querySelector('[data-show]');sb.textContent='Hide costs';sb.setAttribute('aria-pressed',true)}
var qs=new URLSearchParams(location.search),q1=qs.get('t'),q2=qs.get('p');                                          /* S1446: opened at one test or one package */
if(q1&&BY[q1]){tq=$('tq').value=BY[q1][1];tOpen=q1}if(q2){var g2=S.p.filter(function(p){return key(p.name)===key(q2)})[0];if(g2){pq=$('pq').value=g2.name;open=g2.i}}
all()})();"""


_rates_old, _packs_old = P.rates_page, P.packs_page


def view():
    if not P.may():
        return Response("Not permitted.", status=403, mimetype="text/plain")
    if request.args.get("old") and request.path != PAGE or request.args.get("v") == "more":
        return (_packs_old if request.path.endswith("/packages") else _rates_old)()
    try:
        c = P.con_ro()
    except Exception:                                                      # noqa: BLE001
        return Response("The lab database is not readable just now.", status=503, mimetype="text/plain")
    try:
        d = feed(c)
    finally:
        c.close()
    if request.args.get("feed"):
        r = jsonify(d)
        r.headers["Cache-Control"] = "no-store"
        return r
    tests_first = request.path != P.PACKS
    n = sum(1 for t in d["tests"] if t[2] != len(d["groups"]) - 1)
    h = ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Tests and packages</title>"
         "<link rel='stylesheet' href='https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700&amp;display=swap' media='print' onload='this.media=&quot;all&quot;'><style>" + CSS + "</style></head><body><div class='hd'><h1>Tests and "
         "packages</h1><nav>" + ("<button data-show aria-pressed='false'>Show costs</button><a href='/finance/lab/tests/costs'>Costs</a><a href='/finance/lab/tests/expenses'>Expenses</a>" if d["money"] else "") +
         "<a href='" + P.BASE + "?tab=outputs'>Website list</a><a href='/finance/lab/tools/labmate'>For Labmate</a><a href='/finance/lab/tests/names'>Card names</a><a href='" + ("/finance/lab/tools" if P.user() in P.owners() else "/finance/lab/tools/home") + "'>Staff tools</a></nav></div><div class='tabs'><button data-tab='p' class='" + ("" if tests_first else "on") +
         "'>Packages</button><button data-tab='t' class='" + ("on" if tests_first else "") + "'>Tests</button></div><div class='two'><section class='col" + (" off" if tests_first else "") +
         "' id='cp' aria-label='Packages'><div class='top'><h2>Packages · " + str(len(d["packs"])) + "</h2><button class='b' data-new>New package</button></div><div id='un'></div><input id='pq' class='f' type='search' "
         "autocomplete='off' placeholder='Name, like Screen 2 or RAM' aria-label='Find a package'><div class='li' id='pl'></div></section><section class='col" + ("" if tests_first else " off") +
         "' id='ct' aria-label='Tests'><div class='top'><h2>Tests · " + str(n) + "</h2></div><input id='tq' class='f' type='search' autocomplete='off' placeholder='Test, like TSH or cal' aria-label='Find a test'>"
         "<div id='bd' class='col'></div><div class='li' id='tl'></div></section></div><div class='bar' id='bar' role='status'></div><script>window.DATA=" +
         json.dumps(d, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", " ").replace("\u2029", " ") + ";" + JS + "</script></body></html>")
    return Response(h, mimetype="text/html", headers={"Cache-Control": "no-store"})


def attach(bp, fin_db_getter):
    """Called by lab_door before lab_masters_page's own attach: its two short pages and its door are this file's from here on."""
    P._fin_db = fin_db_getter
    P.rates_page, P.packs_page, P.api, P.estimate_rates = view, view, api, estimate_rates
    bp.add_url_rule(PAGE, "s1445_tests", view)
    return bp


if __name__ == "__main__":
    if sys.argv[1:2] == ["seed"]:
        r_ = seed()
        print("SEED rates %d, packages %d%s; here but not on the drawing: %s" % (r_["rates"], r_["packs"], " (done before)" if r_.get("again") else "", ", ".join(r_["left"]) or "none"))
    elif sys.argv[1:2] == ["unseed"]:
        print("UNSEED %d" % unseed())
    else:
        c_ = P.con_ro()
        M_ = master(c_)
        c_.close()
        print("MASTER tests %d (Labmate's unused %d), without a rate %d, samples to confirm %d, packages %d, MRPs to write %d; names nobody knows: %s; not in the list: %s" % (
            len(M_["tests"]), sum(t["old"] for t in M_["tests"]), sum(t["rate"] is None for t in M_["tests"]), sum(1 for t in M_["tests"] if not t["ok"] and not t["old"]), len(M_["packs"]),
            len(_pkg_rows(M_)), ", ".join(t["name"] for t in M_["tests"] if t["id"].startswith("n:")) or "none", ", ".join(t["name"] for t in M_["tests"] if t["group"] == OTHER) or "none"))
