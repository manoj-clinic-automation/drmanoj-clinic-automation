import hashlib, os, sys
here = os.path.dirname(os.path.abspath(__file__))
FROM = sys.argv[1]; TO = sys.argv[2]
PIN = {"clinic_register.py": "42a81900", "day_check.py": "baca5f66", "evening_check.py": "9b1e1c8b", "clinic_money.py": None}
R = []
for part in ("make_s999_cr.py", "make_s999_dc.py"):
    ns = {}
    exec(open(os.path.join(here, part), encoding="utf-8").read(), ns)
    R += ns["R"]
os.makedirs(TO, exist_ok=True)
src = {}
for f, pin in PIN.items():
    b = open(os.path.join(FROM, f), "rb").read()
    m = hashlib.md5(b).hexdigest()
    if pin and not m.startswith(pin):
        sys.exit("FROM %s is %s, not %s -- refusing" % (f, m[:8], pin))
    src[f] = b.decode("utf-8")
    print("FROM %-20s %s" % (f, m[:8]))
for f, old, new in R:
    n = src[f].count(old)
    if n != 1:
        sys.exit("anchor in %s found %d times: %r" % (f, n, old[:80]))
    src[f] = src[f].replace(old, new)
for f, t in src.items():
    open(os.path.join(TO, f), "w", encoding="utf-8", newline="").write(t)
    print("TO   %-20s %s" % (f, hashlib.md5(t.encode("utf-8")).hexdigest()[:8]))
