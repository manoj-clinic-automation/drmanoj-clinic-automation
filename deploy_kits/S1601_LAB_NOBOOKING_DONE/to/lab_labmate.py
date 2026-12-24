# -*- coding: utf-8 -*-
"""lab_labmate.py -- S1470_LAB_FOR_LABMATE (NK Pathology, session 734, 18-Dec-2026). Asked for on 17-Dec ('every change joins a to-correct-in-Labmate list, closed when Labmate's own
copy shows it; a simple spreadsheet, or a copy-paste message for a few') and left out of S1445; his 16:04: 'was to be made a part of rates build which is live today?'.

  /finance/lab/tools/labmate        what Labmate's own support is to change: each rate he decided that Labmate's newest copy does not show, and the tests Labmate has no entry for
                                    (setting lab.labmate.add, LBC to begin with). The message to copy, the Excel file. A line leaves by itself when Labmate shows the change.
  /finance/lab/tools/labmate.xlsx   the same list as a file
S1473 (his 17:56, the same day: 'Add corrections'): the tests INSIDE Labmate's packages too, each package against our own list (his rulings of 14, 16, 17 and 18-Dec; the urine out of A-1 +: his 18:30), by Labmate's codes.
S1478 (18-Dec-2026, his 20:09: 'asks to remove kidney function test and then to add kidney function test ... accurate information to the service engineer as to which'): a test that gives way
to another is one line, 'Replace this (code) with that (code)'; every test stands with its code; the names that look alike are listed with what is inside each; the file also says what each
package holds in the end. FT4, FT3 and CSF go by TL.TWINS, Labmate's other entries of one test.
A MODULE of lab_tools ('labmate'): he and Dr Bhawna open it; given to nobody until he gives it on /finance/lab/tools. No cost, no patient. Labmate is never written.
S1573_LABMATE_NEW_PACKAGE (session 761, 23-Dec-2026, his 21:00 "ADD IT"): a set of his that Labmate carries no package for (PP3 to begin with; setting lab.labmate.newpack,
names joined by |) is asked for as a NEW package in MKA PROFILES (G00S06): its name, rate and every test by code. The line leaves when Labmate has a package of that name;
from then on its tests are checked like any other package's.
S1574_LABMATE_READ_NOW (session 761, 23-Dec-2026, his 21:07: "a button on this page to refresh list from server"): 'Read Labmate again' at the top of the page
(his and Dr Bhawna's logins, as the page) starts /root/labdata/lab_masters_now.py -- lab_masters.load() from the newest lab PC copy that holds lab.mdb -- and the
page reloads when it is done. One at a time; a second tap within a minute of a read starts nothing.
S1587 (Labmate's codes as tables), S1590 (the same-test list as two plain steps), S1591 (both kidney blocks checked): told at their own lines.
S1595_LAB_REPORT_NOTES (session 766, 24-Dec-2026): the card of lab_report_check.py under the read card -- the notes Dr Bhawna OK'd, for support to type in.
S1598_LAB_NOTINUSE_DONE (session 766, his 15:36: 'codes that couldn't be deleted clicked not in use'): a code to delete that Labmate shows ticked 'Test not in use'
is done -- it leaves Step 2, the message and the Excel, as the page tells support; it still counts as gone for our own list and the swaps.
S1601_LAB_NOBOOKING_DONE (session 766, his 17:49 + 17:51: Labmate does not keep the 'Not In Use' tick -- "why not use a work around"): 'Booking Allowed'
set to No in Labmate (TEST.Booking) is done the same way; the page and the message now ask for that, since a test on old reports cannot be deleted."""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import threading

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_discharge as LD                                                 # noqa: E402
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_look as LK                                                      # noqa: E402
import lab_staff as LS                                                     # noqa: E402
import lab_tools as LT                                                     # noqa: E402

KIT = "S1601_LAB_NOBOOKING_DONE"   # on S1470, S1473, S1478, S1573, S1574, S1587, S1590, S1591, S1595, S1598
PAGE, FILE, DO = LT.BASE + "/labmate", LT.BASE + "/labmate.xlsx", LT.BASE + "/labmate/do"
TOOL = ("labmate", "For Labmate", PAGE, "The rates and new tests Labmate's support has to enter: an Excel file and a message to copy.")
ADD, FIRST = "lab.labmate.add", "x:lbc"
NEWPACK, NEWPACK_FIRST, NEWPACK_IN = "lab.labmate.newpack", "PP3", ("G00S06", "MKA PROFILES")       # S1573
READ = PAGE + "/read"                                                         # S1574: read Labmate again
RUN_PY = os.environ.get("LAB_RPY", os.path.join(J.LAB_HOME, "rvenv", "bin", "python3"))
NOW_PY, NOW_JS = os.path.join(J.LAB_HOME, "lab_masters_now.py"), os.path.join(J.LAB_HOME, "masters", "now.json")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
FEW = 12                                                                   # up to so many, the message carries the lines itself
KNOWN = {"x:lbc": ("LBC (LIQUID BASED CYTOLOGY)", r"\bLBC\b|LIQUID\s+BASED", "the same group as PAP SMEAR REPORT (G05S01T27)")}
# S1473 -- tests of ours that Labmate does have, under a code our list does not carry; a package of NK's that Labmate holds under another's name; the two panels of his 17-Dec 09:16 / 09:24
RATE_TOO = ("x:ft4", "x:ft3", "c s f")                                        # S1478: the rate of Labmate's entries of these is asked for with the rest
# what takes the place of what: (taken out, put in), by Labmate's names
SWAP = ((r"KIDNEY\s+FUNCTION|\bKFT\b", r"KIDNEY\s+FUNCTION|\bKFT\b"), (r"LIVER\s+FUNCTION|\bLFT\b", r"LIVER\s+FUNCTION|\bLFT\b"), (r"^THYROID PROFILE", r"\(TSH\)|\(\s*FT4\s*\)"), (r"^T\s*4\b", r"\(\s*FT4\s*\)"))
ALIKE = (("Kidney function", r"^KIDNEY\s+FUNCTION"), ("Liver function", r"^LIVER\s+FUNCTION"), ("Thyroid", r"^(FREE\s+)?THYROID PROFILE|\(\s*FT4\s*\)$"))
PACK_AT = {"Screen 3": ("G00S05T16", "SCREEN 3")}
PANELS = ("lm:G00S02T13", "lm:G00S02T14", "lm:G00S06T11")
PANEL_ALWAYS = ("lm:G00S02T13", "lm:G00S06T11")                             # S1591: both kidney blocks are checked even when no package of ours holds them
URINE = ("G03S01", "G03S02", "G03S03")
WITH = {"G02S01T13": ("G02S01T14", "G02S01T15")}                             # bilirubin: total, direct and indirect come together (his 15:51, 18-Dec)
TWIN = {"lm:G07S01T01": r"VIT.{0,2}B\s*12"}                                 # two entries of one test in Labmate: either will do inside a package
esc = LK.esc


def _clean(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def _twins(by):
    """{code: [the other codes in use that have the very same name]}"""
    import lab_masters_page as P                                           # noqa: PLC0415
    g = {}
    for k, x in by.items():
        if not x.get("off"):
            g.setdefault(P.norm(_clean(x["name"])), []).append(k)
    return dict((k, sorted(z for z in v if z != k)) for v in g.values() if len(v) > 1 for k in v)


def rates(m5):
    """[(code, Labmate's name, its rate now, the right rate, 'test' | 'package')]. A sub-line Labmate charges nothing for is left alone: a rate on it would be added to every bill."""
    import lab_masters_page as P                                           # noqa: PLC0415
    by, out, tw = m5["by_code"], {}, _twins(m5["by_code"])

    def put(code, new, kind):
        x = by.get(code) or {}
        if new and x.get("rate") and not x.get("off") and not P._close(x["rate"], new):
            out[code] = (code, _only(code, x["name"], tw), float(x["rate"]), float(new), kind)
    for r in m5["rows"] + m5["profs"]:
        if r.get("agreed") and r.get("rate") is not None:
            put(r["code5"], r["rate"], "test")
    for d in m5["mka"]:                                                    # his own set's rate stands above a row of the same code
        if d.get("lm"):
            out.pop(d["lm"]["code"], None)
            if d.get("verified"):
                put(d["lm"]["code"], P.num((d.get("v") or {}).get("rate")), "package")
    for d in m5["m"]["pkgs"]:                                              # NK's packages alone: a package called like a test is not that test
        x = d.get("lm") or {}
        if str(x.get("code") or "").startswith("G00S05") and d.get("agreed"):
            put(x["code"], P.num((d.get("now") or {}).get("offer")), "package")
    return sorted(out.values(), key=lambda r: (r[4] == "package", r[0]))


def _only(code, name, tw):
    """Labmate's name of an entry, and which other entries of the same name it is not"""
    return _clean(name) + (" (not %s, which has the same name)" % " or ".join(tw[code]) if tw.get(code) else "")


def _ways(t, by_name):
    """the Labmate codes one of our tests may stand under, the one to ask for first; by_name: the entries whose own name is this test's, the most used inside packages first"""
    if t["id"] == "lm:G03":
        return ["G03"]
    out = [t["id"][3:]] if re.match(r"^lm:G\d\d", t["id"]) else []
    out += [x[0] for x in t["lm"] if x[0] not in out]
    out += [x[0] for x in t.get("twin", []) if x[0] not in out]
    return out + [k for k in by_name.get(t["id"], []) if k not in out]


def packs(c, M):
    """[{code, name, new, out: [(code, name)], in: [(code, name)]}]: a package whose tests in Labmate are not those of our list. The same test under any of its codes is the same;
    what Labmate prints beside a test (direct and indirect bilirubin, the interpretation) is left."""
    import lab_masters_page as P                                           # noqa: PLC0415
    J.test_master(c)
    names, mem, by = J._TM["names"], J._TM["members"], M["by"]
    nm = lambda k: _clean(names.get(k) or k)                                # noqa: E731
    want, m5, n_in, by_name = [], M["m5"], {}, {}
    for ms in mem.values():
        for k in ms or []:
            n_in[k] = n_in.get(k, 0) + 1
    for k, x in sorted(m5["by_code"].items(), key=lambda z: (-n_in.get(z[0], 0), z[0])):
        i = M["names"].get(P.norm(_clean(x["name"])))
        if i and not x.get("off"):
            by_name.setdefault(i, []).append(k)
    mine = dict(((p["kind"], p["key"]), p) for p in M["packs"])
    for d in m5["mka"]:
        if d.get("lm") and d.get("verified") and ("mka", d["key"]) in mine:
            want.append((d["lm"]["code"], mine[("mka", d["key"])]["tests"], None))
    for d in m5["m"]["pkgs"]:
        code, new = PACK_AT.get(d["key"], (str((d.get("lm") or {}).get("code") or ""), None))
        if d.get("agreed") and code.startswith("G00S05") and ("pkg", d["key"]) in mine:
            want.append((code, mine[("pkg", d["key"])]["tests"], new))
    import lab_test_list as TL                                             # noqa: PLC0415
    used = set(i for _c, ids, _n in want for i in ids)
    want += [(p[3:], TL.PANELS[p], None) for p in PANELS if p in used or p in PANEL_ALWAYS]
    lab = lambda k: nm(k) + (" (urine)" if k in URINE else "")              # noqa: E731 -- stool and sputum have parts of the same names
    out = []
    for code, ids, new in want:
        have = [x for x in mem.get(code) or [] if x]
        if not have or code not in names:
            continue
        left, add = list(have), []
        for i in ids:
            t = by.get(i)
            if t is None:
                continue
            ways = _ways(t, by_name)
            if ways[:1] == ["G03"]:
                lack = [] if "G03" in have else [x for x in URINE if x not in have]
                left = [x for x in left if x not in URINE and x != "G03"]
                add += [(x, lab(x)) for x in lack]
                continue
            hit = [x for x in have if x in ways or M["names"].get(P.norm(nm(x))) == i or (i in TWIN and re.search(TWIN[i], nm(x), re.I))]
            left = [x for x in left if x not in hit]
            for w in ways:
                left = [x for x in left if x not in WITH.get(w, ())]
            if not hit:
                add.append((ways[0], nm(ways[0])) if ways else ("", _clean(t["name"])))
        left = [(x, lab(x)) for x in left if "INTERPRETATION" not in nm(x).upper()]
        ren = new if new and _clean(names[code]).upper() != new else None
        if left or add or ren:
            gone = [x for x, _n in left]
            out.append({"code": code, "name": nm(code), "new": ren, "out": left, "in": add, "after": [(x, lab(x)) for x in have if x not in gone] + add})
    return sorted(out, key=lambda p: p["code"])


def new_packs(c, M):
    """S1573: [{key, name, rate, tests: [(code, name)]}] -- his checked sets, named in lab.labmate.newpack, that Labmate has no package for (lab_masters_page finds a
    Labmate MKA profile of the same name and sets its 'lm'): to be made as new packages."""
    import lab_masters_page as P                                           # noqa: PLC0415
    want = set(P._sq(x) for x in (LS.setting(NEWPACK, None) or NEWPACK_FIRST).split("|") if x.strip() and x.strip() != "-")
    if not want:
        return []
    J.test_master(c)
    names, mem, by, m5 = J._TM["names"], J._TM["members"], M["by"], M["m5"]
    n_in, by_name = {}, {}
    for ms in mem.values():
        for k in ms or []:
            n_in[k] = n_in.get(k, 0) + 1
    for k, x in sorted(m5["by_code"].items(), key=lambda z: (-n_in.get(z[0], 0), z[0])):
        i = M["names"].get(P.norm(_clean(x["name"])))
        if i and not x.get("off"):
            by_name.setdefault(i, []).append(k)
    have = set(P._sq(_clean(x["name"])) for x in m5["by_code"].values() if x.get("kind") == "package" and not x.get("off"))
    mine, out = dict(((p["kind"], p["key"]), p) for p in M["packs"]), []
    for d in m5["mka"]:
        p = mine.get(("mka", d["key"]))
        if not p or not d.get("verified") or d.get("lm") or P._sq(d["key"]) not in want or P._sq(d["key"]) in have or not p["price"]:
            continue
        ts = []
        for i in p["tests"]:
            t = by.get(i)
            if t is None:
                continue
            w = _ways(t, by_name)
            ts.append((w[0], _clean(names.get(w[0]) or (m5["by_code"].get(w[0]) or {}).get("name") or t["name"])) if w else ("", _clean(t["name"])))
        if ts:
            out.append({"key": d["key"], "name": _clean(d["key"]).upper(), "rate": float(p["price"]), "tests": ts})
    return out


def alike(M, ps, rs):
    """S1478: [(family, code, name, what is inside, what to do with it)] of the tests that are met by their names alone in Labmate and are not the same"""
    by, mem, after = M["m5"]["by_code"], J._TM["members"], dict((p["code"], p["after"]) for p in ps)
    nm = lambda k: _clean(J._TM["names"].get(k) or k)                       # noqa: E731
    out, names = [], lambda xs: ", ".join(dict.fromkeys(p["new"] or p["name"] for p in xs))      # noqa: E731
    for fam, rx in ALIKE:
        xs = sorted(k for k, x in by.items() if not x.get("off") and re.search(rx, _clean(x["name"]), re.I))
        if not any(k in [c for c, _n in p["out"] + p["in"]] for p in ps for k in xs):
            continue
        for k in xs:
            i, o = [p for p in ps if k in [c for c, _n in p["in"]]], [p for p in ps if k in [c for c, _n in p["out"]]]
            do_ = [w % names(z) for w, z in (("Goes into %s", i), ("Comes out of %s", o)) if z] + (["Its own tests are put right first"] if k in after else [])
            do_ += [("Its rate changes too" if do_ else "Only its rate changes")] if k in [r[0] for r in rs] else [] if do_ else ["Leave it as it is"]
            out.append((fam, k, _clean(by[k]["name"]), ", ".join(n for _c, n in after[k]) if k in after else ", ".join(nm(x) for x in mem.get(k) or []), ". ".join(do_)))
    return out


def panel_rates(M, ps):
    """the rates that go with it: a panel whose tests change, and FT4, at the rate of our list"""
    import lab_masters_page as P                                           # noqa: PLC0415
    by, res, tw, w = M["m5"]["by_code"], [], _twins(M["m5"]["by_code"]), wanted()
    ids = [(i[3:], i) for i in PANELS if i[3:] in [p["code"] for p in ps]] + [(k, t["id"]) for t in M["tests"] for k, _n in t.get("twin", []) if t["id"] in RATE_TOO or t["id"] in w]
    for code, i in ids:
        x, t = by.get(code) or {}, M["by"].get(i)
        if t and t["rate"] and x.get("rate") and not x.get("off") and not P._close(x["rate"], t["rate"]):
            res.append((code, _only(code, CALL.get(code, "") + _clean(x["name"]), tw), float(x["rate"]), float(t["rate"]), "test"))
    return res


CALL = {"G17S01": "CSF examination, in Labmate: "}                         # a name in Labmate that does not say what the test is


def other_names(M):
    """S1478: [{id, name, rate, lm: [(code, name, rate)], on}] -- tests of ours that Labmate has under another name at another rate; seldom used, so asked for only when he says"""
    import lab_masters_page as P                                           # noqa: PLC0415
    by, w, out = M["m5"]["by_code"], wanted(), []
    for t in M["tests"]:
        xs = [(k, n, float(by[k]["rate"])) for k, n in t.get("twin", []) if t["id"] not in RATE_TOO and t["rate"] and k in by and by[k].get("rate") and not by[k].get("off") and not P._close(by[k]["rate"], t["rate"])]
        if xs:
            out.append({"id": t["id"], "name": t["name"], "rate": t["rate"], "lm": xs, "on": t["id"] in w})
    return sorted(out, key=lambda e: e["name"])


def wanted():
    return [x.strip() for x in (LS.setting(ADD, None) or FIRST).split("|") if x.strip() and x.strip() != "-"]


def _entry(t):
    nm, _rx, grp = KNOWN.get(t["id"], (t["name"].upper(), "", ""))
    h = float(t["h"] or 0)
    return {"id": t["id"], "name": nm, "rate": t["rate"], "days": max(1, int(round(h / 24.0))) if h > 24 else 0, "v": _clean("%s %s" % (t["v"] if t["v"] != "Other" else "", t["q"] or "")), "group": grp}


def _in_labmate(t, names):
    rx = KNOWN.get(t["id"], ("", ""))[1]
    return any(re.search(rx, n, re.I) for n in names) if rx else bool(t["lm"])


def adds(M):
    """(the new tests asked for, the others of our list Labmate has no entry for)"""
    names = [x["name"] or "" for x in M["m5"]["by_code"].values()]
    ask, more, w = [], [], wanted()
    for t in M["tests"]:
        if not (t.get("twin") and t["id"] not in KNOWN) and t["on"] and not t["old"] and not t["pan"] and t["rate"] and not t["id"].startswith("n:") and not _in_labmate(t, names) and not t["lm"]:
            (ask if t["id"] in w else more).append(_entry(t))
    return ask, sorted(more, key=lambda e: e["name"])


_LC = None


def _lc():
    """S1587: lab_codes.py (NK's, in LAB_HOME) for the one way two names of a test are compared; None where it is not there"""
    global _LC
    if _LC is None:
        try:
            import lab_codes as m                                          # noqa: PLC0415
        except ImportError:
            try:
                import importlib.util as IU                                # noqa: PLC0415
                sp = IU.spec_from_file_location("lab_codes_s1587", os.path.join(J.LAB_HOME, "lab_codes.py"))
                m = IU.module_from_spec(sp)
                sp.loader.exec_module(m)
            except Exception:                                              # noqa: BLE001
                m = False
        _LC = m
    return _LC or None


def dups(c):
    """S1587: [{keep: (code, name, why), also: [...], drop: [(code, name, why, packages to change first)]}] -- lab_codes.py's lm_code_dup, built at every
    read of Labmate; nothing here before the first read after S1587"""
    try:
        rs = c.execute("SELECT d.dkey, d.code, d.role, COALESCE(d.why, ''), COALESCE(d.switch, ''), COALESCE(m.name, ''), COALESCE(m.off, 0) FROM lm_code_dup d LEFT JOIN lm_code m ON m.code = d.code"
                       " ORDER BY d.dkey, d.role DESC, d.code").fetchall()
    except Exception:                                                      # noqa: BLE001 -- no such table yet
        return []
    out, at, nob = [], {}, _no_booking(c)
    for k, code, role, why, sw, name, off in rs:
        g = at.get(k)
        if g is None:
            g = at[k] = {"keep": None, "also": [], "drop": [], "done": []}
            out.append(g)
        if role == "keep" and code == k:
            g["keep"] = (code, _clean(name), why)
        elif role == "keep":
            g["also"].append((code, _clean(name), why))
        elif off or code in nob:                                           # S1598: ticked 'Test not in use' in Labmate: done; S1601: or 'Booking Allowed' No
            g["done"].append((code, _clean(name), why, sw))
        else:
            g["drop"].append((code, _clean(name), why, sw))
    return sorted((g for g in out if g["keep"] and (g["drop"] or g["done"])), key=lambda g: (g["keep"][1].upper(), g["keep"][0]))


NO_BOOK = ("no", "n", "false", "0")


def _no_booking(c):
    """S1601: the Labmate codes whose 'Booking Allowed' is No (TEST.Booking in lm_master); an empty or unknown value is bookable"""
    out = set()
    try:
        for (row,) in c.execute("SELECT row FROM lm_master WHERE lower(tbl)='test'"):
            try:
                r = dict((str(k).lower(), v) for k, v in json.loads(row or "{}").items())
            except ValueError:
                continue
            if str(r.get("booking") if r.get("booking") is not None else "").strip().lower() in NO_BOOK:
                out.add("%s%s%s" % (str(r.get("group") or "").strip(), str(r.get("subgroup") or "").strip(), str(r.get("tgrpcod") or "").strip()))
    except Exception:                                                      # noqa: BLE001 -- no lm_master yet
        pass
    return out


def steps(c, dd, ps=()):
    """S1590 (his 06:56: 'packages first ... then simply a task to delete'): the same-test list as two plain steps, worked out from what Labmate holds now.
    -> (change: [{pack, name, out: [(code out, its name, code in or '' when the package has it already, its name)]}], delete: [(code, name)], waiting: n)
    A code to delete waits in step 1 while any package that is not itself to be deleted still holds it. A code that 'Tests inside packages' (ps) already
    takes out of a package is left to that list (the Screens' kidney and liver blocks), never asked twice."""
    drop = dict((x[0], (x[1], g["keep"][0], g["keep"][1])) for g in dd for x in g["drop"])
    if not drop:
        return [], [], 0
    try:
        rows = c.execute("SELECT p.pack, COALESCE(m.name, ''), p.member FROM lm_pack p LEFT JOIN lm_code m ON m.code = p.pack ORDER BY p.pack, p.pos").fetchall()
    except Exception:                                                      # noqa: BLE001
        rows = []
    has, held, busy = {}, {}, set((p["code"], x) for p in ps for x, _n in p["out"])
    for pk, _pn, mem in rows:
        has.setdefault(pk, set()).add(mem)
    for pk, pn, mem in rows:
        if mem in drop and pk not in drop and mem not in held.get((pk, pn), []):
            held.setdefault((pk, pn), []).append(mem)
    busy_w = set(x for (pk, x) in busy if x in drop)
    held = dict((k, [x for x in ms if (k[0], x) not in busy]) for k, ms in held.items())
    held = dict((k, ms) for k, ms in held.items() if ms)
    change = [{"pack": pk, "name": _clean(pn), "out": [(x, drop[x][0], "" if drop[x][1] in has.get(pk, ()) else drop[x][1], drop[x][2]) for x in ms]}
              for (pk, pn), ms in sorted(held.items())]
    waiting = set(x for ms in held.values() for x in ms) | busy_w
    delete = sorted(((x, v[0]) for x, v in drop.items() if x not in waiting), key=lambda z: (0 if z[0].startswith("G00") else 1, z[1].upper(), z[0]))
    return change, delete, len(waiting)


def _swap(rep, xs):
    """S1590: a code to be deleted never asked for -- its kept code in its place, once"""
    out = []
    for k, n in xs:
        k, n = rep.get(k, (k, n))
        if (k, n) not in out:
            out.append((k, n))
    return out


def ours(c, M, dd):
    """S1587: tests of our own packages (switched on) that carry no Labmate code, or only a code the list above deletes:
    [(our name, [packages], 'none' | 'deleted', [(Labmate code, name)])]"""
    drop = dict((x[0], g["keep"]) for g in dd for x in g["drop"] + g.get("done", []))
    try:
        lm = c.execute("SELECT code, name, nkey FROM lm_code WHERE kind IN ('test', 'package') AND COALESCE(off, 0) = 0").fetchall()
    except Exception:                                                      # noqa: BLE001
        lm = []
    C, by_key, rows = _lc(), {}, {}
    for code, name, k in lm:
        by_key.setdefault(k, []).append((code, _clean(name)))
    for p in M["packs"]:
        if not p.get("on", 1):
            continue
        for i in p["tests"]:
            t = M["by"].get(i)
            if not t:
                continue
            have = [x[0] for x in t.get("lm") or []]
            if not have:
                kind, to = "none", ([x for x in by_key.get(C.nkey(t["name"]), []) if x[0] not in drop] if C else [])
            elif all(x in drop for x in have):
                kind, to = "deleted", [drop[have[0]][:2]]
            else:
                continue
            r = rows.setdefault(i, [t["name"], [], kind, to])
            if p["name"] not in r[1]:
                r[1].append(p["name"])
    return sorted(rows.values(), key=lambda r: r[0].upper())


def read(c):
    import lab_master as LM                                                # noqa: PLC0415
    M = LM.master(c)
    a, more = adds(M)
    ps = packs(c, M)
    rs = rates(M["m5"])
    rs = sorted(rs + [r for r in panel_rates(M, ps) if r[0] not in [x[0] for x in rs]], key=lambda r: (r[4] == "package", r[0]))
    dd = dups(c)                                                           # S1587
    ch, dl, wt = steps(c, dd, ps)                                          # S1590
    rep = dict((x[0], (g["keep"][0], g["keep"][1])) for g in dd for x in g["drop"] + g.get("done", []))
    for p in ps:
        p["in"], p["after"] = _swap(rep, p["in"]), _swap(rep, p["after"])
    return {"rates": rs, "packs": ps, "add": a, "more": more, "alike": alike(M, ps, rs), "other": other_names(M), "asof": (M["m5"].get("meta") or {}).get("asof") or "", "newp": new_packs(c, M), "dup": dd, "ours": ours(c, M, dd), "chg": ch, "del": dl, "wait": wt}


def _rs(v):
    return "Rs {:,}".format(int(round(v)))


def _n(n, one, many):
    return "%d %s" % (n, one if n == 1 else many)


def _lines(p):
    """[(what, code, name, [(code, name) that take its place])] of one package, as support works them off"""
    out, add, res = list(p["out"]), list(p["in"]), [("Rename to", "", p["new"], [])] if p["new"] else []
    for a, b in SWAP:
        o, n = [x for x in out if re.search(a, x[1], re.I)], [x for x in add if re.search(b, x[1], re.I)]
        if len(o) == 1 and n:
            res.append(("Replace", o[0][0], o[0][1], n))
            out, add = [x for x in out if x not in o], [x for x in add if x not in n]
    return res + [("Take out", k, n, []) for k, n in out] + [("Put in", k, n, []) for k, n in add]


def _word(x):
    w, k, n, by = x
    return "%s %s" % (w, (n + " " + k).strip()) + (" with %s" % " and ".join((b + " " + a).strip() for a, b in by) if by else "")


def message(d):
    """English, for Labmate's support; a few lines are written out, a long list goes with the file."""
    nt, np_ = sum(1 for r in d["rates"] if r[4] == "test"), sum(1 for r in d["rates"] if r[4] == "package")
    what = " and ".join(x for x in (_n(nt, "test", "tests") if nt else "", _n(np_, "package", "packages") if np_ else "") if x)
    few = len(d["rates"]) <= FEW
    ls = []
    if d["rates"]:
        ls.append("Change the rate of %s%s. Find each one by its code and change only the rate%s" % (what, "" if few else ", listed in the attached Excel file", ":" if few else "."))
        if few:
            ls[-1] += "".join("\n- %s %s: %s, now %s" % (r[0], r[1], _rs(r[3]), _rs(r[2])) for r in d["rates"])
    ps = d.get("packs") or []
    n_ = sum(len(_lines(p)) for p in ps)
    if ps and (n_ > FEW or not few):
        ls.append("Change the tests inside %s, listed in the Excel file under 'Tests in packages'. Work from the top: the kidney and liver tests come first, because they go into the Screens. Please go by the code, not by the name: several kidney, liver and thyroid tests have almost the same name (sheet 'Look-alike names'). The sheet 'Packages after' shows what each package must hold in the end." % _n(len(ps), "package", "packages"))
    elif ps:
        ls.append("Change the tests inside %s:" % _n(len(ps), "package", "packages") + "".join("\n- %s %s: %s" % (p["code"], p["name"], "; ".join(_word(x)[0].lower() + _word(x)[1:] for x in _lines(p))) for p in ps))
    for q in d.get("newp") or ():                                         # S1573
        ls.append("Make a new package in %s (%s): name it exactly %s, rate %s, holding these %s. Please tell us its code:" % (NEWPACK_IN[1], NEWPACK_IN[0], q["name"], _rs(q["rate"]), _n(len(q["tests"]), "test", "tests"))
                  + "".join("\n   %s %s" % (k, n) if k else "\n   %s (no entry in Labmate yet)" % n for k, n in q["tests"]))
    ch, dl = d.get("chg") or (), d.get("del") or ()                         # S1590: the same test under two codes, step by step
    if ch:
        nl = sum(len(q["out"]) for q in ch)
        ls.append("Change the tests inside %s%s" % (_n(len(ch), "package", "packages"), (":" + "".join("\n- %s %s: %s" % (q["pack"], q["name"], "; ".join(
            "take out %s %s%s" % (x, xn, ", put in %s %s" % (k, kn) if k else " (%s is in it already)" % kn) for x, xn, k, kn in q["out"])) for q in ch))
            if nl <= FEW else ", listed in the Excel file under 'Step 1 Change packages'."))
    if dl:
        ls.append("Delete %s from Labmate. If Labmate will not delete one (a test on old reports), set its 'Booking Allowed' to No instead%s" % (_n(len(dl), "code", "codes"), (":" + "".join(
            "\n- %s %s" % (x, xn) for x, xn in dl)) if len(dl) <= FEW else ". They are listed in the Excel file under 'Step 2 Delete codes'."))
    for e in d["add"]:
        ls.append("Add a new test: %s, rate %s%s%s." % (e["name"], _rs(e["rate"]), ", in %s" % e["group"] if e["group"] else "", ", report in %d days" % e["days"] if e["days"] else ""))
    if not ls:
        return ""
    body = ls[0] if len(ls) == 1 else "\n".join("%d. %s" % (i + 1, x) for i, x in enumerate(ls))
    return ("Hello, this is NK Pathology, Bareilly. Please do this in our Labmate:\n%s\nPlease take a backup first. Old bills and reports must stay as they are. Please tell us when it is done%s." % (
        body, ", and the code of the new test" if len(d["add"]) == 1 else ", and the codes of the new tests" if d["add"] else ""))


def workbook(d):
    B, AM, BAM = LD.B, LD.AM, LD.BAM
    out = []
    if d["rates"]:
        sh = LD._Sheet("Rates to change", [6, 13, 52, 13, 13, 10])
        sh.add([(x, B) for x in ("No.", "Code", "Name in Labmate", "Rate now", "New rate", "Done")])
        for i, r in enumerate(d["rates"], 1):
            sh.add([(i, 0), (r[0], 0), (r[1], 0), (r[2], AM), (r[3], BAM), (None, 0)])
        out.append(sh)
    if d.get("packs"):
        sh = LD._Sheet("Tests in packages", [6, 14, 32, 12, 13, 36, 14, 38, 10])
        sh.add([(x, B) for x in ("No.", "Package code", "Package in Labmate", "Do this", "Test code", "Test", "Replace with code", "Replace with test", "Done")])
        i = 0
        for p in d["packs"]:
            for j, (w, k, n, by) in enumerate(_lines(p)):
                i += 1
                for z, (a, b) in enumerate(by or [("", "")]):
                    sh.add([(i if z == 0 else None, 0), (p["code"], B if j == 0 and z == 0 else 0), (p["name"], B if j == 0 and z == 0 else 0), (w if z == 0 else "and with", B), (k if z == 0 else None, 0), (n if z == 0 else None, 0), (a or None, B), (b or None, 0), (None, 0)])
        out.append(sh)
        if d.get("alike"):
            sh = LD._Sheet("Look-alike names", [18, 14, 38, 34, 90])
            sh.add([(x, B) for x in ("Kind", "Code", "Name in Labmate", "What to do", "Tests inside it when the work is done")])
            for fam, k, n, ins, do_ in d["alike"]:
                sh.add([(fam, 0), (k, B), (n, 0), (do_, 0), (ins or None, 0)])
            out.append(sh)
        sh = LD._Sheet("Packages after", [14, 36, 13, 46])
        sh.add([(x, B) for x in ("Package code", "Package", "Test code", "Test it must hold")])
        for p in d["packs"]:
            for j, (k, n) in enumerate(p["after"]):
                sh.add([(p["code"], B if j == 0 else 0), (p["new"] or p["name"], B if j == 0 else 0), (k, 0), (n, 0)])
        out.append(sh)
    if d.get("chg"):                                                       # S1590
        sh = LD._Sheet("Step 1 Change packages", [6, 14, 32, 14, 34, 14, 34, 10])
        sh.add([(x, B) for x in ("No.", "Package code", "Package", "Take out code", "Take out", "Put in code", "Put in", "Done")])
        for i, q in enumerate(d["chg"], 1):
            for j, (x, xn, k, kn) in enumerate(q["out"]):
                sh.add([(i if j == 0 else None, 0), (q["pack"] if j == 0 else None, B), (q["name"] if j == 0 else None, B), (x, B), (xn, 0), (k or None, B), (kn if k else "(in it already)", 0), (None, 0)])
        out.append(sh)
    if d.get("del"):                                                       # S1590
        sh = LD._Sheet("Step 2 Delete codes", [6, 14, 44, 10])
        sh.add([(x, B) for x in ("No.", "Code to delete", "Name in Labmate", "Done")])
        for i, (x, xn) in enumerate(d["del"], 1):
            sh.add([(i, 0), (x, B), (xn, 0), (None, 0)])
        out.append(sh)
    if d.get("newp"):                                                      # S1573
        sh = LD._Sheet("New packages to make", [14, 18, 11, 13, 46, 12])
        sh.add([(x, B) for x in ("Package", "Make it in", "Rate", "Test code", "Test it must hold", "New code")])
        for q in d["newp"]:
            for j, (k, n) in enumerate(q["tests"]):
                sh.add([(q["name"] if j == 0 else None, B), ("%s %s" % NEWPACK_IN[::-1] if j == 0 else None, 0), (q["rate"] if j == 0 else None, BAM), (k or None, 0), (n, 0), (None, 0)])
        out.append(sh)
    if d["add"]:
        sh = LD._Sheet("New tests to add", [6, 40, 11, 13, 26, 50, 12])
        sh.add([(x, B) for x in ("No.", "Test name", "Rate", "Report days", "Sample", "Group", "New code")])
        for i, e in enumerate(d["add"], 1):
            sh.add([(i, 0), (e["name"], B), (e["rate"], BAM), (e["days"] or "Same day", 0), (e["v"], 0), (e["group"], 0), (None, 0)])
        out.append(sh)
    if not out:
        sh = LD._Sheet("Nothing to change", [60])
        sh.add([("Labmate has every rate and package as it should be.", 0)])
        out.append(sh)
    return LD.xlsx_bytes(out)


CSS = (".lt{width:100%;border-collapse:collapse;font-size:14px}.lt th,.lt td{padding:8px 6px;border-bottom:1px solid #C5D2CD;text-align:left;vertical-align:top}.lt th{font-size:13px}.cd2{font-style:normal;font-size:12px;font-weight:700;color:#073F3F;background:#E2F1F0;border-radius:5px;padding:1px 5px;white-space:nowrap}.pl{margin-bottom:8px;line-height:1.5}.by{padding-left:14px}.lt .r{text-align:right;white-space:nowrap}.lt small{display:block;color:#2C3A36;font-size:12px;font-weight:600}"
       ".msgt{width:100%;min-height:150px;border:1px solid #7C8F88;border-radius:9px;padding:10px;font:500 14px/1.45 inherit}.big{display:flex;gap:8px;flex-wrap:wrap}.big .kbt{flex:1 1 150px;display:flex;align-items:center;justify-content:center;text-decoration:none;min-height:50px}")
SCR = r"""
function cpy(el){var t=document.getElementById('mt');function ok(){var w=el.textContent;el.textContent='Copied';setTimeout(function(){el.textContent=w},2500)}
 if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(t.value).then(ok,function(){t.select();document.execCommand('copy');ok()})}else{t.select();document.execCommand('copy');ok()}}
function rd(el){var s=document.getElementById('rds'),n=0;el.disabled=true;s.textContent='Reading Labmate now... (about a minute)';
 function look(){fetch('%READ%',{credentials:'same-origin'}).then(function(r){return r.json()}).then(function(j){if(j.state==='running'&&n++<100){setTimeout(look,3000)}
  else if(j.state==='done'){location.reload()}else{s.textContent='Not read: '+(j.why||j.error||'try again in a minute');el.disabled=false}}).catch(function(){if(n++<100){setTimeout(look,3000)}})}
 fetch('%READ%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:'{}'}).then(function(r){return r.json()}).then(function(j){
  if(!j.ok){s.textContent=j.error||'Not started.';el.disabled=false}else if(j.state==='done'){location.reload()}else{setTimeout(look,3000)}}).catch(function(){s.textContent='No connection.';el.disabled=false})}
function ad(id,on,el){el.disabled=true;fetch('%DO%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:id,on:on})}).then(function(r){return r.json()}).then(function(j){if(j.ok){location.reload()}else{alert(j.error||'Not saved.');el.disabled=false}}).catch(function(){alert('Not saved: no connection.');el.disabled=false})}
""".replace("%DO%", DO).replace("%READ%", READ)


def _st():
    try:
        with open(NOW_JS, encoding="utf-8") as fh:
            return json.load(fh) or {}
    except (OSError, ValueError):
        return {}


def _age(s):
    """seconds since an IST stamp; a stamp that cannot be read is old"""
    try:
        return (dt.datetime.now(IST).replace(tzinfo=None) - dt.datetime.strptime(str(s)[:19], "%Y-%m-%d %H:%M:%S")).total_seconds()
    except ValueError:
        return 1e9


def _view():
    s = _st()
    st = s.get("state") or ""
    if st == "running" and _age(s.get("started")) > 600:
        st = "failed"
    return {"state": st, "started": s.get("started") or "", "finished": s.get("finished") or "", "asof": s.get("asof") or "", "why": s.get("why") or ""}


def read_now():
    """S1574: GET -> where the last read stands; POST (JSON) -> start a read, unless one runs or one ended within the minute"""
    u = LS.user()
    if not LT.may(u, "labmate"):
        return jsonify(ok=False, error="This is not for this login."), 403
    if request.method == "GET":
        return jsonify(ok=True, **_view())
    if not request.is_json:
        return jsonify(ok=False, error="JSON only"), 415
    v = _view()
    if v["state"] == "running" or (v["state"] in ("done", "failed") and _age(v["finished"]) < 60):
        return jsonify(ok=True, **v)
    if not (os.path.isfile(NOW_PY) and os.path.isfile(RUN_PY)):
        return jsonify(ok=False, error="The reader is not on this server."), 503
    os.makedirs(os.path.dirname(NOW_JS), exist_ok=True)
    with open(NOW_JS + ".tmp", "w", encoding="utf-8") as fh:
        json.dump({"state": "running", "started": dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S"), "by": u}, fh)
    os.replace(NOW_JS + ".tmp", NOW_JS)
    with open(os.path.join(os.path.dirname(NOW_JS), "load.log"), "a") as log:
        p = subprocess.Popen([RUN_PY, "-B", NOW_PY, "--by", re.sub(r"[^a-z0-9_.-]", "", str(u).lower())[:20]], cwd=J.LAB_HOME, stdin=subprocess.DEVNULL, stdout=log,
                             stderr=subprocess.STDOUT, start_new_session=True, close_fds=True)
    threading.Thread(target=p.wait, daemon=True).start()                   # no process left behind unreaped
    return jsonify(ok=True, **_view())


def page(c, u):
    d, can = read(c), LT.may_set(u)
    msg, n = message(d), len(d["rates"]) + len(d["packs"]) + len(d["add"]) + len(d.get("newp") or ()) + len(d.get("chg") or ()) + len(d.get("del") or ())
    few = len(d["rates"]) <= FEW and sum(len(_lines(p)) for p in d["packs"]) <= FEW
    btn = lambda i, on, w, cl: "<button type='button' class='kbt %s' onclick=\"%s\">%s</button>" % (cl, esc("ad(%s,%d,this)" % (json.dumps(i), on)), w)      # noqa: E731
    tst = lambda k, n: "%s%s" % (esc(n), " <i class='cd2'>%s</i>" % esc(k) if k else "")      # noqa: E731
    v = _view()                                                            # S1574
    h = ("<div class='cd rdl'><div class='kl'>Labmate's list was read <b>%s</b>. The lab PC sends a new copy every few minutes.</div><div class='big'>"
         "<button type='button' class='kbt' id='rdb' onclick='rd(this)'>Read Labmate again</button></div><div class='kl' id='rds' role='status'>%s</div></div>") % (
        esc(LK.when(J.parse_t(d["asof"]))) if J.parse_t(d["asof"]) else "not yet", "Reading Labmate now..." if v["state"] == "running" else "")
    try:                                                                   # S1595: the notes Dr Bhawna OK'd, and the way to the Report fixes
        import lab_report_check as RC                                      # noqa: PLC0415
        h += RC.labmate_card(c, u)
    except Exception as ex:                                                # noqa: BLE001 -- the page stands without it
        print("lab_labmate: the report-check card is not drawn (%s)" % type(ex).__name__, file=sys.stderr)
    if n:
        h += ("<div class='cd'><div class='kl'>%s</div><textarea class='msgt' id='mt' readonly aria-label='The message'>%s</textarea><div class='big'><button type='button' class='kbt gn' onclick='cpy(this)'>Copy message</button>"
              "<a class='kbt' href='%s'>Download Excel</a></div></div>" % ("Copy the message and send it to Labmate's support%s." % ("" if few and not d["add"] and not d.get("newp") and not d.get("chg") and not d.get("del") else ", with the Excel file"), esc(msg), FILE))
    else:
        h += "<div class='cd'><b>Nothing to change.</b><div class='kl'>Labmate has every rate and package as it should be.</div></div>"
    if d["add"]:
        h += "<h2>New tests to add · %d</h2><div class='cd'><table class='lt'>%s</table></div>" % (len(d["add"]), "".join(
            "<tr><td><b>%s</b><small>%s</small></td><td class='r'><b>%s</b></td>%s</tr>" % (esc(e["name"]), esc(" · ".join(x for x in (e["v"], "report in %d days" % e["days"] if e["days"] else "") if x)), esc(J.inr(e["rate"])),
                                                                                          "<td class='r'>%s</td>" % btn(e["id"], 0, "Remove", "") if can else "") for e in d["add"]))
    if d.get("newp"):                                                      # S1573
        h += "<h2>New packages to make \u00b7 %d</h2><div class='cd'><table class='lt'><tr><th>Package</th><th>Its tests</th></tr>%s</table></div>" % (len(d["newp"]), "".join(
            "<tr><td style='width:38%%'><b>%s</b><small>in %s (%s) \u00b7 %s</small></td><td>%s</td></tr>" % (esc(q["name"]), esc(NEWPACK_IN[1]), esc(NEWPACK_IN[0]), esc(J.inr(q["rate"])),
                "".join("<div class='pl'>%s</div>" % tst(k, n) for k, n in q["tests"])) for q in d["newp"]))
    if d["packs"]:
        h += "<h2>Tests inside packages \u00b7 %d</h2><div class='cd'><table class='lt'><tr><th>Package in Labmate</th><th>Change</th></tr>%s</table></div>" % (len(d["packs"]), "".join(
            "<tr><td style='width:38%%'><b>%s</b><small>%s</small></td><td>%s</td></tr>" % (esc(p["name"]), esc(p["code"]), "".join(
                "<div class='pl'><b>%s</b> %s%s</div>" % (w, tst(k, n), "".join("<div class='by'>%s %s</div>" % ("with" if z == 0 else "and", tst(a, b)) for z, (a, b) in enumerate(by))) for w, k, n, by in _lines(p))) for p in d["packs"]))
    if d.get("chg"):                                                       # S1590
        h += "<h2>Step 1 \u00b7 Change these packages \u00b7 %d</h2><div class='cd'><table class='lt'><tr><th>Package in Labmate</th><th>Change</th></tr>%s</table></div>" % (len(d["chg"]), "".join(
            "<tr><td style='width:38%%'><b>%s</b><small>%s</small></td><td>%s</td></tr>" % (esc(q["name"]), esc(q["pack"]), "".join(
                "<div class='pl'><b>Take out</b> %s%s</div>" % (tst(x, xn), "<div class='by'>put in %s</div>" % tst(k, kn) if k else "<div class='by'>(%s is in it already)</div>" % esc(kn))
                for x, xn, k, kn in q["out"])) for q in d["chg"]))
    if d.get("del"):                                                       # S1590
        h += "<h2>%sDelete these codes \u00b7 %d</h2><div class='cd'><div class='kl'>If Labmate will not delete one (a test on old reports), set its 'Booking Allowed' to No. Never rename it: the name prints on its old reports.</div><table class='lt'>%s</table>%s</div>" % (
            "Step 2 \u00b7 " if d.get("chg") else "", len(d["del"]), "".join("<tr><td>%s</td></tr>" % tst(x, xn) for x, xn in d["del"]),
            "<div class='kl'>%s more come here once step 1 is done.</div>" % d["wait"] if d.get("wait") else "")
    elif d.get("wait"):
        h += "<div class='kl'>%s to delete come here once step 1 is done.</div>" % _n(d["wait"], "code", "codes")
    d_dup = [g for g in d.get("dup") or () if g["drop"]]                   # S1598: a group whose codes are all ticked 'not in use' is done
    if can and d_dup:                                                      # S1587, now his alone, folded
        h += ("<details class='kf cd'><summary><span>Why these codes \u00b7 %d</span><i>Show</i></summary><div class='kl'>Which code of each test is kept, and why. The steps above"
              " are worked out from this.</div><table class='lt'><tr><th>Keep</th><th>Delete</th></tr>%s</table></details>") % (len(d_dup), "".join(
            "<tr><td style='width:42%%'>%s<small>%s</small></td><td>%s</td></tr>" % (tst(g["keep"][0], g["keep"][1]), esc(g["keep"][2]), "".join(
                "<div class='pl'>%s<small>%s%s</small></div>" % (tst(k, n_), esc(w), esc(" \u00b7 change first: " + sw) if sw else "") for k, n_, w, sw in g["drop"])) for g in d_dup))
    if d["alike"]:
        h += "<details class='kf cd'><summary><span>Names that look alike in Labmate · %d</span><i>Show</i></summary><div class='kl'>The same table goes in the Excel file, so that support goes by the code.</div><table class='lt'>%s</table></details>" % (len(d["alike"]), "".join(
            "<tr><td style='width:38%%'>%s</td><td><b>%s</b><small>%s</small></td></tr>" % (tst(k, n), esc(do_), esc(ins)) for _f, k, n, ins, do_ in d["alike"]))
    if d["rates"]:
        h += "<h2>Rates to change · %d</h2><div class='cd'><table class='lt'><tr><th>Name in Labmate</th><th class='r'>Now</th><th class='r'>New</th></tr>%s</table></div>" % (len(d["rates"]), "".join(
            "<tr><td>%s<small>%s%s</small></td><td class='r'>%s</td><td class='r'><b>%s</b></td></tr>" % (esc(r[1]), esc(r[0]), " · package" if r[4] == "package" else "", esc(J.inr(r[2])), esc(J.inr(r[3]))) for r in d["rates"]))
    if can and d.get("ours"):                                              # S1587
        h += ("<details class='kf cd'><summary><span>Our own list: tests not under a Labmate code \u00b7 %d</span><i>Show</i></summary><div class='kl'>Our packages name these"
              " tests our own way, or by a code that is to be deleted. Labmate's code is beside each.</div><table class='lt'>%s</table></details>") % (len(d["ours"]), "".join(
            "<tr><td style='width:42%%'><b>%s</b><small>%s</small></td><td>%s</td></tr>" % (esc(nm), esc(", ".join(ps)), "".join("<div class='pl'>%s</div>" % tst(k, n_) for k, n_ in to)
                                                                                     or ("No entry in Labmate" if kind == "none" else "")) for nm, ps, kind, to in d["ours"]))
    if can and d["other"]:
        h += "<details class='kf cd'><summary><span>Seldom used: Labmate has another name and rate · %d</span><i>Show</i></summary><div class='kl'>Tap Ask to have the rate put right too.</div><table class='lt'>%s</table></details>" % (len(d["other"]), "".join(
            "<tr><td><b>%s</b>%s</td><td class='r'><b>%s</b></td><td class='r'>%s</td></tr>" % (esc(e["name"]), "".join("<small>%s · %s · %s</small>" % (esc(n), esc(k), esc(J.inr(r))) for k, n, r in e["lm"]), esc(J.inr(e["rate"])),
                                                                                         btn(e["id"], 0 if e["on"] else 1, "Take off" if e["on"] else "Ask", "")) for e in d["other"]))
    if can and d["more"]:
        h += "<details class='kf cd'><summary><span>Other tests of ours with no entry in Labmate · %d</span><i>Show</i></summary><div class='kl'>Tap Ask to put one on the list above.</div><table class='lt'>%s</table></details>" % (len(d["more"]), "".join(
            "<tr><td>%s</td><td class='r'>%s</td><td class='r'>%s</td></tr>" % (esc(e["name"]), esc(J.inr(e["rate"])), btn(e["id"], 1, "Ask", "")) for e in d["more"]))
    t = J.parse_t(d["asof"])
    h += "<div class='kl'>A line leaves this page by itself when Labmate shows the change.%s</div>" % (" Labmate's list was last read %s." % esc(LK.when(t)) if t else "")
    r = W.shell("For Labmate — NK Pathology", LS.header("For Labmate%s" % (" · %d" % n if n else ""), back="/finance/lab/tests" if can else "/finance/mine") + "<div class='bd'>%s</div>" % h, 200, "en")
    r.set_data(r.get_data(as_text=True).replace("</style>", LT.PCSS + CSS + "</style>", 1).replace("</script>", SCR + "</script>", 1))
    return r


def xlsx(c, u):
    day = dt.date.fromisoformat(J.today())
    return Response(workbook(read(c)), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=NK_Labmate_changes_%s.xlsx" % day.strftime("%d-%b-%Y"), "Cache-Control": "no-store"})


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not LT.may_set(u):
        return jsonify(ok=False, error="This is not for this login."), 403
    c = J.con()
    try:
        d, i = read(c), str(j.get("id") or "")[:80]
        if i not in [e["id"] for e in d["add"] + d["more"] + d["other"]]:
            return jsonify(ok=False, error="That test is not on the list any more. Please open the page again."), 400
        w = [x for x in wanted() if x != i] + ([i] if j.get("on") else [])
        LT.keep(c, ADD, "|".join(w) or "-", u)
        return jsonify(ok=True)
    except ValueError as ex:
        return jsonify(ok=False, error=str(ex)), 400
    finally:
        c.close()


_logins = LT.logins


def logins(tool):
    return [] if tool == "labmate" and LS.setting("lab.tool.labmate.logins", None) is None else _logins(tool)


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_enquiry."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    if TOOL not in LT.TOOLS:
        LT.TOOLS = LT.TOOLS + (TOOL,)
        LT.logins = logins
        W.MODULES_VERSION += 1
    ok = lambda u: LT.may(u, "labmate")                                    # noqa: E731
    bp.add_url_rule(PAGE, "s1470_page", LT.frame(page, "For Labmate", ok))
    bp.add_url_rule(FILE, "s1470_file", LT.frame(xlsx, "For Labmate", ok))
    bp.add_url_rule(DO, "s1470_do", do, methods=["POST"])
    bp.add_url_rule(READ, "s1574_read", read_now, methods=["GET", "POST"])
    return bp
