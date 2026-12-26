"""rules_s1658.py -- S1658's one data step on /root/finance/pulse/rules.json (job_marks.rules() reads it): ok_exit for bank_match.py and
bank_match.py.2 gains 3 ('waiting for the bank statement / the sale report' -- the 09:45 and 10:00-11:45 tries, by design; the noon --final
never exits 3). Every other key of the file is kept as it is. --check: says whether it is in. --undo: takes the 3 out again (and the
file away if this kit made it and it holds nothing else).
  python3 rules_s1658.py <pulse dir> [--check|--undo]"""
import json, os, sys
D = sys.argv[1]; F = os.path.join(D, "rules.json"); MADE = os.path.join(D, ".rules_made_by_S1658")
KEYS = ("bank_match.py", "bank_match.py.2")
def load():
    if not os.path.exists(F):
        return None
    with open(F, encoding="utf-8") as fh:
        return json.load(fh)
def save(x):
    tmp = F + ".s1658tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(x, fh, indent=1, sort_keys=True)
    os.replace(tmp, F)
x = load()
if "--check" in sys.argv:
    ok = bool(x) and all(3 in (x.get("ok_exit") or {}).get(k, []) for k in KEYS)
    print("RULES in" if ok else "RULES not in"); sys.exit(0 if ok else 1)
if "--undo" in sys.argv:
    if x is None:
        print("RULES no file"); sys.exit(0)
    oe = x.get("ok_exit") or {}
    for k in KEYS:
        if k in oe:
            oe[k] = [c for c in oe[k] if c != 3]
            if not oe[k]:
                del oe[k]
    if not oe:
        x.pop("ok_exit", None)
    if os.path.exists(MADE) and not x:
        os.remove(F); os.remove(MADE); print("RULES file removed (this kit made it)")
    else:
        save(x); print("RULES 3 taken out"); 
        if os.path.exists(MADE): os.remove(MADE)
    sys.exit(0)
if x is None:
    x = {}; open(MADE, "w").close()
if not isinstance(x, dict):
    print("RULES the file is not a JSON object - not touched"); sys.exit(2)
oe = x.setdefault("ok_exit", {})
for k in KEYS:
    oe[k] = sorted(set(int(c) for c in oe.get(k, [])) | {3})
save(x)
print("RULES written: ok_exit %s" % json.dumps({k: oe[k] for k in KEYS}))
