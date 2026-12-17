#!/usr/bin/env python3
"""mutate_s1435.py <kit dir> -- each mutant must turn the walk red."""
import os, shutil, subprocess, sys, tempfile
kit = os.path.abspath(sys.argv[1]); only = [int(x) for x in sys.argv[2:]]
D, A, P = "to/marg_door.py", "pc/publish_agent.py", "vps/publish"
M = [(D, "0 <= time.time() - float(a.get(\"at\") or 0) <= S1435_FRESH_S\n            return", "True\n            return"),
     (D, "if a.get(\"id\") != pid or not 0 <= time.time() - float(a.get(\"at\") or 0) <= S1435_FRESH_S:", "if a.get(\"id\") != pid:"),
     (D, "if _s1435_read(\"claimed.json\").get(\"id\") != pid:", "if False:"),
     (D, "if not pid.isalnum() or len(pid) > 40 or phase", "if phase"),
     (D, "    if request.headers.get(\"X-Publish-Agent\"):", "    if True:"),
     (D, "os.rename(os.path.join(S1435_DIR, \"ask.json\"), os.path.join(S1435_DIR, \"claimed.json\"))", "_s1435_write(\"claimed.json\", a)"),
     (A, "if code != 200 or d.get(\"status\") != \"CLAIMED\":", "if False:"),
     (A, "return bool(m), m.group(1) if m else \"\"", "return True, m.group(1) if m else \"\""),
     (A, "\"****\" + re.sub(r\"\\D\", \"\", m.group(0))[-4:]", "m.group(0)"),
     (A, "(?!20\\d\\d-\\d\\d-\\d\\d)", ""),
     (A, "return any(os.path.exists(os.path.join(OFF_DIR, f))", "return False and any(os.path.exists(os.path.join(OFF_DIR, f))"),
     (A, "p.wait(timeout=LIMIT_S)", "p.wait()"),
     (P, "git merge-base --is-ancestor \"$HEAD\" HEAD 2>/dev/null", "true"),
     (P, "if [ \"$(jget \"$D/done.json\" ok)\" != yes ]; then", "if false; then"),
     (P, "if [ ${#M[@]} -ne 1 ]; then", "if [ ${#M[@]} -lt 1 ]; then"),
     (P, "flock -n 9 || {", "true || {"),
     (P, "setsid nohup bash", "bash"),
     (P, "[ -n \"$KIT\" ] || end 0", "end 0"),
     (P, "R=${PIPESTATUS[0]}", "R=0"),
     (P, "[[ \"$KIT\" =~ ^S[0-9]{3,5}(_[A-Z0-9_]+)?$ ]]", "true")]
bad = 0
for n, (f, a, b) in enumerate(M, 1):
    if only and n not in only:
        continue
    t = tempfile.mkdtemp(); d = os.path.join(t, "k"); shutil.copytree(kit, d)
    s = open(os.path.join(d, f), encoding="utf-8").read()
    assert s.count(a) == 1, (n, s.count(a), a)
    open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace(a, b))
    try:
        o = subprocess.run([sys.executable, "-B", os.path.join(d, "walk_s1435.py"), os.path.join(d, "to"), d], capture_output=True, text=True, timeout=150).stdout
    except subprocess.TimeoutExpired as e:
        o = (e.stdout or b"").decode() + "\nRED timeout"
    red = [x[4:8].strip() for x in o.splitlines() if x.startswith("RED")]
    print("m%d %s %s" % (n, "red" if red else "SURVIVED", ",".join(red)), flush=True); bad += not red
    shutil.rmtree(t, ignore_errors=True)
print("survived %d" % bad)
