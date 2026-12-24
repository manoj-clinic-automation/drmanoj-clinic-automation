"""make_s1590.py <was dir> <to dir> -- S1590_LAB_CODES_STEPS: anchored edits of S1587's lab_labmate.py 9690b4f7; each anchor found exactly once"""
import os, sys
W, T = sys.argv[1], sys.argv[2]
s = open(os.path.join(W, "lab_labmate.py"), encoding="utf-8").read()
E = [
('KIT = "S1587_LAB_CODES"   # on S1470, S1473, S1478, S1573, S1574', 'KIT = "S1590_LAB_CODES_STEPS"   # on S1470, S1473, S1478, S1573, S1574, S1587'),
('def ours(c, M, dd):', '''def steps(c, dd, ps=()):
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


def ours(c, M, dd):'''),
('''    dd = dups(c)                                                           # S1587
''', '''    dd = dups(c)                                                           # S1587
    ch, dl, wt = steps(c, dd, ps)                                          # S1590
    rep = dict((x[0], (g["keep"][0], g["keep"][1])) for g in dd for x in g["drop"])
    for p in ps:
        p["in"], p["after"] = _swap(rep, p["in"]), _swap(rep, p["after"])
'''),
('''"dup": dd, "ours": ours(c, M, dd)}''', '''"dup": dd, "ours": ours(c, M, dd), "chg": ch, "del": dl, "wait": wt}'''),
('''    dd = d.get("dup") or ()
    if dd:                                                                 # S1587
        ls.append("Some tests are in Labmate under more than one code: %s to delete, listed in the Excel file under 'Same test, two codes'. For each, first change any"
                  " package that holds a code to be deleted over to the code to keep, then delete that code. If Labmate will not delete a code that has old bills, tick"
                  " 'Test not in use' on it instead." % _n(sum(len(g["drop"]) for g in dd), "code", "codes"))
''', '''    ch, dl = d.get("chg") or (), d.get("del") or ()                         # S1590: the same test under two codes, step by step
    if ch:
        nl = sum(len(q["out"]) for q in ch)
        ls.append("Change the tests inside %s%s" % (_n(len(ch), "package", "packages"), (":" + "".join("\\n- %s %s: %s" % (q["pack"], q["name"], "; ".join(
            "take out %s %s%s" % (x, xn, ", put in %s %s" % (k, kn) if k else " (%s is in it already)" % kn) for x, xn, k, kn in q["out"])) for q in ch))
            if nl <= FEW else ", listed in the Excel file under 'Step 1 Change packages'."))
    if dl:
        ls.append("Delete %s from Labmate. If Labmate will not delete one, tick 'Test not in use' on it instead%s" % (_n(len(dl), "code", "codes"), (":" + "".join(
            "\\n- %s %s" % (x, xn) for x, xn in dl)) if len(dl) <= FEW else ". They are listed in the Excel file under 'Step 2 Delete codes'."))
'''),
('''    if d.get("dup"):                                                       # S1587
        sh = LD._Sheet("Same test, two codes", [6, 34, 14, 40, 14, 34, 30, 44, 10])
        sh.add([(x, B) for x in ("No.", "Test", "Code to keep", "Why this one", "Code to delete", "Its name in Labmate", "Why", "Packages to change first", "Done")])
        for i, g in enumerate(d["dup"], 1):
            for j, (k, n, w, sw) in enumerate(g["drop"]):
                sh.add([(i if j == 0 else None, 0), (g["keep"][1] if j == 0 else None, B), (g["keep"][0] if j == 0 else None, B), (g["keep"][2] if j == 0 else None, 0),
                        (k, B), (n, 0), (w, 0), (sw or None, 0), (None, 0)])
        out.append(sh)
''', '''    if d.get("chg"):                                                       # S1590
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
'''),
('''+ len(d.get("newp") or ()) + len(d.get("dup") or ())''', '''+ len(d.get("newp") or ()) + len(d.get("chg") or ()) + len(d.get("del") or ())'''),
('''and not d.get("newp") and not d.get("dup") else''', '''and not d.get("newp") and not d.get("chg") and not d.get("del") else'''),
('''    if d.get("dup"):                                                       # S1587
        h += ("<h2>Same test, more than one code \\u00b7 %d</h2><div class='cd'><div class='kl'>Keep one code. Change any package that holds the other code over to it first,"
              " then delete the other code.</div><table class='lt'><tr><th>Keep</th><th>Delete</th></tr>%s</table></div>") % (len(d["dup"]), "".join(''',
 '''    if d.get("chg"):                                                       # S1590
        h += "<h2>Step 1 \\u00b7 Change these packages \\u00b7 %d</h2><div class='cd'><table class='lt'><tr><th>Package in Labmate</th><th>Change</th></tr>%s</table></div>" % (len(d["chg"]), "".join(
            "<tr><td style='width:38%%'><b>%s</b><small>%s</small></td><td>%s</td></tr>" % (esc(q["name"]), esc(q["pack"]), "".join(
                "<div class='pl'><b>Take out</b> %s%s</div>" % (tst(x, xn), "<div class='by'>put in %s</div>" % tst(k, kn) if k else "<div class='by'>(%s is in it already)</div>" % esc(kn))
                for x, xn, k, kn in q["out"])) for q in d["chg"]))
    if d.get("del"):                                                       # S1590
        h += "<h2>%sDelete these codes \\u00b7 %d</h2><div class='cd'><div class='kl'>If Labmate will not delete one, tick 'Test not in use' on it.</div><table class='lt'>%s</table>%s</div>" % (
            "Step 2 \\u00b7 " if d.get("chg") else "", len(d["del"]), "".join("<tr><td>%s</td></tr>" % tst(x, xn) for x, xn in d["del"]),
            "<div class='kl'>%s more come here once step 1 is done.</div>" % d["wait"] if d.get("wait") else "")
    elif d.get("wait"):
        h += "<div class='kl'>%s to delete come here once step 1 is done.</div>" % _n(d["wait"], "code", "codes")
    if can and d.get("dup"):                                               # S1587, now his alone, folded
        h += ("<details class='kf cd'><summary><span>Why these codes \\u00b7 %d</span><i>Show</i></summary><div class='kl'>Which code of each test is kept, and why. The steps above"
              " are worked out from this.</div><table class='lt'><tr><th>Keep</th><th>Delete</th></tr>%s</table></details>") % (len(d["dup"]), "".join('''),
('''for k, n_, w, sw in g["drop"])) for g in d["dup"]))
''', '''for k, n_, w, sw in g["drop"])) for g in d["dup"]))
'''),
]
for a, b in E:
    assert s.count(a) == 1, (a[:90], s.count(a))
    s = s.replace(a, b)
open(os.path.join(T, "lab_labmate.py"), "w", encoding="utf-8", newline="\n").write(s)
print("made")
