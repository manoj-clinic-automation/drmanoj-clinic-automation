#!/usr/bin/env python3
"""walk_s1555.py <kit dir> <portal code dir> <finance code dir> [old] -- S1555 on a made-up root: a made-up phone that RUNS the macro file as MacroDroid does
(its shell lines in a real shell, its posts through the portal's own doors). No live file, no network. 'old' = the CONTROL: the files before this kit (must go RED)."""
import copy, datetime as dt, importlib.util, json, os, re, shutil, sqlite3, subprocess, sys, tempfile, time
KIT, LIVE, FIN, OLD = sys.argv[1], sys.argv[2], sys.argv[3], len(sys.argv) > 4 and sys.argv[4] == "old"
R = tempfile.mkdtemp(prefix="s1551w_"); P = R + "/portal"; os.makedirs(P); E = os.environ
for f in os.listdir(LIVE):
    if f.endswith(".py") and "BACKUP" not in f: shutil.copy(LIVE + "/" + f, P)
PK = R + "/pc_kits.py"; shutil.copy((FIN if OLD else KIT) + "/pc_kits.py", PK)
if not OLD:
    shutil.copy(KIT + "/phone_copy.py", P)
E.update(CLINIC_SSO_SECRET="walk-secret", CLINIC_USERS_FILE=P + "/clinic_users.json", PHONE_DESK_DB=P + "/phone_desk.db", PHONE_REC_DB=P + "/phone_rec.db", PHONE_REC_DIR=P + "/recs", PHONE_COPY_DB=P + "/phone_copy.db", PHONE_COPY_PY=P + "/phone_copy.py",
         S1536_OFF=R + "/S1536", S1551_OFF=R + "/S1551", CC_CONSOLE_DB=R + "/cons.db", FINANCE_DB=R + "/fin.db", CALLS_FRESH_DB=R + "/no3", PORTAL_CALL_RULES_DB=R + "/rules.db", SR_STAFF_MASTER=R + "/staff.csv", SR_PUNCH_CSV=R + "/punches.csv",
         SIGNIN_LOG_DB=P + "/signin.db", PRESENCE_SILENCE_STATE=R + "/silence.json", S1533_OFF=R + "/S1533", SR_DB_PATH=R + "/none.db", RING_PORTAL_DIR=P, TZ="Asia/Kolkata", PC_KITS_ROOT=R + "/kits", PC_KIT_LOG=R + "/log.txt", PHONE_KITS_ROOT=R + "/kits/macrodroid", PC_KIT_CODES=R + "/codes.json")
shutil.copy(LIVE + "/tile_grants.json", P); E["TILE_GRANTS_FILE"] = P + "/tile_grants.json"
sys.path.insert(0, P); sys.dont_write_bytecode = True
open(E["SR_STAFF_MASTER"], "w").write("user_id,name,active,wd_start,wd_end,sun_start,sun_end\n"); open(E["SR_PUNCH_CSV"], "w").write("user_id,datetime\n")
json.dump({"agents": {}}, open(P + "/ring_agents.json", "w"))
bad, n = [], 0
def ok(c, w):
    global n
    n += 1
    if not c: bad.append(w); print("   RED  " + w)
SUP = "madeupsupplierkey-0000-zz"; BANK = "madeup-bank-key-0000-yy"; E["BANK_SMS_KEY_FILE"] = R + "/bank.key"; open(R + "/bank.key", "w").write(BANK + "\n")
def db(q, *a, many=False):
    c = sqlite3.connect(E["FINANCE_DB"]); c.execute(q, a); c.commit(); c.close()
db("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT)"); db("INSERT INTO setting VALUES ('supplier_msg.phone_token', ?)", SUP)
db("CREATE TABLE supplier_msg (kind, status, sent_by, sent_at, queued_at)")
B = "https://followup.dr-manoj.in"

class Phone:
    """MacroDroid, as far as this macro needs it."""
    def __init__(s, web, private=True, d="/phone"):
        s.web, s.private, s.d = web, private, R + d; s.priv, s.up = s.d + "/data", s.d + "/Recordings"
        for x in (s.priv + "/files/AutoBackup", s.priv + "/cache", s.up, s.d + "/bin"): os.makedirs(x, exist_ok=True)
        s.apps, s.acc, s.posts, s.calls = ["com.whatsapp.w4b", "com.arlosoft.macrodroid"], "com.x/.y:com.arlosoft.macrodroid/com.arlosoft.macrodroid.triggers.services.MacroDroidAccessibilityServiceJellyBean", [], 0
        for name, t in (("getprop", 'echo "MADE-UP-1"'), ("pm", "cat %s/apps" % s.d)):
            open(s.d + "/bin/" + name, "w").write("#!/bin/sh\n" + t + "\n"); os.chmod(s.d + "/bin/" + name, 0o755)
    def real(s, t): return t.replace("/data/data/com.arlosoft.macrodroid", s.priv).replace("/storage/emulated/0/Recordings", s.up).replace("/storage/emulated/0/Android/media", s.d + "/media")
    def run(s, mac):
        v = {x["m_name"]: "" for x in mac["macro"]["localVariables"]}; stack = []
        open(s.d + "/apps", "w").write("".join("package:%s\n" % a for a in s.apps))
        for a in mac["macro"]["m_actionList"]:
            k = a["m_classType"]
            if k == "IfConditionAction":
                q = a["m_constraintList"][0]; stack.append((not stack or stack[-1]) and q["m_stringValue"] in v[q["m_variable"]["m_name"]]); continue
            if k == "EndIfAction": stack.pop(); continue
            if stack and not stack[-1]: continue
            if k == "ShellScriptAction":
                assert not re.search(r"[\[\]{}\\]", a["m_script"]), "MacroDroid's own signs in a script"
                subprocess.run(["sh", "-c", s.real(a["m_script"])], env=dict(E, PATH=s.d + "/bin:" + E["PATH"]), timeout=30, capture_output=True); continue
            c = a["requestConfig"]; s.calls += 1
            if c["contentBodySource"] == 1:
                f = s.real(c["allFilesAccessPath"])
                if not os.path.isfile(f) or (f.startswith(s.priv) and not s.private): v[c["responseVariableName"]] = ""; continue
                b = open(f, "rb").read()
            else: b = c["contentBodyText"].replace("{setting_secure=enabled_accessibility_services}", s.acc).encode()
            r = s.web.post(c["urlToOpen"].replace(B, ""), query_string={x["paramName"]: x["paramValue"] for x in c["queryParams"]}, data=b, headers={x["paramName"]: x["paramValue"] for x in c["headerParams"]}, content_type=c["contentType"], base_url=B)
            s.posts.append((c["urlToOpen"].rsplit("/", 1)[1], r.status_code)); v[c["responseVariableName"]] = r.get_data(as_text=True)
    def live(s, j, extra=()):
        """MacroDroid's own live files, one to a macro, and the .backup beside each."""
        d = s.priv + "/files/macros"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        for i, m in enumerate(j["macroList"]):
            open("%s/-%d" % (d, 7488798401065093044 + i), "w").write(json.dumps(m, separators=(",", ":"), ensure_ascii=False)); open("%s/-%d.backup" % (d, 7488798401065093044 + i), "w").write("{old")
        for n_, b in extra: open(d + "/" + n_, "w").write(b)
    def media(s, *names):
        shutil.rmtree(s.d + "/media", ignore_errors=True)
        for x in names: os.makedirs(s.d + "/media/" + x)
    def backup(s, j, name="MacroDroid_1.mdr", age=0):
        f = s.priv + "/files/AutoBackup/" + name; open(f, "w").write(json.dumps(j)); t = time.time() - age; os.utime(f, (t, t))

def export(host_key, clinic, copyk):
    var = lambda name, val: dict(m_name=name, m_type=2, m_stringValue=val, m_intValue=7, m_booleanValue=True, m_decimalValue=1.5, dictionary=dict(entries=[dict(key="k", variable="MADE UP PATIENT")]), isLocalVar=True)
    req = lambda key, url: dict(m_classType="HttpRequestAction", requestConfig=dict(urlToOpen=url, headerParams=[dict(paramName="X-Phone-Token", paramValue=key), dict(paramName="Accept", paramValue="text/html")], queryParams=[], clientCertPassword="", basicAuthPassword="hidden-pass"))
    mk = lambda name, acts, **k: dict(m_name=name, m_enabled=True, lastEditedTimestamp=1, m_actionList=acts, m_triggerList=[], localVariables=[var("resp", "MADE UP PATIENT")], **k)
    return dict(exportFormat=2, exportAppVersion=5, timestamp=1797900000000, drawerTextSize=14, smtpServerConfig=dict(password="mailpass", username=""), variables=[var("g", "MADE UP PATIENT")], macroList=[
        mk("Sanjeevni Whatsapp", [req(host_key, B + "/finance/api/supplier-msg/next"), req("a-stranger-key-77", B + "/z")]), mk("Clinic phone", [req(clinic, B + "/x"), dict(m_classType="ShellScriptAction", m_script="curl -H 'X-Phone-Token: %s' x" % clinic)]), mk("Clinic setup copy", [req(copyk, B + "/y")])])

def run():
    import clinic_users as U
    U.DEFAULT_STORE = E["CLINIC_USERS_FILE"]; U.save_store(U.DEFAULT_STORE, {"epoch": 1, "roles": list(U.DEFAULT_ROLES), "users": {}})
    for u, r in (("manoj", "doctor"), ("shivani", "reception")):
        r in U.load_store(U.DEFAULT_STORE)["roles"] or U.add_role(U.DEFAULT_STORE, r); U.add_user(U.DEFAULT_STORE, u, r, "pw-" + u + "-1")
    import portal as M, phone_desk as D, phone_rec as Q
    clock = [dt.datetime(2026, 12, 22, 19, 30)]; D.now = Q.now = lambda: clock[0]
    def at(s): clock[0] = dt.datetime.strptime("2026-" + s, "%Y-%m-%d %H:%M")
    def client(u=None):
        c = M.app.test_client()
        if u: c.post("/portal/login", data={"user": u, "password": "pw-" + u + "-1"}, base_url=B)
        return c
    o, s, p, web = client("manoj"), client("shivani"), client(), client()
    code = o.post("/portal/phone/owner/api", json={"act": "code"}, headers={"X-Desk": "1"}, base_url=B).get_json()["said"]
    ok(p.post("/portal/phone/setup", data={"c": code}, base_url=B).status_code == 302, "the made-up phone is the reception phone")
    r = p.get("/portal/phone/copy", base_url=B); ok(r.status_code == 200 and "Clinic_setup_copy_2.macro" in r.get_data(as_text=True), "the page opens on the phone")
    import phone_copy as K
    pushed, K.now = [], lambda: clock[0]
    import ring_common as RC; RC.push_user = lambda u, m: (pushed.append((u, m)), (1, 1))[1]
    ph = K.RECEPTION
    for c, w in ((o, "/portal/phone/copy/fold"), (s, "/portal")): ok(c.get("/portal/phone/copy", base_url=B).headers.get("Location", "").endswith(w), "another browser is sent away")
    ok(s.get("/portal/phone/copy/file", base_url=B).status_code == 403 and s.get("/portal/phone/copy/state", base_url=B).status_code == 403, "staff cannot take the macro or read the state")
    ok(s.post("/portal/phone/copy/owner", json=dict(act="now", phone=ph), headers={"X-Desk": "1"}, base_url=B).status_code == 403, "nor press his buttons")
    for d in ("ask", "report", "put"): ok(web.post("/portal/phone/copy/" + d, data=b"x", base_url=B).status_code == 401 and web.post("/portal/phone/copy/" + d, data=b"x", headers={"X-Phone-Token": SUP}, base_url=B).status_code == 401, "no door without its own key: " + d)
    mac = json.loads(p.get("/portal/phone/copy/file", base_url=B).get_data(as_text=True)); keyc = mac["macro"]["m_actionList"][0]["requestConfig"]["headerParams"][0]["paramValue"]
    ref = json.loads(Q.macro_file(B, "t"))["macro"]; shape = lambda a: {k for k in a if k != "m_constraintList"}
    have = {a["m_classType"]: a for a in ref["m_actionList"]}
    ok(set(mac["macro"]) == set(ref) and all(a["m_classType"] in have and shape(a) == shape(have[a["m_classType"]]) for a in mac["macro"]["m_actionList"]), "every part has the shape of 'Clinic phone', which that phone took in")
    ok(all(set(a["requestConfig"]) == set(have["HttpRequestAction"]["requestConfig"]) for a in mac["macro"]["m_actionList"] if "requestConfig" in a) and set(mac["macro"]["m_triggerList"][0]) == set(ref["m_triggerList"][0]), "and its posts and its trigger")
    D_ = D.current(); clinic = Q.token_of(D_); ok(keyc not in (clinic, SUP) and len(keyc) == 64, "a key of its own")
    F = Phone(web); X = export(SUP, clinic, keyc); F.backup(X); F.backup(dict(X, macroList=X["macroList"][:1]), "MacroDroid_0.mdr", 90000)
    st = lambda: o.get("/portal/phone/copy/state", base_url=B).get_json()
    rows = lambda: K.con().execute("SELECT * FROM copy ORDER BY id").fetchall()
    # ---- the first copy
    F.run(mac); j = st()
    ok(j["got"] and j["names"] == ["Sanjeevni Whatsapp", "Clinic phone", "Clinic setup copy"] and j["way"] == "1" and len(rows()) == 1, "the first copy, the newest backup, by the private road (%s)" % F.posts)
    ok(j["model"] == "MADE-UP-1" and "com.whatsapp.w4b" in j["apps"] and any("MacroDroid_1.mdr" in x for x in j["files"]) and j["acc"] == "1", "and what is on the phone")
    ok(not os.listdir(F.up) and not os.path.exists(F.priv + "/files/clinic_setup_copy.txt"), "nothing is left lying on the phone")
    blob = open(E["PHONE_COPY_DB"], "rb").read(); ok(not any(x.encode() in blob for x in (SUP, clinic, keyc, "MADE UP PATIENT", "mailpass", "hidden-pass", "a-stranger-key-77")), "no key, no password and no stored value in the store")
    ok(oct(os.stat(E["PHONE_COPY_DB"]).st_mode)[-3:] == "600" and not pushed, "the store is closed to others; a first copy tells nothing")
    pj = p.get("/portal/phone/copy/state", base_url=B).get_json(); ok(pj["got"] and "files" not in pj and "apps" not in pj, "the phone's own page: three ticks, no list")
    # ---- the clock
    k = F.calls; at("12-22 19:45"); F.run(mac); ok(F.calls == k + 1 and len(rows()) == 1, "not due: one short question, nothing sent")
    at("12-23 02:15"); k = F.calls; F.run(mac); ok(F.calls == k + 1, "before 02:30: not due"); at("12-23 02:45"); F.run(mac); ok(st()["got"] == "2026-12-23 02:45:00" and len(rows()) == 1, "the night's copy: the same set-up, only the date moves")
    # ---- what MacroDroid moves by itself is no change
    Y = copy.deepcopy(X); Y["timestamp"] += 9; Y["macroList"][0]["lastEditedTimestamp"] = 99; Y["macroList"][1]["localVariables"][0]["m_stringValue"] = "ANOTHER NAME"; F.backup(Y, "MacroDroid_2.mdr", -5)
    at("12-24 02:45"); F.run(mac); ok(len(rows()) == 1 and not pushed, "a new date or a stored value is no change")
    # ---- a change by hand
    Y["macroList"][0]["m_actionList"][0]["requestConfig"]["urlToOpen"] += "?x=2"; Y["macroList"][1]["m_enabled"] = False; F.backup(Y, "MacroDroid_3.mdr", -10)
    at("12-25 02:45"); F.run(mac); ok(len(rows()) == 2 and not pushed, "a change by hand is saved; nobody is woken at night")
    at("12-25 08:00"); F.run(mac); F.run(mac); ok(len(pushed) == 1 and pushed[0][0] == "manoj" and "‘Clinic phone’ was switched OFF" in pushed[0][1]["body"] and "‘Sanjeevni Whatsapp’ was changed" in pushed[0][1]["body"], "told to him once, in the morning, by name")
    # ---- the other road
    F.private = False; Y["macroList"].append(dict(copy.deepcopy(Y["macroList"][0]), m_name="New one")); F.backup(Y, "MacroDroid_4.mdr", -15); at("12-26 02:45"); F.posts.clear(); F.run(mac)
    ok(len(rows()) == 3 and st()["way"] == "2" and not os.listdir(F.up), "the private road shut: the shared folder, and it is cleared (%s)" % F.posts); F.private = True
    # ---- trouble
    shutil.rmtree(F.priv + "/files/AutoBackup"); os.makedirs(F.priv + "/files/AutoBackup"); at("12-27 02:45"); k = F.calls
    for i in range(9): clock[0] += dt.timedelta(minutes=15); F.run(mac)
    ok(F.calls - k == 6 * 5 + 3 and "no backup of its own" in st()["note"] and len(rows()) == 3, "no backup on the phone: six tries, then quiet, said, and the last copy stays (%d)" % (F.calls - k))
    act = lambda **b: o.post("/portal/phone/copy/owner", json=dict(b, phone=ph), headers={"X-Desk": "1"}, base_url=B).status_code
    ok(act(act="now") == 200, "'Copy now' is taken")
    for i in range(8): clock[0] += dt.timedelta(minutes=15); F.run(mac)
    ok(not st()["waiting"], "a press that never comes through ends by itself")
    F.backup(Y, "MacroDroid_5.mdr"); at("12-28 02:45"); F.run(mac); ok(st()["got"].startswith("2026-12-28") and not st()["note"], "and the next night is not stopped by it")
    for raw, w in ((b"{bad", "broken"), (b'{"macroList": []}', "empty"), (b'{"a": 1}', "strange")):
        r = web.post("/portal/phone/copy/put?w=1", data=raw, headers={"X-Phone-Token": keyc}, base_url=B); ok(r.status_code == 400 and len(rows()) == 3, "a %s backup is not kept" % w)
    ok(web.post("/portal/phone/copy/put?w=1", data=b"x" * (3 * 1024 * 1024 + 9), headers={"X-Phone-Token": keyc}, base_url=B).status_code == 400, "nor one that is too large")
    for i in range(12): Y["drawerTextSize"] = 20 + i; K.take(K.con(), ph, json.dumps(Y).encode(), {SUP: "{{PHONE_TOKEN}}", clinic: "{{CLINIC_PHONE_KEY}}", keyc: "{{COPY_KEY}}"}, clock[0])
    ok(len(rows()) == 10, "the last ten are kept")
    ok(K.differs(X, dict(X, drawerTextSize=99)) == "MacroDroid's own settings were changed" and K.differs(X, dict(X, macroList=X["macroList"][1:])) == "‘Sanjeevni Whatsapp’ was removed" and K.differs(X, X) == "", "the words of a change")
    # ---- the file of 'Set up this phone again'
    raw, miss = K.restore(ph, lambda w: SUP); T = json.loads(raw or b"{}") ; ok(miss == ["a key this server does not know"], "a password this server does not know: the copy is not handed out as whole (%s)" % miss)
    for m in Y["macroList"]:
        for a in m["m_actionList"]:
            if "requestConfig" in a: a["requestConfig"]["basicAuthPassword"] = ""
        m["m_actionList"] = [a for a in m["m_actionList"] if not a.get("requestConfig", {}).get("urlToOpen", "").endswith("/z")]
    F.backup(Y, "MacroDroid_6.mdr", -30); act(act="now"); at("12-28 09:00"); F.run(mac); raw, miss = K.restore(ph, lambda w: SUP); T = json.loads(raw)
    ok(not miss and [m["m_name"] for m in T["macroList"]] == ["Sanjeevni Whatsapp", "New one"] and T["macroList"][0]["m_actionList"][0]["requestConfig"]["headerParams"][0]["paramValue"] == SUP and "{{" not in raw.decode(), "the file: the phone's own macros with the live key; the server-made ones stay out")
    # ---- his page
    sp = importlib.util.spec_from_file_location("pc_kits_w", PK); W = importlib.util.module_from_spec(sp); sp.loader.exec_module(W)
    import flask
    kd = R + "/kits/macrodroid/" + ph; os.makedirs(kd); open(kd + "/macros.template.mdr", "w").write('{"packed": "{{PHONE_TOKEN}}"}'); open(kd + "/KIT_INFO.txt", "w").write("version=packed one\npacked=21-Nov-2026\ntemplate_md5=%s\n" % W._md5(kd + "/macros.template.mdr"))
    app = flask.Flask("w"); W.init(app, lambda: sqlite3.connect(E["FINANCE_DB"]), lambda *a, **k: ({"user": "manoj"}, None), lambda *a, **k: []); w = app.test_client()
    page = lambda: w.get("/finance/pcs").get_data(as_text=True)
    if W._s1551(): W._s1551().now = lambda: clock[0]
    t = page(); ok("Checked: " in t and "WhatsApp Business: Chat backup is on" in t and "Macros copied from the phone: Sanjeevni Whatsapp" in t, "his card has the checked lines")
    ok(all(x in t for x in ("Lock screen", "MyOperator app", "Text-to-speech", "only WhatsApp on the phone")), "and the four lines it did not have")
    ok("The file below is a copy taken" in t and t.count("The file below is a copy taken") == 1, "his Fold's card is as it was; the reception mobile's old sentence is gone")
    hands = lambda: {l["k"]: l for l in K.card(ph)["lines"] if l["k"]}; line = lambda x: [l for l in K.card(ph)["lines"] if x in l["t"]][0]
    ok(set(hands()) == {"wabackup", "contacts", "myoperator", "hindivoice"} and all(l["s"] == "n" for l in hands().values()), "four lines wait for his look; what the phone tells by itself has no button")
    ok(line("only WhatsApp")["s"] == "y", "one WhatsApp, read from the phone"); F.apps.append("com.whatsapp"); act(act="now"); at("12-28 09:15"); F.run(mac); ok(line("only WhatsApp")["s"] == "old" and "the other WhatsApp" in line("only WhatsApp")["w"], "a second WhatsApp is said")
    ok(act(act="hand", k="wabackup") == 200 and hands()["wabackup"]["s"] == "y" and "28-Dec" in hands()["wabackup"]["w"], "'Checked today' is kept with its date")
    ok(act(act="hand", k="zzz") == 400 and o.post("/portal/phone/copy/owner", json=dict(act="now", phone=ph), base_url=B).status_code == 400, "an unknown line, or a post without the page's own header, is refused")
    clock[0] += dt.timedelta(days=91); ok(hands()["wabackup"]["s"] == "old" and line("Macros copied")["s"] == "old", "after 90 days: check again; a phone not heard is said"); clock[0] -= dt.timedelta(days=91)
    ok(line("Supplier WhatsApp")["s"] == "n", "no supplier WhatsApp yet: not confirmed"); db("INSERT INTO supplier_msg VALUES ('check','sent','reception-phone','2026-12-28T09:01:12','x')"); ok(line("Supplier WhatsApp")["s"] == "y" and "28-Dec 09:01" in line("Supplier WhatsApp")["w"], "one sent by itself proves the lock and the permissions")
    F.acc = "com.x/.y"; at("12-28 09:30"); F.run(mac); ok(line("accessibility")["s"] == "old" and "OFF" in line("accessibility")["w"], "its accessibility switched off is said"); F.acc = "{setting_secure=enabled_accessibility_services}"; at("12-28 09:45"); F.run(mac); ok("09:30" in line("accessibility")["w"], "a phone that does not tell it changes nothing")
    r = w.post("/finance/pcs/phone/" + ph); ok(r.status_code == 200 and SUP in r.get_data(as_text=True) and "New one" in r.get_data(as_text=True), "the button gives the phone's own last copy")
    if E.get("WALK_DUMP"): open(E["WALK_DUMP"] + "/card.html", "w").write(page()); open(E["WALK_DUMP"] + "/phone.html", "w").write(K.PAGE)
    W._COPY["m"] = None; r = w.post("/finance/pcs/phone/" + ph); t = page(); ok('"packed"' in r.get_data(as_text=True) and "Checked: " not in t and "packed 21-Nov-2026" in t, "phone_copy away: the card and the file as before")
    # ---- S1552: the live files, as on the phone (19:38 on 22-Dec)
    W._COPY.clear(); W._s1551().now = lambda: clock[0]
    shell = dict(exportFormat=2, drawerTextSize=14, macroList=[X["macroList"][0]]); open(kd + "/macros.template.mdr", "w").write(json.dumps(K.scrub(shell, {SUP: "{{PHONE_TOKEN}}"})).replace("a-stranger-key-77", "x"))
    c_ = K.con(); c_.execute("DELETE FROM copy"); c_.execute("DELETE FROM kv"); c_.close(); pushed.clear(); F.posts.clear()
    Z = dict(macroList=copy.deepcopy(Y["macroList"][:3])); Z["macroList"][0]["m_description"] = "a line that says #clinic-macro-file\n#clinic-macro-file\nin words"; F.live(Z); F.pm = None; F.apps = []; F.media("com.whatsapp.w4b", "org.other"); at("12-29 02:45"); F.run(mac); j = st()
    ok(j["names"] == ["Clinic phone", "Clinic setup copy", "Sanjeevni Whatsapp"] and j["chosen"].endswith("/files/macros") and j["way"] == "1", "the live files are taken, not the old backup, and no .backup (%s %s)" % (j["names"], j["note"]))
    blob = "".join(r["body"] for r in rows()); ok(not any(x in blob for x in (SUP, clinic, keyc, "MADE UP PATIENT")), "their keys and stored values are out")
    ok(j["media"] == ["com.whatsapp.w4b"] and j["apps"] is None and line("only WhatsApp")["s"] == "y" and not line("only WhatsApp")["k"], "WhatsApp Business alone, by the folders, when the phone does not list its apps")
    F.media("com.whatsapp.w4b", "com.whatsapp"); Z["macroList"].reverse(); F.live(Z); act(act="now"); at("12-29 09:00"); F.run(mac); ok(line("only WhatsApp")["s"] == "old", "the other WhatsApp's folder is said"); ok(len(rows()) == 1 and not pushed, "another order of the files is no change")
    raw, miss = K.restore(ph, lambda w: SUP); T = json.loads(raw or b"{}"); ok(not miss and T.get("exportFormat") == 2 and [m["m_name"] for m in T["macroList"]] == ["Sanjeevni Whatsapp"] and SUP in raw.decode() and K.card(ph)["usable"], "the file for a new phone: the live macros inside the phone's own export (%s)" % miss)
    F.live(Z, [("-99", '{"m_name": "half wri')]); at("12-30 02:45"); F.run(mac); ok(len(rows()) == 1 and "not readable" in st()["note"] and not pushed, "a file half written: nothing is kept, nothing is called removed (%s)" % st()["note"][20:])
    Z["macroList"] = [m for m in Z["macroList"] if m["m_name"] != "Sanjeevni Whatsapp"]; F.live(Z); at("12-30 09:00"); F.run(mac); F.run(mac); ok(len(rows()) == 2 and len(pushed) == 1 and "‘Sanjeevni Whatsapp’ was removed" in pushed[0][1]["body"], "a macro deleted on the phone is told")
    shutil.rmtree(F.priv + "/files/macros"); act(act="now"); at("12-30 10:00"); F.run(mac); ok(st()["chosen"].endswith(".mdr"), "no live files: a backup, when there is one")
    raw, miss = b"", ["x"]; os.remove(kd + "/macros.template.mdr"); K.take(K.con(), ph, (K.MARK + "\n" + json.dumps(Y["macroList"][0])).encode(), {SUP: "{{PHONE_TOKEN}}"}, clock[0]); ok(K.restore(ph, lambda w: SUP)[1] == ["the export to put the macros back in"] and not K.card(ph)["usable"], "without that export: not handed out")
    # ---- S1553: a new version of MacroDroid adds empty fields; the Fold
    os.makedirs(kd, exist_ok=True); open(kd + "/macros.template.mdr", "w").write(json.dumps(K.scrub(shell, {SUP: "{{PHONE_TOKEN}}"})))
    c_ = K.con(); c_.execute("DELETE FROM copy"); c_.execute("DELETE FROM kv WHERE k<>'word'"); c_.close(); pushed.clear()
    Z = dict(macroList=copy.deepcopy(Y["macroList"][:3])); F.live(Z); at("12-31 02:45"); F.run(mac); a0 = rows()[0]["at"]
    for m in Z["macroList"]:
        m.update(isPinned=True, exportedSharedScenes=[], newThing=dict(keys=[]))
        for a in m["m_actionList"]: a.update(m_comment="", constraintsCollapsed=True, contextClick=False, m_new=0)
    F.live(Z); at("12-31 09:00"); act(act="now"); F.run(mac); F.run(mac); ok(len(rows()) == 1 and rows()[0]["at"] == a0 and "newThing" in rows()[0]["body"] and not pushed and not K.card(ph)["changes"], "fields a new version adds, empty or off: no change, nobody told; the newest writing is kept")
    Z["macroList"][0]["m_actionList"][0]["m_new"] = 1; F.live(Z); act(act="now"); F.run(mac); F.run(mac); ok(len(rows()) == 2 and len(pushed) == 1 and pushed[0][1]["title"].startswith("Reception mobile"), "one of them switched on by hand: told"); pushed.clear()
    fp = K.FOLD; ok("Your phone (Fold)" in o.get("/portal/phone/copy/fold", base_url=B).get_data(as_text=True) and all(x.get("/portal/phone/copy/fold", base_url=B).status_code == 302 for x in (s, p, client())), "the Fold's page: his login alone")
    ok([x.get("/portal/phone/copy/file?p=fold", base_url=B).status_code for x in (s, p, client())] == [403] * 3 and [x.get("/portal/phone/copy/state?p=fold", base_url=B).status_code for x in (s, p)] == [403] * 2, "its macro and its state too")
    get_f = lambda: json.loads(o.get("/portal/phone/copy/file?p=fold", base_url=B).get_data(as_text=True)); mf = get_f(); kf = mf["macro"]["m_actionList"][0]["requestConfig"]["headerParams"][0]["paramValue"]
    ok(kf not in (keyc, clinic, SUP, BANK, "") and get_f()["macro"]["m_actionList"][0]["requestConfig"]["headerParams"][0]["paramValue"] == kf, "a key of its own, the same at every download")
    ok("Recordings/clinic_setup_list" not in json.dumps(mf) and "Recordings/clinic_setup_list" in json.dumps(json.loads(p.get("/portal/phone/copy/file", base_url=B).get_data(as_text=True))), "its list stays in MacroDroid's own folder; the reception mobile's macro is as it was")
    sms = lambda name: dict(m_name=name, m_enabled=True, m_GUID=5, m_actionList=[dict(m_classType="HttpRequestAction", requestConfig=dict(urlToOpen=B + "/finance/api/bank-sms", headerParams=[dict(paramName="X-Bank-Sms-Key", paramValue=BANK)], queryParams=[dict(paramName="{sms_message}", paramValue="{sms_message}")]))], m_triggerList=[], localVariables=[])
    G = Phone(client(), d="/fold"); G.live(dict(macroList=[sms("Bank SMS to Clinic Server"), sms("Bank SMS 2"), dict(sms("Clinic setup copy"), m_actionList=[dict(m_classType="HttpRequestAction", requestConfig=dict(headerParams=[dict(paramName="X-Phone-Token", paramValue=kf)]))])])); G.media("com.whatsapp"); G.apps = []; n0 = len(rows()); before = K.kv(K.con(), ph, "got")
    G.run(mf); sf = o.get("/portal/phone/copy/state?p=fold", base_url=B).get_json(); fr = K.con().execute("SELECT * FROM copy WHERE phone=?", (fp,)).fetchall()
    ok(len(fr) == 1 and sf["names"] == ["Bank SMS 2", "Bank SMS to Clinic Server", "Clinic setup copy"] and sf["report"] and K.kv(K.con(), ph, "got") == before, "the Fold's copy is the Fold's; the reception mobile's is not touched (%s)" % G.posts)
    ok(BANK not in fr[0]["body"] and kf not in fr[0]["body"] and "{{BANK_SMS_KEY}}" in fr[0]["body"], "its keys are out"); ok(not os.listdir(G.up) and "clinic_setup_list.txt" not in os.listdir(G.priv + "/files"), "nothing is left on it")
    fd = R + "/kits/macrodroid/" + fp; os.makedirs(fd); open(fd + "/macros.template.mdr", "w").write(json.dumps(dict(exportFormat=2, macroList=[]))); open(fd + "/KIT_INFO.txt", "w").write("version=f\npacked=x\ntemplate_md5=%s\n" % W._md5(fd + "/macros.template.mdr"))
    raw, miss = K.restore(fp, lambda w: BANK if w == "bank_sms" else ""); T = json.loads(raw or b"{}"); ok(not miss and [m["m_name"] for m in T["macroList"]] == ["Bank SMS 2", "Bank SMS to Clinic Server"] and raw.decode().count(BANK) == 2, "the file for a new Fold, with the live key"); ok(K.restore(fp, lambda w: "")[1] == ["bank_sms"], "no key, no file")
    db("CREATE TABLE bank_sms_settlement (received_at)"); db("CREATE TABLE bank_sms_yes (received_at)"); db("INSERT INTO bank_sms_yes VALUES ('2026-12-31 08:00:00')"); cf = K.card(fp); ok([l["s"] for l in cf["lines"]] == ["y", "y", "y"] + ["n"] * 5 and cf["usable"], "its card: three read by the server, five for his look (%s)" % [l["s"] for l in cf["lines"]])
    t = page(); ok(t.count("class=chk") == 2 and t.count("Copy the macros now") == 2 - t.count("A copy is asked for") and "Traceback" not in t, "both cards on his page"); ok(act(act="hand", k="tailscale") == 400 and o.post("/portal/phone/copy/owner", json=dict(act="hand", k="tailscale", phone=fp), headers={"X-Desk": "1"}, base_url=B).status_code == 200, "a line belongs to its phone")
    if E.get("WALK_DUMP"): open(E["WALK_DUMP"] + "/card2.html", "w").write(t); open(E["WALK_DUMP"] + "/fold.html", "w").write(o.get("/portal/phone/copy/fold", base_url=B).get_data(as_text=True))
    o.post("/portal/phone/copy/owner", json=dict(act="newkey", phone=fp), headers={"X-Desk": "1"}, base_url=B); k = len(G.posts); G.run(mf); ok(G.posts[k:] == [("ask", 401)] and act(act="newkey") == 400, "a lost Fold: its key ended; the reception mobile's cannot be ended so")
    # ---- S1555: no other app's name is kept
    rep = lambda q: json.loads(K.kv(K.con(), q, "report")); at("12-31 11:00"); act(act="now"); F.apps = ["com.whatsapp.w4b", "com.madeup.bank", "org.madeup.health"]; F.media("com.whatsapp.w4b", "com.madeup.chat"); F.run(mac)
    ok(rep(ph)["apps"] == ["com.whatsapp.w4b"] and rep(ph)["media"] == ["com.whatsapp.w4b"] and line("only WhatsApp")["s"] == "y", "a phone that tells all its apps: the needed ones alone are kept")
    r = web.post("/portal/phone/copy/report", data=b"chosen x\npackage:com.madeup.bank\npackage:com.whatsapp\nmedia com.madeup.chat\n", headers={"X-Phone-Token": keyc}, base_url=B); ok(r.status_code == 200 and rep(ph)["apps"] == ["com.whatsapp"] and rep(ph)["media"] == [], "also from the macro already on the phone")
    c_ = K.con(); K.put_kv(c_, fp, "report", json.dumps(dict(files=["f"], apps=["com.madeup.bank%d" % i for i in range(300)] + ["com.whatsapp"], media=["com.madeup.chat"], model="M"))); c_.close(); ok(b"madeup.bank" in open(E["PHONE_COPY_DB"], "rb").read(), "(a list from before)")
    K.init(); ok(rep(fp) == dict(files=["f"], apps=["com.whatsapp"], media=[], model="M") and b"com.madeup" not in open(E["PHONE_COPY_DB"], "rb").read(), "a list kept before is cleared, out of the file too"); K.init()
    ok(K.few(dict(apps=None, media=[]))["apps"] is None, "a phone that does not list its apps stays so"); ok("Tracker" not in page().split("Reception mobile", 1)[1].split("Other set-ups")[0] and not any("Tracker" in l["t"] for l in K.card(ph)["lines"]), "the Callback Tracker is off the card")
    # ---- off, and the phone let go
    open(E["S1551_OFF"], "w").close(); k = len(F.posts); F.run(mac); ok(F.posts[k:] == [("ask", 401)], "the switch: nothing is taken"); os.remove(E["S1551_OFF"])
    o.post("/portal/phone/owner/api", json={"act": "remove"}, headers={"X-Desk": "1"}, base_url=B); k = len(F.posts); F.run(mac); ok(F.posts[k:] == [("ask", 401)], "the phone let go: its key is dead")
try: run()
except Exception as ex:
    import traceback; traceback.print_exc(limit=3); bad.append("stopped: %r" % (ex,))
finally: shutil.rmtree(R, ignore_errors=True)
print("WALK %s: %d checks, %d red" % ("GREEN" if not bad else "RED", n, len(bad))); sys.exit(1 if bad else 0)
