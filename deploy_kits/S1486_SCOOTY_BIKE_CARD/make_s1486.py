"""make_s1486.py <dir with rm.py, reception_home.py, shavez_home.py> <kit dir> <out dir> -- the kit's three files from the live bytes; every anchor counted."""
import hashlib, os, sys
src, kit, out = sys.argv[1:4]
rd = lambda n, d=src: open(os.path.join(d, n), encoding="utf-8").read()


def one(s, a, b):
    if s.count(a) != 1:
        raise SystemExit("ANCHOR x%d: %s" % (s.count(a), a[:70]))
    return s.replace(a, b)


def cut(s, a, b, new):
    """from a (kept out) up to b (kept)"""
    if s.count(a) != 1 or s.count(b) != 1 or s.index(a) > s.index(b):
        raise SystemExit("CUT anchors: %s .. %s" % (a[:50], b[:50]))
    return s[:s.index(a)] + new + s[s.index(b):]


# ---- rm.py (the Scan App's)
s = rd("rm.py")
s = cut(s, 'STAFF_TPL = """<!doctype html><html lang={{w.lang}}>', "def _may_vslip(r):", "# S1486 (19-Dec-2026): the screen's page and template moved to the S1486 block below (S1124's and S1153's versions replaced).\n\n\n")
s = cut(s, 'S1153_ANCHOR = \'<div class=box><b>{{w.petrol}}</b>\\n\'\n', 'STAFF_WORDS["en"].update(kab="When filled?"', "")
s = cut(s, "S1153_PLACED = STAFF_TPL.count(S1153_ANCHOR) == 1", "# + the per-unit line of his table (S1151)", "")
s = cut(s, "_page_staff_s1124 = page_staff\n", "# ==================================================================================================== S1153 end", "\n")
s = one(s, "# ==================================================================================================== S1153 end\n",
        "# ==================================================================================================== S1153 end\n\n\n" + rd("block_s1486.py", kit).rstrip("\n")
        + "\n# ==================================================================================================== S1486 end\n")
s = one(s, '<a class=btn href="%s">Bike reading aur petrol likhein ›</a>', '<a class=btn href="%s">Scooty aur Bike ›</a>')
s = one(s, 'out.append(("s1124_log", "Bike reading aur petrol", url_for("s1124_log")))', 'out.append(("s1124_log", "Scooty aur Bike", url_for("s1124_log")))')
# ---- the two homes (the parent's)
R = rd("reception_home.py")
R = cut(R, "/* the answers 'kal kuch nahi hua' are given on the morning card itself */\n", "/* S1421: what her bands and the order card already say",
        "/* S1486: the petrol lines open their own card and answer there; the whole morning card stands at the end once nothing waits */\n"
        "function card(){if(!S.s.length||left(S.s))return;var a=line('Subah ka card','→','bl','/finance/subah');a.id='sk';$('b1').appendChild(a);}\n"
        "var VN={scooty:'Scooty',bike:'Bike'};\n"
        "function veh(s){var w=String(s.words||''),r=/^Rs [\\d,]+/.exec(w),t=/\\d\\d:\\d\\d/.exec(w);return {t:VN[s.key]+(r?(' — petrol '+r[0]):' — petrol nahi bhara')+(s.carried?' ('+dm(s.day)+')':''),s:'✓'+(t?' '+t[0]:'')};}\n")
R = one(R, "R.push({o:ok?2:(lt?0:1),late:lt,nahi:/^(scooty|bike|genset|repair)$/.test(s.key),n:line(", "var v=VN[s.key]?veh(s):null;R.push({o:ok?2:(lt?0:1),late:lt,n:line(v&&ok?v.t:")
R = one(R, "(s.key==='docterz'&&!ok?' — reception PC par Docterz se nikaliye':''),ok?'✓':", "(s.key==='docterz'&&!ok?' — reception PC par Docterz se nikaliye':''),ok?(v?v.s:'✓'):")
R = one(R, "ok?'gr':(lt?'rd':'am'),dr(s.key))});}", "ok?'gr':(lt?'rd':'am'),v?(dr(s.key)+(/\\?/.test(dr(s.key))?'&':'?')+'v='+(s.carried?'':s.key)):dr(s.key))});}")
H = rd("shavez_home.py")
H = one(H, "/* S1367: Subah ki entries = the morning card itself (/finance/subah), the same lines, late in red */\n",
        "/* S1367: Subah ki entries = the morning card itself (/finance/subah), the same lines, late in red */\n"
        "/* S1486: the petrol lines say what was answered and when; they open the same card as reception's */\n"
        "var VN={scooty:'स्कूटी',bike:'बाइक'};\n"
        "function veh(s){var w=String(s.words||''),r=/^Rs [\\d,]+/.exec(w),t=/\\d\\d:\\d\\d/.exec(w);return {t:VN[s.key]+(r?(' — पेट्रोल '+r[0]):' — पेट्रोल नहीं भरा'),s:'✓'+(t?' '+t[0]:'')};}\n")
H = one(H, " function add(s,ok,t){if(ok)n++;R.push({o:ok?2:(s.late||s.carried?0:1),n:line(t||", " function add(s,ok,t){if(ok)n++;var v=VN[s.key]?veh(s):null,u=sh(D[s.key],'/finance/subah');if(v)u+=(/\\?/.test(u)?'&':'?')+'v='+(s.carried?'':s.key);R.push({o:ok?2:(s.late||s.carried?0:1),n:line((v&&ok&&v.t)||t||")
H = one(H, "ok?'✓':(s.late||s.carried?'late':'baaki'),ok?'gr':(s.late||s.carried?'rd':'am'),sh(D[s.key],'/finance/subah'))});}", "ok?(v?v.s:'✓'):(s.late||s.carried?'late':'baaki'),ok?'gr':(s.late||s.carried?'rd':'am'),u)});}")
os.makedirs(out, exist_ok=True)
for n, t in (("rm.py", s), ("reception_home.py", R), ("shavez_home.py", H)):
    b = t.encode("utf-8")
    open(os.path.join(out, n), "wb").write(b)
    print("MADE", n, hashlib.md5(b).hexdigest())
