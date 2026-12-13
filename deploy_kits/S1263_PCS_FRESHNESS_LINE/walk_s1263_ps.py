#!/usr/bin/env python3
"""walk_s1263_ps.py <dir holding pipeline_status.py> <fixtures dir> -- 8 cases on the manojz reporter; WALK n / FAILS k."""
import argparse, importlib.util, json, os, re, shutil, subprocess, sys, tempfile
D, FX = sys.argv[1], sys.argv[2]
N = 8; res = []
def ok(n, c, why=""):
    res.append(bool(c)); print(("ok   " if c else "FAIL ") + n + ("" if c else "  " + str(why)[:300]))
def done():
    g = sum(res); print("WALK %d" % g); print("FAILS %d" % (N - g)); sys.exit(0)
try:
    sp = importlib.util.spec_from_file_location("ps_w", os.path.join(D, "pipeline_status.py")); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
    F = P.s1263_pcs_fresh
except Exception as e:                                          # noqa: BLE001
    print("FAIL import/no S1263: %s" % e); print("WALK 0"); print("FAILS %d" % N); sys.exit(0)
T = tempfile.mkdtemp(prefix="s1263ps_")
HB, NT = os.path.join(FX, "heartbeat.txt"), os.path.join(FX, "pc_kits_current.txt")
r = F(HB, NT); m, n = r.get("medical", {}), r.get("nightly", {})
ok("Q1 the heartbeat: agent, AGENT line, 4 kit files none behind",
   m.get("agent") == "S823.1" and m.get("agent_state", "").startswith("up to date") and m.get("kit_files") == 4 and m.get("kit_behind") == [], m)
ok("Q2 the network: the cable, the Wi-Fi not connected", "Ethernet" in m.get("network", "") and m.get("wifi") == "not connected", m)
txt = open(HB).read().replace("marg_txt.py        up to date (30b891ec)", "marg_txt.py        DIFFERS (5e9d00fb)").replace("Wi-Fi  Disconnected", "Wi-Fi  Up")
h2 = os.path.join(T, "hb2.txt"); open(h2, "w").write(txt); m2 = F(h2, NT)["medical"]
ok("Q3 a file not up to date is named", m2.get("kit_behind") == ["marg_txt.py"] and m2.get("kit_files") == 4, m2)
ok("Q4 a Wi-Fi that is up reads 'connected'", m2.get("wifi") == "connected", m2)
pc = n.get("pcs", {})
ok("Q5 the nightly: medical REPACKED (marg_txt.py), 2 waiting, not reached; reception CURRENT 4 files; manojz CURRENT",
   n.get("at") == "2026-12-13 03:39" and n.get("medical_reached") is False and pc.get("medical", {}).get("verdict") == "REPACKED"
   and pc["medical"].get("repacked") == ["marg_txt.py"] and pc["medical"].get("waiting") == 2
   and pc.get("reception", {}).get("verdict") == "CURRENT" and "4 pinned files" in pc["reception"].get("text", "")
   and pc.get("manojz", {}).get("verdict") == "CURRENT", n)
blob = json.dumps(r)
ok("Q6 no path, address or raw error travels", "\\\\" not in blob and not re.search(r"\d+\.\d+\.\d+\.\d+", blob) and "WinError" not in blob, blob[:300])
r3 = F(os.path.join(T, "none.txt"), os.path.join(T, "none2.txt"))
ok("Q7 missing files: each half says it failed, nothing raises", r3["medical"].get("read") is False and r3["nightly"].get("read") is False, r3)
a = argparse.Namespace(archive=T, last_pull=os.path.join(T, "lp"), heartbeat=HB, offsite=os.path.join(T, "x"), medical_host="127.0.0.1",
                       share_probe=os.path.join(T, "x"), facts=os.path.join(T, "f"))
P.DEF_PCKITS = NT
g = P.gather(a)
st = subprocess.run([sys.executable, "-B", os.path.join(D, "pipeline_status.py"), "--selftest"], capture_output=True, text=True, timeout=150)
ok("Q8 the payload carries pcs_fresh, stays small; the file's own selftest passes",
   g.get("pcs_fresh", {}).get("v") == "S1263" and len(json.dumps(g)) < 12000 and "SELFTEST PASSED" in st.stdout, (len(json.dumps(g)), st.stdout[-200:]))
shutil.rmtree(T, ignore_errors=True)
done()
