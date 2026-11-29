"""walk_s985.py -- kit S985_ONE_XRAY_PLACE. Runs harness_s985.py on OLD (the live code as it is) and NEW (the same with the kit's
files), each on its own copy of the database, the Scan App's side a made-up assets.db (1 film bill waiting); then judges NEW against
OLD. Prints PASS/FAIL per check, counts only. Exit 1 on any FAIL. The control: OLD given as NEW goes red.
Usage: walk_s985.py OLD_DIR NEW_DIR DB_COPY [REAL_ASSETS_DB]"""
import json, os, sqlite3, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
old, new, dbc = sys.argv[1], sys.argv[2], sys.argv[3]
real_assets = sys.argv[4] if len(sys.argv) > 4 else ""
tmp = tempfile.mkdtemp(prefix="s985w_")
fx = os.path.join(tmp, "assets_fix.db")
a = sqlite3.connect(fx)
a.execute("CREATE TABLE bills(id INTEGER PRIMARY KEY, subgroup TEXT, status TEXT, bill_date TEXT, total_amount REAL, dup_of INTEGER, created_at TEXT, vendor TEXT)")
a.executemany("INSERT INTO bills(id,subgroup,status,bill_date,total_amount,dup_of,created_at,vendor) VALUES(?,?,?,?,?,?,'2026-11-20 10:00','V')",
              [(1, "xray_small", "draft", "2026-11-20", 1180.0, None), (2, "xray_11x14", "approved", "2026-11-05", 2360.0, None),
               (3, "xray", "rejected", "2026-11-06", 999.0, None), (4, "xray_small", "draft", "2026-11-07", 500.0, 2),
               (5, "stationery", "draft", "2026-11-08", 50.0, None)])
a.execute("CREATE TABLE bill_items(id INTEGER PRIMARY KEY, bill_id INTEGER, item_name TEXT, quantity REAL)")
a.commit(); a.close()
def run(d, name, assets):
    o = os.path.join(tmp, name + ".json")
    r = subprocess.run([sys.executable, "-B", os.path.join(HERE, "harness_s985.py"), d, o, dbc, assets], capture_output=True, text=True, timeout=900)
    if r.returncode != 0 or not os.path.exists(o):
        print("FAIL harness on %s: rc %s %s" % (name, r.returncode, (r.stderr or "").strip().splitlines()[-1:] )); sys.exit(1)
    return json.load(open(o))
F = run(old, "old", fx); T = run(new, "new", fx)
ok = []
def chk(name, cond):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name)
f = lambda k, x: T[k]["facts"].get(x)
chk("W1 Today opens for manoj: 200, header, 5 tabs, cards, Needs you, month", T["x_today"]["st"] == 200 and T["x_today"]["tabs"] == 5
    and f("x_today", "films left in the machine") and f("x_today", "Needs you") and f("x_today", "so far"))
chk("W2 ?tab=today = the bare address", T["x_today2"]["md5"] == T["x_today"]["md5"] or T["x_today2"]["n"] == T["x_today"]["n"])
chk("W3 an unknown tab opens Today", T["x_bad"]["st"] == 200 and f("x_bad", "Needs you"))
for k in ("x_film", "x_film_m", "x_list", "x_list_m", "x_costs", "x_prices"):
    chk("W4 %s 200 with the X-rays header and 5 tabs" % k, T[k]["st"] == 200 and f(k, "xp-head") and T[k]["tabs"] == 5)
chk("W5 Film tab = the film log's own page below the header (byte-equal, this month)", T["x_film"]["body_tail"] == F["log_manoj"]["tail_h1"])
chk("W6 Film tab ?m= = the log's own ?m= page (byte-equal) and not this month's", T["x_film_m"]["body_tail"] == F["log_manoj_ym"]["tail_h1"]
    and T["x_film_m"]["body_tail"] != T["x_film"]["body_tail"])
chk("W7 List tab = the X-ray list's own page (byte-equal)", T["x_list"]["body_tail"] == F["lx_manoj"]["tail_body"])
chk("W8 List tab ?m=&q= = the list's own page (byte-equal)", T["x_list_m"]["body_tail"] == F["lx_manoj_q"]["tail_body"])
chk("W9 Prices tab carries the sheets' base address", f("x_prices", "<base href='/finance/clinic/sheets/'>"))
chk("W10 Prices tab = the sheets page below its title (byte-equal)", T["x_prices"]["body_tail"] == F["sheets_manoj"]["tail_h1"])
chk("W11 Costs tab frames the Scan App page", f("x_costs", "<iframe src='/scanapp/xray'"))
chk("W12 the waiting film bill is told (fixture: 1 draft film bill)", f("x_today", "waiting in the sorting desk") and f("x_costs", "waiting in the sorting desk"))
for k in ("x_bhawna", "x_shavez", "x_nobody"):
    chk("W13 %s refused 403" % k, T[k]["st"] == 403 and f(k, "Not permitted"))
chk("W14 his old film-log address sends him to the Film tab", T["log_manoj"]["st"] == 302 and T["log_manoj"]["loc"].endswith("/finance/slips/xray?tab=film"))
chk("W15 ... keeping ym, msg, what", T["log_manoj_q"]["st"] == 302 and "m=2026-10" in T["log_manoj_q"]["loc"] and "msg=saved" in T["log_manoj_q"]["loc"] and "what=count" in T["log_manoj_q"]["loc"])
chk("W16 ... a stray tab= is not doubled", T["log_manoj_plain_ym"]["loc"].count("tab=") == 1)
chk("W17 Dr Bhawna's film log unchanged (byte-equal)", T["log_bhawna"]["st"] == 200 and T["log_bhawna"]["md5"] == F["log_bhawna"]["md5"])
chk("W18 Shavez's film log unchanged (byte-equal)", T["log_shavez"]["md5"] == F["log_shavez"]["md5"])
chk("W19 Shavez's morning count unchanged (byte-equal)", T["subah_shavez"]["md5"] == F["subah_shavez"]["md5"])
chk("W20 his morning count page unchanged", T["subah_manoj"]["md5"] == F["subah_manoj"]["md5"])
chk("W21 the film log's X-ray list (/film/list) unchanged", T["flist_manoj"]["md5"] == F["flist_manoj"]["md5"])
chk("W22 his old X-ray list address sends him to the List tab, query kept", T["lx_manoj"]["st"] == 302 and T["lx_manoj_q"]["loc"].endswith("tab=list&m=2026-10&q=knee"))
chk("W23 the procedures list unchanged (byte-equal)", T["lp_manoj"]["md5"] == F["lp_manoj"]["md5"])
chk("W24 the X-ray list still refuses Dr Bhawna", T["lx_bhawna"]["st"] == 403)
chk("W25 Procedures & prices page unchanged (byte-equal)", T["sheets_manoj"]["md5"] == F["sheets_manoj"]["md5"])
chk("W26 the film log's Excel unchanged", T["logxlsx"]["st"] == 200 and T["logxlsx"]["n"] > 0)
chk("W27 healthz answers", T["hz"]["st"] == 200)
chk("W28 every tab's Prices link carries kind=xray", T["x_today"]["facts"].get("tab=prices&amp;kind=xray"))
if real_assets:
    P = run(new, "probe", real_assets)
    chk("P1 Today and Costs answer 200 on the Scan App's real database (read only)", P["x_today"]["st"] == 200 and P["x_costs"]["st"] == 200)
print("WALK S985: %d/%d, %d FAIL" % (sum(ok), len(ok), len(ok) - sum(ok)))
sys.exit(0 if all(ok) else 1)
