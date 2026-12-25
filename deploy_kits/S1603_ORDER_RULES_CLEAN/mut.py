"""mut.py SRC MUTANTS.json NAME OUT -- writes SRC with the named mutant's replacements (each anchor found exactly once)."""
import json, sys
s = open(sys.argv[1], encoding="utf-8").read()
for a, b in json.load(open(sys.argv[2]))[sys.argv[3]]:
    assert s.count(a) == 1, sys.argv[3]
    s = s.replace(a, b)
open(sys.argv[4], "w", encoding="utf-8").write(s)
