#!/usr/bin/env python3
"""mutate_s1525.py <new code dir> <old code dir> <copy of finance.db> [first last] -- each mutant of the kit's files must turn the walk red."""
import os, shutil, subprocess, sys, tempfile
NEW, OLD, DB = [os.path.abspath(x) for x in sys.argv[1:4]]
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1525.py")
P = "purchase_app.py"
M = [("m1 the closed doors never hold", P, "    if ep not in _S1525_CLOSED:\n        return None", "    if True:\n        return None"),
     ("m2 no DRAFT on the previews", P, "        elif ep in _S1525_DRAFT and", "        elif False and ep in _S1525_DRAFT and"),
     ("m3 the lock does not look back", P, '                s1525_lookback(con, _who(u) if u else "sms")', "                pass"),
     ("m4 Needs you not told", "sanjeevni_approvals.py", "        lines.extend(purchase_app.s1525_needs_you_lines(con))", "        pass"),
     ("m5 an SMS inside the month taken", P, '            if str(y["sms_date"]) <= _s1525_month_end(month):\n                continue',
      '            if False:\n                continue'),
     ("m6 any account's SMS taken", P, "WHERE kind='neft_debit' AND acct_tail=? ", "WHERE kind='neft_debit' AND ?<>'' "),
     ("m7 the steps not on the page", P, "            if u and not e:\n                bar =", "            if False:\n                bar ="),
     ("m8 the letter's boxes open before the lock", P, '    for k in ("lt_date", "lt_cheque", "lt_sign"):', "    for k in ():"),
     ("m9 no Lock button", P, "    elif gate[0] and doctor:", "    elif False:"),
     ("m10 the look-back not audited", P, "    if hits:\n        _audit(", "    if False:\n        _audit("),
     ("m11 the draft pack prints by itself", P, '                t = t.replace("setTimeout(function(){window.print();},400);", "", 1)', "                pass"),
     ("m12 the cheque register open before the lock", P, '_S1525_CLOSED = ("api_pay_letter", "api_cheque_s270", "page_pay_advice_xlsx")',
      '_S1525_CLOSED = ("api_pay_letter", "page_pay_advice_xlsx")')]
a, b = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (1, len(M))
live = 0
for name, f, old, new in M[a - 1:b]:
    t = tempfile.mkdtemp(prefix="s1525m_"); d = os.path.join(t, "code"); shutil.copytree(NEW, d, symlinks=True)
    p = os.path.join(d, f); s = open(p, encoding="utf-8").read()
    if s.count(old) != 1:
        print("MUTANT-ANCHOR-MISSING", name, s.count(old)); live += 1; shutil.rmtree(t); continue
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", WALK, d, OLD, DB], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    w = [l for l in r.stdout.splitlines() if l.startswith("WALK ")]
    killed = bool(w) and w[-1].split()[1].split("/")[0] != w[-1].split()[1].split("/")[1]
    reds = [l.split()[1] for l in r.stdout.splitlines() if l.startswith("RED")]
    print("%s %s  %s" % ("killed" if killed else "LIVED ", name, " ".join(reds[:8])))
    live += 0 if killed else 1
    shutil.rmtree(t)
print("MUTANTS %d/%d killed" % (len(M[a - 1:b]) - live, len(M[a - 1:b])))
