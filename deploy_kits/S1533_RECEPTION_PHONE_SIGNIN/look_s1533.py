"""look_s1533.py <new files> <portal dir> -- READ ONLY: the new phone_desk.py on the live punches, logins and ring list. First names and times only; its store is a scratch file."""
import json, os, sys, tempfile
NEW, PD = sys.argv[1], sys.argv[2]
sys.path[:0] = [NEW, PD]
os.environ["PHONE_DESK_DB"] = os.path.join(tempfile.mkdtemp(), "phone_desk.db")
os.environ.setdefault("CLINIC_USERS_FILE", PD + "/clinic_users.json")
import phone_desk as D
D._S.update(store=os.environ["CLINIC_USERS_FILE"], secret="look")
D.init()
at = D.now(); day = at.date().isoformat(); got = D.punches(day)
if got is None: print("LOOK RED: the punches could not be read"); sys.exit(1)
miss = [k for k in D.PEOPLE if k not in got[2]]
off = [k for k in D.PEOPLE if not D.role_of(k)]
if miss: print("LOOK RED: not on the machine's list by name: " + ", ".join(miss)); sys.exit(1)
if off: print("LOOK RED: no active portal login: " + ", ".join(off)); sys.exit(1)
import ring_outcome as RO
if not RO.ivr_agent("reception"): print("LOOK RED: the reception phone is not in the ring list"); sys.exit(1)
print("   five names on the machine's list, five logins, the reception phone in the ring list; machine %s" % ("NOT answering" if D.machine_down(at, got) else "answering"))
print("   today so far: " + (" . ".join("%s %s" % (D._hm(a), D.PEOPLE[l]["name"] if l else "nobody") for a, l, _w in D.segments(day, at)) or "nobody yet"))
print("LOOK OK")
