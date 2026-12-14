#!/usr/bin/env python3
"""make_jobs_s1313.py <labpc dir> <S1250 was agent> <j_parse job (holds LIBS)> <out dir> -- writes j_agent_S1313.py and
j_undo_S1313.py (unsigned; lab_sign.py signs them on manojz)."""
import base64, hashlib, os, re, sys

PC, OLD, JP, OUT = sys.argv[1:5]
agent = open(os.path.join(PC, "lab_agent.py"), "rb").read()
delta = open(os.path.join(PC, "lab_delta.py"), "rb").read()
old = open(OLD, "rb").read()
libs = base64.b64decode(re.search(r'^LIBS = "([A-Za-z0-9+/=]+)"', open(JP).read(), re.M).group(1))
md = lambda b: hashlib.md5(b).hexdigest()
assert md(old).startswith("c536ee02")
os.makedirs(OUT, exist_ok=True)

J = '''# timeout=300
# S1313_LAB_AGENT_DELTA (NK Pathology, session 701, 14-Dec-2026) -- the lab agent S655.4 -> S655.5: a SMALL UPDATE of
# Labmate (the day's bills, their tests and receipts, the new log lines) about every 2 minutes while Labmate changes,
# built by lab_delta.py at low priority from its own copy of Lab.mdb; the full copies go on as before. His word 06:52.
# Needs the server's S1312 (installed first). Refuses unless the running agent is md5 c536ee02. config.json not changed.
# Places libs\\access_libs.zip and lab_delta.py, then lab_agent.py.new -- the agent compiles it, keeps the old as .prev,
# restarts under the guard, and the guard puts .prev back if the new one dies. Prints file names and sizes only.
AGENT_B64 = "%s"
DELTA_B64 = "%s"
LIBS_B64 = "%s"
import base64, hashlib, os, sys
D = r"C:\\ClinicLabAgent"
A = os.path.join(D, "lab_agent.py")
WAS, NEW = "%s", "%s"
DMD5, LMD5 = "%s", "%s"
def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()
def put(path, body, want):
    assert hashlib.md5(body).hexdigest() == want
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".s1313.tmp"; open(tmp, "wb").write(body); os.replace(tmp, path)
    assert md5(path) == want
    print("placed %%s (%%d bytes, md5 %%s)" %% (path, len(body), want[:8]))
live = md5(A)
print("running agent md5 %%s" %% live)
if live == NEW:
    print("ALREADY: the wanted agent is running"); sys.exit(0)
if live != WAS:
    print("STOP: the running agent is not %%s -- nothing changed" %% WAS[:8]); sys.exit(1)
put(os.path.join(D, "libs", "access_libs.zip"), base64.b64decode(LIBS_B64), LMD5)
put(os.path.join(D, "lab_delta.py"), base64.b64decode(DELTA_B64), DMD5)
body = base64.b64decode(AGENT_B64)
assert hashlib.md5(body).hexdigest() == NEW
tmp = os.path.join(D, "lab_agent.py.s1313.tmp"); open(tmp, "wb").write(body); os.replace(tmp, os.path.join(D, "lab_agent.py.new"))
print("lab_agent.py.new placed (md5 %%s) -- the agent takes it within seconds and restarts as S655.5" %% NEW[:8])
''' % (base64.b64encode(agent).decode(), base64.b64encode(delta).decode(), base64.b64encode(libs).decode(),
       md(old), md(agent), md(delta), md(libs))

U = '''# timeout=300
# S1313 UNDO (NK Pathology, session 701) -- the lab agent S655.5 -> S655.4 (the S1250 file). Only if S655.5 misbehaves.
# Refuses unless the running agent is md5 %s. lab_delta.py and libs\\access_libs.zip are left (S655.4 never uses them).
AGENT_B64 = "%s"
import base64, hashlib, os, sys
D = r"C:\\ClinicLabAgent"
A = os.path.join(D, "lab_agent.py")
WAS, NEW = "%s", "%s"
live = hashlib.md5(open(A, "rb").read()).hexdigest()
print("running agent md5 %%s" %% live)
if live == NEW:
    print("ALREADY: the wanted agent is running"); sys.exit(0)
if live != WAS:
    print("STOP: the running agent is not %%s -- nothing changed" %% WAS[:8]); sys.exit(1)
body = base64.b64decode(AGENT_B64)
assert hashlib.md5(body).hexdigest() == NEW
tmp = os.path.join(D, "lab_agent.py.s1313.tmp"); open(tmp, "wb").write(body); os.replace(tmp, os.path.join(D, "lab_agent.py.new"))
print("lab_agent.py.new placed (md5 %%s) -- the agent restarts as S655.4" %% NEW[:8])
''' % (md(agent)[:8], base64.b64encode(old).decode(), md(agent), md(old))

open(os.path.join(OUT, "j_agent_S1313.py"), "w", newline="\n").write(J)
open(os.path.join(OUT, "j_undo_S1313.py"), "w", newline="\n").write(U)
print("agent %s . lab_delta %s . libs %s (%d bytes)" % (md(agent)[:8], md(delta)[:8], md(libs)[:8], len(libs)))
