#!/usr/bin/env python3
"""make_s1420.py <old dir> <new dir> -- calls_console.py 50b8ba61 and callback_clock.py 44a07e71, patched by counted anchors (each exactly once)."""
import hashlib, sys
O, N = sys.argv[1:3]; FROM = {"calls_console.py": "50b8ba61442e48206b5fd3439ed0d5be", "callback_clock.py": "44a07e717a65e41c951196ad5cfd7998"}
def load(n):
    b = open(O + "/" + n, "rb").read(); assert hashlib.md5(b).hexdigest() == FROM[n], n; return b.decode("utf-8")
def rep(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:90]); return s.replace(a, b)
c = load("calls_console.py")
c = rep(c, """def register(app, gate, who, cfg_get, helpers):
""", """def s1420_tele(ph):
    \"\"\"S1420: a telecaller's number (telecaller.py: 120, 140, 160). The module missing = nobody is, as before this kit.\"\"\"
    try:
        import telecaller
        return telecaller.hit(ph, _cfg_path)
    except Exception:                                    # noqa: BLE001
        return False


def register(app, gate, who, cfg_get, helpers):
""")
c = rep(c, """        state, words, since = person_state(its, now)
        if ph in spam: """, """        state, words, since = person_state(its, now)
        tele = unknown and ph not in spam and s1420_tele(ph)       # S1420: handled as spam and as 'not a patient' on every screen
        if tele:
            state, words, since = "grey", "telecaller, not a patient", None
        elif ph in spam: """)
c = rep(c, """"last_t": last["t"], "spam": ph in spam,""", """"last_t": last["t"], "spam": ph in spam or tele,""")
c = rep(c, """"not_patient": ph in not_pat,           # S818""", """"not_patient": ph in not_pat or tele,   # S818, S1420""")
c = rep(c, """            "any_answered": any(x["answered"] for x in its),
            "booked\"""", """            "any_answered": any(x["answered"] for x in its), "tele": tele,
            "booked\"""")
c = rep(c, """{% if p.spam %} <span class="spam">marked spam</span>{% endif %}""", """{% if p.spam %} <span class="spam">{{ 'telecaller' if p.tele else 'marked spam' }}</span>{% endif %}""")
c = rep(c, """            if not ph or ph in pats or ph in spam:
                continue
            s = seen.setdefault""", """            if not ph or ph in pats or ph in spam or s1420_tele(ph):
                continue
            s = seen.setdefault""")
open(N + "/calls_console.py", "wb").write(c.encode("utf-8"))
k = load("callback_clock.py")
k = rep(k, """def open_callers(by, pats, spam, cutoff):
""", """def s1420_tele(ph):
    \"\"\"S1420: a telecaller's number (telecaller.py). The module missing = nobody is, as before this kit.\"\"\"
    try:
        if PORTAL_DIR not in sys.path:
            sys.path.insert(0, PORTAL_DIR)
        import telecaller                                # noqa: PLC0415
        return telecaller.hit(ph, cfg)
    except Exception:                                    # noqa: BLE001
        return False


def open_callers(by, pats, spam, cutoff):
""")
k = rep(k, """        if ph in spam:
            continue
        its = sorted(its)
""", """        if ph in spam or (not (pats.get(ph) or ("",))[0] and s1420_tele(ph)):       # S1420: a telecaller is not shouted about
            continue
        its = sorted(its)
""")
open(N + "/callback_clock.py", "wb").write(k.encode("utf-8"))
print({n: hashlib.md5(open(N + "/" + n, "rb").read()).hexdigest()[:8] for n in list(FROM) + ["telecaller.py"]})
