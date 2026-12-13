#!/usr/bin/env python3
# mutate_s1254.py <layout dir> <m1..m9> -- one broken copy for the control; each must turn the walk red on a case of its own.
import sys

LAY, M = sys.argv[1], sys.argv[2]
EDITS = {
    "m1": ("amir_day.py", "for r in first + rest)", "for r in rest + first)"),
    "m2": ("amir_day.py", '_S1254_HIDE = ("packs", "s740")', '_S1254_HIDE = ("packs",)'),
    "m3": ("amir_day.py", "    return _S1254_SI.sub(rep, h)\n", "    return h\n"),
    "m4": ("expiry_watch.py", "        if all(int(x[\"id\"]) in tapped for x in c):\n", "        if False:\n"),
    "m5": ("amir_day.py", "        asis = str(request.form.get(\"asis\") or \"\") == \"1\"\n", "        asis = False\n"),
    "m6": ("amir_day.py", "    return _s1254_gayab_card(S) + h\n", "    return h\n"),
    "m7": ("amir_day.py", "            S.scans = [b for b in (S.scans or []) if int(b.get(\"id\") or 0) not in waiting]\n", "            pass\n"),
    "m8": ("amir_day.py", "    extra = _s1254_kaagaz(S) if step == 7 else \"\"\n", "    extra = _s1254_kaagaz(S) if step == 99 else \"\"\n"),
    "m9": ("stock_amir.html", '||hh==="rest"', ""),
}
f, a, b = EDITS[M]
p = "%s/%s" % (LAY, f)
t = open(p, encoding="utf-8").read()
if t.count(a) != 1:
    sys.exit("!! mutant %s: anchor found %d times" % (M, t.count(a)))
open(p, "w", encoding="utf-8").write(t.replace(a, b))
print("MUTANT", M, f)
