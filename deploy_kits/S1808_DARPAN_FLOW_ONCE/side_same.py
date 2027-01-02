"""side_same.py OLD.json NEW.json -- are all answers the same?  Names only, never an answer's text."""
import json, sys
a, b = (json.load(open(p))["O"] for p in sys.argv[1:3]); d = [k for k in sorted(set(a) | set(b)) if (sorted(a[k]) if isinstance(a.get(k), list) else a.get(k)) != (sorted(b[k]) if isinstance(b.get(k), list) else b.get(k))]
print("SAME %d of %d" % (len(set(a) | set(b)) - len(d), len(set(a) | set(b))), "" if not d else "| not: " + " ; ".join(d[:6])); sys.exit(1 if d or len(a) < 200 else 0)
