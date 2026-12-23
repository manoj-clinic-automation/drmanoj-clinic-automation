#!/usr/bin/env python3
"""walk_s1402.py <old dir> <new dir> <dir with the finance app's four home files> <portal dir (tile_grants.json only)> -- each dir holds portal.py,
staff_register.py, home_frame.py. The real portal.py and staff_register.py as they run, made-up sign-ins, no live store: every status, header and byte of
the old files against the new; and the finance app's 3,640 answers with the old frame against the new one. 'RESULT S1402 n/14'."""
import hashlib, importlib.util, json, os, re, shutil, subprocess, sys, tempfile, types
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
LOGINS = ("bhawna", "sukhveer", "ranjit", "shavez", "darpan", "manoj", "shivani", "alisha", "amir", "bhati", "sandeep", "surendra", "")   # S1566
ROLE = dict(shavez="manager", bhawna="doctor", manoj="doctor"); OFFS = ("", "S1321", "S1332", "S1353", "S1403", "S1421", "S1476")
P = "<!doctype html><html><head><title>%s</title></head><body class='a'>page %s</body></html>"

def extra(app, base):
    from flask import Response, jsonify, make_response
    def any_(k):
        return {"html": lambda: P % ("Forms &amp; <b>papers</b> \n x", "h"), "json": lambda: jsonify(a=1), "404": lambda: make_response(P % ("x", "404"), 404), "nobody": lambda: "<p>none</p>",
                "hasbar": lambda: P % ("x", "<i id=s1353bar></i><i id=s1332bar></i>"), "stream": lambda: Response((c for c in P % ("x", "s")), mimetype="text/html"),
                "upper": lambda: "<HTML><TITLE>Up</TITLE><BODY ID=q>UP</BODY></HTML>", "portalhome": lambda: P % ("x", "Portal Home")}.get(k, lambda: "")()
    app.add_url_rule(base + "/zz/<k>", "zz", any_, methods=["GET", "POST"])
KINDS = ("html", "json", "404", "nobody", "hasbar", "stream", "upper", "portalhome", "empty")

def dump(app_name, code, root, out, frame):
    for n in OFFS[1:]: os.environ[n + "_OFF"] = root + "/off_" + n
    W = {"u": ""}; T = root
    sso = types.ModuleType("clinic_sso"); sso.COOKIE_NAME = "clinic_sso"; sso.clear_cookie_kwargs = lambda: {"path": "/"}; sso.cookie_kwargs = lambda: {"path": "/"}; sys.modules["clinic_sso"] = sso
    cu = types.ModuleType("clinic_users"); cu.DEFAULT_STORE = T + "/none.json"; sys.modules["clinic_users"] = cu; sys.modules["portal_config"] = types.ModuleType("portal_config"); sys.modules.setdefault("gspread", types.ModuleType("gspread"))
    if frame != "-":                                                # never the live one that /root/portal holds
        s = importlib.util.spec_from_file_location("home_frame", frame)
        if frame.endswith("none.py"): sys.modules["home_frame"] = None
        else: m = importlib.util.module_from_spec(s); s.loader.exec_module(m); sys.modules["home_frame"] = m
    D = root + "/" + app_name + "_" + hashlib.md5((code + frame).encode()).hexdigest()[:6]; os.makedirs(D, exist_ok=True)   # alone: the app's other modules are not loaded
    shutil.copy(code + "/" + app_name + ".py", D); shutil.copy(root + "/tile_grants.json", D); os.environ["TILE_GRANTS_FILE"] = D + "/tile_grants.json"
    os.environ.update(SR_DB_PATH=root + "/sr.db", SR_VAULT_DIR=root + "/vault", SR_ATT_DIR=root, SR_PUNCH_CSV=root + "/p.csv", SR_STAFF_MASTER=root + "/m.csv")
    sys.path.insert(0, D); res = {}
    if app_name == "portal":
        import portal as m
        m._usable = lambda: True; m._authed = lambda r: True; m._is_clinic_pc = lambda r: False; m._sso_ready = lambda: W.get("sso", True)
        m._sso_user = lambda r: {"user": W["u"], "role": ROLE.get(W["u"], "staff"), "iat": 1} if W["u"] else None
        for n in OFFS[1:]:
            if hasattr(m, n + "_OFF"): setattr(m, n + "_OFF", root + "/off_" + n)
        paths = ["/portal", "/portal/", "/portal?tiles=1", "/portal/?tiles=1", "/portal?tiles=2", "/portal?all=1", "/portal/login", "/portal/health", "/portal/forms"] + ["/portal/zz/" + k for k in KINDS]
    else:
        import staff_register as m
        m.current_user = lambda r: {"user": W["u"], "role": None, "via": "sso", "caps": {}} if W["u"] else None
        if hasattr(m, "S1355_OFF"): m.S1355_OFF = root + "/off_S1353"
        if hasattr(m, "S1369_OFF"): m.S1369_OFF = root + "/off_S1332"
        paths = ["/register/login", "/register/logout", "/register/nothing"] + ["/register/zz/" + k for k in KINDS]
    extra(m.app, "/" + ("portal" if app_name == "portal" else "register")); m.app.config["PROPAGATE_EXCEPTIONS"] = False
    def put(k, r): b = r.get_data(); res[k] = [r.status_code, sorted((a, v) for a, v in r.headers if a not in ("Date", "Set-Cookie")), len(b), hashlib.md5(b).hexdigest()]
    for o in OFFS + ("nosso",):
        W["sso"] = o != "nosso"
        for n in OFFS[1:]:
            f = root + "/off_" + n
            if os.path.exists(f): os.remove(f)
        if o in OFFS[1:]: open(root + "/off_" + o, "w").close()
        for u in LOGINS:
            W["u"] = u; cl = m.app.test_client()
            for p in paths: put("%s|%s|GET %s" % (o, u, p), cl.get(p))
            put("%s|%s|POST" % (o, u), cl.post(paths[-9])); put("%s|%s|HEAD" % (o, u), cl.head(paths[-9]))
    json.dump(res, open(out, "w"))

def run(app_name, code, root, frame):
    out = root + "/o.json"
    if os.path.exists(out): os.remove(out)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "dump", app_name, code, root, out, frame], cwd=root, env=dict(os.environ, PYTHONHASHSEED="0", TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1"),
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode or not os.path.exists(out): raise RuntimeError(app_name + " " + p.stdout.decode()[-600:])
    return json.load(open(out)), p.stdout.decode()

MUT = (("portal", "Shavez without his home", '"shavez": dict(module="shavez_home", off="S1353"', '"shavezz": dict(module="shavez_home", off="S1353"'),
       ("portal", "the old tiles say 'My home' to the staff", '"Madad", "Naya home")', '"Madad", "My home")'),
       ("portal", "the bar on the portal's sign-in page", 'not_on=("/portal/", "/portal/login", "/portal/logout")', 'not_on=()'),
       ("portal", "a switch not heard", 'return os.path.exists(os.environ.get(name', 'return False and os.path.exists(os.environ.get(name'),
       ("staff_register", "Dr Bhawna without her bar on the register", '    "bhawna": _REG_LAB,\n', ''),
       ("staff_register", "the bar printed on paper", 'under=("/",), not_on=_REG, paper=True)', 'under=("/",), not_on=_REG)'))

def walk(old, new, fin, pd):
    R = []; root = tempfile.mkdtemp(prefix="s1402w_")
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:300]))
    try:
        shutil.copy(pd + "/tile_grants.json", root); F = new + "/home_frame.py"; src = open(F, encoding="utf-8").read()
        A = {a: run(a, old, root, "-")[0] for a in ("portal", "staff_register")}; B = {a: run(a, new, root, F)[0] for a in A}
        d = {a: [k for k in A[a] if A[a][k] != B[a].get(k)] for a in A}
        ok("01 the portal: %d answers equal (eleven logins, the switches, no sign-in; status, headers, bytes)" % len(A["portal"]), not d["portal"] and len(A["portal"]) == len(B["portal"]), d["portal"][:6])
        ok("02 the staff register: %d answers equal" % len(A["staff_register"]), not d["staff_register"] and len(A["staff_register"]) == len(B["staff_register"]), d["staff_register"][:6])
        p, r = A["portal"], A["staff_register"]; loc = lambda k: dict(map(tuple, p[k][1])).get("Location")
        ok("03 what was compared is real: the homes opened, the owner's folded tiles, the line back, the bars", all(p["|%s|GET /portal" % u][0] == 302 and loc("|%s|GET /portal" % u) == "/finance/mine" for u in ("bhawna", "sukhveer", "ranjit", "shavez"))
           and p["|manoj|GET /portal"][0] == 200 and p["|manoj|GET /portal"][2] > 20000 and p["|shavez|GET /portal?tiles=1"][0] == 200 and p["|shavez|GET /portal?tiles=1"] != p["S1353|shavez|GET /portal?tiles=1"]
           and p["|shavez|GET /portal/zz/html"][2] > 1500 and r["|ranjit|GET /register/zz/html"][2] > 500 and r["|shavez|GET /register/zz/html"][2] > 1500 and r["|shivani|GET /register/zz/html"][2] < 200)
        import walk_s1401 as L
        fr = tempfile.mkdtemp(prefix="s1402f_")
        try: L.make(fr); a, _ = L.run(fin, old + "/home_frame.py", fr, fr + "/a.json"); b, _ = L.run(fin, F, fr, fr + "/b.json")
        finally: shutil.rmtree(fr, ignore_errors=True)
        x = [k for k in a if a[k] != b.get(k)]; ok("04 the finance app: %d answers equal, the old frame against the new" % len(a), not x and len(a) == len(b) > 3000, x[:5])
        for i, (app, n, y, z) in enumerate(MUT):
            if src.count(y) != 1: ok("%02d control: %s" % (i + 5, n), False, "the line is not there (%d)" % src.count(y)); continue
            f = root + "/mut%d.py" % i; open(f, "w", encoding="utf-8").write(src.replace(y, z)); m, _ = run(app, new, root, f)
            ok("%02d control: %s -> seen" % (i + 5, n), any(A[app][k] != m.get(k) for k in A[app]), "NOT seen")
        m, say = run("portal", new, root, root + "/none.py")
        ok("11 no frame: every login gets the tiles, the owner's the same as ever, said once", all(m["|%s|GET /portal" % u][0] == 200 for u in ("shavez", "bhawna", "ranjit")) and m["|manoj|GET /portal"] == p["|manoj|GET /portal"] and say.count("NOT loaded") == 1, say[-200:])
        m, say = run("staff_register", new, root, root + "/none.py")
        ok("12 no frame: the register's pages as they are, no bar, said once", m["|shavez|GET /register/zz/html"] == r["|shivani|GET /register/zz/html"] and say.count("NOT loaded") == 1)
        t = open(new + "/portal.py", encoding="utf-8").read(); s = open(new + "/staff_register.py", encoding="utf-8").read()
        ok("13 one home, one way: no bar and no list of who has a home is written in the portal or the register any more", t.count('app.view_functions["home"] =') == 1 and t.count("def _home_blocks(") == 1 and "S1353_USERS" not in t + s and "s1353bar" not in t + s and "S1369_USERS" not in s)
        o = open(old + "/portal.py", encoding="utf-8").read(); so = open(old + "/staff_register.py", encoding="utf-8").read()
        ok("14 nothing else moved: every other function of the two files is there, word for word", all((lambda f1, f2: not [k for k in f1 if k not in f2 or f1[k] != f2[k]])(*[{k: v for k, v in fn(z).items() if not re.match(r"_s1321|_s1332|_s1353|_s1397_h|_s1355|_s1369_bar|_home_blocks|_s1110_english", k)} for z in pair]) for pair in ((o, t), (so, s))))
    except Exception as ex:                                         # noqa: BLE001
        ok("the walk ran", False, repr(ex))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print("RESULT S1402 %d/14" % sum(R))

def fn(text):
    import ast
    L = text.split("\n"); return {n.name: "\n".join(L[n.lineno - 1:n.end_lineno]) for n in ast.walk(ast.parse(text)) if isinstance(n, ast.FunctionDef)}

if __name__ == "__main__":
    dump(*sys.argv[2:7]) if sys.argv[1] == "dump" else walk(*[os.path.abspath(x) for x in sys.argv[1:5]])
