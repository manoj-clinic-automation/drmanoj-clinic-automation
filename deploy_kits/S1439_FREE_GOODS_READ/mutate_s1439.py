#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mutate_s1439.py <finance layout> <finance.db> <assets.db> <spine.db> <assetapp dir> <scratch> [k/n] -- each fault must turn the walk red. At the desk only."""
import os, re, shutil, subprocess, sys
L, DB, AS, SP, AP, SC = [os.path.abspath(x) for x in sys.argv[1:7]]
K, N = [int(x) for x in sys.argv[7].split("/")] if len(sys.argv) > 7 else (0, 1)
HERE = os.path.dirname(os.path.abspath(__file__)); R, F, B, P = "claude_reader.py", "claude_free_pass.py", "bill_lines.py", "provisional_s781.py"
M = [(R, 'PHARMACY_PROMPT = PHARMACY_PROMPT + S1439_RULE', 'pass'), (R, 'if not needs_look(data):\n            return data\n        db_path', 'if True:\n            return data\n        db_path'),
     (R, 'or data.get("free_look") or data.get("doc_kind") not in S1439_BILLS', ''), (R, 'it[doubt] = b ', 'it[f] = b '), (R, 'elif agree_look and not agree_first:', 'elif False:'),
     (R, 'elif agree_first and not agree_look:', 'elif False:'), (R, '_s1439_key(look["lines"][k]["name"])[:5] == key[:5] or len(items) == 1)', 'True)'),
     (R, 'con.execute("UPDATE claude_reading SET data=? WHERE bill_id=? AND ok=1", (json.dumps(new', 'con.execute("SELECT ?, ?", (json.dumps(new'), (R, 'calls_today(con) >= cap(con) - reserve', 'False'),
     (F, "AND b.kind='Pharmacy' AND COALESCE", "AND COALESCE"), (F, "AND substr(COALESCE(b.submitted_at,b.created_at),1,10)>=?", "AND ?<>''"), (F, "AND COALESCE(b.status,'')<>'rejected' ", ""),
     (B, 'if agree and bad and am is not None', 'if False and am is not None'), (B, 'and (am is None or mm is None or abs(am - mm) <= 0.02 * max(abs(am), abs(mm))):', ':'),
     (B, 'return "%s + %s free" % (q, g(fr))', 'return q'), (B, 'if a.get("free_doubt") is not None and abs', 'if False and abs'), (B, 'return _unsure("it reads no free goods', 'note.append("it reads no free goods'),
     (B, 'elif sq and paid is not None and abs(sq - paid - free) <= 0.01:', 'elif False:'), (B, '+ ("." + free_word if free_word else "")', ''),
     (B, 'abs(paid + free - sq - fp) <= 0.01:', 'False:'), (P, 'if k == {"doubt"}:', 'if False:'), (P, 'and own is not None and abs(own - abs(mp)) <= max(200, abs(mp) // 100)', 'and False'), (P, '"unsure": "unsure"', '"unsure": "miss"'),
     (P, 'for k in DOUBTS:\n                        if src.get(k) is not None:', 'for k in DOUBTS:\n                        if False:'), (P, 'height:calc(100vh - 60px)', 'height:480px')]
live = 0
for i, (f, a, b) in enumerate(M, 1):
    if i % N != K: continue
    d, e = os.path.join(SC, "f"), os.path.join(SC, "a")
    for x, y in ((L, d), (AP, e)):
        shutil.rmtree(y, ignore_errors=True); shutil.copytree(x, y, symlinks=True)
    p = os.path.join(e if f in (R, F) else d, f); s = open(p, encoding="utf-8").read()
    if s.count(a) != 1: print("BAD  %02d x%d %s" % (i, s.count(a), a[:60])); live += 1; continue
    open(p, "w", encoding="utf-8").write(s.replace(a, b))
    o = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.join(HERE, "walk_s1439.py"), d, DB, AS, SP, e], capture_output=True, text=True).stdout
    red = re.findall(r"^RED (\w+)", o, re.M)
    if not red and "WALK" in o: live += 1
    print("%s %02d %s  %s" % ("red " if red or "WALK" not in o else "LIVE", i, ",".join(red)[:40], a[:60]))
print("MUTANTS %d (part %d/%d), alive %d" % (len(M), K, N, live))
