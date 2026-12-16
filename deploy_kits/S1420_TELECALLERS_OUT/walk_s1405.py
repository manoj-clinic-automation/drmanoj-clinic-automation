#!/usr/bin/env python3
"""walk_s1405.py <old calls_staff.py> <new calls_staff.py> <live portal dir> <wa dir> -- made-up calls and follow-ups (numbers 5xxxxxxxxx that belong to
nobody), a frozen clock, no live store. 'RESULT S1405 n/14'."""
import ast, datetime as dt, json, os, re, shutil, sqlite3, subprocess, sys, tempfile
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
import walk_s1400 as C
API, PG = "/portal/console/staff/api/lists", "/portal/console/staff"
FOUR = ("missed", "again", "eve", "due")

def build(root):
    """The S1400 stores, with the tracker's own section names, and today's tries on some follow-ups."""
    import fixture_s1400 as fx
    C.build(root); c = sqlite3.connect(root + "/console.db"); t = fx.NOW
    open(root + "/finance_patient_match.py", "w").write("import hashlib\ndef salt(): return 'salt'\ndef fingerprint(m,s): return hashlib.sha256(('%s|%s'%(s,m)).encode()).hexdigest()[:32]\n")
    for k, due in c.execute("SELECT key, due_date FROM fu_all").fetchall():
        a = (t.date() - dt.date.fromisoformat(due)).days
        c.execute("UPDATE fu_all SET section=? WHERE key=?", ("Due Today" if a <= 0 else "Grace Period" if a <= 3 else "Procedure call-back" if a % 9 == 0 else "Actionable Missed Follow-Up" if a <= 14 else "Probable Dropout" if a <= 30 else "Expired Unresolved", k))
    n = 7000
    for age, tries in ((0, ("09:05",)), (0, ("11:10",)), (0, ("09:00", "11:00")), (1, ("09:30",)), (2, ()), (3, ("10:50",)), (6, ("09:10",)), (6, ("11:15",)), (20, ("09:20", "11:05")), (0, ()), (5, ()), (18, ()), (45, ())):
        n += 1; p = "5%09d" % n
        c.execute("INSERT INTO fu_all VALUES (?,?,?,?,?,?,'')", ("w%d" % n, "Due Today" if age <= 0 else "Grace Period" if age <= 3 else "Actionable Missed Follow-Up" if age <= 14 else "Probable Dropout" if age <= 30 else "Expired Unresolved", "Walk <b>%d</b>" % n, p, "Hip", (t.date() - dt.timedelta(days=age)).isoformat()))
        for i, h in enumerate(tries):
            c.execute("INSERT INTO calls (client_ref_id,ref_id,session_id,category,status,direction,answered,total_duration,customer_talk_duration,customer_ring_duration,recording_filename,ended_at_ist,phone10,join_key) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      ("%s_w%d" % (p, i), "w%d_%d" % (n, i), "sw%d_%d" % (n, i), "obd", "missed", "Out", 0, "20", "0", "15", "", "2026-12-16T%s:00+05:30" % h, p, ""))
    c.execute("INSERT INTO fu_all VALUES ('nomob','Due Today','Walk no mobile','','Hip','2026-12-16','')")
    for h, d, p in (("21:20", "2026-12-15", "5000008001"), ("18:10", "2026-12-15", "5000008002"), ("10:02", "2026-12-16", "5000008003"), ("09:40", "2026-12-16", "5000008004")):
        c.execute("INSERT INTO calls (client_ref_id,ref_id,session_id,category,status,direction,answered,total_duration,customer_talk_duration,customer_ring_duration,recording_filename,ended_at_ist,phone10,join_key) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  ("IN-x" + p, "x" + p, "sx" + p, "incoming", "missed", "In", 0, "12", "0", "12", "", "%sT%s:00+05:30" % (d, h), p, ""))
    p = "5000008004"; c.execute("INSERT INTO calls (client_ref_id,ref_id,session_id,category,status,direction,answered,total_duration,customer_talk_duration,customer_ring_duration,recording_filename,ended_at_ist,phone10,join_key) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                (p + "_y", "y" + p, "sy" + p, "obd", "missed", "Out", 0, "20", "0", "0", "", "2026-12-16T09:55:00+05:30", p, ""))
    c.commit(); c.close()

def dump(code, root, out, late=""):
    import fixture_s1400 as fx, walk_s948 as W
    W.CODE = code; sys.path.insert(0, code)
    app, cc = W.build_app(root, root + "/console.db", root + "/inbox.db", fx.NOW.replace(hour=17) if late else fx.NOW)[:2]
    was = cc._CFG; X = {}; cc._CFG = lambda k, d="": X.get(k) or (root + "/finance.db" if k == "FINANCE_DB_PATH" else was(k, d)); cc._H["spam_phones"] = lambda: []
    os.environ["CALLS_FRESH_OFF"] = root + "/off"; import calls_fresh; calls_fresh.CALLS_DB, calls_fresh.OFF = root + "/calls.db", root + "/off"
    cl = app.test_client(); r = {}; import calls_staff as S
    def get(k, u, user, role="staff"):
        x = cl.get(u, headers={"X-Test-User": user, "X-Test-Role": role}); r[k] = [x.status_code, x.get_json(silent=True), x.get_data(as_text=True)]
    for u in ("shivani", "alisha", "shavez", "reception"): get("api " + u, API, u); get("page " + u, PG, u)
    get("other", PG, "amir"); get("owner", PG + "?as=alisha", "manoj", "doctor"); get("pick", PG, "manoj", "doctor")
    if hasattr(S, "call_groups"):
        for u in ("shivani", "alisha", "shavez", "reception"): r["groups " + u] = S.call_groups(r["api " + u][1], u)
        X["PORTAL_STAFF_CALLS_LOWER"] = "shivani"; r["turned"] = [g["k"] for g in S.call_groups(r["api shivani"][1], "shivani")], [g["k"] for g in S.call_groups(r["api alisha"][1], "alisha")]; X.clear()
        w = cc.followup_list; cc.followup_list = lambda *a, **k: {"found": False, "bands": []}; get("nofu", PG, "shivani"); cc.followup_list = w
        e = dict(r["api shivani"][1], tabs=dict(r["api shivani"][1]["tabs"], missed=[], again=[], eve=[], due=[])); r["empty"] = [[g["k"], g["n"], g["empty"]] for g in S.call_groups(e, "shivani") + S.call_groups(e, "alisha")]
    json.dump(r, open(out, "w"))

def run(por, staff, root, wa, late=""):
    d = tempfile.mkdtemp(prefix="code_", dir=root); out = root + "/o.json"
    for f in os.listdir(por):
        if f.endswith(".py") and not os.path.isdir(por + "/" + f): shutil.copy(por + "/" + f, d)
    if isinstance(staff, str): shutil.copy(staff, d + "/calls_staff.py")
    else: open(d + "/calls_staff.py", "w", encoding="utf-8").write(staff[0])
    if os.path.exists(out): os.remove(out)
    e = dict(os.environ, RING_PORTAL_DIR=root, FINANCE_DB=root + "/finance.db", FINANCE_DIR=root, S1400_WA_DIR=wa, PYTHONDONTWRITEBYTECODE="1", TZ="Asia/Kolkata", PYTHONHASHSEED="0")
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "dump", d, root, out, late], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode or not os.path.exists(out): raise RuntimeError(p.stdout.decode()[-500:])
    return json.load(open(out))

def panel(html, k):
    m = re.search(r'<section id="p-%s".*?</section>' % k, html, re.S); return re.sub(r' class="one" hidden| hidden', "", m.group(0), count=1) if m else ""
def key(r): return (r["kind"], r["phone"] or r["name"])
def good(n, u="shivani", late=False):
    """Is every row of the four lists on the page once, in its own group?"""
    d, g = n["api " + u][1], n["groups " + u]; want = sorted(key(r) for k in FOUR for r in d["tabs"][k]); got = sorted(key(r) for x in g for _h, rs in x["subs"] for r in rs)
    return want == got and len(got) == len(set(got)) and all(x["n"] == sum(len(rs) for _h, rs in x["subs"]) for x in g)

def walk(old, new, por, wa):
    R = []; T = tempfile.mkdtemp(prefix="s1405w_"); os.environ["S1400_WA_DIR"] = wa
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:400]))
    try:
        build(T); a, b = run(por, old, T, wa), run(por, new, T, wa); L = run(por, new, T, wa, "late")
        x, y = a["api shivani"][1], b["api shivani"][1]; U = ("shivani", "alisha", "shavez", "reception")
        same = lambda p, q: len(p) == len(q) and all(all(s.get(k) == v for k, v in r.items()) for r, s in zip(p, q))
        ok("01 the lists themselves: every row, its order and its words as before (%s), for four logins" % " ".join("%s %d" % (k, len(x["tabs"][k])) for k in FOUR),
           all(same(a["api " + u][1]["tabs"][k], b["api " + u][1]["tabs"][k]) for u in U for k in x["tabs"]) and all(a["api " + u][1]["counts"] == b["api " + u][1]["counts"] for u in U) and all(len(x["tabs"][k]) > 2 for k in ("missed", "again", "due")))
        ok("02 every call of the four lists is on the page once, in one group -- for each login, morning and evening", all(good(b, u) and good(L, u) for u in U), [u for u in U if not good(b, u)])
        S, A = b["groups shivani"], b["groups alisha"]; ks = lambda g: [z["k"] for z in g]; rows = lambda g, k: [r for z in g if z["k"] == k for _h, rs in z["subs"] for r in rs]
        ok("03 Shivani: missed today, earlier days, today's follow-ups, the grace period folded, the older ones folded", ks(S) == ["missed", "missedold", "today", "grace", "older"] and [z["fold"] for z in S] == [False, False, False, True, True], ks(S))
        ok("04 Alisha and Shavez: the missed calls, then the lower groups by name (the first open), today's and the grace period in one folded line", ks(A)[:3] == ["missed", "missedold", "g0"] and ks(A)[-1] == "near" and A[-1]["fold"] and [z["name"] for z in A[2:-1]] == ["Missed follow-ups", "Probable dropout", "Procedure call-back", "Expired"]
           and [z["fold"] for z in A[2:]] == [False, True, True, True, True] and ks(b["groups shavez"]) == ks(A) and not [r for z in A[2:-1] for _h, rs in z["subs"] for r in rs if r["band"] in ("today", "grace")], [z["name"] for z in A])
        ok("05 the reception mobile keeps today's and the grace period; the setting moves a login", ks(b["groups reception"]) == ks(S) and b["turned"][0][2] == "g0" and b["turned"][1][2] == "today", b["turned"])
        mt, mo = rows(S, "missed"), rows(S, "missedold")
        ok("06 today's missed calls and earlier ones never mixed; the untried first, the longest wait first", all(r["day"] == "2026-12-16" for r in mt) and all(r["day"] < "2026-12-16" and r["day_h"] for r in mo) and len(mo) >= 2 and [bool(r.get("tries")) for r in mt] == sorted(bool(r.get("tries")) for r in mt)
           and [r["sort"] for r in mt if not r.get("tries")] == sorted(r["sort"] for r in mt if not r.get("tries")))
        q = [z for z in S if z["k"] == "today"][0]; un, tr = q["subs"][0][1], q["subs"][1][1]; W = {r["name"]: r for r in tr}
        ok("07 today's follow-ups: not called yet, then called and not connected with the time to call again", q["subs"][0][0] == "Not called yet · %d" % len(un) and q["subs"][1][0] == "Called, not connected · %d" % len(tr) and W["Walk <b>7001</b>"]["say"] == "No answer 09:04 · call again now" and W["Walk <b>7001</b>"]["lit"]
           and W["Walk <b>7002</b>"]["say"] == "No answer 11:09 · again from 13:09" and not W["Walk <b>7002</b>"]["lit"] and W["Walk <b>7003</b>"]["say"] == "No answer 08:59, 10:59 · last try from 4pm", [r["say"] for r in W.values()])
        f = y["fig"]; lw = [z for z in A if z["k"] == "g0"][0]
        ok("08 the figures: connected/called/all -- today %s, grace %s, missed follow-ups %s" % ("/".join(map(str, f["today"])), "/".join(map(str, f["grace"])), "/".join(map(str, lw["fig"]))), q["fig"] == f["today"] and all(v[0] <= v[1] <= v[2] for v in f.values()) and f["today"][2] >= q["n"] and lw["fig"][2] >= lw["n"] and lw["fig"][1] >= 1)
        h, ha = b["page shivani"][2], b["page alisha"][2]; cp = panel(h, "calls")
        ok("09 drawn: every row with its Call, names as text, one way back on top, three tabs, Calls first", cp.count('class="bcall"') == sum(1 for z in S for _h, rs in z["subs"] for r in rs[:150] if r["phone"]) and "Walk &lt;b&gt;7001" in cp and "<b>7001</b>" not in h and "s1353bar s1403bar" in h and h.count('role="tab"') == 3 and
           h.index('id="t-calls" aria-controls="p-calls" aria-selected="true"') > 0 and not re.search(r"None|undefined|\{\{|\{%", re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S)))
        ok("10 WhatsApp and Handled today: the same panels, byte for byte", all(panel(a["page " + u][2], k) == panel(b["page " + u][2], k) for u in U for k in ("wa", "mine")) and len(panel(h, "wa")) > 200)
        ok("11 who may open it: as before", b["other"][0] == a["other"][0] == 403 and b["owner"][0] == 200 and "You are seeing Alisha" in b["owner"][2] and b["pick"][0] == 200 and "See the page as each person sees it" in b["pick"][2])
        e = b["empty"]; nf = panel(b["nofu"][2], "calls")
        ok("12 nothing to call is said with a tick; a list that could not be read is said, never a tick", ["missed", 0, "No missed call waiting ✓"] in e and ["today", 0, "Today’s follow-ups are done ✓"] in e and "could not be read" in nf and "are done" not in nf and "Nobody waiting" not in nf)
        s, t = open(old, encoding="utf-8").read(), open(new, encoding="utf-8").read()
        fn = lambda z: {n.name: ast.get_source_segment(z, n) for n in ast.walk(ast.parse(z)) if isinstance(n, ast.FunctionDef)}
        p, q = fn(s), fn(t); ch = sorted(k for k in p if q.get(k) != p[k])
        ok("13 nothing else moved: only %s changed" % ", ".join(ch), ch == ["_staff_page", "build_lists", "page_tabs", "register", "row"], ch)
        x1 = 'sorted((say(r) for r in rows if r["kind"] == "missed")'; m = t.replace(x1, x1.replace('"missed"', '"missed" and not r.get("tries")')); z = run(por, [m], T, wa)
        x2 = 'lower = [], d.get("fig") or {}, calls_lower(key)'; m2 = t.replace(x2, x2.replace("calls_lower(key)", "False")); z2 = run(por, [m2], T, wa)
        ok("14 controls: a tried missed call left out, the lower groups not heard -> both seen", t.count(x1) == 1 and t.count(x2) == 1 and not good(z) and ks(z2["groups alisha"]) != ks(A))
    except Exception as ex:                                         # noqa: BLE001
        ok("the walk ran", False, repr(ex))
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("RESULT S1405 %d/14" % sum(R))

if __name__ == "__main__":
    dump(*sys.argv[2:6]) if sys.argv[1] == "dump" else walk(*[os.path.abspath(x) for x in sys.argv[1:5]])
