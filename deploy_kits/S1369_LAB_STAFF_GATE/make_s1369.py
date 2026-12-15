#!/usr/bin/env python3
"""make_s1369.py -- builds the six TO files of S1369_LAB_STAFF_GATE from the live bytes (pinned).
    python3 make_s1369.py <dir with the live finance_app.py slip_log.py staff_home.py aaj_kaam.py aaj_seed.py staff_register.py> <out dir>"""
import hashlib, os, sys
SRC, OUT = sys.argv[1], sys.argv[2]
FROM = {"finance_app.py": "351e2ea5a780bf9d4222cc093d097bb1", "slip_log.py": "dbef0a06bd938fc8cabf8d2c17f91a45",
        "staff_home.py": "00290c8307eda4866a4f6c1377095bdf", "aaj_kaam.py": "9b89de6633fc614b5d50a4795a26bdef",
        "aaj_seed.py": "1f0424471d48b1c4c9bd797e557027a0", "staff_register.py": "e83fc77dfa45997cdc38d83e5f46c767"}


def rd(n):
    b = open(os.path.join(SRC, n), "rb").read()
    h = hashlib.md5(b).hexdigest()
    if h != FROM[n]:
        sys.exit("!! %s is %s, not %s" % (n, h[:8], FROM[n][:8]))
    return b.decode("utf-8")


def one(s, a, b, what):
    if s.count(a) != 1:
        sys.exit("!! anchor '%s' found %d times" % (what, s.count(a)))
    return s.replace(a, b)


# ------------------------------------------------------------------------------------------------ finance_app.py
f = rd("finance_app.py")
HELP = '''# --- S1369_LAB_STAFF_GATE begin (the parent, S715, 15-Dec-2026; the owner 16:27: "the lab pages etc are not working for him") ---
# /finance/lab/... has no unit of its own, so the gate below asked for a role on the pharmacy ('medical'). Reception, Shavez and
# Dr Bhawna hold one; the lab's own staff (sukhveer, ranjit, and the DTH / centre staff) do not, so every lab page and door sent them
# to the portal. A pharmacy role for them would be the wrong repair. Now: a login that NK Pathology itself names -- its lab staff list,
# its collectors, its centre and DTH lists, read through NK's OWN functions, with NK's own switches -- passes THIS gate for
# /finance/lab/... only. It grants no role, and every lab page and door still asks its own question (403 as before). Any fault, NK's
# modules missing, or the file /root/finance/_off/S1369: exactly as before.
S1369_OFF = os.environ.get("S1369_OFF", "/root/finance/_off/S1369")


def _s1369_lab_pass(path, user):
    u = str(user or "").strip().lower()
    if not u or not path.startswith("/finance/lab/") or os.path.exists(S1369_OFF):
        return False
    try:
        ls = sys.modules.get("lab_staff")
        if ls is not None and str(ls.setting("lab.staff.on", "0")).strip() == "1" and u in ls.staff_logins():
            return True
    except Exception:                                          # noqa: BLE001 -- fail closed
        pass
    try:
        lc = sys.modules.get("lab_collect")
        return bool(lc is not None and lc.on()
                    and (u in lc.collectors() or u in lc.centre_logins() or u in lc.dth_logins()))
    except Exception:                                          # noqa: BLE001 -- fail closed
        return False
# --- S1369_LAB_STAFF_GATE end ---


@app.before_request
def _gate():
'''
f = one(f, "@app.before_request\ndef _gate():\n", HELP, "gate")
f = one(f, "    unit = _unit_for_path(request.path)\n    if roles_for(db(), unit, u[\"user\"], u.get(\"role\")):\n        return None\n",
        "    unit = _unit_for_path(request.path)\n    if roles_for(db(), unit, u[\"user\"], u.get(\"role\")):\n        return None\n"
        "    if _s1369_lab_pass(request.path, u[\"user\"]):               # S1369: NK's own named logins, its own pages only\n"
        "        return None\n", "gate body")

# --------------------------------------------------------------------------------------------------- slip_log.py
s = rd("slip_log.py")
A = '@bp.route("/finance/slips/api/pending-counts")\n'
s = one(s, A, '''@bp.route("/finance/slips/api/pending-blood")
def api_pending_blood():
    """S1369 (S715): the number on Sukhveer's 'Report baaki' button -- blood only, as the page shows him; a count, no name.
    The doctors' counts door below stays the checkers'."""
    u, err = _require("maker", "checker", "viewer", unit=UNIT)
    if err:
        return err
    d = pending_counts(_db())
    if d is None:
        return jsonify(ok=False), 503
    return jsonify(ok=True, blood=d["blood"], blood_red=d["blood_red"])


''' + A, "pending-counts")

# -------------------------------------------------------------------------------------------------- staff_home.py
h = rd("staff_home.py")
h = one(h, 'VERSION = "S1354"\n', 'VERSION = "S1369"\n', "version")
h = one(h, 'LAB_DESK = "/finance/lab/desk"\n',
        'LAB_DESK = "/finance/lab/pending"                                           # S1369: the staff\'s own page (/finance/lab/desk is Dr Bhawna\'s)\n', "desk")
h = one(h, "  the   /finance/slips/api/pending-counts  ('Report baaki (clinic)', Sukhveer)\n",
        "  the   /finance/slips/api/pending-blood   ('Report baaki (clinic)', Sukhveer; S1369)\n", "doc")
h = one(h, "j('/finance/slips/api/pending-counts').then(function(d){var n=$('repn');if(!d||!d.ok){n.hidden=true;return;}\n"
           " var c=Number(d.blood||0)+Number(d.xray||0);",
        "j('/finance/slips/api/pending-blood').then(function(d){var n=$('repn');if(!d||!d.ok){n.hidden=true;return;}\n"
        " var c=Number(d.blood||0);", "rep")
h = one(h, "function lab(){j('__LAB_API__').then(function(d){if(!d||!d.ok)return;var b=$('labbody');b.textContent='';\n",
        "var labSeen=false;\n"
        "function lab(){j('__LAB_API__').then(function(d){var b=$('labbody');\n"
        " if(!d||!d.ok){if(labSeen)return;b.textContent='';b.appendChild(el('span','mut','Lab ki list abhi nahi aayi \\u2014 '));   /* S1369: say so, never 'aa rahi hai' for ever */\n"
        "  var q=el('a',null,'Lab ki list kholiye \\u2192');q.href='__LAB_DESK__';q.style.cssText='font-size:13px;font-weight:700;color:#0E6E5C';b.appendChild(q);return;}\n"
        " labSeen=true;b.textContent='';\n", "lab")
h = one(h, "        if p.startswith(SHAVEZ_SKIP) or resp.mimetype != \"text/html\" or resp.direct_passthrough or resp.is_streamed or off(lg):\n"
           "            return resp\n        sv = _sv()\n        if sv is None:\n            return resp\n",
        "        if p.startswith(SHAVEZ_SKIP) or resp.mimetype != \"text/html\" or off(lg):\n"
        "            return resp\n        sv = _sv()\n        if sv is None:\n            return resp\n"
        "        if not _readable(resp, p):                       # S1369 (F-2204): a page sent as a file is read first\n            return resp\n", "own bar")
h = one(h, "        resp.set_data(html[:j + 1] + sv.bar_html(html, PORTAL) + html[j + 1:])\n",
        "        resp.set_data(html[:j + 1] + sv.bar_html(html, PORTAL) + _bar_css(sv.BAR_ID, p) + html[j + 1:])\n", "own set")
h = one(h, "            return _bar_own(resp, lg)\n",
        "            return _bar_own(resp, lg)\n        if lg in BAR_ONLY:                               # S1369: Darpan's three pages\n            return _bar_only(resp, lg)\n", "hook")
h = one(h, "    app.after_request(_bar_hook)\n", "    app.before_request(_fresh_hook)                      # S1369\n    app.after_request(_bar_hook)\n", "init")
h = one(h, "def _bar_own(resp, lg):\n", open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bar_block_S1369.txt"), encoding="utf-8").read() + "def _bar_own(resp, lg):\n", "bar only")
h = one(h, "function prow(r,kind){var a=el('a','pt');a.href=sh(r.url,'__LAB_DESK__');",
        "/* S1369: a patient row opens the staff's own list; NK's row url is Dr Bhawna's report check (403 for them) */\n"
        "function rh(u){u=sh(u,'__LAB_DESK__');return /^\\/finance\\/lab\\/(report|desk)([\\/?#]|$)/.test(u)?'__LAB_DESK__':u;}\n"
        "function prow(r,kind){var a=el('a','pt');a.href=rh(r.url);", "prow")
h = one(h, " $('deskl').href=sh(d.desk_url,'__LAB_DESK__');\n", " $('deskl').href=rh(d.desk_url);\n", "deskl")
# read from Sukhveer's own login, 15-Dec 16:49: the parts his settings keep hidden were drawn all the same, and the green tick beside
# 'Aaj ka kaam' stood there while his list had work
h = one(h, "*{box-sizing:border-box}body{margin:0;background:#F4F6F5;", "*{box-sizing:border-box}[hidden]{display:none!important}body{margin:0;background:#F4F6F5;", "hidden")
h = one(h, "if(CFG.report)$('rep').hidden=false;\n", "if(CFG.report)$('rep').hidden=false;\nif(CFG.offtime)$('off').hidden=false;   /* S1369: his box is there at once, not only when the lab list has come */\n", "off")
ka = h.index("function kaam(){j('/finance/aaj/api/line')"); kb = h.index("function rep(){", ka)
h = h[:ka] + """function kaam(){j('/finance/aaj/api/list').then(function(d){var k=$('kaam');   /* S1369: counted from his own list; a tick only when every part was read and nothing is left */
 k.style.background='#1D5B8C';if(!d||!d.ok||!d.person_on){k.textContent='Aaj ka kaam \\u2192';return;}
 var n=Number(d.open||0),wait=0,bad=!!d.partial;function dr(){k.textContent='Aaj ka kaam'+(n?' \\u00b7 '+n+' baaki':((wait||bad)?' \\u2192':' \\u2713'));if(n)k.style.background='#B23A2E';}
 (d.sections||[]).forEach(function(s){(s.rows||[]).forEach(function(r){var f=r.kind==='fetch'&&r.fetch;if(!f||!f.url)return;wait++;
  j(f.url).then(function(x){wait--;if(!x)bad=true;else if((!f.only_if||x[f.only_if])&&Number(x[f.field]||0)>0)n+=1;dr();});});});dr();});}
""" + h[kb:]
h = one(h, "  the   /finance/aaj/api/line         ('Aaj ka kaam . N baaki')\n", "  the   /finance/aaj/api/list         ('Aaj ka kaam . N baaki'; S1369, counts only)\n", "doc2")

# --------------------------------------------------------------------------------------------- staff_register.py
g = rd("staff_register.py")
g = one(g, '\nif __name__ == "__main__":\n', "\n" + open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sr_block_S1369.txt"), encoding="utf-8").read() + '\n\nif __name__ == "__main__":\n', "register main")
# ---------------------------------------------------------------------------- aaj_seed.py + aaj_kaam.py (Darpan's cash line)
e = rd("aaj_seed.py")
e = one(e, "ENGINE = {'alisha.counter_sheet': {'door': '/finance/clinic/register/{since}'},\n",
        "ENGINE = {'alisha.counter_sheet': {'door': '/finance/clinic/register/{since}'},\n"
        " 'darpan.cash_handover': {'door': '/finance/darpan/kal/{since}', 'name_day': 'Kal ka'},   # S1369 (the owner, 15-Dec-2026 16:45): the line names the oldest pending day and opens it\n", "engine")
k = rd("aaj_kaam.py")
k = one(k, "def person_list(rd, doc, view_as=False):\n", '''def _name_day(lid, text, since, today):
    \"\"\"S1369: a line whose ENGINE row says 'name_day' ('Kal ka') names the pending day when that day is not yesterday:
    'Kal ka cash: ...' -> '10-Dec ka cash: ...'. Yesterday, no day, or any other line: the words as they are.\"\"\"
    w = ((SEED.ENGINE.get(lid) or {}) if SEED is not None else {}).get("name_day")
    d = str(since or "")[:10]
    if not w or not DAY_RE.match(d) or d == (today - dt.timedelta(days=1)).isoformat():
        return text
    if text.lower().startswith(w.lower() + " "):
        return "%s ka %s" % (dm(d), text[len(w) + 1:])
    return "%s: %s" % (dm(d), text)


def person_list(rd, doc, view_as=False):
''', "person_list")
k = one(k, "            secs[when].append(dict(id=ln[\"id\"], kind=\"job\", text=text, how=", "            secs[when].append(dict(id=ln[\"id\"], kind=\"job\", text=_name_day(ln[\"id\"], text, st[\"since\"], rd.today), how=", "job text")
for n, t in (("finance_app.py", f), ("slip_log.py", s), ("staff_home.py", h), ("aaj_kaam.py", k), ("aaj_seed.py", e), ("staff_register.py", g)):
    compile(t, n, "exec")
    open(os.path.join(OUT, n), "wb").write(t.encode("utf-8"))
    print(n, FROM[n][:8], "->", hashlib.md5(t.encode("utf-8")).hexdigest())
