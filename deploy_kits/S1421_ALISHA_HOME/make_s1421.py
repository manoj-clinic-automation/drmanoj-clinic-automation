#!/usr/bin/env python3
"""make_s1421.py <old dir> <new dir> -- S1421: five files, patched by counted anchors (each exactly once)."""
import hashlib, re, sys
O, N = sys.argv[1:3]
FROM = {"bhawna_home.py": "e3aafb3fe1dd6ed78bfbd3c24ded16c8", "callback_clock.py": "22a5d8260c982d9b830656298e85b4ad", "calls_staff.py": "44ae3038ca73a64b891205648a266583",
        "home_frame.py": "5a509686ada284045bb567b4453f8956", "reception_home.py": "872bae391c62aab51c296cee15a1cd4f"}
def load(n):
    b = open(O + "/" + n, "rb").read(); assert hashlib.md5(b).hexdigest() == FROM[n], n; return b.decode("utf-8")
def rep(s, a, b, n=1):
    assert s.count(a) == n, (s.count(a), a[:100]); return s.replace(a, b)
def save(n, s): open(N + "/" + n, "wb").write(s.encode("utf-8"))

# ---------------------------------------------------------------- the frame: her home, her three bars
f = load("home_frame.py")
f = rep(f, '''    "shivani": dict(module="reception_home", off="S1403", lang="hi", help=""),
''', '''    "shivani": dict(module="reception_home", off="S1403", lang="hi", help=""),
    "alisha": dict(module="reception_home", off="S1421", lang="hi", help=""),      # S1421_ALISHA_HOME (S726, 16-Dec-2026): the same page, her own row in WHO
''')
b = '''    "shivani": dict(look="dark_title", id="s1403bar", off="S1403", name="Shivani", under=("/finance/",), skip=("/finance/darpan/kal/card",),
                    not_on=("/finance/mine", "/finance/mine/"), files=_FILES, owner_links=True, paper=True),
'''
f = rep(f, b, b + b.replace('"shivani"', '"alisha"').replace('off="S1403"', 'off="S1421"').replace('name="Shivani"', 'name="Alisha"').replace("\n                    not_on", "\n                   not_on"))
for b in ('''    "shivani": dict(look="dark_title", id="s1403bar", off="S1403", name="Shivani", under=("/portal/",), not_on=("/portal/", "/portal/login", "/portal/logout")),
''', '''    "shivani": dict(look="dark_title", id="s1403bar", off="S1403", name="Shivani", under=("/",), not_on=_REG),
'''):
    f = rep(f, b, b + b.replace('"shivani"', '"alisha"').replace('off="S1403"', 'off="S1421"').replace('name="Shivani"', 'name="Alisha"'))
save("home_frame.py", f)

# ---------------------------------------------------------------- the door of the homes: a tap of her evening list
h = load("bhawna_home.py")
h = rep(h, '''@bp.route("/finance/mine/api")
def api():
    try:
        m, sl, _pv = _staff()
        if m is not None:
''', '''@bp.route("/finance/mine/api", methods=["GET", "POST"])
def api():
    try:
        m, sl, _pv = _staff()
        if request.method == "POST":                     # S1421: 'done' on a line of her own evening list (reception_home.tick); never from a preview
            if m is None or _pv or not hasattr(m, "tick") or not isinstance(request.get_json(silent=True), dict):
                return jsonify(ok=False, error="not_this_login"), 403
            return jsonify(m.tick(sl, request.get_json(silent=True), _now()))
        if m is not None:
''')
save("bhawna_home.py", h)

# ---------------------------------------------------------------- the calls: who calls whom, the newest first
c = load("calls_staff.py")
c = rep(c, '''
ONE PAGE, SIX TABS, for the phone staff''', '''
S1421_ALISHA_HOME (the parent, S726, 16-Dec-2026; the owner 17:11, 17:20 and 17:37): WHO CALLS WHOM, by the Call Console's own divisions (calls_console.fu_band).
Shivani and the reception mobile: today's and the grace period. The logins of PORTAL_STAFF_CALLS_OVERDUE (default "alisha"): the grace period's patients nobody
has reached, then Overdue (4 to 14 days). The logins of PORTAL_STAFF_CALLS_LAPSED (default "shavez"): yesterday's procedures, then Lapsed (15 days and more).
Everybody else's groups are one folded line each, with the name of the one who calls them. THE NEWEST FIRST in every group (it was the oldest). This replaces
PORTAL_STAFF_CALLS_LOWER and the section names (Missed follow-ups, Probable dropout, Expired) on this page. /api/line also says overdue and lapsed.

ONE PAGE, SIX TABS, for the phone staff''')
c = rep(c, '''LOWER_DEFAULT = "alisha,shavez"   # S1405: the logins that call the groups below the grace period
''', '''KIT_S1421 = "S1421_ALISHA_HOME"
ROLES = (("overdue", "PORTAL_STAFF_CALLS_OVERDUE", "alisha"), ("lapsed", "PORTAL_STAFF_CALLS_LAPSED", "shavez"))   # S1421: who calls what is below the grace period
''')
i = c.index("def calls_lower(key):"); j = c.index("def calls_proc(key):")
c = c[:i] + '''def calls_role(key):
    """'overdue', 'lapsed' or 'near': which of the follow-ups this login calls (S1421; two comma lists of first names)."""
    for role, name, who in ROLES:
        if key and key in [re.sub(r"[^a-z]", "", x.strip().lower()) for x in str(_cfg(name, who) or "").split(",")]:
            return role
    return "near"


''' + c[j:]
i = c.index('GROUP_NAMES = {"probable dropout"'); j = c.index("def call_groups(d, key):")
c = c[:i] + '''def newest(rs):
    """S1421: the latest due date first, then by name."""
    return sorted(sorted(rs, key=lambda r: (r.get("name") or "").lower()), key=lambda r: r.get("due") or "", reverse=True)


''' + c[j:]
c = rep(c, '''            x = f.setdefault(section_label(r), [0, 0, 0])
            x[0], x[1], x[2] = x[0] + bool(r.get("reached_today")), x[1] + bool(r.get("line_today")), x[2] + 1
''', '''            for k in (section_label(r), band[0]):         # S1421: and the division itself
                x = f.setdefault(k, [0, 0, 0])
                x[0], x[1], x[2] = x[0] + bool(r.get("reached_today")), x[1] + bool(r.get("line_today")), x[2] + 1
''')
c = rep(c, 'out, fig, lower = [], d.get("fig") or {}, calls_lower(key)', 'out, fig, role = [], d.get("fig") or {}, calls_role(key)')
c = rep(c, '''        rs = sorted(rs, key=lambda r: tried(r) if r.get("tries") else (0, 0, r.get("order") or r.get("sort") or ""))
        new, old = [r for r in rs if not r.get("tries")], [r for r in rs if r.get("tries")]
''', '''        new, old = newest([r for r in rs if not r.get("tries")]), sorted((r for r in rs if r.get("tries")), key=tried)
        rs = new + old
''')
i = c.index('    near, older = [r for r in fu if r.get("band") in ("today", "grace")]'); j = c.index('    if not d.get("fu_ok"):                               # said, never an empty list in its place')
c = c[:i] + '''    B = {k: [r for r in fu if r.get("band") == k] for k in ("today", "grace", "overdue", "lapsed")}
    if role == "near":
        add("today", "Today’s follow-ups", "fu", B["today"], fig.get("today"), empty="Today’s follow-ups are done ✓")
        add("grace", "Grace period", "vi", B["grace"], fig.get("grace"), fold=True, empty="Nobody waiting in the grace period ✓")
    elif role == "overdue":
        add("grace", "Grace period — not reached", "vi", B["grace"], fig.get("grace"), empty="Nobody left in the grace period ✓")
        add("overdue", "Overdue", "fu", B["overdue"], fig.get("overdue"), empty="Nobody overdue is waiting ✓")
    else:
        add("lapsed", "Lapsed", "te", B["lapsed"], fig.get("lapsed"), empty="Nobody lapsed is waiting ✓")
    for k, name, rs, who_, mine in (("near", "Today’s follow-ups" if role == "overdue" else "Today’s and grace period", B["today"] + ([] if role == "overdue" else B["grace"]), "Shivani", "near"),
                                    ("odue", "Overdue", B["overdue"], "Alisha", "overdue"), ("low", "Lapsed", B["lapsed"], "Shavez", "lapsed")):
        if rs and role != mine:                          # the others' groups: one folded line each, with the name of the one who calls them
            add(k, name, "gy", rs, fold=True, split=False, hint=who_)
    for g in out:                                        # the laptop's three columns: the calls in, this login's own groups, the others'
        g["col"] = {"red": 1, "old": 1, "fu": 2}.get(g["tone"], 3) if role == "near" else (1 if g["tone"] in ("red", "old") or g["k"] == "proc" else (3 if g["tone"] == "gy" else 2))
''' + c[j:]
c = rep(c, '''            "grace": {"reached": int(g.get("rt") or 0), "called": int(g.get("ct") or 0), "due": int(g.get("n") or 0)}}
''', '''            "grace": {"reached": int(g.get("rt") or 0), "called": int(g.get("ct") or 0), "due": int(g.get("n") or 0)},
            **{k: dict(zip(("reached", "called", "due"), s1405_figures(fu).get(k) or [0, 0, 0])) for k in ("overdue", "lapsed")}}      # S1421
''')
c = rep(c, "{% if g.fig %}connected/called/all <b>", "{% if g.fig %}{% if g.name|length <= 20 %}<span class=fw>connected/called/all</span> {% endif %}<b>")   # a long name: the words only where they fit
c = rep(c, "@media (min-width:900px){.wrap{max-width:1280px;", "@media (max-width:375px){.fw{display:none}}@media (min-width:900px){.wrap{max-width:1280px;")
c = rep(c, "{% for col in (('red', 'old'), ('fu',), ('vi', 'te', 'gy')) %}<div class=\"cgc\">{% for g in t.groups if g.tone in col %}",
        "{% for col in (1, 2, 3) %}<div class=\"cgc\">{% for g in t.groups if (g.col or {'red': 1, 'old': 1, 'fu': 2}.get(g.tone, 3)) == col %}")
assert "calls_lower" not in c and "GROUP_NAMES" not in c
save("calls_staff.py", c)

# ---------------------------------------------------------------- F-2233: 'Call again due' goes to the one who calls that patient
k = load("callback_clock.py")
k = rep(k, '''def open_callers(by, pats, spam, cutoff):
''', '''def s1421_split(rows, who):
    """S1421 (F-2233): [(logins, rows)] -- a follow-up tried once is told to the one who calls it: overdue and lapsed to the names of the staff page's own
    settings; the grace period to Shivani while she is on duty, after her to the overdue's; today's and every missed caller to everyone on duty, as before."""
    who = list(who)
    names = lambda k, d: [x for x in (re.sub(r"[^a-z]", "", p.strip().lower()) for p in str(cfg(k, d) or "").split(",")) if x]      # noqa: E731
    od, lp, out = names("PORTAL_STAFF_CALLS_OVERDUE", "alisha"), names("PORTAL_STAFF_CALLS_LAPSED", "shavez"), {}
    for r in rows:
        b, to = r.get("band") if r.get("kind") == "fu" else "", who
        if b == "lapsed":
            to = lp or who
        elif b in ("overdue", "grace"):
            to = ["shivani"] if b == "grace" and "shivani" in who else [w for w in od if w in who]
            to = to + [w for w in who if w == RECEPTION] if to else who      # the shared mobile keeps its ring
        out.setdefault(tuple(to), []).append(r)
    return list(out.items())


def open_callers(by, pats, spam, cutoff):
''')
k = rep(k, '''                s_, f_, n_ = send(p, who, "Call again due: %d" % len(new_a), row_names(new_a) + " — tap to open Call again",
                                  landing(adm, cfg("PORTAL_CLOCK_AGAIN_URL", AGAIN_URL)), "cb-clock-3")
                res["sent"]["again"], nt = (s_, f_), nt + n_
''', '''                tot = [0, 0]
                for to_, rows_ in s1421_split(new_a, who):   # S1421 (F-2233)
                    s_, f_, n_ = send(p, list(to_), "Call again due: %d" % len(rows_), row_names(rows_) + " — tap to open Call again",
                                      landing(adm, cfg("PORTAL_CLOCK_AGAIN_URL", AGAIN_URL)), "cb-clock-3")
                    tot, nt = [tot[0] + s_, tot[1] + f_], nt + n_
                res["sent"]["again"] = tuple(tot)
''')
save("callback_clock.py", k)

# ---------------------------------------------------------------- the page
p = load("reception_home.py")
p = rep(p, '''one late line is '1 baaki (late)', no longer counted twice; Subah ki entries has a colour of its own, not the missed calls' red."""
''', '''one late line is '1 baaki (late)', no longer counted twice; Subah ki entries has a colour of its own, not the missed calls' red.

S1421_ALISHA_HOME (the parent, S726, 16-Dec-2026; the owner's 17:11, 17:20 and 17:37 on mock-up v3): ALISHA'S HOME = this page with her own row in WHO.
  . Call Console: her own follow-ups (the grace period nobody has reached + overdue) as connected / called / total;
  . Shaam ka kaam, from 17:00 (Sunday 12:00): those calls, the X-ray photos of the morning and any earlier one still open (slip_log.xray_pending: a morning
    X-ray is due the same day at 15:00, an evening one the next day, which is Shivani's), the blood reports the lab has not emailed, the tubes and syringes of
    reception, the mobiles on charge, and the Sanjeevni order card, which moves in here;
  . Jaane se pehle, from 20:00 (Sunday 13:30): the lab statement's print and the two Docterz reports (no report is made on a Sunday);
  . Subah ki entries only while something of it is open, without the X-ray line (it is in her evening); no 'Aaj ki reports' (she has no such page).
Three lines have no other record, so a tap is kept: table home_tick (day, login, line, time), written by tick() alone, through POST /finance/mine/api.
For Shivani nothing changes."""
''')
p = rep(p, 'VERSION = "S1417"\nWHO = {"shivani": {"name": "Shivani"}}\n', '''VERSION = "S1421"
WHO = {"shivani": {"name": "Shivani"}, "alisha": {"name": "Alisha", "evening": True}}
SHAAM, NIGHT = ("17:00", "12:00"), ("20:00", "13:30")     # S1421: (Monday to Saturday, Sunday) -- closing is 21:00, on a Sunday 14:30 to 15:00
TICKS = ("tubes", "charge", "stmt")
''')
p = rep(p, '''def page(login, preview=False):
''', '''def phase(now):
    """'day', 'shaam' or 'night' of her duty."""
    s, t = int(now.weekday() == 6), now.strftime("%H:%M")
    return "night" if t >= NIGHT[s] else ("shaam" if t >= SHAAM[s] else "day")


def ticks(con, login, day):
    """{line: 'HH:MM'} of today's taps; {} when none was ever made (no table yet)."""
    try:
        return {r[0]: str(r[1])[11:16] for r in con.execute("SELECT key, at FROM home_tick WHERE day=? AND login=?", (day, login))}
    except sqlite3.OperationalError:
        return {}


def tick(login, body, now):
    """A line of hers is done: one row per day, login and line; the first tap stands. Only her lines, only from her evening on."""
    k = str(body.get("tick") or "")
    if not WHO[login].get("evening") or k not in TICKS or phase(now) == "day":
        return dict(ok=False, error="not_now")
    import shavez_home                                   # noqa: PLC0415
    con = shavez_home._con()
    con.execute("CREATE TABLE IF NOT EXISTS home_tick (day TEXT NOT NULL, login TEXT NOT NULL, key TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY (day, login, key))")
    con.execute("INSERT OR IGNORE INTO home_tick (day, login, key, at) VALUES (?,?,?,?)", (now.strftime("%Y-%m-%d"), login, k, now.strftime("%Y-%m-%d %H:%M:%S")))
    con.commit()
    return dict(ok=True)


def evening(con, login, now):
    """Her evening, by the clock: each part alone; one that cannot be read is null, and the page says so."""
    day, out = now.strftime("%Y-%m-%d"), dict(phase=phase(now))
    if out["phase"] == "day":
        return out
    out["ticks"] = ticks(con, login, day)
    try:
        import slip_log                                  # noqa: PLC0415 -- Report baaki's own lists
        x = [r for r in slip_log.xray_pending(con) if r["st"] != "mailed"]
        out["xray"] = dict(today=sum(1 for r in x if str(r["day"]) == day), older=sum(1 for r in x if str(r["day"]) < day))
    except Exception:                                    # noqa: BLE001
        out["xray"] = None
    try:
        out["blood"] = sum(1 for r in slip_log.blood_pending(con)[0] if r["st"] != "later")
    except Exception:                                    # noqa: BLE001
        out["blood"] = None
    if out["phase"] == "night" and now.weekday() != 6:
        try:
            got = {r[0] for r in con.execute("SELECT DISTINCT kind FROM docterz_export WHERE business_date=?", (day,))}
            out["docterz"] = {k: k in got for k in ("consultation", "followup")}
        except sqlite3.Error:
            out["docterz"] = None
    return out


def page(login, preview=False):
''')
p = rep(p, '''    y = today - dt.timedelta(days=1)
''', '''    if WHO[login].get("evening"):                        # S1421
        try:
            import sys                                   # noqa: PLC0415
            out["evening"] = evening(shavez_home._con(), login, sys.modules["bhawna_home"]._now())
        except Exception:                                # noqa: BLE001
            out["evening"] = None
    y = today - dt.timedelta(days=1)
''')
p = rep(p, '''        h = h.replace(k, v)
    return h
''', '''        h = h.replace(k, v)
    if WHO[login].get("evening"):                        # S1421: her parts are told by one word of the page's script; a page she does not have is left out
        h = h.replace("var EV=0;", "var EV=1;").replace('<a class=tl href="/finance/reports/aaj"><span>Aaj ki reports</span></a>', "").replace("Aur 8 page", "Aur 7 page")
    return h
''')
p = rep(p, ".wk.ok{", ".k4{background:#E6E7F6;border-color:#C3C6EA;border-left-color:#2F357F}.k4 .t{color:#2F357F}.k5{background:#F8ECE3;border-color:#E6CFBF;border-left-color:#8A3F14}.k5 .t{color:#8A3F14}.k5 .or .t{color:#0E6E5C}.k5 .or{margin-top:2px}.wk.ok{")
p = rep(p, '<div><details class="wk k1" id=w1', '''<div><details class="wk k4" id=w4 hidden><summary><span class=t>Jaane se pehle</span><b id=n4></b><span class=c>&#9662;</span></summary><div class=in id=b4></div></details>
 <details class="wk k5" id=w5 hidden><summary><span class=t>Shaam ka kaam</span><b id=n5></b><span class=c>&#9662;</span></summary><div class=in><div id=b5></div></div></details>
 <details class="wk k1" id=w1''')
p = rep(p, "/* ---- Check karein */", "var EV=0;   /* S1421: 1 on Alisha's page */\n/* ---- Check karein */") if "/* ---- Check karein */" in p else rep(p, "/* ---- Check karein\n", "var EV=0;   /* S1421: 1 on Alisha's page */\n/* ---- Check karein\n") if "/* ---- Check karein\n" in p else p
assert p.count("var EV=0;") >= 1
p = rep(p, " if(d.today)tri($('ct'),'aaj',", ''' if(EV){CF=d;$('cg').textContent='';$('cw').textContent=d.at||'';if(FZ==='day'&&d.grace&&d.overdue)tri($('ct'),'follow-up',['reached','called','due'].map(function(k){return d.grace[k]+d.overdue[k];}));else $('ct').textContent='';eve();return;}
 if(d.today)tri($('ct'),'aaj',''')
p = rep(p, "var S={a:[],m:[],s:[]},OK={a:false,s:false};", "var S={a:[],m:[],s:[],e:[],n:[]},OK={a:false,s:false};")
p = rep(p, "  $('w1').classList.toggle('ok',!o1);fill($('b1'),S.s);card();}", "  $('w1').classList.toggle('ok',!o1);if(EV)$('w1').hidden=!o1;fill($('b1'),EV?S.s.filter(function(x){return x.o<2;}):S.s);card();}")
p = rep(p, "var all=S.s.concat(S.a,S.m),", "var all=S.s.concat(S.a,S.m,S.e,S.n),")
p = rep(p, " (d.sections||[]).forEach(function(s){(s.rows||[]).forEach(function(r){var own=", " (d.sections||[]).forEach(function(s){(s.rows||[]).forEach(function(r){if(EV&&MINE.test(r.id))return;var own=")
p = rep(p, "var MON=/^", '''/* S1421: what her bands and the order card already say is not said again in the list */
var MINE=/^reception\\.(order_arrival|bill_scan|medicine_orders|night_exports|night_counter_sheet)$/;
var FZ='day',EVD=null,CF=null,ORD=0,P0='';
/* a line of hers with no other record: two taps (the print: one, it opens the page) */
function done(k,f){fetch('/finance/mine/api',{method:'POST',credentials:'same-origin',keepalive:true,headers:{'Content-Type':'application/json'},body:JSON.stringify({tick:k})}).then(function(x){return x.json();}).catch(function(){return null;}).then(f);}
function own(k,t,go){var at=(EVD.ticks||{})[k];if(at)return {o:2,n:line(t,'✓ '+at,'gr',go||'')};
 var w=el('div','ln'),x=el('span',null,t);x.style.cssText='flex:1;min-width:0';w.appendChild(x);w.appendChild(el('span','s am','baaki'));
 var b=el('button','tk',go?'Print →':'Tick karein'),z=0,h;b.type='button';b.onclick=function(){if(AS){b.textContent='Preview only';setTimeout(function(){b.textContent=go?'Print →':'Tick karein';},2000);return;}
  if(go){b.disabled=true;done(k,function(){location.href=go;});return;}
  if(!z){z=1;b.textContent='Pakka?';b.classList.add('on');h=setTimeout(function(){z=0;b.textContent='Tick karein';b.classList.remove('on');},5000);return;}
  clearTimeout(h);b.disabled=true;b.textContent='…';done(k,function(r){if(r&&r.ok){mine();return;}z=0;b.disabled=false;b.classList.remove('on');b.textContent='Nahi hua — dobara';});};
 w.appendChild(b);return {o:0,n:w};}
function cnt(t,n,s,href){return n==null?FAIL(t,href):{o:n?0:2,n:line(t,n?s:'✓',n?'am':'gr',href)};}
function calls1(t,f){if(!f)return FAIL(t,'/portal/console/staff');var r={o:f.called<f.due?0:2,n:line(t,'','',cu('calls'))};if(!f.due){r.n.lastChild.textContent='✓';r.n.lastChild.className='s gr';return r;}r.n.lastChild.style.fontWeight='400';tri(r.n.lastChild,'',[f.reached,f.called,f.due]);r.n.lastChild.firstChild.remove();return r;}
function eve(){if(!EV||!EVD)return;var d=EVD;FZ=d.phase;if(FZ==='day'){$('w4').hidden=$('w5').hidden=true;S.e=[];S.n=[];return;}
 var x=d.xray,E=[calls1('Call karein — Grace, jo reh gaye',CF&&CF.grace),calls1('Call karein — Overdue',CF&&CF.overdue),
  cnt('X-ray file karein — aaj subah ke',x?x.today+x.older:null,x?(x.today?(x.today+(x.older?(' · pehle ka '+x.older):'')):('pehle ka '+x.older)):'','/finance/slips/pending?t=xray'),
  cnt('Blood report lab se email karwayein',d.blood,d.blood+' baaki','/finance/slips/pending?t=blood'),own('tubes','Reception mein tube, syringe poore karein'),own('charge','Mobile phone charge karein')];
 S.e=E;var N=[];if(FZ==='night'){N.push(own('stmt','Lab daily statement print karein','/finance/lab/statement'));
  if(d.docterz===null)N.push(FAIL('Docterz ki report','/finance/clinic/day'));else if(d.docterz)[['consultation','Docterz Consultation report'],['followup','Docterz Follow-up log']].forEach(function(k){N.push({o:d.docterz[k[0]]?2:0,n:line(k[1],d.docterz[k[0]]?'✓':'baaki',d.docterz[k[0]]?'gr':'am','')});});}
 S.n=N;var B=$('b5');if($('or').parentNode!==B.parentNode)B.parentNode.appendChild($('or'));
 band('5',S.e,ORD);band('4',S.n,0);$('w5').hidden=false;$('w4').hidden=FZ!=='night';
 if(P0!==FZ){P0=FZ;var big=window.matchMedia&&window.matchMedia('(min-width:900px)').matches;$('w5').open=FZ==='shaam'||big;$('w4').open=true;}paint();}
function band(i,R,more){var o=left(R)+(more?1:0);$('n'+i).textContent=say(R,o);$('w'+i).classList.toggle('ok',!o);fill($('b'+i),R);
 if(i==='4'&&R.some(function(r){return r.o===0&&/Docterz/.test(r.n.textContent);}))$('b4').appendChild(el('div','foot','Docterz report: reception PC par nikaliye'));}
var MON=/^''')
p = rep(p, "(c.lines||[]).forEach(function(s){if(s.key==='register')", "(c.lines||[]).forEach(function(s){if(EV&&s.key==='xray')return;if(s.key==='register')")
p = rep(p, " if(!t.textContent){t.className=nul?", " if(EV){ORD=w+c+s+l+pr;if(EVD)eve();}\n if(!t.textContent){t.className=nul?")
p = rep(p, " if(a.ok&&a.inn){ATT=", " if(EV){if(d.evening){EVD=d.evening;FZ=EVD.phase;if(CF&&FZ!=='day')$('ct').textContent='';eve();}else if(d.evening===null){$('w5').hidden=false;$('n5').textContent='abhi nahi khula';}}\n if(a.ok&&a.inn){ATT=")
p = rep(p, "j('/finance/slips/api/pending-blood').then(function(d){tile('t_rb',!d||!d.ok?'':", "j('/finance/slips/api/pending-blood').then(function(d){tile('t_rb',!d||!d.ok||(EV&&FZ!=='day')?'':")
save("reception_home.py", p)
print({n: hashlib.md5(open(N + "/" + n, "rb").read()).hexdigest()[:8] for n in FROM})
