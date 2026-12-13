#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""control_s1281.py -- install 1 of the NK lab journey. Runs walk_s1281.py on copies of the kit with ONE rule broken
in each; every mutant must turn the walk red (and the unbroken kit must be green first).
  python3 control_s1281.py <the kit's to/ folder> <the folder with the other live lab_*.py>  -> 'CONTROL n/m red' last."""
import os
import shutil
import subprocess
import sys
import tempfile

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1281.py")
MUT = [
    ("m1 a slip that differs taken as matched", "lab_journey.py",
     'elif req != s["slip_no"]:', 'elif False:'),
    ("m2 money kept on a DTH entry", "lab_journey.py",
     "cash = upi = balance = None                     # DTH", "pass                     # DTH"),
    ("m3 the old reception page not led to the new", "lab_journey_web.py",
     'return Response("", 302, {"Location": to})', 'return fn(*a, **k)'),
    ("m4 reception open while the switch is off", "lab_journey_web.py",
     'return LS.is_owner(u) or (on() and bool(u) and u in rec_logins())', 'return LS.is_owner(u) or (bool(u) and u in rec_logins())'),
    ("m5 the tick ignores the switch", "lab_journey.py",
     'if str(setting_fin("lab.journey.on", "0", fin_path)).strip() != "1":', 'if False:'),
    ("m6 Urgent not halved", "lab_journey.py", "(2.0 if urgent else 1.0)", "1.0"),
    ("m7 a centre's balance not put on the staff's account", "lab_journey.py",
     "\" (?,?,?,'owed',?,?,?)\", (to, sid, bal, who, stamp(), fam))", "\" (?,?,?,'owed',?,?,?)\", (to, sid, 0, who, stamp(), fam))"),
    ("m8 the pages not mounted", "lab_door.py", "import lab_journey_web as _s1281", "import lab_journey_webX as _s1281"),
    ("m9 a patient name not escaped on reception", "lab_journey_web.py",
     'esc(d["lab_no"]), esc(d["name"] or "—"), _origin_line(d)', 'esc(d["lab_no"]), (d["name"] or "—"), _origin_line(d)'),
    ("m10 Labmate written", "lab_journey.py",
     '    bills = day_bills(c, day)\n    out = {}\n    for s in samples(c, day=day):',
     '    c.execute("UPDATE bills SET name=name||\'\'  WHERE 0=1 OR srlno=\'15\'")\n    c.execute("UPDATE bills SET net=net+1 WHERE srlno=\'15\'")\n    bills = day_bills(c, day)\n    out = {}\n    for s in samples(c, day=day):'),
    ("m11 a Req. No on a DTH indoor bill not red", "lab_journey.py",
     'return ("wrong_entry", "red"', 'return ("matched", "green"'),
    ("m12 the bulk series on the lab's list", "lab_journey.py", "        if is_bulk(b[\"srlno\"]):\n            continue\n", ""),
    ("m13 PS issue open to the lab", "lab_journey_web.py",
     'if k in ("issue", "approve", "reject") and not may_desk(u):', 'if k in ("approve", "reject") and not may_desk(u):'),
    ("m14 a counter balance handed out without cash / UPI / not taken", "lab_journey.py",
     'raise ValueError("Balance: cash / UPI / नहीं लिया?")', 'pass'),
    ("m15 an alert raised twice", "lab_journey.py", "INSERT OR IGNORE INTO lab_alert", "INSERT INTO lab_alert"),
]


def run(folder):
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", WALK, folder, LIVE], capture_output=True, text=True,
                       timeout=600, env=dict(os.environ, TZ="Asia/Kolkata"))
    last = (p.stdout.strip().splitlines() or ["(no output)"])[-1]
    return last, p.stdout + p.stderr


def main():
    base, _ = run(TO)
    a, b = base.replace("WALK ", "").split("/") if base.startswith("WALK ") else ("0", "1")
    if a != b:
        print("CONTROL the unbroken kit is not green: %s" % base)
        return 1
    red = 0
    for name, fn, old, new in MUT:
        tmp = tempfile.mkdtemp(prefix="c1281_")
        try:
            for x in os.listdir(TO):
                if x.endswith(".py"):
                    shutil.copy(os.path.join(TO, x), tmp)
            p = os.path.join(tmp, fn)
            s = open(p, encoding="utf-8").read()
            if s.count(old) != 1:
                print("%s ANCHOR %s (found %d)" % ("BROKEN", name, s.count(old)))
                continue
            open(p, "w", encoding="utf-8").write(s.replace(old, new))
            last, _out = run(tmp)
            ok = not (last.startswith("WALK ") and last.split()[1].split("/")[0] == last.split()[1].split("/")[1])
            red += ok
            print("%s %s -> %s" % ("red " if ok else "GREEN?", name, last))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print("CONTROL %d/%d red" % (red, len(MUT)))
    return 0 if red == len(MUT) else 1


if __name__ == "__main__":
    sys.exit(main())
