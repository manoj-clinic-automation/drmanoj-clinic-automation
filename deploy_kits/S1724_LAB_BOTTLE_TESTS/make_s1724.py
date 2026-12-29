#!/usr/bin/env python3
"""make_s1724.py -- anchored edits: lab_test_costs.py 64407901 and lab_door.py 963d2788 -> TO. usage: make_s1724.py <folder of the live files> <folder to write>. Each anchor stands exactly once."""
import hashlib
import os
import sys

src, dst = sys.argv[1], sys.argv[2]
EDITS = {"lab_test_costs.py": ("64407901", (
    ('P.KINDS = tuple(P.KINDS) + ("m_pack",)', 'P.KINDS = tuple(P.KINDS) + ("m_pack", "m_bottle")                        # m_bottle: S1724, what the lab staff type (lab_bottles)'),
    ('(r"^CPK\\W*MB", "cpk mb", None), (r"^CPK\\b(?!\\W*MB)", "cpk", None),', '(r"^CP?K\\W*MB", "cpk mb", None), (r"^CP?K\\b(?!\\W*MB)", "cpk", None), (r"^PPD\\b", "mantoux", None),'),
    ('def bills(ans, path=None):\n', '''def box_of(name):
    """S1724: (bottles in the box, ml in each) of an item that comes in bottles, else None"""
    if pack_of(name)[1] != "ml":
        return None
    m = re.search(r"(\\d+)\\s*X\\s*(\\d+)\\s*ML", name, re.I)
    return (int(m.group(1)), int(m.group(2))) if m else (1, pack_of(name)[0])


def bills(ans, path=None):
'''),
    ('            typed = P.num((ans.get(("m_pack", P._sq(name), "tests")) or {}).get("value"))\n            d.update(key=P._sq(name), n=typed or n, unit="typed" if typed else unit)\n',
     '''            a = max((ans.get((k, P._sq(name), "tests")) or {"id": 0} for k in ("m_pack", "m_bottle")), key=lambda x: x["id"])      # S1724: his figure or the staff's, the later one
            typed = P.num(a.get("value"))
            d.update(key=P._sq(name), n=typed or n, unit=("staff" if a["kind"] == "m_bottle" else "typed") if typed else unit)
            if typed:
                d.update(by=LS.who_name(a["who"]), at=a["at"])
'''),
    ('def split(rs):\n    """the three parts of the page"""\n', 'def split(rs):\n    """the four parts of the page: S1724, first what the lab staff typed and he has not taken yet"""\n'),
    ('    miss = sorted((r for r in rs if r["cost"] is None), key=key)\n', '''    new = sorted((r for r in rs if not r["total"] and r["bill"] and r["bill"].get("unit") == "staff" and (r["cost"] is None or abs(r["bill"]["cost"] - r["cost"]) >= .005)), key=key)
    at = set(r["id"] for r in new)
    rs = [r for r in rs if r["id"] not in at]
    miss = sorted((r for r in rs if r["cost"] is None), key=key)
'''),
    ('    return miss, diff, sorted(', '    return new, miss, diff, sorted('),
    ('"typed": "tests in the pack, typed by you"}[b["unit"]]', '"typed": "tests in the pack, typed by %s" % P.esc(b.get("by")),\n           "staff": "tests in the pack, typed by %s, %s" % (P.esc(b.get("by")), M._day(b.get("at")))}[b["unit"]]'),
    ('    miss, diff, other = split(rs)\n', '    new, miss, diff, other = split(rs)\n'),
    ('    h += "<h2>No cost yet · %d done since April</h2>" % len(now)\n', '''    if new:
        h += "<h2>Typed by the lab staff, for you to accept · %d</h2><p class='mu' style='margin:0'>They typed how many tests a box gives. Press Use to take the cost it gives, then Save. If a number looks wrong, type your own.</p>" % len(new) + _table(new)
    h += "<h2>No cost yet · %d done since April</h2>" % len(now)
'''),
    ('    miss_, diff_, other_ = split(rs_)\n', '    new_, miss_, diff_, other_ = split(rs_)\n'),
    ('    for r in miss_ + diff_ + other_:\n', '    for r in new_ + miss_ + diff_ + other_:\n'),
)), "lab_door.py": ("963d2788", (
    ('    ("S1377", "lab_html_fix", None,', '    ("S1724", "lab_bottles", "S1452", "how many tests a box of each bottled reagent gives: the lab staff type it, he accepts it on Costs"),\n    ("S1377", "lab_html_fix", None,'),
))}
for f, (pin, eds) in EDITS.items():
    b = open(os.path.join(src, f), "rb").read()
    if hashlib.md5(b).hexdigest()[:8] != pin:
        sys.exit("%s is not at %s - nothing written" % (f, pin))
    t = b.decode("utf-8")
    for a, z in eds:
        if t.count(a) != 1:
            sys.exit("%s: anchor stands %d times: %r" % (f, t.count(a), a[:90]))
        t = t.replace(a, z)
    if f == "lab_test_costs.py" and "import lab_staff as LS" not in t:
        a = "import lab_masters_page as P"
        if t.count(a) != 1:
            sys.exit("the import anchor stands %d times" % t.count(a))
        i = t.index(a)
        i = t.index("\n", i) + 1
        t = t[:i] + "import lab_staff as LS                                                     # noqa: E402\n" + t[i:]
    with open(os.path.join(dst, f), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(t)
    print(f, pin, "->", hashlib.md5(t.encode("utf-8")).hexdigest()[:8])
