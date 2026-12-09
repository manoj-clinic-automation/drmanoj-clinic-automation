#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_masters_page.py -- kit S1201_LAB_MASTERS (NK Pathology, session 662, 08-Dec-2026). NK PATHOLOGY'S FILE.

THE OWNER, 21:36 08-Dec-2026, "Ok build please" on mock-up v2 YZL5vc8bP1K15BTm2Gbmut ("consolidate it, correct it one
place"; a box to type the right rate; each package's tests listed).

  GET  /finance/lab/masters        one page, English: (1) test rates -- Labmate . walk-in card . website, take one or type
                                   the right rate; (2) packages -- price and the tests inside from the package master and
                                   the website side by side, tick the tests, type the prices; (3) report times; (4) the
                                   list for the web vendor; (5) the list of what to change in Labmate; decided rulings
  POST /finance/lab/masters/api    every save (JSON only)

Who: the owner (darpan.owners) and the logins in the finance setting lab.masters.logins (default 'bhawna'); every other
login 403. Reads: Labmate's masters (lm_master, lab_masters.py), the frozen side lists
/root/labdata/masters/masters_sources.json (the walk-in card, the outsource list, the package master, the website read
08-Dec-2026). Writes ONLY rows of lab_answer (kinds m_rate, m_tat, m_pkg, m_vendor: who, when, old, new) -- the table
the nightly export already carries (S1199). Labmate is never written: a figure agreed here that Labmate does not carry
goes on "To change in Labmate" and leaves it by itself when the next Labmate read carries it (A-D257).
"""
import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import sys

from flask import Response, jsonify, request

KIT = "S1201_LAB_MASTERS"   # + S1202: a Labmate Charge of 0 (billed only inside a package) is no rate -- drawn "—", never a difference
LAB_DB = os.environ.get("LAB_DB", "/root/labdata/lab.db")
SOURCES = os.environ.get("LAB_MASTERS_SRC", "/root/labdata/masters/masters_sources.json")
BASE = "/finance/lab/masters"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
DASH = "—"
KINDS = ("m_rate", "m_tat", "m_pkg", "m_vendor")
# Labmate's shape, PROVEN on the live copy 08-Dec-2026 22:16 (j_analyse_S662): a test is group + subgroup + Tgrpcod
# (G01S01T13 = ESR); a sub-test billed whole is group + Tgrpcod in `subgroup`; a group billed whole is `Group`.gcode;
# a package (profile) is a TEST row of group G00 whose members are profile.Test1..Test30. The walk-in card's "Labmate
# code" is TEST.booked_code. A rate is Charge; report days Reptday (Group: reportday). PanelRates' nine categories
# (C1..C9) are not named in Labmate -- the rate of record here is the item's own Charge (DTH pays the walk-in card).
ACTIVE_DAYS = 730
RULINGS = ["DTH pays the walk-in card; the 2020 Association list is history only",
           "A test is active if billed in the last 24 months",
           "Diabetic Care Panels 1–8 and Fever Panels 3–4 stay",
           "Screen 4 = ₹2,950",
           "The newer rate file (edited 07-Oct-2026) is the walk-in card",
           "The individual-test rate list comes off the website"]

_fin_db = None


def attach(bp, fin_db_getter):
    """Called by lab_door.py at import time, BEFORE finance_app registers the blueprint."""
    global _fin_db
    _fin_db = fin_db_getter
    bp.add_url_rule(BASE, "s1201_masters", page)
    bp.add_url_rule(BASE + "/api", "s1201_masters_api", api, methods=["POST"])
    return bp


# ------------------------------------------------------------------------------------------------- who and settings
def _who():
    for name in ("finance_app", "__main__"):
        m = sys.modules.get(name)
        f = getattr(m, "current_user", None) if m is not None else None
        if callable(f):
            try:
                return f() or {}
            except Exception:                                              # noqa: BLE001
                return {}
    return {}


def user():
    return str(_who().get("user") or "").strip().lower()


def _fin():
    try:
        return _fin_db() if _fin_db else None
    except Exception:                                                      # noqa: BLE001
        return None


def setting(key, default=""):
    con = _fin()
    if con is None:
        return default
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return r[0] if r and r[0] is not None else default
    except Exception:                                                      # noqa: BLE001
        return default


def owners():
    m = sys.modules.get("darpan_app")
    con = _fin()
    if m is not None and con is not None and callable(getattr(m, "_owners", None)):
        try:
            return set(str(x).lower() for x in m._owners(con))
        except Exception:                                                  # noqa: BLE001
            pass
    v = setting("darpan.owners", "manoj") or "manoj"
    return set(w.strip().lower() for w in v.split(",") if w.strip())


def may(u=None):
    u = user() if u is None else u
    if not u:
        return False
    extra = set(w.strip().lower() for w in (setting("lab.masters.logins", "bhawna") or "").split(",") if w.strip())
    return u in owners() or u in extra


def stamp():
    return dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")


def esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def inr(x):
    if x is None:
        return DASH
    try:
        v = float(x)
    except (TypeError, ValueError):
        return esc(x)
    s = ("%d" % round(v)) if abs(v - round(v)) < 0.005 else ("%.2f" % v)
    neg, s = s.startswith("-"), s.lstrip("-")
    head, _, tail = s.partition(".")
    if len(head) > 3:
        h, last = head[:-3], head[-3:]
        parts = []
        while len(h) > 2:
            parts.insert(0, h[-2:])
            h = h[:-2]
        if h:
            parts.insert(0, h)
        head = ",".join(parts + [last])
    return ("-" if neg else "") + "₹" + head + (("." + tail) if tail else "")


def norm(s):
    s = (s or "").lower().replace("&", " and ").replace("pottassium", "potassium").replace("phosphorus", "phosphorous")
    s = re.sub(r"[^a-z0-9+]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def num(v):
    try:
        x = float(str(v).replace(",", "").replace("₹", "").strip())
        return x if x == x else None
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------------------------------------------- the data
def con_ro(path=None):
    p = path or LAB_DB
    c = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=20)
    c.execute("PRAGMA busy_timeout=20000")
    return c


ANSWER_SCHEMA = ("CREATE TABLE IF NOT EXISTS lab_answer (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL,"
                 " key TEXT NOT NULL, field TEXT NOT NULL, value TEXT, old TEXT, who TEXT, at TEXT, via TEXT,"
                 " status TEXT, note TEXT)")


def con_rw(path=None):
    p = path or LAB_DB
    if not os.path.isfile(p):
        raise FileNotFoundError(p)
    c = sqlite3.connect(p, timeout=20)
    c.execute("PRAGMA busy_timeout=20000")
    c.execute(ANSWER_SCHEMA)
    c.execute("CREATE INDEX IF NOT EXISTS lab_answer_k ON lab_answer (kind, key, field)")
    return c


def _has(c, t):
    return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone() is not None


def sources(path=None):
    try:
        with open(path or SOURCES, encoding="utf-8") as fh:
            return json.load(fh).get("sources") or {}
    except (OSError, ValueError):
        return {}


def answers(c):
    """(kind, key, field) -> the newest row not undone."""
    out = {}
    if not _has(c, "lab_answer"):
        return out
    q = "SELECT id, kind, key, field, value, old, who, at, status, note FROM lab_answer WHERE kind IN (%s) ORDER BY id" % (
        ",".join("?" * len(KINDS)))
    for r in c.execute(q, KINDS):
        d = dict(zip(("id", "kind", "key", "field", "value", "old", "who", "at", "status", "note"), r))
        k = (d["kind"], d["key"], d["field"])
        if d["status"] == "undone":
            continue
        out[k] = d
    return out


def _lc(d):
    return {str(k).lower(): (str(v).strip() if v is not None else "") for k, v in d.items()}


def labmate(c):
    """Labmate's billable items (tests, sub-tests billed whole, groups billed whole, packages) as {code, name, rate,
    days, booked, kind, members}, and the read's meta. Codes as Labmate writes them on results (G01S01T13)."""
    meta, items = {}, []
    if not _has(c, "lm_master"):
        return items, {}, meta
    meta = dict(c.execute("SELECT k, v FROM lm_master_meta")) if _has(c, "lm_master_meta") else {}
    by = {}
    for tbl, row in c.execute("SELECT tbl, row FROM lm_master ORDER BY tbl, i"):
        try:
            by.setdefault(str(tbl).lower(), []).append(_lc(json.loads(row or "{}")))
        except ValueError:
            continue
    names = {}
    for r in by.get("test", []):
        code = r.get("group", "") + r.get("subgroup", "") + r.get("tgrpcod", "")
        if not re.match(r"^G\d\dS\d\dT\d\d$", code):
            continue
        names[code] = r.get("desc", "")
        items.append({"code": code, "name": r.get("desc", ""), "rate": num(r.get("charge")) or None,   # S1202: Rs 0 = none
                      "days": r.get("reptday", ""),
                      "booked": r.get("booked_code", ""), "off": r.get("testnotinuse", "").lower() in ("true", "1"),
                      "kind": "package" if code.startswith("G00") else "test"})
    for r in by.get("subgroup", []):
        code = r.get("group", "") + r.get("tgrpcod", "")
        names.setdefault(code, r.get("desc", ""))
        if num(r.get("charge")):
            items.append({"code": code, "name": r.get("desc", ""), "rate": num(r.get("charge")), "days": r.get("reptday", ""),
                          "booked": r.get("booked_code", ""), "off": r.get("subgrpnotinuse", "").lower() in ("true", "1"),
                          "kind": "sub-test"})
    for r in by.get("group", []):
        names.setdefault(r.get("gcode", ""), r.get("desc", ""))
        if num(r.get("charge")):
            items.append({"code": r.get("gcode", ""), "name": r.get("desc", ""), "rate": num(r.get("charge")),
                          "days": r.get("reportday", ""), "booked": r.get("booked_code", ""),
                          "off": r.get("groupnotinuse", "").lower() in ("true", "1"), "kind": "group"})
    prof = {}
    for r in by.get("profile", []):
        prof[r.get("sub_code", "")] = [r.get("test%d" % i) for i in range(1, 31) if r.get("test%d" % i)]
    for it in items:
        if it["kind"] == "package":
            it["members"] = [names.get(m, m) for m in prof.get(it["code"], [])]
    used = {"tests": sum(i["kind"] == "test" for i in items), "packages": sum(i["kind"] == "package" for i in items)}
    return items, used, meta


def active_codes(c, days=ACTIVE_DAYS):
    """Labmate codes on a bill line in the last `days` days (bill_tests joined to bills), or None when not readable."""
    if not (_has(c, "bill_tests") and _has(c, "bills")):
        return None
    since = (dt.datetime.now(IST).date() - dt.timedelta(days=days)).isoformat()
    try:
        return set(r[0] for r in c.execute("SELECT DISTINCT bt.code FROM bill_tests bt JOIN bills b ON b.source = bt.source"
                                           " AND b.refno = bt.refno WHERE b.bill_date >= ? AND b.cancelled = 0", (since,)))
    except sqlite3.Error:
        return None


def model(c, src=None):
    src = sources() if src is None else src
    ans = answers(c)
    lm, used, meta = labmate(c)
    act = active_codes(c)
    lm_tests = [x for x in lm if x["kind"] != "package"]
    lm_by_booked, lm_by_name = {}, {}
    for r in lm_tests:
        if r.get("booked"):
            lm_by_booked.setdefault(r["booked"], r)
        lm_by_name.setdefault(norm(r["name"]), r)
    card = (src.get("card") or {}).get("rows") or []
    web = (src.get("website") or {}).get("rows") or []
    tat = (src.get("tat") or {}).get("rows") or []
    pm = (src.get("package_master") or {}).get("rows") or []
    # ---- 1 tests: the card and the website's single tests, each met to a Labmate item (booking code, else the same
    #      name); then every other Labmate item billed in the last 24 months
    tests, taken = {}, set()
    for x in card:
        t = tests.setdefault(x["key"], {"key": x["key"], "name": x["name"], "code": x.get("labmate_code") or ""})
        t["card"], t["card_text"] = x.get("rate"), x.get("rate_text")
    for w in web:
        if w.get("type") or w.get("code") == "NOPAGE":
            if w.get("code") == "NOPAGE":
                tests.setdefault(w["key"], {"key": w["key"], "name": w["name"], "code": ""})["web_missing"] = True
            continue
        t = tests.setdefault(w["key"], {"key": w["key"], "name": w["name"], "code": ""})
        t["web"], t["web_mrp"], t["web_code"], t["web_name"] = w.get("price"), w.get("mrp"), w.get("code"), w["name"]
    for t in tests.values():
        r = None
        for code in (t.get("code") or "").split("/"):
            r = r or lm_by_booked.get(code.strip())
        r = r or lm_by_name.get(norm(t["name"])) or lm_by_name.get(norm(t.get("web_name")))
        if r and r["code"] not in taken:
            taken.add(r["code"])
            t["lm"], t["lm_code"], t["lm_name"], t["lm_days"] = r.get("rate"), r["code"], r["name"], r.get("days")
            t["active"] = (act is None) or (r["code"] in act)
    for r in lm_tests:
        if r["code"] in taken or r.get("off") or (act is not None and r["code"] not in act):
            continue
        k = "lm:" + r["code"]
        tests[k] = {"key": k, "name": r["name"], "code": "", "lm": r.get("rate"), "lm_code": r["code"], "lm_name": r["name"],
                    "lm_days": r.get("days"), "active": True, "lm_only": True}
    for t in tests.values():
        a = ans.get(("m_rate", t["key"], "rate"))
        t["agreed"] = a
        vals = [v for v in (t.get("lm"), t.get("card"), t.get("web")) if v is not None]
        t["differ"] = len(set(round(v, 2) for v in vals)) > 1 or (t.get("web") is not None and t["web"] <= 1)
        t["state"] = "agreed" if a else ("waiting" if t["differ"] else "same")
        if a and t.get("lm") is not None and num(a["value"]) is not None and abs(num(a["value"]) - t["lm"]) > 0.004:
            t["to_labmate"] = True
        elif a and t.get("lm") is None and lm:
            t["to_labmate"] = "missing"
    test_list = sorted(tests.values(), key=lambda t: norm(t["name"]))
    # ---- 2 packages
    pk = {}
    for p in pm:
        if p.get("pkg"):
            pk.setdefault(p["pkg"], {"key": p["pkg"]})["master"] = p
    for w in web:
        if w.get("pkg") and w.get("type"):
            d = pk.setdefault(w["pkg"], {"key": w["pkg"]})
            d.setdefault("webs", []).append(w)
    price = {}
    for t in tests.values():
        for v in (t.get("agreed") and num(t["agreed"]["value"]), t.get("card"), t.get("web")):
            if v:
                price.setdefault(norm(t["name"]), v)
    for w in web:
        if w.get("type") and w.get("price"):
            for k in (w["name"],):
                price.setdefault(norm(k), w["price"])
    for d in pk.values():
        m, w = d.get("master"), (d.get("webs") or [None])[0]
        d["web"] = w
        a = set(m["tests_key"]) if m else set()
        b = set(w["includes_key"]) if w else set()
        d["both"] = sorted(a & b, key=norm) if (m and w) else sorted(a | b, key=norm)
        d["only_web"] = sorted(b - a, key=norm) if (m and w) else []
        d["only_master"] = sorted(a - b, key=norm) if (m and w) else []
        whys = []
        if m and w:
            if d["only_web"] or d["only_master"]:
                whys.append("tests differ")
            if (m.get("offer") or 0) != (w.get("price") or 0):
                whys.append("offer %s vs %s" % (inr(w.get("price")), inr(m.get("offer"))))
            if w.get("mrp") == w.get("price"):
                whys.append("MRP missing on the website")
            elif (m.get("mrp") or 0) != (w.get("mrp") or 0):
                whys.append("MRP %s vs %s" % (inr(w.get("mrp")), inr(m.get("mrp"))))
        elif w:
            whys.append("on the website only")
        else:
            whys.append("in the master only — not on the website")
        if len(d.get("webs") or []) > 1:
            whys.append("listed twice on the website (%s)" % ", ".join(x["name"] for x in d["webs"]))
        d["why"] = whys
        d["agreed"] = ans.get(("m_pkg", d["key"], "all"))
        try:
            d["agreed_v"] = json.loads(d["agreed"]["value"]) if d["agreed"] else None
        except ValueError:
            d["agreed_v"] = None
        d["state"] = "agreed" if d["agreed"] else ("waiting" if whys else "same")
        d["sum_hint"] = sum(price.get(norm(x)) or 0 for x in (d["agreed_v"] or {}).get("tests", [])) if d["agreed_v"] else None
    lm_pk = [x for x in lm if x["kind"] == "package" and not x.get("off")]
    used_pk = set()
    for d in pk.values():
        names = [norm(d["key"])] + [norm(x["name"]) for x in d.get("webs") or []] + (
            [norm(d["master"]["name"].split("—")[0])] if d.get("master") else [])
        hit = None
        for x in lm_pk:
            n = norm(x["name"])
            if x["code"] not in used_pk and n and any(n == y or (len(y) > 5 and (y in n or n in y)) for y in names if y):
                hit = x
                break
        if hit:
            used_pk.add(hit["code"])
            d["lm"] = hit
            if hit.get("rate") is not None and d.get("web") and hit["rate"] != d["web"].get("price"):
                d["why"].append("Labmate charges %s" % inr(hit["rate"]))
                if d["state"] == "same":
                    d["state"] = "waiting"
    lm_other = [x for x in lm_pk if x["code"] not in used_pk and (act is None or x["code"] in act or x.get("rate"))]
    pkg_list = sorted(pk.values(), key=lambda d: ({"waiting": 0, "same": 1, "agreed": 2}[d["state"]], norm(d["key"])))
    # ---- 3 report times
    tl = []
    for x in tat:
        r = lm_by_name.get(norm(x["name"])) or lm_by_name.get(norm(x["key"]))
        a = ans.get(("m_tat", norm(x["name"]), "time"))
        tl.append({"key": norm(x["name"]), "name": x["name"], "list": x["time"], "by": x["by"], "mrp": x.get("mrp"),
                   "lm": (r or {}).get("days"), "agreed": a, "state": "agreed" if a else "waiting"})
    # ---- 4 web vendor, 5 Labmate
    vendor = ["Take the individual-test rate list off the site (your ruling)",
              "Screen 4: ₹2,950 (your ruling; the site shows ₹2,500)"]
    for t in test_list:
        if t.get("web") is not None and t["web"] <= 1:
            vendor.append("%s shows %s — fix or remove" % (t.get("web_name") or t["name"], inr(t["web"])))
        if t.get("web_missing"):
            vendor.append("%s is in the site's search list but has no page" % t["name"])
    codes = {}
    for w in web:
        if w.get("code") and w["code"] != "NOPAGE":
            codes.setdefault(w["code"], []).append(w["name"])
    for code, names in sorted(codes.items()):
        if len(names) > 1 and len(set(norm(n).replace(" basic", "") for n in names)) > 1:
            vendor.append("Code %s is used by %s — one item each" % (code, " and ".join(names)))
    vendor.append("\"Report in 24 hours\" on every item — the agreed report times instead")
    for d in pkg_list:
        w, v = d.get("web"), d.get("agreed_v")
        if not w:
            continue
        if v:
            ch = []
            if set(v.get("tests") or []) != set(w["includes_key"]):
                ch.append("tests: %s" % ", ".join(v.get("tests") or []))
            if num(v.get("offer")) is not None and num(v.get("offer")) != w.get("price"):
                ch.append("offer %s" % inr(v.get("offer")))
            if num(v.get("mrp")) is not None and num(v.get("mrp")) != w.get("mrp"):
                ch.append("MRP %s" % inr(v.get("mrp")))
            if ch:
                vendor.append("%s — %s" % (w["name"], "; ".join(ch)))
        elif w.get("mrp") == w.get("price"):
            vendor.append("%s — the crossed-out MRP is missing" % w["name"])
    sent = ans.get(("m_vendor", "list", "sent"))
    labm = [t for t in test_list if t.get("to_labmate")]
    tiles = {"lm_tests": ("%d of %d" % (sum(1 for x in lm if x["kind"] != "package" and (act is None or x["code"] in act)),
                                       sum(1 for x in lm if x["kind"] != "package"))) if lm else None, "waiting": sum(t["state"] == "waiting" for t in test_list) +
             sum(d["state"] == "waiting" for d in pkg_list) + sum(1 for x in tl if x["state"] == "waiting"),
             "labmate": len(labm), "vendor": len(vendor)}
    return {"lm_other": lm_other, "active_known": act is not None, "tests": test_list, "pkgs": pkg_list, "tat": tl, "vendor": vendor, "sent": sent, "labmate": labm,
            "tiles": tiles, "used": used, "meta": meta, "price": price,
            "all_tests": sorted(set(norm(x) and x for x in [t["name"] for t in test_list] +
                                    [x for d in pkg_list for x in d["both"] + d["only_web"] + d["only_master"]]), key=norm)}


# -------------------------------------------------------------------------------------------------------- drawing
CSS = ("body{margin:0;background:#F4F6F8;font-family:Inter,system-ui,sans-serif;color:#1D2731}*{box-sizing:border-box}"
       "a{color:#0F6E78}.w{max-width:1280px;margin:0 auto;padding:28px 20px 60px;display:flex;flex-direction:column;gap:24px}"
       "h1{margin:6px 0 0;font-size:28px}h2{margin:0;font-size:19px}.mu{color:#56626E}.sm{font-size:13px}"
       ".tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}"
       "@media(max-width:760px){.tiles{grid-template-columns:repeat(2,minmax(0,1fr))}.g3{grid-template-columns:1fr!important}}"
       ".tile{background:#fff;border:1px solid #D5DCE3;border-radius:10px;padding:14px}.tile b{display:block;font-size:26px;margin-top:4px}"
       ".tile.am{border-color:#E8B46A}.tile.am b{color:#8A5A12}"
       "section{background:#fff;border:1px solid #D5DCE3;border-radius:10px;overflow:hidden}"
       ".sh{padding:16px 18px 8px}.sh .mu{font-size:14px;margin-top:4px}.box{overflow-x:auto}"
       "table{border-collapse:collapse;width:100%;font-size:14px}th{text-align:left;font-weight:600;color:#4A5561;font-size:12px;"
       "text-transform:uppercase;letter-spacing:.04em;padding:9px 10px;border-bottom:1px solid #D5DCE3;background:#F8FAFB}"
       "td{padding:9px 10px;border-bottom:1px solid #E6EBF0;vertical-align:middle}tr.ok td{background:#F1F8F6}"
       "button{font:inherit;font-size:13px;min-height:36px;padding:0 11px;border-radius:6px;border:1px solid #C4CDD6;"
       "background:#fff;color:#1D2731;cursor:pointer;white-space:nowrap}button.pri{background:#0F6E78;border-color:#0F6E78;color:#fff}"
       "input.rs{font:inherit;font-size:14px;width:92px;min-height:36px;padding:0 8px;border:1px solid #C4CDD6;border-radius:6px}"
       ".row{display:flex;gap:6px;flex-wrap:wrap;align-items:center}.bad{color:#B3261E;font-weight:600}"
       ".tabs{display:flex;gap:6px;flex-wrap:wrap;padding:0 18px 10px}.tabs a{padding:6px 12px;border:1px solid #C4CDD6;"
       "border-radius:16px;text-decoration:none;font-size:13px;color:#1D2731}.tabs a.on{background:#0F6E78;color:#fff;border-color:#0F6E78}"
       "details.pk{border:1px solid #D5DCE3;border-radius:8px;padding:12px 14px;margin:0 18px 10px}summary{cursor:pointer;font-weight:600;font-size:15px}"
       "summary .why{font-weight:400;color:#8A5A12;font-size:14px}summary .ok{font-weight:400;color:#2E7D5B;font-size:14px}"
       ".g3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin-top:12px;font-size:14px}"
       ".tg{display:inline-block;font-size:13px;padding:3px 8px;border-radius:5px;margin:0 5px 5px 0;background:#EEF1F4}"
       ".tw{background:#FDEBD8;color:#7A4510}.tm{background:#DCEBF7;color:#1B4F7A}.ag{border-top:1px solid #E6EBF0;margin-top:12px;"
       "padding-top:10px;display:flex;flex-direction:column;gap:10px;font-size:14px}.ck{display:flex;flex-wrap:wrap;gap:6px 16px}"
       ".two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}@media(max-width:760px){.two{grid-template-columns:1fr}}"
       ".ven{background:#FFFBF3;border-color:#E8B46A;padding:16px 18px}.lab{background:#F3F8FB;border-color:#B9D3E6;padding:16px 18px}"
       "ol,ul{margin:8px 0;padding-left:20px;line-height:1.7;font-size:14px}.foot{font-size:13px;color:#56626E}"
       "@media print{.np{display:none}body{background:#fff}}")

JS = r"""
function post(b,el){if(el)el.disabled=true;fetch('%BASE%/api',{method:'POST',credentials:'same-origin',
 headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()})
 .then(function(j){if(j.ok){location.reload()}else{alert(j.error||'Not saved');if(el)el.disabled=false}})
 .catch(function(){alert('No network - try again');if(el)el.disabled=false})}
function v(id){var e=document.getElementById(id);return e?e.value.trim():''}
function pkgSave(i,key,el){var bs=document.querySelectorAll('[data-p="'+i+'"]:checked'),t=[];for(var k=0;k<bs.length;k++)t.push(bs[k].value);
 var x=v('pa'+i);if(x)t.push(x);post({a:'pkg',key:key,tests:t,offer:v('po'+i),mrp:v('pm'+i)},el)}
function sumUp(i){var p=window.PRICE||{},bs=document.querySelectorAll('[data-p="'+i+'"]:checked'),s=0,miss=0;
 for(var k=0;k<bs.length;k++){var n=bs[k].getAttribute('data-n');if(p[n])s+=p[n];else miss++}
 var e=document.getElementById('ps'+i);if(e)e.textContent='Sum of the ticked tests at their single rates: Rs '+s.toLocaleString('en-IN')+(miss?' (+'+miss+' without a rate)':'')}
function copyList(){var t=document.getElementById('vtext').value;if(navigator.clipboard){navigator.clipboard.writeText(t).then(function(){alert('Copied')})}
 else{var e=document.getElementById('vtext');e.style.display='block';e.select();document.execCommand('copy');alert('Copied')}}
""".replace("%BASE%", BASE)


def shell(body, code=200):
    html = ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,"
            "initial-scale=1'><title>Lab masters</title><link rel='stylesheet' href='https://fonts.googleapis.com/css2?"
            "family=Inter:wght@400;600;700&display=swap'><style>%s</style></head><body>%s<script>%s</script></body></html>"
            % (CSS, body, JS))
    return Response(html, status=code, mimetype="text/html", headers={"Cache-Control": "no-store"})


def _agreed_cell(a):
    return ("<span><b>%s</b> · %s %s · <a href='#' onclick=\"post({a:'undo',id:%d},null);return false\">Undo</a></span>"
            % (esc(inr(a["value"]) if num(a["value"]) is not None else a["value"]), esc(a["who"]), esc((a["at"] or "")[:16]),
               a["id"]))


def _rate_row(t, i):
    if t["state"] == "agreed":
        right = _agreed_cell(t["agreed"])
    else:
        btn = []
        for src, lab in (("lm", "Labmate"), ("card", "Card"), ("web", "Website")):
            if t.get(src) is not None and not (src == "web" and t[src] <= 1):
                btn.append("<button onclick=\"post({a:'rate',key:%s,src:'%s'},this)\">%s</button>"
                           % (esc(json.dumps(t["key"])), src, lab))
        right = ("<div class='row'>%s<label class='sm mu'>or ₹ <input class='rs' id='r%d' inputmode='decimal' aria-label='Correct "
                 "rate for %s'></label><button class='pri' onclick=\"post({a:'rate',key:%s,value:v('r%d')},this)\">Save</button>"
                 "</div>" % ("".join(btn), i, esc(t["name"]), esc(json.dumps(t["key"])), i))
    web = DASH if t.get("web") is None else inr(t["web"])
    if t.get("web") is not None and t["web"] <= 1:
        web = "<span class='bad'>%s (typo)</span>" % inr(t["web"])
    elif t.get("web_missing"):
        web = "<span class='bad'>no page</span>"
    card = esc(t.get("card_text")) if t.get("card") is None and t.get("card_text") else inr(t.get("card"))
    nm = esc(t["name"]) + (("<div class='sm mu'>Labmate: %s</div>" % esc(t["lm_name"]))
                            if t.get("lm_name") and norm(t["lm_name"]) != norm(t["name"]) and not t.get("lm_only") else "")
    return ("<tr class='%s'><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
        "ok" if t["state"] == "agreed" else "", nm, esc(t.get("lm_code") or t.get("code") or DASH),
        inr(t.get("lm")) if t.get("lm") is not None else DASH, card, web, right))


def _tags(xs, cls=""):
    return "".join("<span class='tg %s'>%s</span>" % (cls, esc(x)) for x in xs) or "<span class='mu'>—</span>"


def _pkg(d, i, m):
    w, ms, v = d.get("web"), d.get("master"), d.get("agreed_v")
    head = ("<span class='ok'> · agreed by %s %s</span>" % (esc(d["agreed"]["who"]), esc(d["agreed"]["at"][:10]))
            if d["state"] == "agreed" else (" <span class='why'>· %s</span>" % esc(" · ".join(d["why"])) if d["why"]
                                           else " <span class='ok'>· the two agree</span>"))
    name = (w or {}).get("name") or (ms or {}).get("name") or d["key"]
    col_w = ("<div><b>Website</b> (%d listed)<div style='margin-top:6px'>%s%s</div><div class='mu'>Offer %s · MRP shown %s"
             " · code %s</div></div>" % (len(w["includes"]), _tags(d["both"] if ms else []), _tags(
                 d["only_web"] if ms else w["includes_key"], "tw"), inr(w.get("price")), inr(w.get("mrp")), esc(w.get("code")))
             if w else "<div><b>Website</b><div class='mu'>not on the website</div></div>")
    col_m = ("<div><b>Package master</b> (May 2026)<div style='margin-top:6px'>%s%s</div><div class='mu'>Offer %s · MRP %s · %s"
             "</div><div class='mu sm'>As written: %s</div></div>" % (
                 _tags(d["both"] if w else []), _tags(d["only_master"] if w else ms["tests_key"], "tm"), inr(ms.get("offer")),
                 inr(ms.get("mrp")), esc(ms.get("status") or ""), esc(ms.get("tests_text")))
             if ms else "<div><b>Package master</b><div class='mu'>not in the master</div></div>")
    lp = d.get("lm")
    col_l = ("<div><b>Labmate package</b> (%s)<div style='margin-top:6px'>%s</div><div class='mu'>Charge %s · code %s</div></div>"
             % (esc(lp["name"]), _tags(lp.get("members") or []), inr(lp.get("rate")), esc(lp["code"])) if lp else
             "<div><b>Labmate package</b><div class='mu'>%s</div></div>" % (
                 "not read yet" if not m["meta"] else "none found under this name"))
    union = list(dict.fromkeys(d["both"] + d["only_web"] + d["only_master"]))
    if v:
        union = list(dict.fromkeys(union + list(v.get("tests") or [])))
    ticked = set(v.get("tests") or []) if v else set(d["both"] if (w and ms) else union)
    cks = "".join("<label><input type='checkbox' data-p='%d' data-n='%s' value='%s'%s onchange='sumUp(%d)'> %s</label>" % (
        i, esc(norm(x)), esc(x), " checked" if x in ticked else "", i, esc(x)) for x in union)
    offer = (v or {}).get("offer") or ""
    mrp = (v or {}).get("mrp") or ""
    return ("<details class='pk'%s><summary>%s%s</summary><div class='g3'>%s%s%s</div><div class='ag'><b>Agreed tests</b>"
            "<div class='ck'>%s<label>+ <input class='rs' style='width:200px' id='pa%d' list='alltests' placeholder='add a test'>"
            "</label></div><div class='row'><label>Offer ₹ <input class='rs' id='po%d' value='%s' inputmode='decimal'></label>"
            "<label>MRP ₹ <input class='rs' id='pm%d' value='%s' inputmode='decimal'></label><span class='mu' id='ps%d'></span>"
            "<button class='pri' onclick=\"pkgSave(%d,%s,this)\">Save %s</button>%s</div></div></details>" % (
                " open" if i == 0 and d["state"] == "waiting" else "", esc(name), head, col_w, col_m, col_l, cks, i, i, esc(offer),
                i, esc(mrp), i, i, esc(json.dumps(d["key"])), esc(name),
                (" <a href='#' onclick=\"post({a:'undo',id:%d},null);return false\">Undo</a>" % d["agreed"]["id"])
                if d["agreed"] else ""))


def _tat_row(x, i):
    if x["state"] == "agreed":
        right = _agreed_cell(x["agreed"])
    else:
        right = ("<div class='row'><button onclick=\"post({a:'tat',key:%s,src:'list'},this)\">List</button>%s"
                 "<input class='rs' id='t%d' placeholder='e.g. 4 h'><button class='pri' onclick=\"post({a:'tat',key:%s,"
                 "value:v('t%d')},this)\">Save</button></div>" % (
                     esc(json.dumps(x["key"])), ("<button onclick=\"post({a:'tat',key:%s,src:'lm'},this)\">Labmate</button>"
                                                 % esc(json.dumps(x["key"]))) if x.get("lm") else "", i,
                     esc(json.dumps(x["key"])), i))
    return "<tr class='%s'><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
        "ok" if x["state"] == "agreed" else "", esc(x["name"]), esc(x.get("lm") or DASH), esc(x["list"]), esc(x["by"]), right)


def draw(m, show="waiting"):
    tl = m["tiles"]
    meta = m["meta"]
    lm_line = ("Labmate read: %s" % esc(meta.get("asof", "")[:16])) if meta else "Labmate: not read yet"
    tests = [t for t in m["tests"] if show == "all" or t["state"] == show]
    out = ["<div class='w'><div class='row' style='justify-content:space-between;align-items:flex-end'><div>"
           "<div class='sm mu'>NK Pathology · Dr Manoj and Dr Bhawna</div><h1>Lab masters — tests, rates and packages in one place</h1>"
           "<div class='mu' style='max-width:900px;margin-top:6px'>Every source side by side: Labmate, the walk-in card, the package "
           "master and the website. Where none is right, type the correct figure. What you agree here is the lab's one master; "
           "what Labmate must change goes on the list for the lab staff (bills stay Labmate's).</div></div>"
           "<div class='sm mu'>%s · Website read: 08-12-2026</div></div>" % lm_line]
    out.append("<div class='tiles'><div class='tile'>Labmate tests billed in 24 months<b>%s</b></div><div class='tile am'>Waiting for your word<b>%d</b>"
               "</div><div class='tile'>To change in Labmate<b>%d</b></div><div class='tile'>For the web vendor<b>%d</b></div></div>"
               % (tl["lm_tests"] or DASH, tl["waiting"], tl["labmate"], tl["vendor"]))
    rows = "".join(_rate_row(t, i) for i, t in enumerate(tests)) or (
        "<tr><td colspan='6' class='mu'>Nothing here.</td></tr>")
    cnt = {s: sum(t["state"] == s for t in m["tests"]) for s in ("waiting", "same", "agreed")}
    tabs = "".join("<a class='%s' href='?show=%s#rates'>%s (%d)</a>" % ("on" if show == s else "", s, lab, n) for s, lab, n in (
        ("waiting", "Waiting", cnt["waiting"]), ("same", "All sources agree", cnt["same"]), ("agreed", "Agreed", cnt["agreed"]),
        ("all", "All", len(m["tests"]))))
    out.append("<section id='rates'><div class='sh'><h2>1 · Test rates</h2><div class='mu'>DTH pays the walk-in card. Take one "
               "source, or type the correct rate and Save. A rate that differs from Labmate's goes on “To change in Labmate”."
               "</div></div><div class='tabs np'>%s</div><div class='box'><table><thead><tr><th>Test</th><th>Labmate code</th>"
               "<th>Labmate</th><th>Walk-in card</th><th>Website</th><th>Agreed rate</th></tr></thead><tbody>%s</tbody></table>"
               "</div></section>" % (tabs, rows))
    out.append("<section><div class='sh'><h2>2 · Packages — price and the tests inside</h2><div class='mu'>Each package opens to "
               "its tests from every source. <span class='tg tw'>only on the website</span> <span class='tg tm'>only in the "
               "master</span> Tick what the package should hold, add any test, type the prices, Save.</div></div>%s</section>"
               % "".join(_pkg(d, i, m) for i, d in enumerate(m["pkgs"])))
    if m.get("lm_other"):
        out.append("<details style='background:#fff;border:1px solid #D5DCE3;border-radius:10px;padding:14px 18px'><summary>Labmate"
                   " packages on neither the website nor the master · %d</summary><ul>%s</ul></details>" % (
                       len(m["lm_other"]), "".join("<li>%s — %s · %s</li>" % (esc(x["name"]), inr(x.get("rate")), esc(
                           ", ".join(x.get("members") or []))) for x in m["lm_other"])))
    out.append("<section><div class='sh'><h2>3 · Report times</h2><div class='mu'>The outsource list (Aug-2026): in-house times and"
               " tests sent to SRL. Take the list, Labmate's, or type the right time.</div></div><div class='box'><table><thead>"
               "<tr><th>Test</th><th>Labmate</th><th>Outsource list</th><th>Done by</th><th>Agreed</th></tr></thead><tbody>%s"
               "</tbody></table></div></section>" % "".join(_tat_row(x, i) for i, x in enumerate(m["tat"])))
    vtext = "NK Pathology — website corrections (%s)\n%s" % (dt.datetime.now(IST).strftime("%d-%m-%Y"), "\n".join(
        "%d. %s" % (i + 1, x) for i, x in enumerate(m["vendor"])))
    sent = m["sent"]
    labm = "".join("<li>%s — Labmate %s → %s</li>" % (esc(t["name"]), inr(t.get("lm")) if t.get("lm") is not None else "none",
                                                       inr(t["agreed"]["value"])) for t in m["labmate"]) or \
        "<li class='mu'>Nothing yet — it fills as you agree rates.</li>"
    out.append("<div class='two'><section class='ven'><h2>4 · To send to the web vendor</h2><ol>%s</ol><textarea id='vtext' "
               "style='display:none'>%s</textarea><div class='row np'><button class='pri' onclick='copyList()'>Copy for WhatsApp"
               "</button><button onclick=\"post({a:'sent'},this)\">Mark as sent</button><span class='sm mu'>%s</span></div></section>"
               "<section class='lab'><h2>5 · To change in Labmate</h2><ul>%s</ul><div class='sm mu'>The next Labmate read takes a "
               "line off by itself when Labmate carries the agreed rate.</div><div class='row np' style='margin-top:8px'>"
               "<button class='pri' onclick='window.print()'>Print for the lab</button></div></section></div>" % (
                   "".join("<li>%s</li>" % esc(x) for x in m["vendor"]), esc(vtext),
                   ("Last sent %s by %s" % (esc(sent["at"][:16]), esc(sent["who"]))) if sent else "Not sent yet", labm))
    out.append("<details style='background:#fff;border:1px solid #D5DCE3;border-radius:10px;padding:14px 18px'><summary>Already "
               "decided · %d</summary><ul>%s</ul></details>" % (len(RULINGS), "".join("<li>%s</li>" % esc(x) for x in RULINGS)))
    out.append("<div class='foot'>Every save is kept with who and when, and can be undone. Sources: walk-in card (07-Oct-2026), "
               "outsource list (Aug-2026), package master (21-May-2026), website (read 08-Dec-2026)%s.</div>" % (
                   (", Labmate (%s)" % esc(meta.get("copy"))) if meta else ""))
    out.append("<datalist id='alltests'>%s</datalist></div>" % "".join("<option value='%s'>" % esc(x) for x in m["all_tests"]))
    out.append("<script>window.PRICE=%s;</script>" % json.dumps(m["price"]).replace("</", "<\\/"))
    return "".join(out)


# ------------------------------------------------------------------------------------------------------- the doors
def page():
    if not may():
        return Response("Not permitted.", status=403, mimetype="text/plain")
    show = request.args.get("show", "waiting")
    if show not in ("waiting", "same", "agreed", "all"):
        show = "waiting"
    try:
        c = con_ro()
    except sqlite3.Error:
        return shell("<div class='w'><h1>Lab masters</h1><p class='mu'>The lab database is not readable just now.</p></div>", 503)
    try:
        m = model(c)
    finally:
        c.close()
    return shell(draw(m, show))


def _bad(msg, code=400):
    return jsonify({"ok": False, "error": msg}), code


def _write(kind, key, field, value, who, old=None, note=None):
    c = con_rw()
    try:
        c.execute("INSERT INTO lab_answer (kind, key, field, value, old, who, at, via, status, note) VALUES (?,?,?,?,?,?,?,?,?,?)",
                  (kind, key, field, value, old, who, stamp(), "masters", None, note))
        c.commit()
    finally:
        c.close()


def api():
    u = user()
    if not may(u):
        return _bad("Not permitted.", 403)
    if not request.is_json:
        return _bad("JSON only", 415)
    j = request.get_json(silent=True) or {}
    a = str(j.get("a") or "")
    key = str(j.get("key") or "")[:200]
    c = con_ro()
    try:
        m = model(c)
        ans = answers(c)
    finally:
        c.close()
    if a == "rate":
        t = next((x for x in m["tests"] if x["key"] == key), None)
        if t is None:
            return _bad("Unknown test.")
        src = str(j.get("src") or "")
        val = t.get(src) if src in ("lm", "card", "web") else num(j.get("value"))
        if val is None or not (0 < val <= 200000):
            return _bad("Type a rate in rupees.")
        if src == "web" and val <= 1:
            return _bad("The website's figure is a typo.")
        old = ans.get(("m_rate", key, "rate"))
        _write("m_rate", key, "rate", ("%.2f" % val).rstrip("0").rstrip("."), u, old["value"] if old else None,
               note=("from " + src) if src else "typed")
    elif a == "tat":
        x = next((y for y in m["tat"] if y["key"] == key), None)
        if x is None:
            return _bad("Unknown test.")
        src = str(j.get("src") or "")
        val = x["list"] if src == "list" else (x.get("lm") if src == "lm" else str(j.get("value") or "").strip()[:40])
        if not val:
            return _bad("Type the time, e.g. 4 h or 2 days.")
        old = ans.get(("m_tat", key, "time"))
        _write("m_tat", key, "time", str(val), u, old["value"] if old else None, note=("from " + src) if src else "typed")
    elif a == "pkg":
        d = next((y for y in m["pkgs"] if y["key"] == key), None)
        if d is None:
            return _bad("Unknown package.")
        tests = [str(x).strip()[:120] for x in (j.get("tests") or []) if str(x).strip()][:120]
        if not tests:
            return _bad("Tick at least one test.")
        offer, mrp = num(j.get("offer")), num(j.get("mrp"))
        if offer is None or not (0 < offer <= 200000):
            return _bad("Type the offer price.")
        if mrp is not None and mrp < offer:
            return _bad("The MRP is below the offer.")
        old = ans.get(("m_pkg", key, "all"))
        _write("m_pkg", key, "all", json.dumps({"tests": list(dict.fromkeys(tests)), "offer": offer, "mrp": mrp},
                                               ensure_ascii=False), u, old["value"] if old else None)
    elif a == "sent":
        text = "\n".join(m["vendor"])
        _write("m_vendor", "list", "sent", text, u, note=hashlib.sha1(text.encode("utf-8")).hexdigest()[:12])
    elif a == "undo":
        try:
            rid = int(j.get("id") or 0)
        except (TypeError, ValueError):
            return _bad("Unknown entry.")
        c = con_rw()
        try:
            r = c.execute("SELECT kind, status FROM lab_answer WHERE id=?", (rid,)).fetchone()
            if not r or r[0] not in KINDS or r[1] == "undone":
                return _bad("Nothing to undo.")
            c.execute("UPDATE lab_answer SET status='undone' WHERE id=?", (rid,))
            c.execute("INSERT INTO lab_answer (kind, key, field, value, old, who, at, via, status, note) SELECT kind, key, field,"
                      " NULL, value, ?, ?, 'masters', 'undone', 'undo of ' || id FROM lab_answer WHERE id=?", (u, stamp(), rid))
            c.commit()
        finally:
            c.close()
    else:
        return _bad("Unknown action.")
    return jsonify({"ok": True})
