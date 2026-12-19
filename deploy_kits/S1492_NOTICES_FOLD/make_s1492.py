#!/usr/bin/env python3
"""make_s1492.py FROM_DIR TO_DIR -- builds the three files of S1492_NOTICES_FOLD from the live bytes. Every anchor must be there exactly once."""
import hashlib
import os
import sys

src, out = sys.argv[1:3]
FROM = {"owner_notice.py": "fa111d6196954d1da51d7960a1618c68", "patients_part2.py": "6eae4a205d0bf42b74ee1176805e9d29", "portal_console.py": "22c22ad50381647b68c6dd1cbdfa69c9"}
T = {}
for n, h in FROM.items():
    b = open(os.path.join(src, n), "rb").read()
    assert hashlib.md5(b).hexdigest() == h, n + " is not the live file"
    T[n] = b.decode("utf-8")


def one(t, a):
    assert t.count(a) == 1, (t.count(a), a[:80])
    return t.index(a)


def rep(n, a, b):
    one(T[n], a)
    T[n] = T[n].replace(a, b)


def cut(t, a, b):
    """From a (kept in the cut) up to b (not in it)."""
    i = one(t, a)
    return t[i:t.index(b, i)]


# ------------------------------------------------------------------------------------------------------------ 1. owner_notice.py: the fold
t = T["owner_notice.py"]
secs = {k: cut(t, "# ---- %s (" % k, "# ---- %s end" % k) for k in ("S755", "S756", "S803", "S814", "S815", "S1048")}


def part(sec, kit, keep_const):
    """A section's comment and its _part function: from its first line up to its first saved name; the KIT line goes."""
    s = secs[sec]
    s = s[:s.index("\n_collect_before_s")].rstrip("\n") + "\n"
    s = "\n".join(l for l in s.split("\n") if not l.startswith("KIT_" + sec))
    assert keep_const in s
    return s.rstrip("\n") + "\n\n\n"


parts = part("S755", "S755", "CHECK_URL") + part("S803", "S803", "BILLS_URL") + part("S814", "S814", "ASK_A_DAY")


def words(sec):
    """A section's comment lines alone."""
    ls = secs[sec].split("\n")
    return [l for l in ls[1:] if l.startswith("#")]


head = t[:one(t, "\n\n# S756 (F-1207): the command-line guard is at the END of this file")]
new = head
# the parts stand before collect
i = one(new, "def collect(con, now):\n    \"\"\"-> (messages, errors).")
new = new[:i] + parts + new[i:]
# collect: the riders after the pass's own parts, in the order the layers ran
a = """            seen.add(m["key"])
            uniq.append(m)
    return uniq, errors
"""
b = """            seen.add(m["key"])
            uniq.append(m)
    for name, fn in (("summaries", lambda: _part_summaries(con, now)),         # S755
                     ("bills", lambda: _part_bills(con, now)),                 # S803
                     ("ask", lambda: _part_ask(con, now)),                     # S814
                     ("amir_visit", lambda: _part_amir_visit(con, now))):      # S1048
        try:
            more = fn()
        except Exception as e:                                    # noqa: BLE001
            more, errors = [], errors + ["%s: %s" % (name, e.__class__.__name__)]
            if name == "amir_visit":
                _rollback(con)
        if name in ("summaries", "bills"):
            try:
                con.commit()
            except sqlite3.Error:
                pass
        seen = {m["key"] for m in uniq}
        uniq = uniq + [m for m in more if m["key"] not in seen]
    return uniq, errors
"""
one(new, a)
new = new.replace(a, b)
new = new.replace("def collect(con, now):\n    \"\"\"-> (messages, errors).", '''def _part_amir_visit(con, now):
    """S1048: the owner's report of each Amir visit (amir_visit.py) rides on this pass."""
    import amir_visit                                             # noqa: PLC0415
    return list(amir_visit.tick(con, now))


def _rollback(con):
    try:
        con.rollback()
    except sqlite3.Error:
        pass


def collect(con, now):
    """-> (messages, errors).''', 1)
# _payload: one table of links
p0 = cut(new, "def _payload(key, title, body):\n", "\n\ndef deliver(")
p1 = '''def _url(key):
    """Where a tap on the message goes, by the key's first word."""
    key = str(key)
    if key.startswith("hand:"):                                   # S706
        return HAND_URL
    if key.startswith("purchase_"):                               # S1434
        return WATCH_URL
    if key.startswith("summaries:"):                              # S755: the month's purchase check
        return CHECK_URL % key.split(":")[1]
    if key.startswith(("bill:", "ask:")):                         # S803, S814: the Marg watch
        return BILLS_URL
    if key.startswith("amir_visit:"):                             # S1048: the visit's own page
        return "/finance/amir/visit?d=%s" % key.split(":", 1)[1][:10]
    return CONSOLE_URL


def _payload(key, title, body):
    return dict(kind="owner", title="Sanjeevni · " + title, body=body, url=_url(key), tag="owner-" + key, ttl=86400,
                renotify=True, ts=int(dt.datetime.now().timestamp() * 1000))
'''
new = new.replace(p0, p1)
# _tick: what goes before the pass, the pass, the dealer reminder after it
t0 = "def _tick(con, now=None):\n    try:\n        off = _off()\n"
one(new, t0)
tick = '''def _aware(now):
    return now if (now is not None and now.tzinfo is not None) else now_ist()


def _before_pass(con, now):
    """The Marg watch's own tables, before the pass. Fail-soft: the tick never waits for the Marg watch; nothing here sends anything."""
    try:                                                          # S815: the report asks closed when their files have come, the cluster rule's asks made (D929)
        if not _off():
            import marg_billwatch as BW                           # noqa: PLC0415
            BW.rpt_tick(con)
    except Exception:                                             # noqa: BLE001
        _rollback(con)
    try:                                                          # S803: what is new is noted and judged once (billwatch_seen only)
        if not _off() and setting(con, "owner_notice.on").strip().lower() == "on":
            import marg_billwatch as BW                           # noqa: PLC0415
            BW.refresh(con)
            BW.judge(con, _aware(now).replace(tzinfo=None))
    except Exception:                                             # noqa: BLE001
        _rollback(con)


def _dealer_reminder(con, now, r):
    """S756 (the owner's go 06:31 IST, 09-Nov-2026): after the pass scan_register.s756_queue queues the day's WhatsApp to each awaited dealer (from the 7th,
    at summary_wa.hhmm, Sundays too) on the supplier_msg road. The tick's own switches stop it too, and withdraw what was queued. Its answer stands in the log line."""
    try:
        n = _aware(now)
        shared = os.environ.get("SHARED_LIB_DIR") or os.path.join(os.path.dirname(HERE), "shared")
        if os.path.isdir(shared) and shared not in sys.path:
            sys.path.append(shared)
        import scan_register as SR                                # noqa: PLC0415 -- this project's register
        if r.get("off"):                                          # a switch is off: nothing is left for the phone either (the cold review)
            return {"withdrawn": SR.s756_withdraw_all(con, "switched off (%s)" % r.get("off")), "why": "owner_notice is off"}
        return SR.s756_queue(con, n)
    except Exception as e:                                        # noqa: BLE001
        return {"error": e.__class__.__name__}


def _tick(con, now=None):
    _before_pass(con, now)
    r = _pass(con, now)
    r["summary_wa"] = _dealer_reminder(con, now, r)
    return r


def _pass(con, now=None):
    try:
        off = _off()
'''
new = new.replace(t0, tick)
rep_kit = 'KIT = "S702_OWNER_REPORT_NOTICES"           # S722_ALARMS_REACH_OWNER adds the medical PC\'s silence and return (F-1134)\n'
one(new, rep_kit)
new = new.replace(rep_kit, rep_kit + "# S1492_NOTICES_FOLD (the parent, S738, 19-Dec-2026): collect, _payload and _tick stood in five layers (S755, S756, S803, S814, S815, S1048); each is\n# written once now. A new message: its _part_ function, one line in collect, its link in _url. Nothing is bound again below.\n")
new = new.rstrip("\n") + '\n\n\nif __name__ == "__main__":\n    sys.exit(main())\n'
assert "_before_s" not in new and new.count("def collect(") == new.count("def _tick(") == new.count("def _payload(") == 1
T["owner_notice.py"] = new

# ------------------------------------------------------------------------------------------------------------ 2. patients_part2.py: F-2256
rep("patients_part2.py", "def load_calls(con, cc, lo, hi):\n    out = []\n", '''_TC = [None, None]


def telecaller_hit(ph):
    """S1492 (F-2256): the Call Console's rule (telecaller.py beside calls_console.py: 120, 140, 160). The file missing = nobody is."""
    try:
        path = os.path.join(os.path.dirname(CC_PATH), "telecaller.py")
        mt = os.stat(path).st_mtime
        if _TC[0] is None or _TC[1] != mt:
            spec = importlib.util.spec_from_file_location("_s1492_telecaller", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _TC[0], _TC[1] = mod, mt
        return bool(_TC[0].hit(ph))
    except Exception:                                                  # noqa: BLE001
        return False


def load_calls(con, cc, lo, hi, known=()):
    """Every call but a telecaller's (S1492); a number in the patient list is never one."""
    out = []
''')
rep("patients_part2.py", "        if len(ph) != 10 or t is None:\n            continue\n        d = (r[\"direction\"] or \"\").strip()\n",
    "        if len(ph) != 10 or t is None or (ph not in known and telecaller_hit(ph)):\n            continue\n        d = (r[\"direction\"] or \"\").strip()\n")
rep("patients_part2.py", "        calls = load_calls(con, cc, lo, hi)\n", "        calls = load_calls(con, cc, lo, hi, known)\n")

# ------------------------------------------------------------------------------------------------------------ 3. portal_console.py: F-2256
rep("portal_console.py", "def build_conversations(conn):\n", '''TELECALLER_PY = os.environ.get("PC_TELECALLER", "/root/portal/telecaller.py")


def telecaller_rule():
    """S1492 (F-2256): the Call Console's rule for a telecaller's number (telecaller.py). The file missing = nobody is, as before."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("_s1492_telecaller", TELECALLER_PY)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.hit("")
        return mod.hit
    except Exception:
        return lambda ph: False


def build_conversations(conn):
''')
rep("portal_console.py", "    connected leg in either direction. Outbound-miss-only is NOT a candidate.\"\"\"\n    groups = {}\n", '''    connected leg in either direction. Outbound-miss-only is NOT a candidate.
    S1492: a telecaller's number that is no patient's is never open."""
    tele = telecaller_rule()
    known = {r[0] for r in conn.execute("SELECT phone10 FROM patients WHERE COALESCE(phone10,'')<>''")}
    groups = {}
''')
rep("portal_console.py", "        net_open = 1 if (miss_attempts > 0 and not any_conn) else 0\n",
    "        net_open = 1 if (miss_attempts > 0 and not any_conn and (phone in known or not tele(phone))) else 0\n")
for n in T:
    with open(os.path.join(out, n), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(T[n])
    print(hashlib.md5(T[n].encode("utf-8")).hexdigest(), n, T[n].count("\n"))
