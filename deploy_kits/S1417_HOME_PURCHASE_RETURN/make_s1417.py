"""make_s1417.py <old dir> <new dir> -- reception_home.py of S1417 from the live one; every piece there exactly once."""
import sys
O, N = sys.argv[1:3]
s = open(O + "/reception_home.py", encoding="utf-8").read()
for a, b in [
 ('VERSION = "S1411"', 'VERSION = "S1417"'),
 ("l=Number(d.late||0);\n", "l=Number(d.late||0),pr=Number(d.credit||0);   /* S1417: Sanjeevni's purchase returns whose paper is not scanned (S1413) */\n"),
 ("['late',l,'rd']].forEach(", "['late',l,'rd'],['return',pr,'am']].forEach("),
]:
    if s.count(a) != 1: raise SystemExit("%d times: %s" % (s.count(a), a[:100]))
    s = s.replace(a, b)
i = s.index(" if(l)step('3 · Order late"); j = s.index("\n", i) + 1
if s.count(" if(l)step('3 · Order late") != 1: raise SystemExit("the late step")
s = s[:j] + " if(pr)step('4 · Purchase return',pr+' return','am','dealer ka return wala kaagaz scan kijiye',[[['Purchase return scan karein',sh(d.url_credit,P+'credit'),'']]]);\n" + s[j:]
open(N + "/reception_home.py", "w", encoding="utf-8").write(s)
