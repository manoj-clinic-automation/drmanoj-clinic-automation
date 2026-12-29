#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1721.py <folder of the live files> <out folder> -- the two files of S1721_LAB_VOLUMES_REVIEW, by anchored edits (each anchor exactly once)."""
import hashlib
import os
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
FROM = {"lab_volumes.py": "89d36100", "lab_test_list.py": "ab3bbb0a"}


def build(name, edits):
    b = open(os.path.join(SRC, name), "rb").read()
    if hashlib.md5(b).hexdigest()[:8] != FROM[name]:
        sys.exit("STOP: %s is not at %s" % (name, FROM[name]))
    t = b.decode("utf-8")
    for old, new in edits:
        n = t.count(old)
        if n != 1:
            sys.exit("STOP: %s: an anchor occurs %d times: %r" % (name, n, old[:90]))
        t = t.replace(old, new)
    compile(t, name, "exec")
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "wb") as f:
        f.write(t.encode("utf-8"))
    print(hashlib.md5(t.encode("utf-8")).hexdigest(), name)


# ---------------------------------------------------------------------------------------------- the costs (his October 2022 rate list, test by test)
build("lab_test_list.py", [
    (" 'calcium': 20,\n", " 'calcium': 30,\n"),
    (" 'triglycerides': 10,\n 'lm:G00S02T08': 70,\n",
     " 'triglycerides': 30,\n 'lm:G02S02T08': 30,\n 'lm:G02S02T10': 0,\n 'lm:G06S02T10': 123.5,\n 'free thyroid profile': 151,\n 'lm:G00S01T27': 11,\n"
     " 'lm:G08S01T51': 200,\n 'lm:G00S02T08': 70,\n"),
    ("COST_EM200 = {'sodium': 18,\n",
     "COST_EM200 = {'lm:G06S02T10': 123.5,\n 'free thyroid profile': 151,\n 'lm:G00S01T27': 11,\n 'lm:G08S01T51': 200,\n 'lm:G02S01T61': 11.3,\n 'lm:G01S01T33': 13.3,\n"
     " 'lm:G03S05T37': 100.24,\n 'sodium': 18,\n"),
    ("COST_2022 = ['lm:G01S03T18', ", "COST_2022 = ['calcium', 'triglycerides', 'lm:G02S02T08', 'lm:G02S02T10', 'lm:G01S03T18', "),
    (" 'triglycerides': 'Not written alone in your sheets. Taken as cholesterol. To confirm.',\n 'calcium': 'Your 2022 sheet has 10, 20 and 30. To confirm.',\n",
     " 'lm:G08S01T51': 'From an old sheet. To confirm.',\n"),
])

# ---------------------------------------------------------------------------------------------- the page
E = []
E.append(('Off: /root/labdata/_off/VOLUMES_OFF stops', """+ S1721_LAB_VOLUMES_REVIEW (session 818, 29-Dec-2026, his review of the page 19:48):
  * the semi-automatic costs are the page's figures; the EM200 is a proposed machine, shown only on its switch and its own tab;
  * a parameter is a line with a RESULT in it: headings of every level (G01, G01S05, a profile's own name) and lines Labmate prints empty (basophils,
    casts ...) are not counted; a test with no typed value at all (its report is a text) counts one;
  * TLC, DLC, platelets and the small haemogram sets count as a CBC, one a bill; the lines of a Screen count under their own tests;
  * a lipid profile's cholesterol, triglycerides, HDL and LDL carry no second cost: n_cost = the tests that are charged (a new column of lab_vol_month);
  * urine albumin and sugar belong to the urine R/M, urine culture is sent out: no cost is asked for them; GGT and ionic calcium have no figure of the
    semi-automatic machine in his sheets: blank until he types one on Costs;
  * the EM200's glucose = every blood sugar, the slips too; HbA1c, CRP and RA factor on it at the lab's own volume (the kit's controls shared by fewer tests).

Off: /root/labdata/_off/VOLUMES_OFF stops"""))
E.append(('KIT = "S1716_LAB_VOLUMES_HEADINGS"                                         # S1714_LAB_TEST_VOLUMES, then S1716',
          'KIT = "S1721_LAB_VOLUMES_REVIEW"                                           # S1714_LAB_TEST_VOLUMES, S1716, then S1721'))
E.append(('HEADING = re.compile(r"^G\\d+$")                                           # S1716: Labmate prints a group\'s heading as a line of its own\n'
          'NOT_LINES = ("G02S02T14",)                                                 # S1716: the lipid profile\'s INTERPRETATION (lab_card.skip)\n',
          '''HEADING = re.compile(r"^(G\\d+(S\\d+)?|G00S\\d+T\\d+)$")                      # S1716 / S1721: a group's, a subgroup's or a profile's own heading line
# S1716: the lipid INTERPRETATION; S1721: total lipids (never filled), the thyroid NOTE, the CSF report's inner headings
NOT_LINES = ("G02S02T14", "G02S02T05", "G06S02T09", "G17S01T08", "G17S01T10", "G17S01T14", "G17S01T20")
CBC, LIPID, HB = "lm:G00S01T09", "lm:G00S02T08", "hb"
HAEMO = re.compile(r"^(G01S01T(03|15|22|24)|G01S03T(14|15|16|20|4[3-9]|5[01])|G01S05T\\d+)$")     # what the CBC counter gives in one run
AS_CBC = ("tlc", "lm:G01S05", "platelet count", "absolute eosinophil count", "lm:G00S01T08", "lm:G00S01T10", "lm:G00S01T16")
LIPID_LINES = ("G02S02T09", "G02S02T12", "G02S02T13")                      # VLDL and the two ratios: only a lipid profile has them
LIPID_PARTS = ("cholesterol", "triglycerides", "lm:G02S02T08", "lm:G02S02T10")
OWN_ESR = ("esr", "lm:G01S01T12")
NOT_COSTED = {"albumin": "in Urine R/M", "lm:G03S02T03": "in Urine R/M", "urine pus sputum for c s": "sent out"}                       # his word, 29-Dec-2026
BORROWED = ("lm:G02S01T41", "lm:G02S01T76")                                # GGT, ionic calcium: the starting figure is another machine's
GLUCOSE = ("lm:G02S01T02", "blood sugar pp", "lm:G02S01T06")               # the EM200 runs every one of them as glucose
# the EM200's tests whose controls cost a fixed sum a month (his June 2026 model): rupees a test, rupees a month
EM_FIXED = {"lm:G01S03T18": (99.81, 20800), "lm:G08S03T02": (22.68, 1665), "r a factor quantitative": (62.18, 832)}
'''))
E.append(('''    tc = test_of(code, exact, pre)
    tb = test_of(booked, exact, pre) if booked and booked != code else None
''', '''    tc = test_of(code, exact, pre)
    tb = test_of(booked, exact, pre) if booked and booked != code else None
    if HAEMO.match(code) or tc in AS_CBC:                                  # S1721: whatever it was booked under
        return CBC
    if code in LIPID_LINES:
        return LIPID
    if tb in AS_CBC or tb == CBC:                                          # the ESR of a small set stays an ESR
        return tc if tc in OWN_ESR else CBC
    if booked and booked.startswith(("G00S05", "G00S06")):                 # a Screen, a package: every line under its own test
        return tc or (tb if tb in TL.PANELS else None)
'''))
E.append(('''    """{"vol": {test id: [lines w d c s, tests w d c s]}, "bills"''', '''    """{"vol": {test id: [lines w d c s, tests w d c s, charged w d c s]}, "bills"'''))
E.append(("        src, seen = {}, {}\n        for ref, code, booked in c.execute(\"SELECT r.refno, r.code, r.booked FROM lm_results r",
          "        src, seen = {}, {}\n        for ref, code, booked, value in c.execute(\"SELECT r.refno, r.code, r.booked, r.value FROM lm_results r"))
E.append(('''            k = src[ref]
            v = vol.setdefault(i, [0] * 8)
            v[k] += 1
            if (ref, i) not in seen:
                seen[(ref, i)] = 1
                v[4 + k] += 1
''', '''            seen.setdefault(ref, {}).setdefault(i, 0)
            seen[ref][i] += 1 if str(value or "").strip() else 0
        for ref, ts in seen.items():                                       # S1721: a bill at a time
            k = src[ref]
            if CBC in ts and HB in ts:                                     # an Hb typed beside a TLC: the same run of the counter
                ts[CBC] += ts.pop(HB)
            for i, n in ts.items():
                v = vol.setdefault(i, [0] * 12)
                v[k] += max(n, 1)
                v[4 + k] += 1
                v[8 + k] += 0 if i in LIPID_PARTS and LIPID in ts else 1
'''))
E.append(('''        v = vol.setdefault(i, [0] * 8)
        v[3] += sug
        v[7] += sug
''', '''        v = vol.setdefault(i, [0] * 12)
        v[3] += sug
        v[7] += sug
        v[11] += sug
'''))
E.append(('''    t = L["by"].get(i)
    return [t["cost"]["now"], t["cost"]["em"]] if t else [None, None]
''', '''    t = L["by"].get(i)
    if not t or i in NOT_COSTED:
        return [None, None]
    return [None if i in BORROWED and not t["cost"]["now_by"] else t["cost"]["now"], t["cost"]["em"]]
'''))
E.append(('''    for ym, i, s, nl, nb, cn, ce, at in c.execute("SELECT ym, test_id, src, n_lines, n_bills, cost_now, cost_em, frozen_at FROM lab_vol_month ORDER BY ym"):
''', '''    nc = "COALESCE(n_cost, n_bills)" if "n_cost" in [r[1] for r in c.execute("PRAGMA table_info(lab_vol_month)")] else "n_bills"
    for ym, i, s, nl, nb, cn, ce, at, ch in c.execute("SELECT ym, test_id, src, n_lines, n_bills, cost_now, cost_em, frozen_at, %s FROM lab_vol_month ORDER BY ym" % nc):
'''))
E.append(('''        v = f["vol"].setdefault(i, [0] * 8)
        v[k], v[4 + k] = nl, nb
''', '''        v = f["vol"].setdefault(i, [0] * 12)
        v[k], v[4 + k], v[8 + k] = nl, nb, ch
'''))
E.append(('''def freeze(ym, who, what, cr=None, L=None, today=None):
''', '''def tables(c):
    for s in SCHEMA:
        c.execute(s)
    if "n_cost" not in [r[1] for r in c.execute("PRAGMA table_info(lab_vol_month)")]:
        c.execute("ALTER TABLE lab_vol_month ADD COLUMN n_cost INTEGER")   # S1721: the tests that carry a reagent cost


def freeze(ym, who, what, cr=None, L=None, today=None):
'''))
E.append(('''        for s in SCHEMA:
            c.execute(s)
        L = L or M.master(c)
''', '''        tables(c)
        L = L or M.master(c)
'''))
E.append(('''        for s in SCHEMA:
            c.execute(s)
        have = set(''', '''        tables(c)
        have = set('''))
E.append(("                    rows.append((ym, i, s, v[k], v[4 + k], cn, ce, at))\n", "                    rows.append((ym, i, s, v[k], v[4 + k], cn, ce, at, v[8 + k]))\n"))
E.append(('rows.append((ym, ALL, s, 0, x["bills"][k], None, None, at))', 'rows.append((ym, ALL, s, 0, x["bills"][k], None, None, at, None))'))
E.append(('cost_now, cost_em, frozen_at) VALUES (?,?,?,?,?,?,?,?)", rows)', 'cost_now, cost_em, frozen_at, n_cost) VALUES (?,?,?,?,?,?,?,?,?)", rows)'))
E.append(('''        if tt:
            tests.append({"id": i, "name": tt["name"],
''', '''        if tt:
            cn, ce = costs_of(L, i)
            tests.append({"id": i, "name": tt["name"], "st": NOT_COSTED.get(i),
'''))
E.append(('"price": tt["rate"], "now": tt["cost"]["now"], "em": tt["cost"]["em"],\n                          "ask": [int(i in TL.COST_ASK and not tt["cost"]["now_by"]), int(i in TL.COST_ASK_EM200 and not tt["cost"]["em_by"])]})',
          '"price": tt["rate"], "now": cn, "em": ce,\n                          "ask": [int(cn is not None and i in TL.COST_ASK and not tt["cost"]["now_by"]), 0]})'))
E.append(('"group": OTHER, "price": None, "now": None, "em": None, "ask": [0, 0]})', '"group": OTHER, "price": None, "now": None, "em": None, "ask": [0, 0], "st": None})'))
E.append(('''    out["tests"] = sorted(tests, key=lambda x: (GROUPS.index(x["group"]), x["name"].lower()))
    return out
''', '''    out["tests"] = sorted(tests, key=lambda x: (GROUPS.index(x["group"]), x["name"].lower()))
    out["glucose"] = list(GLUCOSE)
    w = whole(out)
    for t in tests:                                                        # S1721: the EM200's fixed controls shared by the lab's own volume
        if t["id"] in EM_FIXED and not L["by"][t["id"]]["cost"]["em_by"]:
            each, month = EM_FIXED[t["id"]]
            t["em"] = round(each + month / max(done(out, t, w) / float(len(w)), 1.0), 2)
            for m in out["cost"]:
                if t["id"] in out["cost"][m]:
                    out["cost"][m][t["id"]] = [out["cost"][m][t["id"]][0], t["em"]]
    return out
'''))
E.append(('''    return sum(((S["vol"][m].get(t["id"]) or [0] * 8)[k] if k is not None else sum((S["vol"][m].get(t["id"]) or [0] * 8)[:4])) for m in ms)
''', '''    return sum(((S["vol"][m].get(t["id"]) or [0] * 12)[k] if k is not None else sum((S["vol"][m].get(t["id"]) or [0] * 12)[:4])) for m in ms)
'''))
E.append(('''    return sum(sum((S["vol"][m].get(t["id"]) or [0] * 8)[4:]) for m in ms)
''', '''    return sum(sum((S["vol"][m].get(t["id"]) or [0] * 12)[4:8]) for m in ms)
'''))
E.append(('''    """(rupees on the tests done in these months, any month without a cost)"""
    s, gap = 0.0, False
    for m in ms:
        n = sum((S["vol"][m].get(t["id"]) or [0] * 8)[4:])
''', '''    """(rupees on the tests charged in these months, any month without a cost)"""
    s, gap = 0.0, False
    if t.get("st"):
        return s, gap
    for m in ms:
        n = sum((S["vol"][m].get(t["id"]) or [0] * 12)[8:])
'''))
E.append(('''        real = int(round(done(S, t, w) / float(len(w))))
        out.append({"name": t["name"],''', '''        real = int(round(sum(done(S, by[i], w) for i in (GLUCOSE if k == GLUCOSE[0] else (k,)) if i in by) / float(len(w))))
        out.append({"name": "Glucose (every blood sugar)" if k == GLUCOSE[0] else t["name"],'''))
E.append(('"Tests done", "Price each", "Reagent each, now", "Reagent each, EM200", "Reagents, now", "Reagents, EM200",\n              "EM200 minus now"])',
          '"Tests done", "Price each", "Reagent each, semi-automatic", "Reagent each, EM200 (proposed)", "Reagents, semi-automatic",\n              "Reagents, EM200 (proposed)", "EM200 minus semi-automatic"])'))
E.append(('"Reagents, now", "Reagents, EM200"])\n    for t in S["tests"]:\n        vs = [lines(S, t, [x])', '"Reagents, semi-automatic", "Reagents, EM200 (proposed)"])\n    for t in S["tests"]:\n        vs = [lines(S, t, [x])'))
E.append(('    ws = wb.create_sheet("EM200 check")\n', '    ws = wb.create_sheet("EM200 proposal")\n'))
E.append(('"EM200 a month at real volume", "Now a month"])', '"EM200 a month at real volume", "Semi-automatic a month"])'))
# the page's script
E.append(("var VIEWS={month:'This month',year:'The year',one:'One test',source:'By source',em200:'EM200 check'};", "var VIEWS={month:'This month',year:'The year',one:'One test',source:'By source',em200:'EM200 proposal'};"))
E.append(("[t.id]||[0,0,0,0,0,0,0,0]}", "[t.id]||[0,0,0,0,0,0,0,0,0,0,0,0]}"))
E.append(("function R(t,xs,md){var s=0,gap=false;xs.forEach(function(m){var b=B(t,[m]);if(!b)return;",
          "function K(t,m){var r=row(m,t);return r[8]+r[9]+r[10]+r[11]}\n"
          "function R(t,xs,md){var s=0,gap=false;if(t.st)return [0,false];xs.forEach(function(m){var b=K(t,m);if(!b)return;"))
E.append(("function whole(){", "function each(t,v,ask){return t.st?\"<span class='mu'>\"+E(t.st)+'</span>':v==null?\"<span class='ask'>—</span>\":inr(v)+(ask?\" <span class='ask'>to confirm</span>\":'')}\n"
          "function spent(t,r){return t.st?\"<span class='mu'>\"+E(t.st)+'</span>':r[1]&&!r[0]?\"<span class='ask'>no cost yet</span>\":inr(r[0])}\nfunction whole(){"))
E.append(("""  "<div class='bx'><small>Biochemistry parameters</small><b>"+n(bio)+"</b><small>what the EM200 would run</small></div>"+
  "<div class='bx'><small>Reagents, now</small><b class='now'>"+inr(cn)+"</b><small>semi-automatic, per test done</small></div>"+
  "<div class='bx'><small>Reagents, with the EM200</small><b class='em'>"+inr(ce)+"</b><small>"+(ce<=cn?'saves '+inr(cn-ce):'costs '+inr(ce-cn)+' more')+"</small></div>"+
""".replace("\n  ", "\n ").replace("  \"<div class='bx'><small>Bio", " \"<div class='bx'><small>Bio", 1),
          """ "<div class='bx'><small>Tests done</small><b>"+n(sum(ts.map(function(t){return B(t,xs)})))+"</b><small>one CBC is one test</small></div>"+
 "<div class='bx'><small>Biochemistry parameters</small><b>"+n(bio)+"</b><small>sugar slips included</small></div>"+
 "<div class='bx'><small>Reagents</small><b class='now'>"+inr(cn)+"</b><small>today's machines, semi-automatic</small></div>"+
 (MODE==='em'?"<div class='bx'><small>If the EM200 were bought</small><b class='em'>"+inr(ce)+"</b><small>"+(ce<=cn?'would save '+inr(cn-ce):'would cost '+inr(ce-cn)+' more')+"</small></div>":'')+
"""))
E.append(('var hdr="<thead><tr><th>Test</th><th>Parameters done</th><th>Tests done</th><th>Share</th><th>Price each</th><th>Reagent each, now</th><th>with EM200</th><th>Reagents this period, "+(MODE===\'now\'?\'now\':\'EM200\')+"</th><th>Difference</th></tr></thead>";',
          'var P2=MODE===\'em\',hdr="<thead><tr><th>Test</th><th>Parameters done</th><th>Tests done</th><th>Share</th><th>Price each</th><th>Reagent each</th>"+(P2?"<th>EM200 each (proposed)</th>":\'\')+"<th>Reagents this period"+(P2?", EM200":\'\')+"</th>"+(P2?"<th>EM200 minus today</th>":\'\')+"</tr></thead>";'))
E.append(("\"'><td colspan='9'>\"", "\"'><td colspan='\"+(P2?9:7)+\"'>\""))
E.append(("""+inr(t.price)+"</td><td>"+(t.now==null?"<span class='ask'>—</span>":inr(t.now)+(t.ask[0]?" <span class='ask'>to confirm</span>":''))+"</td><td>"+(t.em==null?"<span class='ask'>—</span>":inr(t.em)+(t.ask[1]?" <span class='ask'>to confirm</span>":''))+"</td><td>"+(r[1]&&!r[0]?"<span class='ask'>no cost yet</span>":inr(r[0]))+"</td><td class='"+(d==null?'mu':d<0?'pf':d>0?'ls':'mu')+"'>"+(d==null?'—':(d<0?'−':d>0?'+':'')+inr(Math.abs(d)))+"</td></tr>\"""",
          """+inr(t.price)+"</td><td>"+each(t,t.now,t.ask[0])+"</td>"+(P2?"<td>"+each(t,t.em,0)+"</td>":'')+"<td>"+spent(t,r)+"</td>"+(P2?"<td class='"+(d==null?'mu':d<0?'pf':d>0?'ls':'mu')+"'>"+(d==null?'—':(d<0?'−':d>0?'+':'')+inr(Math.abs(d)))+"</td>":'')+"</tr>\""""))
E.append(('<th>a month</th><th>Reagents, "+(MODE===\'now\'?\'now\':\'EM200\')+"</th>', '<th>a month</th><th>Reagents"+(MODE===\'now\'?\'\':\', EM200 (proposed)\')+"</th>'))
E.append(("""</td><td>"+(r[1]&&!r[0]?"<span class='ask'>—</span>":inr(r[0]))+'</td></tr>'})});
 return "<p class='note'>Every month""", """</td><td>"+spent(t,r)+'</td></tr>'})});
 return "<p class='note'>Every month"""))
E.append(("""' · price '+inr(t.price)+' · reagent now '+(t.now==null?'not typed':inr(t.now))+' · with EM200 '+(t.em==null?'not typed':inr(t.em))+"</p>"+""",
          """' · price '+inr(t.price)+' · reagent '+(t.st?E(t.st):t.now==null?'not typed':inr(t.now))+(t.em==null?'':' · on the proposed EM200 '+inr(t.em))+"</p>"+"""))
E.append(("""reagents since April: now <b class='now'>"+(a[1]&&!a[0]?'—':inr(a[0]))+"</b>, with the EM200 <b class='em'>"+(b[1]&&!b[0]?'—':inr(b[0]))+'</b>'+""",
          """reagents since April <b class='now'>"+(t.st||a[1]&&!a[0]?'—':inr(a[0]))+"</b>, on the proposed EM200 <b class='em'>"+(t.st||b[1]&&!b[0]?'—':inr(b[0]))+'</b>'+"""))
E.append(("A parameter is one result line in Labmate: a CBC counts its 20, a KFT its 5. A test done is one bill carrying it — what a reagent is used for.",
          "A parameter is one line with a result in it: headings, comments, interpretations and lines left empty are not counted. A test done is one bill carrying it — what a reagent is used for. TLC, DLC and platelets count as a CBC."))
E.append(("var a=S.erba[k][1],real=Math.round(B(t,w)/w.length);", "var g=k===S.glucose[0],a=S.erba[k][1],real=Math.round((g?sum(S.glucose.map(function(i){return by[i]?B(by[i],w):0})):B(t,w))/w.length);"))
E.append(("""  rows+="<tr class='t'><td>"+E(t.name)+"</td><td class='mu'>"+n(a)+""", """  rows+="<tr class='t'><td>"+(g?'Glucose (every blood sugar)':E(t.name))+"</td><td class='mu'>"+n(a)+"""))
E.append(("The per-test reagent cost holds; the calibrator, control and wash costs per test rise when fewer tests share them.</p>",
          "The EM200 is a proposed machine; the lab does not have it. HbA1c, CRP and RA factor are priced at the lab's own volume, because fewer tests share the same monthly controls. Glucose counts every blood sugar, the sugar slips too.</p>"))
E.append(("<div class='bx'><small>Same tests now</small>", "<div class='bx'><small>Same tests, semi-automatic</small>"))
E.append(("<th>EM200 reagents / month at real volume</th><th>Now / month</th>", "<th>EM200 reagents / month at real volume</th><th>Semi-automatic / month</th>"))
# the page's frame
E.append(('                                                                         ("em200", "EM200 check")))\n', '                                                                         ("em200", "EM200 proposal")))\n'))
E.append(("<button data-m='now' class='on'>Now, semi-automatic</button><button data-m='em'>With the EM200</button>", "<button data-m='now' class='on'>Semi-automatic (in use)</button><button data-m='em'>EM200 (proposed)</button>"))
E.append(("Tests and packages → Costs</a> (your June 2026 sheet; EM200 from the ERBA CPRT sheet). ", "Tests and packages → Costs</a> (your October 2022 rate list for the semi-automatic machine, your June 2026 sheet for the rest). "))
E.append(('"its reagents now and with the EM200.</div>")', '"and its reagents.</div>")'))
E.append(('sum(sum(x[4:]) for x in v_.values()),', 'sum(sum(x[4:8]) for x in v_.values()),'))
build("lab_volumes.py", E)
