#!/usr/bin/env python3
"""walk_s1263.py <layout dir holding pc_kits.py> <kit root PC_KITS> <pcs_fresh json file> -- 12 cases on the real page,
drawn by Flask's test client from a scratch database; prints WALK n / FAILS k. Nothing live is read or written."""
import copy, html as H, importlib.util, json, os, re, sqlite3, sys, tempfile, datetime as dt
LAY, KROOT, PF = sys.argv[1], sys.argv[2], sys.argv[3]
N = 13
res = []
def ok(name, cond, why=""):
    res.append(bool(cond)); print(("ok   " if cond else "FAIL ") + name + ("" if cond else "  " + str(why)[:300]))
def done():
    g = sum(res); print("WALK %d" % g); print("FAILS %d" % (N - g)); sys.exit(0)
T = tempfile.mkdtemp(prefix="s1263w_")
os.environ.update(PC_KITS_ROOT=KROOT, PC_KIT_CODES=os.path.join(T, "codes.json"), PC_KIT_LOG=os.path.join(T, "log.txt"),
                  LAB_BEAT=os.path.join(T, "lab_beat.json"), PHONE_KITS_ROOT=os.path.join(T, "phones"))
now = dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)
json.dump({"received_ist": now.strftime("%Y-%m-%dT%H:%M:%S"), "from": "labpc", "beat": {"agent": "S655.7", "attention": []}},
          open(os.environ["LAB_BEAT"], "w"))
sys.path.insert(0, LAY)
try:
    import flask
    sp = importlib.util.spec_from_file_location("pc_kits", os.path.join(LAY, "pc_kits.py"))
    K = importlib.util.module_from_spec(sp); sys.modules["pc_kits"] = K; sp.loader.exec_module(K)
except Exception as e:                                          # noqa: BLE001
    print("FAIL import: %s" % e); print("WALK 0"); print("FAILS %d" % N); sys.exit(0)
con = sqlite3.connect(os.path.join(T, "f.db"), check_same_thread=False); con.row_factory = sqlite3.Row
con.execute("CREATE TABLE pipeline_status (id INTEGER PRIMARY KEY, received_at TEXT NOT NULL, source TEXT NOT NULL, payload_json TEXT NOT NULL)")
BASE = json.load(open(PF))
def post(pf, raw=None, ago_min=0):
    at = (dt.datetime.now() - dt.timedelta(minutes=ago_min)).replace(microsecond=0).isoformat()
    con.execute("INSERT INTO pipeline_status (received_at, source, payload_json) VALUES (?,?,?)",
                (at, "manojz", raw if raw is not None else json.dumps({"source": "manojz", "pcs_fresh": pf} if pf is not None else {"source": "manojz"})))
    con.commit()
app = flask.Flask("w")
def health(_c):
    return {"checks": [{"key": "reception", "state": "ok", "detail": "heard 1 min ago"},
                       {"key": "watcher", "state": "ok", "detail": "watcher alive"},
                       {"key": "pipeline", "state": "ok", "detail": "pull ok"}]}
K.init(app, lambda: con, lambda *r: ({"user": "manoj"}, None), health)
cl = app.test_client()
def page():
    r = cl.get("/finance/pcs"); return r.status_code, H.unescape(re.sub(r"<[^>]+>", " ", r.get_data(as_text=True)))
def card(txt, label):
    i = txt.find(label); return re.sub(r"\s+", " ", txt[i:i + 1600]) if i >= 0 else ""
post(BASE)
st, t = page(); med = card(t, "Medical PC (Sanjeevni)")
ok("P1 medical: up to date, the agent and 14 files, heard time",
   st == 200 and re.search(r"Up to date\? Up to date: agent S823\.1 and all 14 kit files match what the PC runs \(heard \d\d:\d\d\)\.", med), med[:400])
ok("P2 medical: the cable, the Wi-Fi dongle not connected", "Internet: the cable; the Wi-Fi dongle is not connected." in med, med[:500])
ok("P3 medical: last night could not reach it, 7 files wait", "Last night's kit check could not reach the PC (it was off), so 7 files wait for tonight." in med, med[:600])
rec = card(t, "Reception PC")
ok("P4 reception: 4 program files match (checked last night 03:39)", "Up to date: its 4 program files match its kit (checked last night, " in rec and "03:39" in rec, rec[:400])
mz = card(t, "Dr Manoj")
ok("P5 manojz: nothing to compare, the SSD", "Nothing to compare: it is restored from the nightly copy on the SSD." in mz, mz[:300])
lab = card(t, "Pathology lab PC")
ok("P6 lab: running agent S655.7, no kit to compare", re.search(r"Running agent S655\.7 \(heard \d\d:\d\d\)\. This page has no kit to compare it with\.", lab), lab[:400])
ok("P7 the medical kit label is read from the kit, not 'agent S499.1'",
   "agent S823.1 (read from the kit itself)" in med and "agent S499.1" not in med, med[:900])
ok("P8 the stale Wi-Fi note is gone", "Either one keeps this PC online" not in t and "Which one is in use now is on the" in med, med[:1200])
b = copy.deepcopy(BASE); b["medical"]["age_hours"] = 5.2; post(b)
st, t = page(); med = card(t, "Medical PC (Sanjeevni)")
ok("P9 a heartbeat 5 hours old: not heard, cannot say; no network claim",
   "Not heard for 5 hours" in med and "Up to date: agent" not in med and "Internet:" not in med, med[:400])
b = copy.deepcopy(BASE); b["medical"]["kit_behind"] = ["marg_txt.py", "guard.py"]; post(b)
st, t = page(); med = card(t, "Medical PC (Sanjeevni)")
ok("P10 two kit files differ: NOT up to date, both named", "NOT up to date: 2 of 14 kit files differ: marg_txt.py, guard.py" in med, med[:400])
b = copy.deepcopy(BASE); b["medical"]["agent_state"] = "behind <y> the Drive copy"; post(b)
raw = cl.get("/finance/pcs").get_data(as_text=True)
ok("P13 words from the PC are escaped on the page", "&lt;y&gt;" in raw and "<y>" not in raw, raw[:200])
post(None)
st, t = page(); med = card(t, "Medical PC (Sanjeevni)"); rec = card(t, "Reception PC")
ok("P11 an older reporter (no pcs_fresh): 'not reported yet', page whole", st == 200 and "Not reported yet" in med and "Not reported yet" in rec, med[:300])
post(None, raw="{not json")
st, t = page()
ok("P12 a broken payload: the page still draws, 'not reported yet'", st == 200 and "Not reported yet" in card(t, "Medical PC (Sanjeevni)"), t[:300])
done()
