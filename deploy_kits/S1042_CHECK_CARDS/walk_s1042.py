"""walk_s1042.py -- S1042_CHECK_CARDS (S588, 01-Dec-2026). The real finance modules (argv[1]) on a COPY of the database (argv[2]); the
kit's s1042_refile.py (argv[3]); scratch in argv[4]. Counts only -- no patient name, number or ID printed (F-185). Last line:
RESULT n/m GREEN|RED. The control (the live records.py / check_screens.py, before S1042) goes red at W01."""
import json, os, re, sqlite3, sys, importlib.util
FIN, DBP, TOOL, TMP = sys.argv[1:5]
os.makedirs(TMP, exist_ok=True)
NOW = os.environ.get("S1042_WALK_NOW", "2026-12-01 13:00:00")
os.environ.update(RECORDS_NOW=NOW, SLIP_NOW=NOW, FINANCE_DB=DBP, FINANCE_DIR=FIN, S1042_AUDIT=os.path.join(TMP, "audit.json"))
sys.path.insert(0, FIN)
import records as R                                      # noqa: E402
import check_screens as C                                # noqa: E402
from flask import Flask                                  # noqa: E402
from urllib.parse import unquote                         # noqa: E402
ok = bad = 0
STRICT = os.environ.get("S1042_WALK_STRICT") == "1"       # the build's own copy: every shape must be there; the server's live copy: what is there


def absent(name, what):
    """A shape this copy of the database does not hold (the live copy changes by the minute): ok on the server, a FAIL on the build's copy."""
    global ok, bad
    if STRICT:
        bad += 1; print("FAIL %s (not in this copy: %s)" % (name, what))
    else:
        ok += 1; print("ok   %s (not in this copy: %s -- nothing to prove)" % (name, what))


def t(name, cond, why=""):
    global ok, bad
    if cond:
        ok += 1; print("ok   %s" % name)
    else:
        bad += 1; print("FAIL %s %s" % (name, why))


con = sqlite3.connect(DBP); con.row_factory = sqlite3.Row
R.ensure(con)
try:
    con.execute("INSERT OR REPLACE INTO record_setting(key, value, set_at) VALUES ('xray_chase_from', '2026-10-01', '2026-12-01 10:22:00')")
except Exception:                                        # noqa: BLE001
    pass
con.commit()
SHV, REC = {"user": "shavez", "roles": ["maker"]}, {"user": "reception", "roles": ["maker"]}
FORM = re.compile(r'<form class="ck"[^>]*action="([^"]+)"><input type="hidden" name="key" value="([^"]+)"')


def page(u):
    items = [i for i in R._floor_items(con, u, R.check_items(con)) if i["kind"] != "xray_file"]
    return items, C.staff_page(con, u, items, "").get_data(as_text=True)


# W01 -- the badge counts the questions too (the control: the live page counts only the photos)
t("W01 the badge counts the photos AND the questions (one count with the bar)", "(B.others||0))+' baaki'" in C.STAFF_PAGE
  and hasattr(R, "s1042_detail") and getattr(R, "S1042_DOOR", False))
items0, h0 = page(SHV)
forms = FORM.findall(h0)
keys = [k for _, k in forms]
xm_days = [k.split(":")[1] for k in keys if k.startswith("xm:")]
print("     cards %d (X-ray missing %d, lab ID %d, blood %d)" % (len(keys), len(xm_days), len([k for k in keys if k.startswith("lu:")]),
                                                              len([k for k in keys if k.startswith("bo:")])))
t("W02 every card drawn (the forms = the questions)", len(forms) == len(items0), "%d %d" % (len(forms), len(items0)))
nonred = [i for i in items0 if i.get("kind") not in C.S1042_TOP_KINDS]
days = [str(i.get("day") or "") for i in C._s1042_order(nonred)]
drawn = [k for k in keys]
first_nonred = next((k for k in drawn if not k.startswith(("xs:", "ce:"))), "")
t("W03 newest first: the drawn order is by day, newest on top; the bar's first card the newest", days == sorted(days, reverse=True)
  and xm_days == sorted(xm_days, reverse=True) and (not nonred or first_nonred == C._s1042_order(nonred)[0]["key"]))
red = [{"key": "zz:1", "kind": "xray_stuck", "day": "2026-10-01"}, {"key": "aa:1", "kind": "blood", "day": "2026-11-30"}]
t("W04 a red item stays on top whatever its day", [i["key"] for i in C._s1042_order(red)] == ["zz:1", "aa:1"])
lu = [k for k in keys if k.startswith("lu:")]
raw_lu = [i for i in R._s1042_check_items_before(con) if i.get("kind") == "lab_id"]
groups = {tuple(R._s1042_lab_group(con, i["file_id"])) for i in raw_lu}
if len(groups) < len(raw_lu):
    t("W05 two copies of one lab report are ONE card (and the bar counts one)", len(lu) == len(groups), "%d %d %d" % (len(raw_lu), len(lu), len(groups)))
else:
    absent("W05 two copies of one lab report are ONE card", "no lab report with a copy open")
n42 = sum(1 for a, k in forms if a.endswith("/answer42"))
t("W06 the X-ray-missing and lab-ID cards post to the S1042 door; the others as before",
  n42 == len([k for k in keys if k.startswith(("xm:", "lu:"))]) and all(a.endswith("/answer") for a, k in forms if not k.startswith(("xm:", "lu:"))))
t("W07 every X-ray-missing card says what was done: a parchi line (number, studies) or the Docterz line",
  h0.count("Parchi <b>") + h0.count("Docterz mein") >= len(xm_days) and h0.count('.s42{') == 1)
word = [i for i in items0 if i["kind"] == "xray_missing" and not R._s1042_real(con, i["clinic_id"])]
t("W08 a parchi with no real ID (a word, '0000') asks for the ID on its card", h0.count("Parchi par ID") == len(word) and (len(word) >= 2 or not STRICT))
boxes = [f for f in re.findall(r'<form class="ck".*?</form>', h0, re.S) if 'name="new_id"' in f]
firsts = [re.search(r'<button name="a" value="([^"]+)"', f).group(1) for f in boxes]
t("W08b Enter in an ID box is 'Sahi ID lagayein' -- never a suggested patient (the form's first button)", boxes
  and all(x == "id_fixed" for x in firsts) or (not boxes and not STRICT), "%s" % sorted(set(firsts)))
strict = R.s1042_strict(con)
print("     his 11-Nov rule: %d photo(s), %d card(s)" % (len(strict), len({(m["day"], m["to"]) for m in strict})))
t("W09 his 11-Nov rule finds the clear neighbouring-ID photos (the build's copy: 3 photos, 2 cards), each for an open card",
  all(any(i["key"] == "xm:%s:%s" % (m["day"], m["to"]) for i in R.check_items(con)) for m in strict)
  and (not STRICT or (len(strict) == 3 and len({(m["day"], m["to"]) for m in strict}) == 2)), "%d" % len(strict))
if strict:
    m0 = strict[0]
    p0 = next(p for p in R.s1042_photos(con, m0["day"], m0["to"]) if p["ref"] == str(m0["fid"]))
    tk0 = R._s1042_toks(R._s1042_name(con, m0["to"]))
    ot0 = R._s1042_toks(R._s1042_name(con, m0["frm"]))
    t("W09b the rule is narrow: never on a film's read ID alone, never when the file names the patient it is under too, never two IDs",
      R._s1042_is_strict(con, m0["to"], tk0, p0)
      and not R._s1042_is_strict(con, m0["to"], tk0, dict(p0, why="ID"))
      and not R._s1042_is_strict(con, m0["to"], tk0, dict(p0, fn=p0["fn"] + " " + " ".join(ot0)))
      and not R._s1042_is_strict(con, m0["to"], tk0, dict(p0, fn=p0["fn"] + " 99999")))
else:
    absent("W09b the rule is narrow", "no photo under a neighbouring ID")
# the one audited step
sp = importlib.util.spec_from_file_location("s1042_refile", TOOL); T = importlib.util.module_from_spec(sp); sp.loader.exec_module(T)
T.DB, T.AUDIT, T.FIN = DBP, os.path.join(TMP, "audit.json"), FIN
before_keys = {i["key"] for i in R.check_items(con)}
moved_days = {(m["day"], m["to"]) for m in strict}
frm_days = {(m["pday"], m["frm"]) for m in strict}
xm0 = R.s1025_match(con)
AL0 = con.execute("SELECT COUNT(*) FROM audit_log WHERE action='s1042_xray_move'").fetchone()[0]
MV = ",".join(["'mv:%d'" % m["fid"] for m in strict] + ["'none'"])
MV0 = con.execute("SELECT COUNT(*) FROM record_check WHERE key IN (%s)" % MV).fetchone()[0]
NOTE0 = {m["fid"]: con.execute("SELECT note FROM record_file WHERE id=?", (m["fid"],)).fetchone()[0] for m in strict}
rc = T.main(["--apply"])
con2 = sqlite3.connect(DBP); con2.row_factory = sqlite3.Row
after_keys = {i["key"] for i in R.check_items(con2)}
xm1 = R.s1025_match(con2)
closed = {k for k in before_keys - after_keys}
t("W10 applied: the cards of those days close, nothing else leaves or comes",
  rc == 0 and closed == {"xm:%s:%s" % d for d in moved_days} and after_keys <= before_keys, "%d" % len(closed))
t("W11 the patients the photos left keep their own X-ray days filed", all(xm0.state(d, c) == xm1.state(d, c) for (d, c) in frm_days
  if xm0.state(d, c) is not None))
aud = json.load(open(os.path.join(TMP, "audit.json")))
al = con2.execute("SELECT COUNT(*) FROM audit_log WHERE action='s1042_xray_move'").fetchone()[0] - AL0

t("W12 every move audited (the file, audit_log, the Move trail mv:)", len(aud["moves"]) == len(strict) == al
  and con2.execute("SELECT COUNT(*) FROM record_check WHERE key IN (%s)" % MV).fetchone()[0] == len(strict))
t("W13 applied twice: nothing more", T.main(["--apply"]) == 0
  and con2.execute("SELECT COUNT(*) FROM audit_log WHERE action='s1042_xray_move'").fetchone()[0] - AL0 == len(strict))
T.main(["--undo"])
con3 = sqlite3.connect(DBP); con3.row_factory = sqlite3.Row
t("W14 undone: every record back, the cards back, the trail gone", {i["key"] for i in R.check_items(con3)} == before_keys
  and con3.execute("SELECT COUNT(*) FROM record_check WHERE key IN (%s)" % MV).fetchone()[0] == MV0
  and all(tuple(con3.execute("SELECT clinic_id, note FROM record_file WHERE id=?", (m["fid"],)).fetchone()) == (m["frm"], NOTE0[m["fid"]])
          for m in strict))
con = con3
# the answer door, through the real view functions (the gate and the database given)
app = Flask("walk")
USER = {"u": SHV}
R._check_gate = lambda: (USER["u"], None)
R._db = lambda: con


def post(data):
    with app.test_request_context("/finance/checks/answer42", method="POST", data=data):
        r = R.checks_answer42()
    con.commit() if con.in_transaction else None
    return r.status_code, unquote(r.headers.get("Location", ""))


open_keys = lambda: {i["key"] for i in R.check_items(con)}
wk = next((i for i in R.check_items(con) if i["kind"] == "xray_missing" and not R._s1042_real(con, i["clinic_id"])
           and con.execute("SELECT 1 FROM slip WHERE day=? AND clinic_id=? AND series='xp' AND state='ok'", (i["day"], i["clinic_id"])).fetchone()
           and [c for c in R._s1042_pool(con, i["day"]) if R._s1042_real(con, c)]), None)
if wk is None:
    absent("W15 a made-up ID is refused on the parchi card", "no parchi with a word for an ID")
    absent("W16 a tap on a likely patient puts his ID on the parchi", "no parchi with a word for an ID")
else:
    pool = [c for c in R._s1042_pool(con, wk["day"]) if R._s1042_real(con, c)]
    s0 = con.execute("SELECT COUNT(*) FROM slip WHERE day=? AND clinic_id=?", (wk["day"], wk["clinic_id"])).fetchone()[0]
    F0 = con.execute("SELECT COUNT(*) FROM audit_log WHERE action='slip_id_fixed' AND after_json LIKE '%S1042%'").fetchone()[0]
    st, loc = post({"key": wk["key"], "a": "id_fixed", "new_id": "99999999"})
    t("W15 a made-up ID is refused on the parchi card; nothing changed", st == 303 and "list mein nahi" in loc
      and con.execute("SELECT COUNT(*) FROM slip WHERE day=? AND clinic_id=?", (wk["day"], wk["clinic_id"])).fetchone()[0] == s0)
    nid = pool[0]
    st, loc = post({"key": wk["key"], "a": "pick:" + nid})
    t("W16 a tap on a likely patient puts his ID on the parchi (audited); the word card closes",
      st == 303 and wk["key"] not in open_keys() and con.execute("SELECT COUNT(*) FROM slip WHERE day=? AND clinic_id=?", (wk["day"], wk["clinic_id"])).fetchone()[0] == 0
      and con.execute("SELECT COUNT(*) FROM audit_log WHERE action='slip_id_fixed' AND after_json LIKE '%S1042%'").fetchone()[0] - F0 == s0)
lk = next((i for i in R.check_items(con) if i["kind"] == "lab_id"), None)
if lk is None:
    absent("W17 'ID sahi hai' on a report with copies answers every copy", "no lab report with an unknown ID")
else:
    g = R._s1042_lab_group(con, lk["file_id"])
    st, loc = post({"key": lk["key"], "a": "id_ok"})
    t("W17 'ID sahi hai' on a report (and its copies) answers every copy; the card does not come back", st == 303 and lk["key"] not in open_keys()
      and not any(("lu:%d" % x) in open_keys() for x in g)
      and con.execute("SELECT COUNT(*) FROM record_check WHERE key IN (%s) AND answer='id_ok'" % ",".join("'lu:%d'" % x for x in g)).fetchone()[0] == len(g))
hint = None
for i in R.check_items(con):
    if i["kind"] == "xray_missing" and R._s1042_real(con, i["clinic_id"]):
        ph = [p for p in R.s1042_photos(con, i["day"], i["clinic_id"]) if p["kind"] == "filed"]
        if ph:
            hint = (i, ph[0]); break
if hint is None:
    for _n in ("W18 the photo tap is Shavez's and the doctors' only", "W19 a photo not shown on the card is refused",
               "W20 'Haan, yeh isi ki photo hai' moves the photo's record"):
        absent(_n, "no filed photo of another ID on an open card")
else:
    USER["u"] = REC
    st, loc = post({"key": hint[0]["key"], "a": "pm:" + hint[1]["ref"]})
    t("W18 the photo tap is Shavez's and the doctors' only (reception refused, nothing moved)", "Shavez / Doctor" in loc
      and con.execute("SELECT clinic_id FROM record_file WHERE id=?", (int(hint[1]["ref"]),)).fetchone()[0] == hint[1]["to"])
    USER["u"] = SHV
    st, loc = post({"key": hint[0]["key"], "a": "pm:999999999"})
    t("W19 a photo not shown on the card is refused", "nahi dikhti" in loc)
    st, loc = post({"key": hint[0]["key"], "a": "pm:" + hint[1]["ref"]})
    t("W20 'Haan, yeh isi ki photo hai' moves the photo's record to this patient (audited, Move trail)", st == 303
      and con.execute("SELECT clinic_id FROM record_file WHERE id=?", (int(hint[1]["ref"]),)).fetchone()[0] == hint[0]["clinic_id"]
      and con.execute("SELECT answer FROM record_check WHERE key=?", ("mv:" + hint[1]["ref"],)).fetchone()[0] == "moved")
USER["u"] = SHV
xmk = next((i for i in R.check_items(con) if i["kind"] == "xray_missing" and i["key"] not in
            {r[0] for r in con.execute("SELECT key FROM record_check")}), None) or {"key": "xm:none"}
st, loc = post({"key": xmk["key"], "a": "asked"})
_r = con.execute("SELECT answer FROM record_check WHERE key=?", (xmk["key"],)).fetchone()
t("W21 every other answer goes on to the old door exactly as before ('File baad mein daalenge')", st == 303
  and ((_r is not None and _r[0] == "asked") or (xmk["key"] == "xm:none" and "pehle hi" in loc)))
pk = None
for i in R.check_items(con):
    if i["kind"] == "xray_missing" and R._s1042_real(con, i["clinic_id"]):
        pp = [p for p in R.s1042_photos(con, i["day"], i["clinic_id"]) if p["kind"] == "parked"]
        if pp:
            pk = (i, pp[0]); break
if pk is None:                                           # the copy: lay a parked picture of a real card's patient's name
    i = next((i for i in R.check_items(con) if i["kind"] == "xray_missing" and R._s1042_real(con, i["clinic_id"])
              and R._s1042_toks(R._s1042_name(con, i["clinic_id"]))), None)
    if i is not None:
        print("     (no parked photo on a real card in this copy: W22 made on a laid row)")
        nm = R._s1042_toks(R._s1042_name(con, i["clinic_id"]))
        con.execute("INSERT INTO xray_filing(src_id, orig_name, file_time, action, clinic_id, day, state, verdict, planned_at) VALUES "
                    "('S1042WALK', ?, ?, 'check', '', ?, 'check', 'walk', ?)", (" ".join(nm) + " knee", i["day"] + " 12:00:00", i["day"], NOW))
        con.commit()
        pk = (i, next((p for p in R.s1042_photos(con, i["day"], i["clinic_id"]) if p["kind"] == "parked"), None))
        pk = pk if pk[1] else None
if pk is None:
    absent("W22 a parked photo tapped is given this ID", "no open X-ray card of a real patient")
else:
    st, loc = post({"key": pk[0]["key"], "a": "pp:" + pk[1]["ref"]})
    xm2 = R.s1025_match(con)
    t("W22 a parked photo tapped is given this ID; the X-ray day reads 'on its way' (filing), the card closes",
      st == 303 and tuple(con.execute("SELECT answer, note FROM record_check WHERE key=?", ("xf:" + pk[1]["ref"],)).fetchone()) == ("id_fixed", pk[0]["clinic_id"])
      and xm2.state(pk[0]["day"], pk[0]["clinic_id"]) in ("filing", "filed") and pk[0]["key"] not in open_keys())
# a fault in the details never breaks the page
_d = R.s1042_detail
R.s1042_detail = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("walk"))
items9, h9 = page(SHV)
R.s1042_detail = _d
t("W23 a fault in a card's details: the page stands, every card drawn", len(FORM.findall(h9)) == len(items9) > 0)
_items, _h = page(REC)
t("W24 reception's page draws (its own list; no X-ray-missing card)", "Check karein" in _h and not any(k.startswith("xm:") for _, k in FORM.findall(_h)))
print("RESULT %d/%d %s" % (ok, ok + bad, "GREEN" if bad == 0 else "RED"))
