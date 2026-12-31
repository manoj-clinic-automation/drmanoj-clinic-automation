#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1775.py <folder with the live files> <to> -- anchored edits, each anchor once; anything else stops it. lab_dthauto.py is new and is not made here."""
import hashlib
import os
import sys

SRC, TO = sys.argv[1:3]
PINS = {"lab_dthpay.py": "df8428c9", "lab_dthpdf.py": "2bd092af", "lab_dthread.py": "95cbf535", "lab_dthsum.py": "de373db7"}


def patch(name, edits):
    b = open(os.path.join(SRC, name), "rb").read()
    assert hashlib.md5(b).hexdigest()[:8] == PINS[name], "%s is not at its pin" % name
    t = b.decode("utf-8")
    for a, z in edits:
        assert t.count(a) == 1, (name, t.count(a), a[:90])
        t = t.replace(a, z)
    open(os.path.join(TO, name), "wb").write(t.encode("utf-8"))


patch("lab_dthread.py", [
    ('KIT = "S1769_NK_DTH_PAPER"\n', 'KIT = "S1775_NK_DTH_AUTO"\nLATER = UNDONE = None                                                      # S1775: lab_dthauto, the system confirms what agrees\n'),
    ("NOTHING IS PAID BEFORE THE TAP. The tap", "WHAT AGREES IS CONFIRMED BY THE SYSTEM (S1775, lab_dthauto); a statement he took back waits for the tap. The tap"),
    ('''            pass
    finally:
        if con:
            con.close()


def start(c, i):
''', '''            pass
    finally:
        if con:
            con.close()
    if LATER:
        LATER()


def start(c, i):
'''),
    ('''        P.log(c, u, "confirm taken back", "", d["stmt"])
        return {"ok": True}
''', '''        P.log(c, u, "confirm taken back", "", d["stmt"])
        if UNDONE:
            UNDONE(c, u, i)
        return {"ok": True}
'''),
    ('''        r = act(c, u, j)
        c.commit()
        return jsonify(r)
''', '''        r = act(c, u, j)
        c.commit()
        if LATER and j.get("a") in ("pick", "amt", "total"):               # put right: perhaps it adds up now
            LATER()
        return jsonify(r)
'''),
    ('''        for r in match(d["rows"], xs, d["scheme"], d["month"], d["picks"]):
            all_.append((d, r))
''', '''        if d["stmt"]:                                                      # S1775: confirmed: each of its lines was paid by DTH, and is not looked for on paper
            got += [(fold(r["name"]), r["doa"], "") for r in d["rows"] if r["amt"]]
            continue
        for r in match(d["rows"], xs, d["scheme"], d["month"], d["picks"]):
            all_.append((d, r))
'''),
    ('''            head, T("पक्का हो गया: %d केस, ₹ %s", "Confirmed: %d cases, ₹ %s") % (len(ls),''', '''            head, (T("System ने पक्का किया: %d लाइनें, ₹ %s", "Confirmed by the system: %d lines, ₹ %s") if ls and any(r["who"] == "system" for r in ls) else T("पक्का हो गया: %d केस, ₹ %s", "Confirmed: %d cases, ₹ %s")) % (len(ls),'''),
    ("    held = set(k for _, _, k in got)\n", """    held = set(k for _, _, k in got if k)
    if J.has(c, "dthpay_ask"):                                             # S1775: on a confirmed statement, its line waits for an answer
        held |= set(k for (q,) in c.execute("SELECT key FROM dthpay_ask WHERE gone_at IS NULL AND ans IS NULL AND COALESCE(key,'')<>''") for k in q.split("+"))
"""),
])
patch("lab_dthpdf.py", [
    ('''        c.commit()
        return jsonify(ok=True)
    finally:
        c.close()


def get_file(c, u):
''', '''        c.commit()
        if X.LATER and j.get("a") == "set":                                # S1775: its kind and month are known now
            X.LATER()
        return jsonify(ok=True)
    finally:
        c.close()


def get_file(c, u):
'''),
    ('T("ये फ़ाइलें यहीं clinic के server पर हैं। पक्का करने से पहले कोई केस paid नहीं होता।", "The files are kept on the clinic\'s own server. No case is marked paid before you confirm.")',
     'T("ये फ़ाइलें यहीं clinic के server पर हैं।", "The files are kept on the clinic\'s own server.")'),
    ('"The kind and the month come from each file\'s name; the payment is taken as the month after. Nothing to type."', '"The kind and the month come from each file\'s name. The system confirms what agrees, and asks only the rest."'),
    ('"किस्म और महीना फ़ाइल के नाम से अपने आप आ जाता है। पैसा अगले महीने आया माना जाता है।"', '"किस्म और महीना फ़ाइल के नाम से अपने आप आ जाता है। जो मिल जाए वो system पक्का करता है, बाकी पूछता है।"'),
])
patch("lab_dthpay.py", [
    ('KIT = "S1773_NK_DTH_ONEVIEW"\n', 'KIT = "S1775_NK_DTH_AUTO"\nWAITS = "waits for an answer"                                              # S1775: a statement\'s line that is asked on the page (lab_dthauto)\n'),
    ('''    xs = [(r, differ(r)) for r in lines(c, " AND state='paid'")]\n''', '''    xs = [(r, differ(r)) for r in lines(c, " AND state='paid'") if r["note"] != WAITS and (r["key"] or not r["decided"])]\n'''),
    ('''            "<span class=bad>%s</span>" % T("हमारे पास नहीं", "Not with us") if not r["key"] else ""''', '''            "<span class=bad>%s</span>" % (T("जवाब बाकी", "Waits for an answer") if r["note"] == WAITS else T("हमारे पास नहीं", "Not with us")) if not r["key"] else ""'''),
])
patch("lab_dthsum.py", [
    ('KIT = "S1773_NK_DTH_ONEVIEW"\n', 'KIT = "S1775_NK_DTH_AUTO"\n'),
    ('import lab_dthlook as K                                                    # noqa: E402\n', 'import lab_dthauto as A                                                    # noqa: E402\nimport lab_dthlook as K                                                    # noqa: E402\n'),
    ('''    M, S, said = matched(c)[0], seen(c), P.said(c)
''', '''    M, S, said, W = matched(c)[0], seen(c), P.said(c), A.waiting(c)
'''),
    ('''        elif k in S and k not in said:''', '''        elif k in W:                                                       # S1775: on a confirmed statement, its line asked
            out[k] = {"t": "q", "month": ""}
        elif k in S and k not in said:'''),
    ('''    """Where such a case stands, with the way to the paper."""
''', '''    """Where such a case stands, with the way to the paper."""
    if h["t"] == "q":
        return "<span class=bad>%s</span> <a href='%s#asks'>%s</a>" % (T("Statement में है, जवाब बाकी", "On a statement, waits for an answer"), P.BASE, T("जवाब दें", "Answer it"))
'''),
    ('''    wait, true = [x for x in L if x["key"] in H], [x for x in L if x["key"] not in H]
''', '''    wait, true, ask_ = [x for x in L if H.get(x["key"], {}).get("t") in ("s", "o")], [x for x in L if x["key"] not in H], [x for x in L if H.get(x["key"], {}).get("t") == "q"]
'''),
    ('''    h += row(T("DTH दे चुका, आपके पक्का करने का इंतज़ार", "Paid by DTH's statements, waiting for your confirm") if can else T("", "Paid by DTH's statements, not confirmed yet"), wait, 1) + row(''', '''    h += (row(T("DTH दे चुका, आपके पक्का करने का इंतज़ार", "Paid by DTH's statements, waiting for your confirm") if can else T("", "Paid by DTH's statements, not confirmed yet"), wait, 1) if wait else "") + (
        row(T("DTH के statement में, नीचे जवाब बाकी", "On DTH's statements, waiting for an answer below"), ask_, 1) if ask_ else "") + row('''),
    ('''    return h + "</section>" + (SCRIPT if can else "")
''', '''    return h + "</section>" + asked(c, u, T) + (SCRIPT if can else "")
'''),
    ('''def top(old):
''', '''def asked(c, u, T):
    try:
        return A.section(c, u, T)
    except Exception as ex:                                                # noqa: BLE001 -- never the reason the rest is not shown
        print("lab_dthsum: the lines to answer are left out: %s" % type(ex).__name__, file=sys.stderr)
        return "<section id=asks class=bad>%s</section>" % T("जवाब वाली लाइनें अभी नहीं दिख रहीं।", "The lines to answer cannot be shown now.")


def top(old):
'''),
    ('''    P.TOP, P.HELD, P.HELDW = top(P.TOP), held, word
''', '''    P.TOP, P.HELD, P.HELDW = top(P.TOP), held, word
    A.attach(bp)
'''),
])
print("made")
