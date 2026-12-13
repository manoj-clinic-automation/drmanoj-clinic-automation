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


# =====================================================================================================================
# S1293_LAB_RATES_FINALISE (NK Pathology, session 694, 13-Dec-2026) -- kit 5 of S691_NK_JOURNEY_BUILD_PLAN_v1, the
# frame "Rates -- finalise" of mock-up v6 (46e4jNkwzZgwp2d2vVcKPW, his 20:28 word). ONE APPENDED BLOCK: everything above
# stands; this block re-binds page() and api() (attach() reads them when lab_door calls it, after this import).
#   * Rates: only the tests IN USE (billed in 24 months; a sub-line with no rate of its own is never a row), each with
#     its Labmate code and bills in the last 12 months; Labmate . walk-in card . website side by side; a Pick or a typed
#     rate per row; tabs Left to decide . Differs . Decided . Profiles . Duplicates; two bulk rules, each two taps and
#     each undone as a batch; "Goes to" says what a decision feeds.
#   * Packages: the NK packages (as before) + the MKA sets (RAM . A 1 . PP3 . A1 plus . VBHP) with their tests and one rate.
#   * Outputs, re-made on every decision: the Estimate rate table (walk-in card = the DTH rate), the website vendor's
#     list, the engineer's list for Labmate (rate changes, duplicates to merge, the "in use" switch) -- each printable.
#   * estimate_rates(c) -- the table kit 6's Estimate screen reads. Nothing is chosen for him: a row with no decision
#     stays out of the table unless every source already agrees.
# Writes ONLY lab_answer rows (new kinds m_dup, m_mka; bulk rows are m_rate with a note 'bulk:<rule>:<batch>').
# =====================================================================================================================
KIT5 = "S1293_LAB_RATES_FINALISE"
KINDS = tuple(KINDS) + ("m_dup", "m_mka")
DUP_FAMILIES = (("LFT", ("G00S06T10", "G00S02T10", "G00S02T14")), ("KFT", ("G00S06T11", "G00S02T09", "G00S02T13")),
                ("WIDAL", ("G08S01T21", "G08S01T83")), ("GBP", ("G01S01T29", "G11S01T01")))
MKA_SETS = ("RAM", "A 1", "PP3", "A1 plus", "VBHP")
MKA_LABMATE = {"A 1": "G00S06T02"}                     # a set Labmate already carries as a profile (S668 s2)
PROFILE_ALIAS = {"complete haemogram": ("complete hemogram", "complete blood count cbc", "cbc"),
                 "lipid profile": ("lipid profile",), "liver function test": ("liver function test", "lft"),
                 "kidney function tests": ("kidney function test", "kft"), "blood group and rh typing": ("blood group",)}
USE_DAYS = 365


def usage(c, days=USE_DAYS):
    """Labmate code -> bills in the last `days` days that carried it, or {} when not readable."""
    if not (_has(c, "bill_tests") and _has(c, "bills")):
        return {}
    since = (dt.datetime.now(IST).date() - dt.timedelta(days=days)).isoformat()
    try:
        return dict(c.execute("SELECT bt.code, COUNT(DISTINCT b.source || '|' || b.refno) FROM bill_tests bt JOIN bills b"
                              " ON b.source = bt.source AND b.refno = bt.refno WHERE b.bill_date >= ? AND b.cancelled = 0"
                              " GROUP BY bt.code", (since,)))
    except sqlite3.Error:
        return {}


def _close(a, b):
    return a is not None and b is not None and abs(float(a) - float(b)) < 0.005


def _settle(r, ans):
    """state . differ . agreed . the rate in force . what the decision feeds."""
    a = ans.get(("m_rate", r["key"], "rate"))
    r["agreed"] = a
    vals = [r[k] for k in ("lm", "card") if r.get(k) is not None] + ([r["web"]] if r.get("web") is not None and r["web"] > 1 else [])
    r["differ"] = len(set(round(v, 2) for v in vals)) > 1 or (r.get("web") is not None and r["web"] <= 1)
    r["state"] = "agreed" if a else ("waiting" if r["differ"] or not vals else "same")
    r["rate"] = num(a["value"]) if a else (vals[0] if r["state"] == "same" else None)
    goes = []
    if r["rate"] is not None:
        goes.append("card list")
        if r.get("web") is not None and not _close(r["web"], r["rate"]):
            goes.append("website")
        if r.get("lm") is None or not _close(r["lm"], r["rate"]):
            goes.append("Labmate (engineer's list)")
    r["goes"] = goes
    return r


def model5(c, src=None):
    src = sources() if src is None else src
    m = model(c, src)
    ans = answers(c)
    lm, _used, meta = labmate(c)
    act = active_codes(c)
    use = usage(c)
    by_code = dict((x["code"], x) for x in lm)
    rows, spare = [], []
    for t in m["tests"]:
        code = t.get("lm_code")
        if not code:
            spare.append(t)
            continue
        if act is not None and code not in act:
            continue
        if t.get("lm") is None and t.get("card") is None and t.get("web") is None:
            continue                                          # a sub-line billed through its parent (S668 s4)
        r = dict(t)
        r.update(kind="test", code5=code, bills=use.get(code, 0))
        rows.append(_settle(r, ans))
    unused = sum(1 for x in lm if x["kind"] != "package" and not x.get("off") and act is not None and x["code"] not in act)
    # ---- profiles in use: Labmate's packages billed in 24 months; the card / website figure met by booking code, name
    profs, took = [], set()
    for x in lm:
        if x["kind"] != "package" or x.get("off") or (act is not None and x["code"] not in act) or (act is None and not x.get("rate")):
            continue
        names = set([norm(x["name"])] + list(PROFILE_ALIAS.get(norm(x["name"]), ())))
        r = {"key": "lm:" + x["code"], "name": x["name"], "lm": x.get("rate"), "lm_code": x["code"], "code5": x["code"],
             "lm_name": x["name"], "kind": "profile", "bills": use.get(x["code"], 0), "members": x.get("members") or []}
        for side in ("card", "web"):                          # the card and the website may sit on two separate rows
            for t in spare:
                if t["key"] in took or t.get(side) is None:
                    continue
                codes = [s.strip() for s in (t.get("code") or "").split("/") if s.strip()]
                if (x.get("booked") and x["booked"] in codes) or norm(t["name"]) in names or norm(t.get("web_name")) in names:
                    took.add(t["key"])
                    if side == "card":
                        r.update(card=t.get("card"), card_text=t.get("card_text"))
                    if t.get("web") is not None and r.get("web") is None:
                        r.update(web=t.get("web"), web_name=t.get("web_name"))
                    break
        profs.append(_settle(r, ans))
    rows.sort(key=lambda r: (-r["bills"], norm(r["name"])))
    profs.sort(key=lambda r: (-r["bills"], norm(r["name"])))
    # ---- duplicates: the families S668 found; the busiest first; his Keep decides which survives in Labmate
    dups = []
    for fam, codes in DUP_FAMILIES:
        ms = [{"code": k, "name": by_code[k]["name"], "rate": by_code[k].get("rate"), "bills": use.get(k, 0)}
              for k in codes if k in by_code]
        if len(ms) < 2:
            continue
        ms.sort(key=lambda d: -d["bills"])
        keep = ans.get(("m_dup", fam, "keep"))
        dups.append({"key": fam, "members": ms, "keep": keep, "state": "agreed" if keep else "waiting"})
    # ---- the MKA sets: their tests and one rate (A 1 is a Labmate profile -- its members shown, not chosen)
    mka = []
    for nm in MKA_SETS:
        a = ans.get(("m_mka", nm, "all"))
        try:
            v = json.loads(a["value"]) if a else None
        except ValueError:
            v = None
        hint = by_code.get(MKA_LABMATE.get(nm, ""))
        mka.append({"key": nm, "agreed": a, "v": v, "lm": hint, "state": "agreed" if v else "waiting"})
    allr = rows + profs
    b1 = [r for r in allr if r["state"] == "waiting" and r.get("lm") is not None and _close(r["lm"], r.get("card"))]
    b2 = [r for r in allr if r["state"] == "waiting" and r.get("card") is not None]
    batches = []
    if _has(c, "lab_answer"):
        for note, n, at, who in c.execute("SELECT note, COUNT(*), MIN(at), MIN(who) FROM lab_answer WHERE kind='m_rate'"
                                          " AND note LIKE 'bulk:%' AND status IS NULL GROUP BY note ORDER BY MIN(id) DESC"):
            batches.append({"note": note, "n": n, "at": at, "who": who})
    # ---- the outputs
    est = []
    for r in allr:
        if r["rate"] is not None:
            est.append({"code": r["code5"], "name": r["name"], "rate": r["rate"], "kind": r["kind"],
                        "how": "decided" if r["agreed"] else "all sources agree"})
    for d in mka:
        if d["v"] and num(d["v"].get("rate")):
            est.append({"code": "MKA:" + d["key"], "name": d["key"], "rate": num(d["v"]["rate"]), "kind": "mka",
                        "how": "decided", "tests": d["v"].get("tests") or []})
    for d in m["pkgs"]:
        v, ms = d.get("agreed_v"), d.get("master")
        offer = num((v or {}).get("offer")) if v else (ms or {}).get("offer")
        if offer:
            est.append({"code": "PKG:" + d["key"], "name": ((d.get("web") or {}).get("name") or (ms or {}).get("name") or d["key"]),
                        "rate": offer, "kind": "package", "how": "decided" if v else "package master",
                        "mrp": num((v or {}).get("mrp")) if v else (ms or {}).get("mrp"),
                        "tests": (v or {}).get("tests") if v else (ms or {}).get("tests_key") or []})
    vendor = list(m["vendor"])
    for r in allr:
        if r["rate"] is not None and "website" in r["goes"]:
            vendor.append("%s: the website shows %s, the rate is %s" % (r.get("web_name") or r["name"], inr(r["web"]), inr(r["rate"])))
    eng = []
    for r in allr:
        if r["agreed"] and "Labmate (engineer's list)" in r["goes"]:
            eng.append("%s %s: Labmate %s → %s" % (r["code5"], r["name"], inr(r["lm"]) if r.get("lm") is not None else "no rate",
                                                     inr(r["rate"])))
    for d in dups:
        if d["keep"]:
            k = d["keep"]["value"]
            eng.append("%s: keep %s; merge %s into it and mark them not in use" % (
                d["key"], k, ", ".join(x["code"] for x in d["members"] if x["code"] != k)))
    unused_codes = sorted(x["code"] for x in lm if not x.get("off") and act is not None and x["code"] not in act)
    if unused_codes:
        eng.append("The \"in use\" switch: mark the %d items not billed in 24 months as not in use (list below)" % len(unused_codes))
    left = sum(r["state"] == "waiting" for r in allr)          # the duplicates are counted on their own tab
    tiles = {"in_use": len(rows), "profiles": len(profs), "unused": unused, "differ": sum(bool(r["differ"]) for r in allr),
             "decided": sum(r["state"] == "agreed" for r in allr),
             "left": left, "act_known": act is not None}
    by_key = dict((r["key"], r) for r in allr)
    return {"m": m, "rows": rows, "profs": profs, "dups": dups, "mka": mka, "b1": b1, "b2": b2, "batches": batches,
            "est": est, "vendor": vendor, "eng": eng, "unused_codes": unused_codes, "tiles": tiles, "by_key": by_key,
            "meta": meta, "by_code": by_code}


def estimate_rates(c=None):
    """For kit 6 (the Estimate screen): [{code, name, rate, kind, how, tests?, mrp?}] -- decided rows, rows where every
    source agrees, the MKA sets with a rate, the NK packages. Opens lab.db read-only when no connection is given."""
    own = c is None
    c = con_ro() if own else c
    try:
        return model5(c)["est"]
    finally:
        if own:
            c.close()


# -------------------------------------------------------------------------------------------------------- drawing
CSS = CSS + (".pick button{min-height:32px;font-size:12.5px}.gt{font-size:12.5px;color:#2E5E3E}.gt.no{color:#8A9098}"
             ".chip{display:inline-block;font-size:12px;padding:2px 8px;border-radius:10px;background:#EEF1F4;margin-right:4px}"
             ".bulk{display:flex;gap:10px;flex-wrap:wrap;align-items:center;padding:0 18px 12px}.bulk .arm{background:#B3261E;"
             "border-color:#B3261E;color:#fff}.top{display:flex;gap:8px;flex-wrap:wrap}.top a{padding:8px 16px;border:1px solid "
             "#C4CDD6;border-radius:8px;text-decoration:none;color:#1D2731;font-weight:600;background:#fff}.top a.on{background:"
             "#1D2731;color:#fff;border-color:#1D2731}tr.dim td{color:#8A9098}.code{font-family:ui-monospace,Menlo,monospace;"
             "font-size:12.5px}td.n{text-align:right}")
JS = JS + r"""
function bulk(rule,n,el){if(el.getAttribute('data-arm')){post({a:'bulk',rule:rule,n:n},el);return}
 el.setAttribute('data-arm','1');el.className='arm';el.textContent='Yes — set '+n+' rows'}
function mkaSave(i,key,el){var bs=document.querySelectorAll('[data-k="'+i+'"]:checked'),t=[];for(var k=0;k<bs.length;k++)t.push(bs[k].value);
 var x=v('ka'+i);if(x)t.push(x);post({a:'mka',key:key,tests:t,rate:v('kr'+i)},el)}
"""


def _pick(r, i):
    if r["state"] == "agreed":
        return _agreed_cell(r["agreed"])
    btn = []
    for src, lab in (("lm", "Labmate"), ("card", "Card"), ("web", "Web")):
        if r.get(src) is not None and not (src == "web" and r[src] <= 1):
            btn.append("<button onclick=\"post({a:'rate',key:%s,src:'%s'},this)\">%s %s</button>"
                       % (esc(json.dumps(r["key"])), src, lab, inr(r[src]).replace("₹", "")))
    lead = "<span class='mu sm'>Agree — nothing to do</span> " if r["state"] == "same" else ""
    return ("<div class='row pick'>%s%s<input class='rs' id='r%d' inputmode='decimal' placeholder='₹' aria-label='Right rate for %s'>"
            "<button class='pri' onclick=\"post({a:'rate',key:%s,value:v('r%d')},this)\">Save</button></div>"
            % (lead, "".join(btn), i, esc(r["name"]), esc(json.dumps(r["key"])), i))


def _row5(r, i):
    web = DASH if r.get("web") is None else inr(r["web"])
    if r.get("web") is not None and r["web"] <= 1:
        web = "<span class='bad'>%s (typo)</span>" % inr(r["web"])
    card = esc(r.get("card_text")) if r.get("card") is None and r.get("card_text") else inr(r.get("card"))
    nm = esc(r["name"]) + (("<div class='sm mu'>Labmate: %s</div>" % esc(r["lm_name"]))
                            if r.get("lm_name") and norm(r["lm_name"]) != norm(r["name"]) else "")
    if r["kind"] == "profile" and r.get("members"):
        nm += "<div class='sm mu'>%s</div>" % esc(", ".join(r["members"][:8]) + (" …" if len(r["members"]) > 8 else ""))
    goes = (" · ".join(r["goes"]) if r["goes"] else DASH)
    return ("<tr class='%s'><td class='code'>%s</td><td>%s</td><td class='n'>%s</td><td>%s</td><td>%s</td><td>%s</td>"
            "<td>%s</td><td class='gt%s'>%s</td></tr>" % (
                "ok" if r["state"] == "agreed" else "", esc(r["code5"]), nm, "{:,}".format(r["bills"]),
                inr(r.get("lm")) if r.get("lm") is not None else DASH, card, web, _pick(r, i),
                "" if r["goes"] else " no", esc(goes)))


def _dups(m5):
    out = []
    for d in m5["dups"]:
        k = d["keep"]["value"] if d["keep"] else None
        trs = []
        for j, x in enumerate(d["members"]):
            if k:
                act_ = "<b>Keep</b>" if x["code"] == k else "<span class='mu'>merge into %s</span>" % esc(k)
            else:
                act_ = "<button onclick=\"post({a:'dup',key:%s,code:%s},this)\">Keep this</button>" % (
                    esc(json.dumps(d["key"])), esc(json.dumps(x["code"])))
            trs.append("<tr class='%s'><td class='code'>%s</td><td>%s</td><td class='n'>%s</td><td>%s</td><td>%s</td></tr>" % (
                "dim" if (j and not k) or (k and x["code"] != k) else "", esc(x["code"]), esc(x["name"]),
                "{:,}".format(x["bills"]), inr(x.get("rate")), act_))
        undo = (" · %s %s · <a href='#' onclick=\"post({a:'undo',id:%d},null);return false\">Undo</a>" % (
            esc(d["keep"]["who"]), esc((d["keep"]["at"] or "")[:16]), d["keep"]["id"])) if d["keep"] else ""
        out.append("<div class='sh'><b>%s — %d codes</b><span class='sm mu'>%s</span></div><div class='box'><table><thead><tr>"
                   "<th>Code</th><th>Labmate name</th><th>Bills / yr</th><th>Labmate</th><th></th></tr></thead><tbody>%s</tbody>"
                   "</table></div>" % (esc(d["key"]), len(d["members"]), undo, "".join(trs)))
    return "".join(out) or "<div class='sh mu'>No duplicates found in Labmate's masters.</div>"


def _mka(m5, m):
    out = []
    for i, d in enumerate(m5["mka"]):
        v, lp = d["v"] or {}, d["lm"]
        sug = list(lp.get("members") or []) if lp else []
        have = list(v.get("tests") or [])
        union = list(dict.fromkeys(have + sug))
        cks = "".join("<label><input type='checkbox' data-k='%d' value='%s'%s> %s</label>" % (
            i, esc(x), " checked" if x in have else "", esc(x)) for x in union)
        head = ("<span class='ok'> · %s · %s %s · <a href='#' onclick=\"post({a:'undo',id:%d},null);return false\">Undo</a>"
                "</span>" % (inr(v.get("rate")), esc(d["agreed"]["who"]), esc((d["agreed"]["at"] or "")[:10]), d["agreed"]["id"])
                if d["agreed"] else " <span class='why'>· tests and rate to set</span>")
        lpl = ("<div class='mu sm'>Labmate carries it as %s %s · %s</div>" % (esc(lp["code"]), esc(lp["name"]), inr(lp.get("rate")))
               if lp else "<div class='mu sm'>Not a Labmate profile — tick or add its tests.</div>")
        out.append("<details class='pk'><summary>%s%s</summary>%s<div class='ag'><b>Tests in the set</b><div class='ck'>%s"
                   "<label>+ <input class='rs' style='width:200px' id='ka%d' list='alltests' placeholder='add a test'></label>"
                   "</div><div class='row'><label>Rate ₹ <input class='rs' id='kr%d' value='%s' inputmode='decimal'></label>"
                   "<span class='mu sm'>discount applies (his 20:23)</span><button class='pri' onclick=\"mkaSave(%d,%s,this)\">"
                   "Save %s</button></div></div></details>" % (
                       esc(d["key"]), head, lpl, cks, i, i, esc(("%g" % num(v.get("rate"))) if num(v.get("rate")) else ""),
                       i, esc(json.dumps(d["key"])), esc(d["key"])))
    return "".join(out)


def _outputs(m5, m):
    est = m5["est"]
    erow = "".join("<tr><td class='code'>%s</td><td>%s</td><td>%s</td><td class='n'>%s</td><td class='sm mu'>%s</td></tr>" % (
        esc(x["code"]), esc(x["name"]), esc(x["kind"]), inr(x["rate"]), esc(x["how"])) for x in est)
    sent = m["sent"]
    vtext = "NK Pathology — website corrections (%s)\n%s" % (dt.datetime.now(IST).strftime("%d-%m-%Y"), "\n".join(
        "%d. %s" % (i + 1, x) for i, x in enumerate(m5["vendor"])))
    return ("<section><div class='sh'><h2>Estimate rate table <span class='mu sm'>· %d rates · walk-in card = the DTH rate</span>"
            "</h2><div class='mu'>What reception's Estimate screen prices from. A row joins when you decide it, or when every "
            "source already agrees. Still to decide: %d.</div><div class='row np' style='margin-top:8px'><a href='?print=estimate'"
            " target='_blank'><button>Print / save as PDF</button></a></div></div><div class='box'><table><thead><tr><th>Code</th>"
            "<th>Name</th><th>Kind</th><th>Rate</th><th>How</th></tr></thead><tbody>%s</tbody></table></div></section>"
            "<div class='two'><section class='ven'><h2>The website vendor's list · %d</h2><ol>%s</ol><textarea id='vtext' "
            "style='display:none'>%s</textarea><div class='row np'><button class='pri' onclick='copyList()'>Copy for WhatsApp"
            "</button><button onclick=\"post({a:'sent'},this)\">Mark as sent</button><a href='?print=vendor' target='_blank'>"
            "<button>Print / PDF</button></a><span class='sm mu'>%s</span></div></section><section class='lab'><h2>The engineer's "
            "list for Labmate · %d</h2><ul>%s</ul><div class='sm mu'>Nothing is written into Labmate by us.</div><div class='row np'"
            " style='margin-top:8px'><a href='?print=engineer' target='_blank'><button class='pri'>Print / PDF</button></a></div>"
            "</section></div>" % (
                len(est), m5["tiles"]["left"], erow or "<tr><td colspan='5' class='mu'>Nothing decided yet.</td></tr>",
                len(m5["vendor"]), "".join("<li>%s</li>" % esc(x) for x in m5["vendor"]), esc(vtext),
                ("Last sent %s by %s" % (esc(sent["at"][:16]), esc(sent["who"]))) if sent else "Not sent yet",
                len(m5["eng"]), "".join("<li>%s</li>" % esc(x) for x in m5["eng"]) or "<li class='mu'>Nothing yet.</li>"))


def _print(m5, which):
    d = dt.datetime.now(IST).strftime("%d-%m-%Y %H:%M")
    if which == "estimate":
        body = "<h1>NK Pathology — rate table</h1><p class='mu'>%s · walk-in card = the DTH rate</p><table><thead><tr><th>Code" \
               "</th><th>Name</th><th>Rate</th></tr></thead><tbody>%s</tbody></table>" % (d, "".join(
                   "<tr><td class='code'>%s</td><td>%s</td><td class='n'>%s</td></tr>" % (esc(x["code"]), esc(x["name"]),
                                                                                        inr(x["rate"])) for x in m5["est"]))
    elif which == "vendor":
        body = "<h1>NK Pathology — website corrections</h1><p class='mu'>%s</p><ol>%s</ol>" % (
            d, "".join("<li>%s</li>" % esc(x) for x in m5["vendor"]))
    else:
        body = "<h1>NK Pathology — changes for Labmate</h1><p class='mu'>%s · for the Labmate engineer</p><ol>%s</ol>%s" % (
            d, "".join("<li>%s</li>" % esc(x) for x in m5["eng"]),
            ("<h2>Not billed in 24 months — mark not in use (%d)</h2><p class='code'>%s</p>" % (
                len(m5["unused_codes"]), esc(" · ".join(m5["unused_codes"])))) if m5["unused_codes"] else "")
    return ("<div class='w'>%s<div class='row np'><button class='pri' onclick='window.print()'>Print</button></div></div>" % body)


def draw5(m5, tab="rates", show="left"):
    m, tl = m5["m"], m5["tiles"]
    meta = m5["meta"]
    lm_line = ("Labmate read: %s" % esc(meta.get("asof", "")[:16])) if meta else "Labmate: not read yet"
    tops = "".join("<a class='%s' href='?tab=%s'>%s</a>" % ("on" if tab == k else "", k, lab) for k, lab in (
        ("rates", "Rates"), ("packages", "Packages"), ("times", "Report times"), ("outputs", "Outputs")))
    out = ["<div class='w'><div class='row' style='justify-content:space-between;align-items:flex-end'><div>"
           "<div class='sm mu'>NK Pathology · Dr Manoj and Dr Bhawna</div><h1>Rates — finalise</h1><div class='mu' "
           "style='margin-top:6px'>The masters page on the in-use list (%d tests · %d profiles). Labmate, the walk-in card and "
           "the website side by side; Pick one or type the right rate.</div></div><div class='sm mu'>%s · Website read: "
           "08-12-2026</div></div><div class='top np'>%s</div>" % (tl["in_use"], tl["profiles"], lm_line, tops)]
    if tab == "rates":
        out.append("<div class='tiles'><div class='tile'>Tests in use<b>%d</b><span class='sm mu'>%s</span></div><div class='tile'>"
                   "Rows where the sources disagree<b>%d</b></div><div class='tile'>Decided<b>%d</b></div><div class='tile am'>Left"
                   "<b>%d</b><span class='sm mu'>the page opens on these</span></div></div>" % (
                       tl["in_use"], ("billed in 24 months · %d unused folded away" % tl["unused"]) if tl["act_known"] else
                       "the bills are not readable — every Labmate item shown", tl["differ"], tl["decided"], tl["left"]))
        allr = m5["rows"] + m5["profs"]
        cnt = {"left": sum(r["state"] == "waiting" for r in allr), "differs": sum(bool(r["differ"]) for r in allr),
               "decided": sum(r["state"] == "agreed" for r in allr), "profiles": len(m5["profs"]), "dups": len(m5["dups"]),
               "all": len(m5["rows"])}
        tabs = "".join("<a class='%s' href='?tab=rates&show=%s#rates'>%s · %d</a>" % ("on" if show == s else "", s, lab, cnt[s])
                       for s, lab in (("left", "Left to decide"), ("differs", "Differs"), ("decided", "Decided"),
                                      ("profiles", "Profiles"), ("dups", "Duplicates"), ("all", "All tests")))
        bl = ["<div class='bulk np'>"]
        for rule, lab, lst in (("b1", "Card = Labmate for all equal rows", m5["b1"]), ("b2", "Walk-in card = DTH rate — take the "
                                                                                       "card on every row left", m5["b2"])):
            bl.append(("<button onclick=\"bulk('%s',%d,this)\">%s · %d rows</button>" % (rule, len(lst), esc(lab), len(lst)))
                      if lst else "<button disabled>%s · 0 rows</button>" % esc(lab))
        for b in m5["batches"][:3]:
            bl.append("<span class='sm mu'>%s: %d rows %s · <a href='#' onclick=\"post({a:'bulk_undo',note:%s},null);return "
                      "false\">Undo this</a></span>" % ("Card = Labmate" if b["note"].startswith("bulk:b1") else "Card on every row",
                                                       b["n"], esc((b["at"] or "")[:16]), esc(json.dumps(b["note"]))))
        bl.append("</div>")
        if show == "dups":
            body = _dups(m5)
        else:
            src = m5["profs"] if show == "profiles" else m5["rows"]
            pick = {"left": lambda r: r["state"] == "waiting", "differs": lambda r: bool(r["differ"]),
                    "decided": lambda r: r["state"] == "agreed"}.get(show, lambda r: True)
            lst = [r for r in (allr if show in ("left", "differs", "decided") else src) if pick(r)]
            body = ("<div class='box'><table><thead><tr><th>Code</th><th>Test</th><th>Bills / yr</th><th>Labmate</th><th>Walk-in "
                    "card</th><th>Website</th><th>Pick — or type the right one</th><th>Goes to</th></tr></thead><tbody>%s</tbody>"
                    "</table></div>" % ("".join(_row5(r, i) for i, r in enumerate(lst)) or
                                        "<tr><td colspan='8' class='mu'>Nothing here.</td></tr>"))
        out.append("<section id='rates'><div class='sh'><h2>Test rates</h2><div class='mu'>DTH pays the walk-in card. A decision "
                   "feeds the Estimate rate table, the website vendor's list and the engineer's list by itself.</div></div>"
                   "<div class='tabs np'>%s</div>%s%s</section>" % (tabs, "".join(bl), body))
    elif tab == "packages":
        out.append("<section><div class='sh'><h2>MKA sets</h2><div class='mu'>RAM · A 1 · PP3 · A1 plus · VBHP — their tests and"
                   " one rate; a discount applies to them.</div></div>%s</section>" % _mka(m5, m))
        out.append("<section><div class='sh'><h2>NK packages — price and the tests inside</h2><div class='mu'>Already "
                   "discounted — no discount at the counter. <span class='tg tw'>only on the website</span> <span class='tg tm'>"
                   "only in the master</span></div></div>%s</section>" % "".join(_pkg(d, i, m) for i, d in enumerate(m["pkgs"])))
    elif tab == "times":
        out.append("<section><div class='sh'><h2>Report times</h2><div class='mu'>The outsource list (Aug-2026): in-house times "
                   "and tests sent to SRL. Take the list, Labmate's, or type the right time.</div></div><div class='box'><table>"
                   "<thead><tr><th>Test</th><th>Labmate</th><th>Outsource list</th><th>Done by</th><th>Agreed</th></tr></thead>"
                   "<tbody>%s</tbody></table></div></section>" % "".join(_tat_row(x, i) for i, x in enumerate(m["tat"])))
    else:
        out.append(_outputs(m5, m))
    out.append("<div class='foot'>Every save is kept with who and when, and can be undone. Nothing is written into Labmate. "
               "Sources: walk-in card (07-Oct-2026), outsource list (Aug-2026), package master (21-May-2026), website (read "
               "08-Dec-2026)%s.</div>" % ((", Labmate (%s)" % esc(meta.get("copy"))) if meta else ""))
    out.append("<datalist id='alltests'>%s</datalist></div>" % "".join("<option value='%s'>" % esc(x) for x in m["all_tests"]))
    out.append("<script>window.PRICE=%s;</script>" % json.dumps(m["price"]).replace("</", "<\\/"))
    return "".join(out)


def page():
    if not may():
        return Response("Not permitted.", status=403, mimetype="text/plain")
    tab = request.args.get("tab", "rates")
    tab = tab if tab in ("rates", "packages", "times", "outputs") else "rates"
    show = request.args.get("show", "left")
    show = show if show in ("left", "differs", "decided", "profiles", "dups", "all") else "left"
    try:
        c = con_ro()
    except sqlite3.Error:
        return shell("<div class='w'><h1>Rates — finalise</h1><p class='mu'>The lab database is not readable just now.</p></div>", 503)
    try:
        m5 = model5(c)
    finally:
        c.close()
    pr = request.args.get("print")
    if pr in ("estimate", "vendor", "engineer"):
        return shell(_print(m5, pr))
    return shell(draw5(m5, tab, show))


_api_s1201 = api


def api():
    u = user()
    if not may(u):
        return _bad("Not permitted.", 403)
    if not request.is_json:
        return _bad("JSON only", 415)
    j = request.get_json(silent=True) or {}
    a = str(j.get("a") or "")
    if a not in ("rate", "bulk", "bulk_undo", "dup", "mka"):
        return _api_s1201()
    key = str(j.get("key") or "")[:200]
    c = con_ro()
    try:
        m5 = model5(c)
        ans = answers(c)
    finally:
        c.close()
    if a == "rate":
        r = m5["by_key"].get(key)
        if r is None:
            return _bad("Unknown test.")
        src = str(j.get("src") or "")
        val = r.get(src) if src in ("lm", "card", "web") else num(j.get("value"))
        if val is None or not (0 < val <= 200000):
            return _bad("Type a rate in rupees.")
        if src == "web" and val <= 1:
            return _bad("The website's figure is a typo.")
        old = ans.get(("m_rate", key, "rate"))
        _write("m_rate", key, "rate", ("%.2f" % val).rstrip("0").rstrip("."), u, old["value"] if old else None,
               note=("from " + src) if src else "typed")
    elif a == "bulk":
        rule = str(j.get("rule") or "")
        if rule not in ("b1", "b2"):
            return _bad("Unknown rule.")
        lst = m5[rule]
        try:
            n = int(j.get("n"))
        except (TypeError, ValueError):
            n = -1
        if not lst:
            return _bad("No row to set.")
        if n != len(lst):
            return _bad("The page was out of date — it now shows the rows again.")
        note = "bulk:%s:%s" % (rule, dt.datetime.now(IST).strftime("%Y%m%d%H%M%S%f"))
        at = stamp()
        c = con_rw()
        try:
            for r in lst:
                v = r["card"]
                c.execute("INSERT INTO lab_answer (kind, key, field, value, old, who, at, via, status, note) VALUES"
                          " ('m_rate',?,'rate',?,NULL,?,?,'masters',NULL,?)",
                          (r["key"], ("%.2f" % v).rstrip("0").rstrip("."), u, at, note))
            c.commit()
        finally:
            c.close()
    elif a == "bulk_undo":
        note = str(j.get("note") or "")[:80]
        if not re.match(r"^bulk:b[12]:\d{14,20}$", note):
            return _bad("Nothing to undo.")
        c = con_rw()
        try:
            ids = [r[0] for r in c.execute("SELECT id FROM lab_answer WHERE kind='m_rate' AND note=? AND status IS NULL", (note,))]
            if not ids:
                return _bad("Nothing to undo.")
            at = stamp()
            for rid in ids:
                c.execute("UPDATE lab_answer SET status='undone' WHERE id=?", (rid,))
                c.execute("INSERT INTO lab_answer (kind, key, field, value, old, who, at, via, status, note) SELECT kind, key,"
                          " field, NULL, value, ?, ?, 'masters', 'undone', 'undo of ' || id FROM lab_answer WHERE id=?", (u, at, rid))
            c.commit()
        finally:
            c.close()
    elif a == "dup":
        d = next((x for x in m5["dups"] if x["key"] == key), None)
        code = str(j.get("code") or "")
        if d is None or code not in [x["code"] for x in d["members"]]:
            return _bad("Unknown code.")
        old = ans.get(("m_dup", key, "keep"))
        _write("m_dup", key, "keep", code, u, old["value"] if old else None)
    elif a == "mka":
        if key not in MKA_SETS:
            return _bad("Unknown set.")
        tests = [str(x).strip()[:120] for x in (j.get("tests") or []) if str(x).strip()][:60]
        if not tests:
            return _bad("Tick or add at least one test.")
        rate = num(j.get("rate"))
        if rate is None or not (0 < rate <= 200000):
            return _bad("Type the set's rate.")
        old = ans.get(("m_mka", key, "all"))
        _write("m_mka", key, "all", json.dumps({"tests": list(dict.fromkeys(tests)), "rate": rate}, ensure_ascii=False), u,
               old["value"] if old else None)
    return jsonify({"ok": True})


# =====================================================================================================================
# S1295_LAB_TAT_CODES (NK Pathology, session 694, 13-Dec-2026): the outsource list's short names ("URINE C/S", "VIT D")
# met to Labmate's codes. The Report times tab gains a "Labmate test" column: the code(s) each row means, changed by
# typing codes and Save (each code must be one Labmate carries), or cleared. Stored as lab_answer kind m_tat, field
# 'code', value {"codes": [...], "srl": <the list says SRL>} -- the journey (lab_journey.tat_codes) reads it for the lab's
# SRL section and the agreed report times. seed_tat_codes() writes the first map (from the in-use list, S668) at install,
# only for rows with no 'code' answer yet; Labmate is never written.
# =====================================================================================================================
TAT_SEED = {"ra m": ["G08S03T04"], "pp3": ["G02S01T04"], "vit d": ["G06S01T35"], "vit b12": ["G07S01T01"],
            "tsh": ["G06S02T03"], "esr": ["G01S01T12", "G01S01T13"], "anti ccp": ["G02S02T31"],
            "iron studies": ["G02S01T61", "G01S01T33"], "prl": ["G06S01T10"], "psa": ["G08S01T51"], "hlab27": ["G08S01T98"],
            "e2": ["G06S01T13"], "insulin": ["G02S02T17"], "urine c s": ["G09S01T01"], "blood c s": ["G00S03T04"],
            "pus c s": ["G09S01T03", "G00S03T05"], "sputum c s": ["G09S01T06"]}
_CTX1295 = {"codes": {}, "by_code": {}}


def tat_code_answers(c):
    """tat key -> {"codes": [...], "srl": bool, "row": the answer} (newest not undone)."""
    out = {}
    for (kind, key, field), a in answers(c).items():
        if kind == "m_tat" and field == "code":
            try:
                v = json.loads(a["value"] or "{}")
            except ValueError:
                v = {}
            out[key] = {"codes": list(v.get("codes") or []), "srl": bool(v.get("srl")), "row": a}
    return out


def seed_tat_codes(path=None, who="S1295"):
    """Install's data step: the first map, only where the row has no 'code' answer and the code is in Labmate. -> n."""
    c = con_rw(path)
    try:
        lm, _u, _m = labmate(c)
        have = set(x["code"] for x in lm)
        done = tat_code_answers(c)
        src = sources()
        n = 0
        for x in (src.get("tat") or {}).get("rows") or []:
            k = norm(x["name"])
            codes = [y for y in TAT_SEED.get(k, []) if y in have]
            if not codes or k in done:
                continue
            c.execute("INSERT INTO lab_answer (kind, key, field, value, old, who, at, via, status, note) VALUES"
                      " ('m_tat',?,'code',?,NULL,?,?,'S1295',NULL,'seed from the in-use list')",
                      (k, json.dumps({"codes": codes, "srl": "SRL" in (x.get("by") or "").upper()}), who, stamp()))
            done[k] = True
            n += 1
        c.commit()
        return n
    finally:
        c.close()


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
    tc = _CTX1295["codes"].get(x["key"])
    bc = _CTX1295["by_code"]
    names = "".join("<div class='sm'><span class='code'>%s</span> %s</div>" % (esc(k), esc((bc.get(k) or {}).get("name") or "?"))
                    for k in (tc or {}).get("codes") or [])
    cell = ("%s<div class='row' style='margin-top:4px'><input class='rs' style='width:190px' id='tc%d' value='%s' "
            "placeholder='code(s), e.g. G09S01T01'><button onclick=\"post({a:'tat_code',key:%s,codes:v('tc%d')},this)\">Save"
            "</button></div>" % (names or "<span class='bad sm'>not met to a Labmate test</span>", i,
                                 esc(", ".join((tc or {}).get("codes") or [])), esc(json.dumps(x["key"])), i))
    return "<tr class='%s'><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
        "ok" if x["state"] == "agreed" else "", esc(x["name"]), esc(x.get("lm") or DASH), esc(x["list"]), esc(x["by"]), right,
        cell)


_draw5_s1293 = draw5


def draw5(m5, tab="rates", show="left"):
    h = _draw5_s1293(m5, tab, show)
    if tab == "times":
        h = h.replace("<th>Done by</th><th>Agreed</th></tr>", "<th>Done by</th><th>Agreed</th><th>Labmate test</th></tr>", 1)
    return h


_page_s1293 = page


def page():
    if may() and request.args.get("tab") == "times":
        try:
            c = con_ro()
            try:
                lm, _u, _m = labmate(c)
                _CTX1295.update(codes=tat_code_answers(c), by_code=dict((x["code"], x) for x in lm))
            finally:
                c.close()
        except sqlite3.Error:
            _CTX1295.update(codes={}, by_code={})
    return _page_s1293()


_api_s1293 = api


def api():
    u = user()
    if not may(u):
        return _bad("Not permitted.", 403)
    if not request.is_json:
        return _bad("JSON only", 415)
    j = request.get_json(silent=True) or {}
    if str(j.get("a") or "") != "tat_code":
        return _api_s1293()
    key = str(j.get("key") or "")[:200]
    c = con_ro()
    try:
        m = model(c)
        lm, _u, _m = labmate(c)
        old = tat_code_answers(c).get(key)
    finally:
        c.close()
    x = next((y for y in m["tat"] if y["key"] == key), None)
    if x is None:
        return _bad("Unknown test.")
    have = set(y["code"] for y in lm)
    codes = list(dict.fromkeys(re.findall(r"G\d\d(?:S\d\d(?:T\d\d)?)?", str(j.get("codes") or "").upper())))
    bad = [k for k in codes if k not in have]
    if bad:
        return _bad("Labmate has no code %s." % ", ".join(bad))
    if not codes and not old:
        return _bad("Type a Labmate code, e.g. G09S01T01.")
    _write("m_tat", key, "code", json.dumps({"codes": codes, "srl": "SRL" in (x.get("by") or "").upper()}), u,
           old["row"]["value"] if old else None, note="typed" if codes else "cleared")
    return jsonify({"ok": True})


# =====================================================================================================================
# S1297_LAB_ESTIMATE (NK Pathology, session 698, 14-Dec-2026): the Estimate rate table's first reader is reception's
# Estimate screen (lab_journey_web.py). Two things change here, nothing above is edited:
#   * F-2156: a row with ONE source is no longer called "all sources agree" -- it is "only Labmate has a rate" (or the
#     card / the website); every row keeps its rate. Each row also carries its key, the website's name and fasting
#     mark, and each NK package its section of the package master (Full body . Fever . Diabetic . Thyroid ...).
#   * seed_mka(): the install's data step writes the five MKA sets (RAM . A 1 . PP3 . A1 plus . VBHP) as m_mka answers
#     -- their tests (Labmate's names) and one rate, read from the clinic's "CAMPS PLANNING 2024.xlsx" (sheet "MK PATH
#     PANELS", the set totals) -- only for a set with no answer yet; he sees and changes them on the Packages tab.
# Labmate is never written.
# =====================================================================================================================
MKA_SEED = (
    ("RAM", ["COMPLETE HAEMOGRAM", "ESR (WGN)", "S.G.P.T", "SERUM CREATININE", "URINE EXAMINATION REPORT"], 1300.0),
    ("A 1", ["HAEMOGLOBIN", "ESR (WGN)", "SERUM URIC ACID", "R.A.FACTOR (QUANTITATIVE)",
             "C-REACTIVE PROTEIN (QUANTITATIVE)"], 1700.0),
    ("PP3", ["COMPLETE HAEMOGRAM", "ESR (WINTROBE)", "BLOOD UREA", "S.G.P.T", "SERUM CALCIUM", "VITAMIN D", "VIT B12",
             "SERUM CREATININE", "BLOOD SUGAR RANDOM", "SERUM URIC ACID"], 4400.0),
    ("A1 plus", ["COMPLETE HAEMOGRAM", "ESR (WGN)", "BLOOD SUGAR RANDOM", "SERUM URIC ACID", "S.G.P.T", "SERUM CREATININE",
                 "Serum Ionic Calcium", "R.A.FACTOR (QUANTITATIVE)", "C-REACTIVE PROTEIN (QUANTITATIVE)", "BLOOD UREA"],
     3200.0),
    ("VBHP", ["COMPLETE HAEMOGRAM", "R.A.FACTOR (QUANTITATIVE)", "C-REACTIVE PROTEIN (QUANTITATIVE)", "SERUM URIC ACID",
              "ALKALINE PHOSPHATASE", "VITAMIN D", "VIT B12"], 4550.0))
MKA_FROM = "CAMPS PLANNING 2024.xlsx"
SRC_NAME = {"lm": "Labmate", "card": "the card", "web": "the website"}


def _sources_of(r):
    out = [k for k in ("lm", "card") if r.get(k) is not None]
    if r.get("web") is not None and r["web"] > 1:
        out.append("web")
    return out


def _how(r):
    if r.get("agreed"):
        return "decided"
    s = _sources_of(r)
    if len(s) >= 2:
        return "all sources agree"
    return "only %s has a rate" % SRC_NAME.get(s[0], s[0]) if s else "no source"


_model5_s1293 = model5


def model5(c, src=None):
    src = sources() if src is None else src
    m5 = _model5_s1293(c, src)
    web = dict((norm(w.get("key") or w.get("name")), w) for w in (src.get("website") or {}).get("rows") or [])
    pm = dict((p.get("pkg"), p) for p in (src.get("package_master") or {}).get("rows") or [] if p.get("pkg"))
    by5 = {}
    for r in m5["rows"] + m5["profs"]:
        by5.setdefault(r["code5"], r)
    for e in m5["est"]:
        if e["kind"] in ("test", "profile"):
            r = by5.get(e["code"])
            if r is None:
                continue
            e["how"] = _how(r)
            e["key"] = r.get("key")
            e["web_name"] = r.get("web_name")
            w = web.get(norm(r.get("web_name"))) or web.get(norm(r.get("key"))) or web.get(norm(r.get("name")))
            e["fasting"] = bool(w and str(w.get("fasting") or "").strip().lower() in ("yes", "y", "1", "true"))
        elif e["kind"] == "package":
            p = pm.get(e["code"][4:]) or {}
            e["section"] = p.get("section") or ""
            e["category"] = p.get("category") or ""
            e["tests_text"] = p.get("tests_text") or ""
    return m5


def seed_mka(path=None, who="S1297 from " + MKA_FROM):
    """Install's data step: the five MKA sets as m_mka answers, only for a set with no answer yet. -> n written."""
    c = con_rw(path)
    try:
        have = answers(c)
        n = 0
        for key, tests, rate in MKA_SEED:
            if key not in MKA_SETS or ("m_mka", key, "all") in have:
                continue
            c.execute("INSERT INTO lab_answer (kind, key, field, value, old, who, at, via, status, note) VALUES"
                      " ('m_mka',?,'all',?,NULL,?,?,'S1297',NULL,?)",
                      (key, json.dumps({"tests": tests, "rate": rate}, ensure_ascii=False), who, stamp(),
                       "seed: the set total on " + MKA_FROM))
            n += 1
        c.commit()
        return n
    finally:
        c.close()


# =====================================================================================================================
# S1299_LAB_VERIFY_DISCOUNT (NK Pathology, session 698, 14-Dec-2026, his 00:39: "rate list 113 individual tests?
# verification needed"). A rate only ONE source carries (mostly Labmate's own charge) is no longer "nothing to do": it
# is LEFT TO DECIDE until he taps the rate or types the right one. Its rate still prices the Estimate meanwhile
# (labelled "only Labmate has a rate"). The Rates tab gains "Print the list to verify" (?print=verify, a blank column for
# the right rate) and, once he has checked the list, one tap: "Labmate's rate is right on every row to verify" (rule b3,
# kept as one batch with Undo, like b1 / b2). Writes only lab_answer rows; Labmate is never written.
# =====================================================================================================================
_model5_s1297 = model5


def model5(c, src=None):
    m5 = _model5_s1297(c, src)
    ver = []
    for r in m5["rows"] + m5["profs"]:
        if r["state"] == "same" and not r.get("agreed") and len(_sources_of(r)) == 1:
            r["state"], r["verify"] = "waiting", True
            ver.append(r)
    allr = m5["rows"] + m5["profs"]
    m5["tiles"]["left"] = sum(r["state"] == "waiting" for r in allr)
    m5["b3"] = [r for r in ver if r.get("lm") is not None]
    m5["verify"] = ver
    return m5


_draw5_s1295 = draw5


def draw5(m5, tab="rates", show="left"):
    h = _draw5_s1295(m5, tab, show)
    if tab != "rates":
        return h
    b3 = m5.get("b3") or []
    btn = (("<button onclick=\"bulk('b3',%d,this)\">Labmate's rate is right on every row to verify · %d rows</button>"
            % (len(b3), len(b3))) if b3 else "<button disabled>Labmate's rate is right on every row to verify · 0 rows</button>")
    add = ("%s<a href='?print=verify' target='_blank'><button>Print the list to verify · %d</button></a>"
           % (btn, len(m5.get("verify") or [])))
    h = h.replace("<div class='bulk np'>", "<div class='bulk np'>" + add, 1)
    for b in m5["batches"][:3]:
        if b["note"].startswith("bulk:b3"):
            h = h.replace("Card on every row: %d rows %s" % (b["n"], esc((b["at"] or "")[:16])),
                          "Labmate's rate confirmed: %d rows %s" % (b["n"], esc((b["at"] or "")[:16])), 1)
    if m5.get("verify"):
        h = h.replace("<div class='tabs np'>", "<div class='sh mu' style='padding-top:0'>%d rows in Left to decide carry a rate "
                      "from one source only (mostly Labmate's own charge) — check each against your rate list: tap it if right, "
                      "or type the right one.</div><div class='tabs np'>" % len(m5["verify"]), 1)
    return h


def _print_verify(m5):
    d = dt.datetime.now(IST).strftime("%d-%m-%Y %H:%M")
    rows = [r for r in m5["rows"] + m5["profs"] if r["state"] == "waiting"]
    rows.sort(key=lambda r: (not r.get("verify"), -r["bills"], norm(r["name"])))
    body = ("<h1>NK Pathology — rates to verify</h1><p class='mu'>%s · %d rows · tick the rate if right, or write the right one"
            "</p><table><thead><tr><th>Code</th><th>Test</th><th>Bills / yr</th><th>Labmate</th><th>Walk-in card</th>"
            "<th>Website</th><th>Right rate ₹</th></tr></thead><tbody>%s</tbody></table>" % (d, len(rows), "".join(
                "<tr><td class='code'>%s</td><td>%s</td><td class='n'>%s</td><td class='n'>%s</td><td class='n'>%s</td>"
                "<td class='n'>%s</td><td style='min-width:90px;border-bottom:1px solid #999'></td></tr>" % (
                    esc(r["code5"]), esc(r["name"]), "{:,}".format(r["bills"]),
                    inr(r.get("lm")) if r.get("lm") is not None else DASH,
                    inr(r.get("card")) if r.get("card") is not None else DASH,
                    inr(r.get("web")) if r.get("web") is not None else DASH) for r in rows)))
    return ("<div class='w'>%s<div class='row np'><button class='pri' onclick='window.print()'>Print</button></div></div>" % body)


_page_s1295 = page


def page():
    if may() and request.args.get("print") == "verify":
        try:
            c = con_ro()
        except sqlite3.Error:
            return shell("<div class='w'><p class='mu'>The lab database is not readable just now.</p></div>", 503)
        try:
            m5 = model5(c)
        finally:
            c.close()
        return shell(_print_verify(m5))
    return _page_s1295()


_api_s1295 = api


def api():
    u = user()
    if not may(u):
        return _bad("Not permitted.", 403)
    if not request.is_json:
        return _bad("JSON only", 415)
    j = request.get_json(silent=True) or {}
    a, rule, note = str(j.get("a") or ""), str(j.get("rule") or ""), str(j.get("note") or "")[:80]
    if a == "bulk" and rule == "b3":
        c = con_ro()
        try:
            lst = model5(c)["b3"]
        finally:
            c.close()
        try:
            n = int(j.get("n"))
        except (TypeError, ValueError):
            n = -1
        if not lst:
            return _bad("No row to set.")
        if n != len(lst):
            return _bad("The page was out of date — it now shows the rows again.")
        note = "bulk:b3:%s" % dt.datetime.now(IST).strftime("%Y%m%d%H%M%S%f")
        at = stamp()
        c = con_rw()
        try:
            for r in lst:
                c.execute("INSERT INTO lab_answer (kind, key, field, value, old, who, at, via, status, note) VALUES"
                          " ('m_rate',?,'rate',?,NULL,?,?,'masters',NULL,?)",
                          (r["key"], ("%.2f" % r["lm"]).rstrip("0").rstrip("."), u, at, note))
            c.commit()
        finally:
            c.close()
        return jsonify({"ok": True})
    if a == "bulk_undo" and re.match(r"^bulk:b3:\d{14,20}$", note):
        c = con_rw()
        try:
            ids = [x[0] for x in c.execute("SELECT id FROM lab_answer WHERE kind='m_rate' AND note=? AND status IS NULL", (note,))]
            if not ids:
                return _bad("Nothing to undo.")
            at = stamp()
            for rid in ids:
                c.execute("UPDATE lab_answer SET status='undone' WHERE id=?", (rid,))
                c.execute("INSERT INTO lab_answer (kind, key, field, value, old, who, at, via, status, note) SELECT kind, key,"
                          " field, NULL, value, ?, ?, 'masters', 'undone', 'undo of ' || id FROM lab_answer WHERE id=?", (u, at, rid))
            c.commit()
        finally:
            c.close()
        return jsonify({"ok": True})
    return _api_s1295()
