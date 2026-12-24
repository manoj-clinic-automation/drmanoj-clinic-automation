"""make_s1587.py <was dir> <to dir> -- S1587_LAB_CODES: anchored edits of S1574's lab_labmate.py 04237abb and lab_masters_now.py 1903cf7a; each anchor found exactly once"""
import sys, os
W, T = sys.argv[1], sys.argv[2]


def edit(name, pairs):
    s = open(os.path.join(W, name), encoding="utf-8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (name, a[:80], s.count(a))
        s = s.replace(a, b)
    open(os.path.join(T, name), "w", encoding="utf-8", newline="\n").write(s)


LM = [
('KIT = "S1574_LABMATE_READ_NOW"   # on S1470, S1473, S1478, S1573', 'KIT = "S1587_LAB_CODES"   # on S1470, S1473, S1478, S1573, S1574'),
('def read(c):\n', '''_LC = None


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
        rs = c.execute("SELECT d.dkey, d.code, d.role, COALESCE(d.why, ''), COALESCE(d.switch, ''), COALESCE(m.name, '') FROM lm_code_dup d LEFT JOIN lm_code m ON m.code = d.code"
                       " ORDER BY d.dkey, d.role DESC, d.code").fetchall()
    except Exception:                                                      # noqa: BLE001 -- no such table yet
        return []
    out, at = [], {}
    for k, code, role, why, sw, name in rs:
        g = at.get(k)
        if g is None:
            g = at[k] = {"keep": None, "also": [], "drop": []}
            out.append(g)
        if role == "keep" and code == k:
            g["keep"] = (code, _clean(name), why)
        elif role == "keep":
            g["also"].append((code, _clean(name), why))
        else:
            g["drop"].append((code, _clean(name), why, sw))
    return sorted((g for g in out if g["keep"] and g["drop"]), key=lambda g: (g["keep"][1].upper(), g["keep"][0]))


def ours(c, M, dd):
    """S1587: tests of our own packages (switched on) that carry no Labmate code, or only a code the list above deletes:
    [(our name, [packages], 'none' | 'deleted', [(Labmate code, name)])]"""
    drop = dict((x[0], g["keep"]) for g in dd for x in g["drop"])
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
'''),
('''"asof": (M["m5"].get("meta") or {}).get("asof") or "", "newp": new_packs(c, M)}''',
 '''"asof": (M["m5"].get("meta") or {}).get("asof") or "", "newp": new_packs(c, M), "dup": dups(c)} -- S1587 below'''),
('''    for e in d["add"]:
        ls.append("Add a new test''', '''    dd = d.get("dup") or ()
    if dd:                                                                 # S1587
        ls.append("Some tests are in Labmate under more than one code: %s to delete, listed in the Excel file under 'Same test, two codes'. For each, first change any"
                  " package that holds a code to be deleted over to the code to keep, then delete that code. If Labmate will not delete a code that has old bills, tick"
                  " 'Test not in use' on it instead." % _n(sum(len(g["drop"]) for g in dd), "code", "codes"))
    for e in d["add"]:
        ls.append("Add a new test'''),
('''    if d.get("newp"):                                                      # S1573
        sh = LD._Sheet("New packages to make"''', '''    if d.get("dup"):                                                       # S1587
        sh = LD._Sheet("Same test, two codes", [6, 34, 14, 40, 14, 34, 30, 44, 10])
        sh.add([(x, B) for x in ("No.", "Test", "Code to keep", "Why this one", "Code to delete", "Its name in Labmate", "Why", "Packages to change first", "Done")])
        for i, g in enumerate(d["dup"], 1):
            for j, (k, n, w, sw) in enumerate(g["drop"]):
                sh.add([(i if j == 0 else None, 0), (g["keep"][1] if j == 0 else None, B), (g["keep"][0] if j == 0 else None, B), (g["keep"][2] if j == 0 else None, 0),
                        (k, B), (n, 0), (w, 0), (sw or None, 0), (None, 0)])
        out.append(sh)
    if d.get("newp"):                                                      # S1573
        sh = LD._Sheet("New packages to make"'''),
('''msg, n = message(d), len(d["rates"]) + len(d["packs"]) + len(d["add"]) + len(d.get("newp") or ())''',
 '''msg, n = message(d), len(d["rates"]) + len(d["packs"]) + len(d["add"]) + len(d.get("newp") or ()) + len(d.get("dup") or ())'''),
('''("" if few and not d["add"] and not d.get("newp") else ", with the Excel file")''', '''("" if few and not d["add"] and not d.get("newp") and not d.get("dup") else ", with the Excel file")'''),
('''    if d["alike"]:
        h += "<details''', '''    if d.get("dup"):                                                       # S1587
        h += ("<h2>Same test, more than one code \\u00b7 %d</h2><div class='cd'><div class='kl'>Keep one code. Change any package that holds the other code over to it first,"
              " then delete the other code.</div><table class='lt'><tr><th>Keep</th><th>Delete</th></tr>%s</table></div>") % (len(d["dup"]), "".join(
            "<tr><td style='width:42%%'>%s<small>%s</small></td><td>%s</td></tr>" % (tst(g["keep"][0], g["keep"][1]), esc(g["keep"][2]), "".join(
                "<div class='pl'>%s<small>%s%s</small></div>" % (tst(k, n_), esc(w), esc(" \\u00b7 change first: " + sw) if sw else "") for k, n_, w, sw in g["drop"])) for g in d["dup"]))
    if d["alike"]:
        h += "<details'''),
('''    if can and d["other"]:''', '''    if can and d.get("ours"):                                              # S1587
        h += ("<details class='kf cd'><summary><span>Our own list: tests not under a Labmate code \\u00b7 %d</span><i>Show</i></summary><div class='kl'>Our packages name these"
              " tests our own way, or by a code that is to be deleted. Labmate's code is beside each.</div><table class='lt'>%s</table></details>") % (len(d["ours"]), "".join(
            "<tr><td style='width:42%%'><b>%s</b><small>%s</small></td><td>%s</td></tr>" % (esc(nm), esc(", ".join(ps)), "".join("<div class='pl'>%s</div>" % tst(k, n_) for k, n_ in to)
                                                                                     or ("No entry in Labmate" if kind == "none" else "")) for nm, ps, kind, to in d["ours"]))
    if can and d["other"]:'''),
]
edit("lab_labmate.py", LM)
# read(): the owner-only list of our own needs M; it is made where M is
s = open(os.path.join(T, "lab_labmate.py"), encoding="utf-8").read()
a = '''"newp": new_packs(c, M), "dup": dups(c)} -- S1587 below'''
assert s.count(a) == 1
s = s.replace(a, '''"newp": new_packs(c, M), "dup": dd, "ours": ours(c, M, dd)}''')
a = '''    rs = sorted(rs + [r for r in panel_rates(M, ps) if r[0] not in [x[0] for x in rs]], key=lambda r: (r[4] == "package", r[0]))\n'''
assert s.count(a) == 1
s = s.replace(a, a + '''    dd = dups(c)                                                           # S1587\n''')
open(os.path.join(T, "lab_labmate.py"), "w", encoding="utf-8", newline="\n").write(s)

MN = [
('KIT = "S1574_LABMATE_READ_NOW"\n', 'KIT = "S1587_LAB_CODES"                                                   # on S1574_LABMATE_READ_NOW\n'),
('''def run(by="", reader=None, folder=None, db=None):''', '''def codes_after(db=None):
    """S1587: Labmate's codes made into tables (lab_codes.py) from what was just read; a failure here never fails the read itself"""
    try:
        import lab_codes as C                                              # noqa: PLC0415
        r = C.build(db=db or M.DB)
    except Exception as ex:                                                # noqa: BLE001
        return {"ok": False, "why": type(ex).__name__}
    return r if r.get("ok") else {"ok": False, "why": str(r.get("why") or "")[:160]}


def run(by="", reader=None, folder=None, db=None):'''),
('''        put(state="done", started=t0, finished=now(), by=by, copy=r["copy"], asof=r["asof"], tables=len(r["tables"]))
        return 0, "%s lab_masters_now: %s (as of %s): %s%s" % (now(), r["copy"], r["asof"], " . ".join("%s %d" % (t, v["rows"]) for t, v in sorted(r["tables"].items())),
                                                             ("; refused " + ", ".join(sorted(r["refused"]))) if r["refused"] else "")''',
'''        cb = codes_after(db)                                               # S1587
        put(state="done", started=t0, finished=now(), by=by, copy=r["copy"], asof=r["asof"], tables=len(r["tables"]), codes=cb.get("codes"), dups=cb.get("dups"),
            codes_why=cb.get("why") or "")
        return 0, "%s lab_masters_now: %s (as of %s): %s%s%s" % (now(), r["copy"], r["asof"], " . ".join("%s %d" % (t, v["rows"]) for t, v in sorted(r["tables"].items())),
                                                               ("; refused " + ", ".join(sorted(r["refused"]))) if r["refused"] else "",
                                                               ("; codes %d, same test twice %d" % (cb["codes"], cb["dups"])) if cb.get("ok") else "; codes NOT made (%s)" % cb.get("why"))'''),
]
edit("lab_masters_now.py", MN)
print("made")
