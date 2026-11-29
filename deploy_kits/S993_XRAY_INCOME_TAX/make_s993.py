"""make_s993.py -- builds S993's xray_place.py from S988's bytes (FROM 374139dd) by anchors that occur once each; every line
outside the replaced regions stays byte-equal. Usage: make_s993.py base/xray_place.py TO src   (base = S988 374139dd; the result is S993 TO)"""
import hashlib, sys, os
fr, to, src = sys.argv[1:4]
t = open(fr, encoding="utf-8").read()
assert hashlib.md5(t.encode()).hexdigest().startswith("374139dd"), "FROM is not 374139dd"
P = lambda n: open(os.path.join(src, n), encoding="utf-8").read()
def one(a, b):
    global t
    assert t.count(a) == 1, "anchor count %d: %r" % (t.count(a), a[:70])
    t = t.replace(a, b)
def region(start, stop, new):
    global t
    assert t.count(start) == 1 and t.count(stop) == 1, (start[:60], stop[:60])
    i, j = t.index(start), t.index(stop)
    assert i < j
    t = t[:i] + new + t[j:]
SEP = "# " + "=" * 92 + " "
one('VERSION = "S988-XRAY-PLACE-1.2"   # S987: the count card on Today runs from the 1st; S988: Costs becomes Income & costs',
    'VERSION = "S993-XRAY-PLACE-1.4"   # S987: the 1st; S988: Income & costs; S992: refined page + running costs; S993: income tax')
one("Writes nothing:\nno table, no setting, no audit row.",
    "Writes only his X-ray\nrunning costs (S992): two tables of its own, xray_cost_setting and xray_cost_audit (ensure_cost), set from\n"
    "'My X-ray costs' on Income & costs by the login manoj alone; nothing else.")
one('ONE owner page for everything about X-rays:', 'S992 (D1133, D1134): the page refined -- a white header card, Portal a solid pill, icon tabs, every action a\n'
    'rounded button, 1440 px wide -- and X-ray costing on Income & costs and Today: variable and fixed costs in one place, the real\n'
    'cost of one X-ray and the break-even. S993: income tax (section 44ADA) as a variable X-ray cost.\n\nONE owner page for everything about X-rays:')
one("import datetime as dt\nimport os\n", "import datetime as dt\nimport json\nimport math\nimport os\n")
region(SEP + "the header drawn over every tab\n", "_BODY_RE = re.compile", P("p_head.py"))
region(SEP + "Today\n", SEP + "Income & costs (S988, D1124)\n", P("p_today.py"))
region('_IC_CSS = """<style>\n', SEP + "the route\n", P("p_costs1.py") + P("p_costs2.py") + P("p_costs3.py"))
region(SEP + "the route\n", "def to_tab(", P("p_route.py"))
open(to, "w", encoding="utf-8").write(t)
print("TO", hashlib.md5(t.encode()).hexdigest(), len(t))
