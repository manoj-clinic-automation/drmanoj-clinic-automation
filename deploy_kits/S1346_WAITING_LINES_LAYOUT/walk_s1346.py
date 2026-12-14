"""walk_s1346.py -- S1346_WAITING_LINES_LAYOUT (the parent, S706, 15-Dec-2026). Reads one owner_console.html and says whether it is S1346's:
the line with action buttons gets 'hasacts'; its text takes the full row; the link and buttons wrap under it. Usage: walk_s1346.py <dir>.
The control (today's file cf47117a) must fail W1-W3 and pass W4-W6 (3/6)."""
import hashlib, os, sys
d = sys.argv[1]
s = open(os.path.join(d, "owner_console.html"), encoding="utf-8").read()
A_OLD = "var d=el('div','line '+(l.dot||'n')+(l.sub?' sub':''));"
A_NEW = "var d=el('div','line '+(l.dot||'n')+(l.sub?' sub':'')+(l.acts&&l.act?' hasacts':''));   // S1346: a line with buttons: text on its own row, buttons under it"
C_OLD = ".line>button.act:disabled{opacity:.55;cursor:default}"
C_ADD = ("\n.line.hasacts>.m{flex:1 1 100%}   /* S1346: the text keeps the full width; the link and the buttons wrap onto the row under it */"
         "\n.line.hasacts>a,.line.hasacts>button.act{min-height:38px;padding:0 11px}")
res = []
def t(k, ok, why): res.append((k, bool(ok), why))
t("W1", s.count(A_NEW) == 1, "line() adds hasacts to a line that has buttons, once")
t("W2", s.count(C_OLD + C_ADD) == 1, "the two CSS rules sit right after the act-button rule, once")
t("W3", s.count("hasacts") == 4, "hasacts named exactly four times (1 js + 3 css)")
back = s.replace(A_NEW, A_OLD, 1).replace(C_OLD + C_ADD, C_OLD, 1)
t("W4", hashlib.md5(back.encode("utf-8")).hexdigest() == "cf47117a690c5f3c2c83f37ed11b6c72", "taking the two pieces out gives today's file (cf47117a) byte for byte")
t("W5", s.count("function act(row,k,a)") == 1 and s.count("bt.addEventListener('click',function(){ act(d,k,l.act); })") == 1, "the buttons still call act() as before")
t("W6", "confirm(" not in s and "prompt(" not in s, "no confirm()/prompt() (his browser cannot answer them)")
for k, ok, why in res:
    print(("PASS " if ok else "FAIL ") + k + " " + why)
print("RESULT S1346 %d/%d" % (sum(1 for r in res if r[1]), len(res)))
