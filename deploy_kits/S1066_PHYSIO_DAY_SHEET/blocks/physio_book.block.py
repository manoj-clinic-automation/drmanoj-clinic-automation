

# =====================================================================================================================
# S1066_PHYSIO_DAY_SHEET (02-Dec-2026, the parent's session 598; S593_PHYSIO_PLAN_FINAL K1, D1220; the owner's "go" 09:45 IST,
# the mock-up https://claude.ai/artifact/Fc1vwQDRhswyrK8gBv17Fd passed 08:07-08:24). Bhati's page and the owner's report:
#   * THE DAY SHEET (Clinic tab): one day at a time (< > and a list from the floor), reception's figure for that day on top,
#     many slip lines and ONE Save (all or nothing), a Subah / Shaam switch that stays set (kept on each slip, column sess),
#     the slip box BLANK (F-1925: the book's own number is typed, never guessed), the patient as a clinic ID or a name with
#     a mobile, "Date galat?" on every saved slip (moves it to its right day: the old row voided 'date', a new row written --
#     the money never UPDATEd), and the day's verdict against reception.
#   * BAAKI DIN: every day from the floor to yesterday that is not yet right -- not entered, differs, Cash/UPI split differs,
#     or slips on a day the clinic was shut -- by month, each opening its day sheet; the days that match counted.
#   * HOME VISIT (the name everywhere): one card per patient -- "Visit ho gaya" in one tap (today, the patient's rate),
#     "Payment received" opens his page; the month calendar stays on his page.
#   * THE SUNDAY RULE (the owner, 08:15 + 08:24): every day stands alone. Until the setting physio_book.sunday_alone_from
#     (written by K2, the reception's Sunday box; default never) a Sunday with no reception figure is read with the Monday
#     after it -- reception wrote Sun + Mon in Monday's figure -- and nothing in the money is rewritten.
#   * THE REPORT (owner, English): opens on the latest month with Bhati's slips; four tiles; every day of the month with its
#     status -- Matched / Differs / Not entered / Cash-UPI split / Sunday (in Monday's total) / Clinic shut -- date to check;
#     patient-wise (clinic, with the record link) and home visits; month totals.
# Reception's total is the money (clinic_physio_day, READ ONLY here); Bhati's slips say who it was. Tables: one column added
# (physio_session.sess, default ''); nothing else changes in the schema. Nothing here writes clinic_physio_day, packs, the day
# revenue or the morning match.
S1066_ALONE_KEY = "physio_book.sunday_alone_from"
S1066_ALONE_DEFAULT = "9999-12-31"
S1066_ROWS = 3
S1066_ROWS_MAX = 30
S1066_SESS = (("subah", "Subah"), ("shaam", "Shaam"))
S1066_SESS_COOKIE = "physio_sess"
_s1066_ready = False

MSG["newhome"] = "✓ Home visit patient jud gaya"
MSG["sheet"] = "✓ {n} slip save ho gayi"
MSG["moved"] = "✓ Slip sahi din par chali gayi"
MSG["tap"] = "✓ Aaj ka visit likh diya"
ERR["clinic_only"] = "Home visit Bhati ji hi likhte hain. Aap Clinic ki slips likhiye."
ERR["exists"] = "Is patient ka home visit pehle se chal raha hai — neeche dekhiye."
ERR["moveday"] = "Sahi din chuniye (floor se aaj tak, aur alag din)."
ERR["twice"] = "Is patient ka aaj ka visit pehle se likha hai."


def _s1066_ensure(con):
    global _s1066_ready
    _ensure(con)
    if _s1066_ready:
        return
    have = {r[1] for r in con.execute("PRAGMA table_info(physio_session)")}
    if "sess" not in have:
        try:
            con.execute("ALTER TABLE physio_session ADD COLUMN sess TEXT NOT NULL DEFAULT ''")
            con.commit()
        except Exception:                        # noqa: BLE001 -- review NOTE: a second worker added it first
            con.rollback()
            if "sess" not in {r[1] for r in con.execute("PRAGMA table_info(physio_session)")}:
                raise
    _s1066_ready = True


def s1066_alone_from(con):
    v = str(_setting(con, S1066_ALONE_KEY, S1066_ALONE_DEFAULT) or "").strip()
    return v if _iso_ok(v) else S1066_ALONE_DEFAULT


def _s1066_wd(d):
    return dt.date.fromisoformat(d).weekday()       # Monday 0 ... Sunday 6


def _s1066_prev(d):
    return (dt.date.fromisoformat(d) - dt.timedelta(days=1)).isoformat()


def s1066_slips(con, d):
    """Bhati's clinic slips of one day: n, cash, upi (paise)."""
    out = dict(n=0, cash=0, upi=0)
    for r in con.execute("SELECT s.mode, s.amount_p FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                         "WHERE c.kind='clinic' AND s.day=? AND s.voided_at=''", (d,)):
        out["n"] += 1
        if r["mode"] in ("cash", "upi"):
            out[r["mode"]] += r["amount_p"] or 0
    return out


def s1066_rec(con, d):
    """Reception's figure of one day (clinic_physio_day, read only), or None when nothing is written."""
    try:
        r = con.execute("SELECT cash_p, upi_p FROM clinic_physio_day WHERE business_date=?", (d,)).fetchone()
    except Exception:                            # noqa: BLE001
        return None
    return dict(cash=r["cash_p"] or 0, upi=r["upi_p"] or 0) if r else None


def s1066_clinic_open(con, d):
    """Docterz holds lines of that day -> the clinic was open."""
    try:
        return con.execute("SELECT 1 FROM clinic_day_line WHERE business_date=? LIMIT 1", (d,)).fetchone() is not None
    except Exception:                            # noqa: BLE001
        return False


def s1066_status(con, d):
    """One day's verdict. dict(key, day, b, r, pair, diff). key: ok | baaki | differs | split | shut | sunday | wait | none."""
    alone = s1066_alone_from(con)
    b = s1066_slips(con, d)
    r = s1066_rec(con, d)
    out = dict(day=d, b=b, r=r, pair=None, diff=0)
    sun = _s1066_wd(d) == 6
    if sun and d < alone and r is None:
        out["key"] = "sunday" if b["n"] else "none"
        return out
    if _s1066_wd(d) == 0:
        p = _s1066_prev(d)
        if p < alone and s1066_rec(con, p) is None:
            pb = s1066_slips(con, p)
            out["pair"] = p
            out["b_own"] = dict(b)
            b = dict(n=b["n"] + pb["n"], cash=b["cash"] + pb["cash"], upi=b["upi"] + pb["upi"])
            out["b"] = b
    if r is None:
        if not b["n"]:
            out["key"] = "none"
        elif d >= _today().isoformat() or sun or s1066_clinic_open(con, d):
            out["key"] = "wait"
        else:
            out["key"] = "shut"
        return out
    rt, bt = r["cash"] + r["upi"], b["cash"] + b["upi"]
    out["diff"] = bt - rt
    if not rt and not b["n"]:
        out["key"] = "none"
    elif not b["n"]:
        out["key"] = "baaki"
    elif b["cash"] == r["cash"] and b["upi"] == r["upi"]:
        out["key"] = "ok"
    elif bt == rt:
        out["key"] = "split"
    else:
        out["key"] = "differs"
    return out


def s1066_words(st, lang="hi"):
    """The status in words: (pill text, pill colour class)."""
    k, diff = st["key"], abs(st.get("diff") or 0)
    if lang == "en":
        return {"ok": ("Matched" + (" (with Sunday)" if st.get("pair") else ""), "pg"),
                "baaki": ("Not entered", "pr"), "differs": ("Differs %s" % _r(diff), "pa"), "split": ("Cash / UPI split differs", "pa"),
                "shut": ("Clinic shut — date to check", "pa"), "sunday": ("Sunday · in Monday's total", "pn"),
                "wait": ("Reception not written yet", "pn"), "none": ("No physio posted", "pn")}[k]
    return {"ok": ("Mil gaya", "pg"), "baaki": ("Baaki", "pr"), "differs": ("Farak %s" % _r(diff), "pa"),
            "split": ("Cash / UPI alag", "pa"), "shut": ("Date dekhiye", "pa"), "sunday": ("Ravivaar — Monday ke saath", "pn"),
            "wait": ("Reception ne abhi nahi likha", "pn"), "none": ("—", "pn")}[k]


def s1066_baaki(con):
    """Every day from the floor to yesterday that is not right yet (oldest first), and how many match."""
    lo = floor_day(con)
    y = (_today() - dt.timedelta(days=1)).isoformat()
    days = set()
    for sql in ("SELECT DISTINCT business_date FROM clinic_physio_day WHERE business_date BETWEEN ? AND ?",
                "SELECT DISTINCT s.day FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                "WHERE c.kind='clinic' AND s.voided_at='' AND s.day BETWEEN ? AND ?"):
        try:
            days.update(r[0] for r in con.execute(sql, (lo, y)))
        except Exception:                        # noqa: BLE001
            pass
    alone = s1066_alone_from(con)               # review SHOULD 2: a Sunday's slips are judged on the Monday after it
    for d in list(days):
        if _s1066_wd(d) == 6 and d < alone:
            m = (dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat()
            if m <= y:
                days.add(m)
    todo, ok = [], 0
    for d in sorted(days):
        st = s1066_status(con, d)
        if st["key"] == "ok":
            ok += 1
        elif st["key"] in ("baaki", "differs", "split", "shut"):
            todo.append(st)
    return todo, ok


def _s1066_sess_default():
    v = request.cookies.get(S1066_SESS_COOKIE, "")
    if v in dict(S1066_SESS):
        return v
    return "subah" if _now().hour < 14 else "shaam"


def s1066_resolve(con, text):
    """A line's patient as typed: (spec, label, err). spec: ('p', id) | ('c', clinic_id) | ('new', name, mobile)."""
    t = re.sub(r"\s+", " ", str(text or "")).strip()[:100]
    if not t:
        return None, "", "who"
    if re.fullmatch(r"[A-Za-z0-9/\-]{2,20}", t) and not re.fullmatch(r"(?:\+?91)?[6-9]\d{9}", t):
        r = con.execute("SELECT id, name, clinic_id FROM physio_patient WHERE clinic_id=? COLLATE NOCASE ORDER BY id LIMIT 1", (t,)).fetchone()
        if r:
            return ("p", r["id"]), "%s · %s" % (r["name"], r["clinic_id"]), None
        try:
            d = con.execute("SELECT clinic_id, patient FROM clinic_day_line WHERE clinic_id=? COLLATE NOCASE "
                            "ORDER BY business_date DESC LIMIT 1", (t,)).fetchone()
        except Exception:                        # noqa: BLE001
            d = None
        if d and d["clinic_id"]:
            return ("c", d["clinic_id"]), "%s · %s" % ((d["patient"] or "?").strip(), d["clinic_id"]), None
        if not re.search(r"[A-Za-z]{2}", t):
            return None, "", "id"
    m = re.search(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)", t)
    mob = _mobile(m.group(0)) if m else None
    name = re.sub(r"\s+", " ", (t[:m.start()] + " " + t[m.end():]) if m else t).strip(" ,-")
    if mob:
        named = len(re.sub(r"[^A-Za-z]", "", name)) >= 2
        if named:                                # review SHOULD 1: a shared family mobile -- the typed name decides
            r = con.execute("SELECT id, name, clinic_id FROM physio_patient WHERE mobile=? AND name=? COLLATE NOCASE ORDER BY id LIMIT 1",
                            (mob, name[:80])).fetchone()
        else:                                    # second look SHOULD: two patients on one mobile -> ask for the name, never guess
            rs = list(con.execute("SELECT id, name, clinic_id FROM physio_patient WHERE mobile=? ORDER BY id LIMIT 2", (mob,)))
            if len(rs) > 1:
                return None, "", "name"
            r = rs[0] if rs else None
        if r:
            return ("p", r["id"]), "%s%s" % (r["name"], (" · " + r["clinic_id"]) if r["clinic_id"] else ""), None
        if named:
            return ("new", name[:80], mob), "%s (naya)" % name[:80], None
        return None, "", "name"
    if re.search(r"[A-Za-z]", t) and not re.search(r"\d", t):
        rs = list(con.execute("SELECT id, name, clinic_id FROM physio_patient WHERE name=? COLLATE NOCASE ORDER BY id LIMIT 2", (t,)))
        if len(rs) == 1:
            r = rs[0]
            return ("p", r["id"]), "%s%s" % (r["name"], (" · " + r["clinic_id"]) if r["clinic_id"] else ""), None
        return None, "", "mobile"
    return None, "", "id"


S1066_LINE_ERR = {"who": "Clinic ID ya naam likhiye", "id": "Yeh Clinic ID nahi mili — naam ke saath mobile likhiye",
                  "mobile": "Naya patient: naam ke saath mobile likhiye", "name": "Mobile ke saath naam bhi likhiye",
                  "slip": "Slip number likhiye (sirf ank)", "dup": "Yeh slip number pehle se likha hai",
                  "dupform": "Yeh slip number is sheet mein do baar hai", "amount": "Amount sahi likhiye", "mode": "Cash ya UPI chuniye"}


def _s1066_nav(con, day):
    days = _days_back(con)
    i = days.index(day) if day in days else 0
    newer = days[i - 1] if i > 0 else None
    older = days[i + 1] if i + 1 < len(days) else None
    opts = "".join("<option value='%s'%s>%s</option>" % (d, " selected" if d == day else "", _short(d)) for d in days)

    def arrow(d, s, w):
        if d:
            return "<a class='nv' href='/finance/physio/book?day=%s' aria-label='%s'>%s</a>" % (d, w, s)
        return "<span class='nv off' aria-hidden='true'>%s</span>" % s
    return ("<div class='card dayc'><div class='navr'>%s<div class='dname'><b>%s</b><form method='get' action='/finance/physio/book' class='row'>"
            "<select name='day' class='note' aria-label='Din chuniye' onchange='this.form.submit()'>%s</select>"
            "<noscript><button type='submit' class='save'>Kholo</button></noscript></form></div>%s</div>" % (
                arrow(older, "‹", "Pichhla din"), dt.date.fromisoformat(day).strftime("%a %d %b"), opts, arrow(newer, "›", "Agla din")))


def _s1066_rec_box(con, day, st):
    r = st["r"]
    if st["key"] == "sunday":
        return ("<div class='recb'><div class='mut'>Ravivaar</div><div>Reception ne is Ravivaar ka physio <b>Monday ke saath</b> likha "
                "(Nov tak). Aapki slips isi din par rahengi; milaan Monday par hota hai.</div></div></div>")
    if r is None:
        return "<div class='recb'><div class='mut'>Reception ne is din abhi kuch nahi likha.</div></div></div>"
    note = ""
    if st.get("pair"):
        note = "<div class='mut'>Is Monday ke jod mein %s (Ravivaar) bhi hai — reception ne dono din ek saath likhe.</div>" % _short(st["pair"])
    return ("<div class='recb'><div class='mut'>Reception ne is din likha</div><div class='recf'>Cash %s · UPI %s · <b>kul %s</b></div>%s</div></div>" % (
        _r(r["cash"]), _r(r["upi"]), _r(r["cash"] + r["upi"]), note))


def _s1066_line(i, v, rate, e):
    v = v or {}
    err = ("<div class='le'>%s</div>" % _esc(S1066_LINE_ERR.get(e, e))) if e else ""
    mode = v.get("mode") or ""
    amt = v.get("amt") if v.get("amt") not in (None, "") else "{:g}".format(rate / 100.0)
    return ("<div class='ln%s' data-i='%d'><div class='lg'>"
            "<input name='slip_%d' class='li' inputmode='numeric' aria-label='Slip number' placeholder='slip' value='%s' autocomplete='off'>"
            "<div><input name='who_%d' class='li who' aria-label='Clinic ID ya naam' placeholder='ID ya naam + mobile' value='%s' autocomplete='off' data-i='%d'>"
            "<div class='lw' id='lw%d'>%s</div></div>"
            "<input name='amt_%d' class='li r' inputmode='decimal' aria-label='Amount' value='%s'></div>"
            "<div class='two2'><label class='mb'><input type='radio' name='mode_%d' value='cash'%s> Cash</label>"
            "<label class='mb'><input type='radio' name='mode_%d' value='upi'%s> UPI</label></div>%s</div>" % (
                " lerr" if e else "", i, i, _esc(v.get("slip") or ""), i, _esc(v.get("who") or ""), i, i, _esc(v.get("label") or ""), i,
                _esc(amt), i, " checked" if mode == "cash" else "", i, " checked" if mode == "upi" else "", err))


S1066_JS = """<script>
(function(){
 var box=document.getElementById('lines'); if(!box) return;
 function look(el){var i=el.getAttribute('data-i'),w=document.getElementById('lw'+i),q=el.value.trim();
  if(!w) return; if(q.length<2){w.textContent='';return;}
  fetch('/finance/physio/book/api/who?q='+encodeURIComponent(q),{credentials:'same-origin'}).then(function(r){return r.json()}).then(function(j){
   w.textContent=j.ok?('\\u2713 '+j.label):(j.why||''); w.className='lw '+(j.ok?'lok':'lno');}).catch(function(){});}
 box.addEventListener('change',function(ev){if(ev.target.classList.contains('who')) look(ev.target);});
 var add=document.getElementById('addln'); if(add){add.addEventListener('click',function(ev){
  var rows=document.getElementById('rows'),n=parseInt(rows.value,10)+1,last=box.lastElementChild; if(!last||n>%d) return; ev.preventDefault();
  var o=last.getAttribute('data-i'),c=last.cloneNode(true); c.setAttribute('data-i',String(n)); c.classList.remove('lerr');
  var ins=c.querySelectorAll('input'); for(var k=0;k<ins.length;k++){var t=ins[k],nm=t.getAttribute('name')||'';
   t.setAttribute('name',nm.replace('_'+o,'_'+n)); if(t.getAttribute('data-i')) t.setAttribute('data-i',String(n));
   if(t.type==='radio'){t.checked=false}else if(nm.indexOf('amt_')!==0){t.value=''}}
  var le=c.querySelector('.le'); if(le) le.parentNode.removeChild(le);
  var lw=c.querySelector('.lw'); if(lw){lw.textContent=''; lw.id='lw'+n; lw.className='lw';}
  box.appendChild(c); rows.value=String(n);});}
})();
</script>""" % S1066_ROWS_MAX


def s1066_sheet(con, a, typed=None, errs=None, top_err=""):
    """The day sheet (the Clinic tab)."""
    _s1066_ensure(con)
    typed = typed or {}
    day = typed.get("day") or a.get("day") or _today().isoformat()
    if not _day_ok(con, day):
        day = _today().isoformat()
    rate = _int_setting(con, CLINIC_RATE_KEY, CLINIC_RATE_P)
    st = s1066_status(con, day)
    out = [_s1066_nav(con, day) + _s1066_rec_box(con, day, st)]
    try:
        nrows = int(typed.get("rows") or a.get("rows") or S1066_ROWS)
    except (TypeError, ValueError):
        nrows = S1066_ROWS
    nrows = max(1, min(S1066_ROWS_MAX, nrows))
    sess = typed.get("sess") or _s1066_sess_default()
    lines = "".join(_s1066_line(i, (typed.get("lines") or {}).get(i), rate, (errs or {}).get(i)) for i in range(1, nrows + 1))
    sb = "".join("<label class='sb'><input type='radio' name='sess' value='%s'%s> %s</label>" % (k, " checked" if k == sess else "", w)
                 for k, w in S1066_SESS)
    out.append("<form method='post' action='/finance/physio/book/sheet' class='card'><h2>Is din ki slips</h2>%s"
               "<input type='hidden' name='day' value='%s'><input type='hidden' name='rows' id='rows' value='%d'>"
               "<div class='two2'>%s</div><div class='lh'><span>Slip no.</span><span>Clinic ID → patient</span><span class='r'>₹</span></div>"
               "<div id='lines'>%s</div>"
               "<p><a id='addln' class='addl' href='/finance/physio/book?day=%s&amp;rows=%d'>+ Ek aur slip</a></p>"
               "<button type='submit' class='save wide'>Save karo</button></form>" % (
                   ("<div class='bad'>%s</div>" % _esc(top_err)) if top_err else "", day, nrows, sb, lines, day, min(S1066_ROWS_MAX, nrows + 3)))
    out.append(_s1066_verdict(con, st))
    out.append(_s1066_saved(con, day))
    out.append(S1066_JS)
    return "".join(out)


def _s1066_verdict(con, st):
    b, r, k = st["b"], st["r"], st["key"]
    mine = "Aapki slips (%d): Cash %s · UPI %s = %s" % (b["n"], _r(b["cash"]), _r(b["upi"]), _r(b["cash"] + b["upi"]))
    if st.get("pair"):
        mine += " (Ravivaar %s ke saath)" % _short(st["pair"])
    if k == "ok":
        return "<div class='gbox'><b>✓ Din poora — reception se mil gaya</b><div>%s</div></div>" % mine
    if k == "none":
        return "<div class='nbox'>%s</div>" % mine
    if k == "sunday":
        return "<div class='nbox'>%s<div>Ravivaar ka milaan Monday ki sheet par hota hai.</div></div>" % mine
    if k == "wait":
        return "<div class='nbox'>%s<div>Reception ka jod aane par yahan milaan dikhega.</div></div>" % mine
    if k == "shut" and st.get("pair"):
        return ("<div class='ybox'>%s<div><b>%s (Ravivaar) ki slips ke liye reception ne Monday ko kuch nahi likha</b> — Ravivaar ki sheet "
                "kholkar slips aur date dekhiye.</div></div>" % (mine, _short(st["pair"])))
    if k == "shut":
        return ("<div class='ybox'>%s<div><b>Is din clinic band tha</b> — slip book dekh kar date sahi ho to theek; warna har slip par "
                "\"Date galat?\" se sahi din chuniye.</div></div>" % mine)
    rt = (r["cash"] + r["upi"]) if r else 0
    if k == "baaki":
        what = "Reception ne %s likha — is din ki slips likhiye" % _r(rt)
    elif k == "split":
        what = "Jod barabar hai, par Cash / UPI alag — reception: Cash %s · UPI %s" % (_r(r["cash"]), _r(r["upi"]))
    else:
        what = "Reception se %s %s — baaki slips likhiye ya galat hatayiye" % (_r(abs(st["diff"])), "kam" if st["diff"] < 0 else "zyada")
    return "<div class='ybox'>%s<div><b>%s</b></div></div>" % (mine, what)


def _s1066_saved(con, day):
    rows = day_clinic(con, day)
    if not rows:
        return "<div class='card'><h2>Saved slips</h2><p class='mut'>Is din abhi koi slip save nahi hui.</p></div>"
    opts = "".join("<option value='%s'>%s</option>" % (d, _short(d)) for d in _days_back(con) if d != day)
    body = []
    for r in rows:
        keys = r.keys()
        sess = dict(S1066_SESS).get(r["sess"], "") if "sess" in keys else ""
        if r["voided_at"]:
            why = "din badla" if r["void_why"] == "date" else dict(VOID_WHY).get(r["void_why"], r["void_why"])
            body.append("<div class='sv void'><b>%s</b> · %s · %s · hata di (%s)</div>" % (
                r["slip_no"] or "—", _esc(r["name"]), _r(r["amount_p"]), _esc(why)))
            continue
        mv = ("<details class='vd'><summary>Date galat?</summary><form method='post' action='/finance/physio/book/move' class='row'>"
              "<input type='hidden' name='id' value='%d'><select name='to' class='note' aria-label='Sahi din'>%s</select>"
              "<button type='submit' class='save'>Is din bhejo</button></form></details>" % (r["id"], opts))
        body.append("<div class='sv'><div><b>%s</b> · %s%s · %s %s%s</div>%s%s</div>" % (
            r["slip_no"] or "—", _esc(r["name"]), (" <span class='mut'>%s</span>" % _esc(r["clinic_id"])) if r["clinic_id"] else "",
            _r(r["amount_p"]), (r["mode"] or "").upper(), (" · " + sess) if sess else "", mv,
            _void_form("session", r["id"], "/finance/physio/book?day=%s" % day)))
    inside, before = missing_slips(con, day)
    miss = ""
    if inside or before:
        parts = (["beech mein: %s" % ", ".join(str(n) for n in inside)] if inside else []) + (
            ["pichhle din ke baad: %s" % ", ".join(str(n) for n in before)] if before else [])
        miss = "<p class='bad'>Slip number chhoot gaye — %s</p>" % "; ".join(parts)
    return "<div class='card'><h2>Saved slips</h2>%s%s</div>" % ("".join(body), miss)


def s1066_baaki_tab(con):
    todo, ok = s1066_baaki(con)
    if not todo:
        return ("<div class='gbox'><b>✓ Koi din baaki nahi</b><div>%d din reception se mil gaye. Ab roz us din ki sheet bhariye.</div></div>" % ok)
    months = {}
    for st in todo:
        months.setdefault(st["day"][:7], []).append(st)
    tiles = "".join("<div class='mt'><div>%s</div><b>%d din</b><div>%s</div></div>" % (
        dt.date.fromisoformat(ym + "-01").strftime("%B"), len(xs),
        _r(sum(((x["r"] or {}).get("cash", 0) + (x["r"] or {}).get("upi", 0)) for x in xs if x["key"] == "baaki")))
        for ym, xs in sorted(months.items()))
    out = ["<div class='card'><div class='mut'>Yeh din abhi reception se nahi mile. Din tap karein — us din ki sheet khulti hai, upar reception ka jod.</div>"
           "<div class='mts'>%s</div></div>" % tiles]
    for ym, xs in sorted(months.items()):
        li = []
        for st in xs:
            pill, cls = s1066_words(st)
            r = st["r"]
            sub = ("Reception %s · aapki %d slips" % (_r(r["cash"] + r["upi"]), st["b"]["n"])) if r else (
                "Aapki %d slips · reception ne kuch nahi likha" % st["b"]["n"])
            li.append("<a class='bd' href='/finance/physio/book?day=%s'><span><b>%s</b><br><span class='mut'>%s</span></span>"
                      "<span class='pill %s'>%s</span></a>" % (st["day"], dt.date.fromisoformat(st["day"]).strftime("%a %d %b"), sub, cls, _esc(pill)))
        out.append("<div class='card'><h2>%s</h2>%s</div>" % (dt.date.fromisoformat(ym + "-01").strftime("%B %Y"), "".join(li)))
    out.append("<div class='gbox'><b>Mil gaye din — %d</b><div>Aapki slips = reception.</div></div>" % ok)
    out.append("<p class='mut'>Ravivaar physio ka din hai. Nov tak reception ne Ravivaar ka paisa Monday ke saath likha — "
               "aapki Ravivaar ki slips Ravivaar par hi rahengi, milaan Monday par.</p>")
    return "".join(out)


def _s1066_home_cards(con):
    t = _today().isoformat()
    m0 = t[:7] + "-01"
    cards = []
    for c in home_courses(con):
        if c["status"] == "closed":
            continue
        s = course_sums(con, c["id"])
        mn = con.execute("SELECT COUNT(*) FROM physio_session WHERE course_id=? AND voided_at='' AND day BETWEEN ? AND ?", (c["id"], m0, t)).fetchone()[0]
        today_done = t in _home_days(con, c["patient_id"])
        if c["status"] != "active":
            tap = "<span class='mut'>Ruka hua — patient kholiye</span>"
        elif today_done:
            tap = "<button type='button' class='hb done' disabled>Aaj likha gaya</button>"
        else:
            tap = ("<form method='post' action='/finance/physio/book/home/tap' class='inline0'><input type='hidden' name='course' value='%d'>"
                   "<button type='submit' class='hb go'>Visit ho gaya ✓</button></form>" % c["id"])
        cards.append("<div class='card hc'><div class='hrow'><a href='/finance/physio/book/home/%d'><b>%s</b></a>%s<span class='mut'>%s / visit</span></div>"
                     "<div class='mut'>Aakhri visit: %s · Is mahine %d visit · Baaki <b>%s</b></div>"
                     "<div class='two2'>%s<a class='hb pay' href='/finance/physio/book/home/%d'>Payment received</a></div></div>" % (
                         c["id"], _esc(c["name"]), (" <span class='mut'>· ID %s</span>" % _esc(c["clinic_id"])) if c["clinic_id"] else "",
                         _r(c["rate_p"]), _short(s["last"]) if s["last"] else "—", mn, _r(s["due"]), tap, c["id"]))
    return "".join(cards) if cards else "<div class='card'><p class='mut'>Abhi koi home visit patient nahi.</p></div>"


def _s1066_home_new(con, a):
    rate = _int_setting(con, HOME_RATE_KEY, HOME_RATE_P)
    key = (a.get("pick") or "").strip()
    lab = pick_label(con, key)
    rt = ("<tr><th class='sec'>Ek visit ₹</th><td><input name='rate' class='amt' inputmode='decimal' value='%s'></td></tr>" % "{:g}".format(rate / 100.0)
          + "<tr><th class='sec'>Shuru kab hua</th><td><input type='date' name='started' class='note' value='%s' min='%s' max='%s'></td></tr>" % (
              _today().isoformat(), floor_day(con), _today().isoformat()))
    card = ["<details class='card'%s><summary><b>+ Naya home visit patient</b> <span class='mut'>(Clinic ID ya naam + mobile)</span></summary>" % (
        " open" if (key or a.get("q")) else "")]
    if lab:
        card.append("<form method='post' action='/finance/physio/book/home/new' class='entry'><input type='hidden' name='pick' value='%s'>"
                    "<table class='grid nums'><tbody><tr><th class='sec'>Patient</th><td><b>%s</b> %s</td></tr>"
                    "<tr><th class='sec'>Mobile</th><td><input name='mobile' class='note' inputmode='tel' maxlength='14' placeholder='agar register mein nahi'></td></tr>%s"
                    "</tbody></table><button type='submit' class='save'>Shuru karo</button></form>" % (
                        _esc(key), _esc(lab[0]), ("· " + _esc(lab[1])) if lab[1] else "", rt))
    else:
        card.append(_pick_block(con, a, "home", ""))
        card.append("<form method='post' action='/finance/physio/book/home/new' class='entry'><table class='grid nums'><tbody>"
                    "<tr><th class='sec'>Naam</th><td><input name='name' class='note' maxlength='80'></td></tr>"
                    "<tr><th class='sec'>Mobile</th><td><input name='mobile' class='note' inputmode='tel' maxlength='14'></td></tr>%s"
                    "</tbody></table><button type='submit' class='save'>Naya patient jodo</button></form>" % rt)
    card.append("</details>")
    return "".join(card)


def _s1066_home_tab(con, a):
    closed = [c for c in home_courses(con) if c["status"] == "closed"]
    tail = ""
    if closed:
        tail = "<details class='card'><summary>Band (%d)</summary>%s</details>" % (len(closed), "".join(
            "<p><a href='/finance/physio/book/home/%d'>%s</a></p>" % (c["id"], _esc(c["name"])) for c in closed))
    return ("<div class='card'><div class='mut'>Visit ka din</div><b class='big'>Aaj · %s</b> <span class='mut'>— purane din ka visit: patient kholiye "
            "(mahine ka calendar)</span></div>%s%s%s<p class='mut'>Home visit ka paisa aapka — clinic ki kamaai mein nahi; Dr sahab ki report "
            "mein alag dikhta hai.</p>" % (_today().strftime("%a %d %b"), _s1066_home_cards(con), _s1066_home_new(con, a), tail))


S1066_CSS = """<style>
.dayc{padding:12px}.navr{display:flex;align-items:center;justify-content:space-between;gap:8px}
a.nv,span.nv{min-width:48px;min-height:48px;display:inline-flex;align-items:center;justify-content:center;border:2px solid var(--line);border-radius:9px;
 background:#fff;font-size:26px;text-decoration:none;color:var(--accent)}span.nv.off{color:#8a9aa6}
.dname{flex:1;text-align:center}.dname b{font-size:22px}.dname .row{margin:4px 0 0}
.recb{background:#eef2f5;border-radius:8px;padding:10px;margin-top:10px}.recf{font-size:20px}
.two2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:8px 0}
label.sb,label.mb{display:flex;align-items:center;justify-content:center;gap:6px;min-height:48px;border:2px solid var(--line);border-radius:9px;background:#fff;font-size:18px;font-weight:600}
label.sb input,label.mb input{width:22px;height:22px}
.lh{display:grid;grid-template-columns:72px minmax(0,1fr) 80px;gap:6px;font-size:14px;color:var(--mut)}
.lg{display:grid;grid-template-columns:72px minmax(0,1fr) 80px;gap:6px;align-items:start}
.ln{border-bottom:1px solid #cfdae3;padding:8px 0}.ln.lerr{background:#fdecea}
input.li{width:100%;min-height:48px;font-size:19px;border:2px solid #5b6b76;border-radius:8px;padding:4px 8px;background:var(--entry)}
.lw{font-size:14px;min-height:18px}.lok{color:#1e6b3a}.lno{color:#9c2a20}.le{color:#9c2a20;font-weight:600;font-size:15px}
a.addl{display:block;text-align:center;border:2px dashed var(--accent);border-radius:9px;padding:12px;text-decoration:none;font-weight:600}
button.wide{width:100%;min-height:56px;font-size:21px}
.gbox{background:#dff0d8;border:2px solid #1e6b3a;border-radius:10px;padding:12px;margin:0 0 16px;color:#14451f}
.ybox{background:#fff4d6;border:2px solid #b7791f;border-radius:10px;padding:12px;margin:0 0 16px;color:#5b4210}
.nbox{background:#eef2f5;border:2px solid var(--line);border-radius:10px;padding:12px;margin:0 0 16px}
.sv{border-bottom:1px solid #cfdae3;padding:8px 0}.sv.void{color:#5f6a72;text-decoration:line-through}
.mts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:8px}.mt{background:#fbe9e9;border-radius:8px;padding:8px;color:#6b1f1f}.mt b{font-size:20px}
a.bd{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:10px 0;border-top:1px solid #cfdae3;text-decoration:none;color:var(--ink);min-height:44px}
.pill.pr{background:#8c2f2f;color:#fff}.pill.pa{background:#8a5a00;color:#fff}.pill.pg{background:#1e6b3a;color:#fff}.pill.pn{background:#e3e8eb}
a.tab.bk{color:#8c2f2f;border-color:#8c2f2f}a.tab.bk.on{background:#8c2f2f;color:#fff}
.hrow{display:flex;justify-content:space-between;gap:8px;align-items:baseline;flex-wrap:wrap}
.hb{display:flex;align-items:center;justify-content:center;min-height:54px;border-radius:9px;font-size:18px;font-weight:700;text-decoration:none;width:100%}
.hb.go{background:#1e6b3a;color:#fff;border:0}.hb.done{background:#eef2f5;color:var(--mut);border:2px solid var(--line)}
.hb.pay{background:#fff;color:var(--accent);border:2px solid var(--accent)}.inline0{margin:0}
</style>"""


def _s1066_head(con, tab, checker, a, clinic_only=False):
    note = ""
    if checker and not is_on(con):
        note = ("<div class='bad'>Preview — this page is still closed for Bhati. Open it from "
                "<a href='/finance/physio/book/report'>the report</a>.</div>")
    msg = MSG.get(a.get("msg") or "", "").replace("{n}", _esc((a.get("n") or "")[:4]))
    e = a.get("err") or ""
    etext = ERR.get(e, "").replace("{floor}", _human(floor_day(con)))
    flash = ("<div class='ok'>%s</div>" % msg if msg else "") + ("<div class='bad'>%s</div>" % etext if etext else "")
    baaki = a.get("tab") == "baaki"
    try:
        nb = len(s1066_baaki(con)[0])
    except Exception:                            # noqa: BLE001
        nb = 0
    tabs = ("<div class='tabs'><a class='tab%s' href='/finance/physio/book'>Clinic</a>%s"
            "<a class='tab bk%s' href='/finance/physio/book?tab=baaki'>Baaki din%s</a>%s</div>" % (
                " on" if tab == "clinic" and not baaki else "",
                "" if clinic_only else "<a class='tab%s' href='/finance/physio/book?tab=home'>Home visit</a>" % (" on" if tab == "home" else ""),
                " on" if baaki else "", (" · %d" % nb) if nb else "",
                "<a class='tab' href='/finance/physio/book/report'>Report ›</a>" if checker else ""))
    return S1066_CSS + note + tabs + flash


def _s1066_clinic_tab(con, a):
    _s1066_ensure(con)
    if a.get("tab") == "baaki":
        return s1066_baaki_tab(con)
    return s1066_sheet(con, a)


_clinic_tab = _s1066_clinic_tab
_home_tab = _s1066_home_tab
_head = _s1066_head


@bp.route("/finance/physio/book/api/who")
def s1066_api_who():
    from flask import jsonify                     # noqa: PLC0415
    u, roles, err = _gate()
    if err:
        return jsonify(ok=False, why=""), 403
    con = _db()
    _s1066_ensure(con)
    if not is_on(con) and "checker" not in roles:   # review SHOULD 3: closed register, no names
        return jsonify(ok=False, why="")
    spec, label, e = s1066_resolve(con, request.args.get("q") or "")
    if spec:
        return jsonify(ok=True, label=label)
    return jsonify(ok=False, why=S1066_LINE_ERR.get(e, ""))


def _s1066_page_again(con, u, typed, errs, top):
    roles = set(u.get("roles") or [])
    head = _head(con, "clinic", "checker" in roles, {}, _clinic_only(con, u, roles))
    return _shell("Physio register", head + s1066_sheet(con, {}, typed, errs, top))


@bp.route("/finance/physio/book/sheet", methods=["POST"])
def s1066_post_sheet():
    u, who, con, err = _write_gate()
    if err:
        return err
    _s1066_ensure(con)
    f = request.form
    day = f.get("day") or ""
    if not _day_ok(con, day):
        return _back("/finance/physio/book", err="day")
    sess = f.get("sess") if f.get("sess") in dict(S1066_SESS) else ""
    try:
        nrows = max(1, min(S1066_ROWS_MAX, int(f.get("rows") or S1066_ROWS)))
    except (TypeError, ValueError):
        nrows = S1066_ROWS
    typed = dict(day=day, rows=nrows, sess=sess, lines={})
    errs, good, seen = {}, [], {}
    for i in range(1, nrows + 1):
        v = dict(slip=(f.get("slip_%d" % i) or "").strip(), who=(f.get("who_%d" % i) or "").strip(),
                 amt=(f.get("amt_%d" % i) or "").strip(), mode=f.get("mode_%d" % i) or "")
        typed["lines"][i] = v
        if not v["slip"] and not v["who"]:
            continue
        if not re.fullmatch(r"\d{1,9}", v["slip"]) or int(v["slip"]) <= 0:
            errs[i] = "slip"
            continue
        n = int(v["slip"])
        if n in seen:
            errs[i] = "dupform"
            continue
        if slip_owner(con, n):
            errs[i] = "dup"
            continue
        spec, label, e = s1066_resolve(con, v["who"])
        v["label"] = label
        if not spec:
            errs[i] = e
            continue
        amt = _paise(v["amt"])
        if amt is None:
            errs[i] = "amount"
            continue
        if v["mode"] not in ("cash", "upi"):
            errs[i] = "mode"
            continue
        seen[n] = i
        good.append((i, n, spec, amt, v["mode"]))
    if errs or not good:
        top = "Kuch lines theek kijiye — kuch bhi save nahi hua." if errs else "Kam se kam ek slip likhiye."
        return _s1066_page_again(con, u, typed, errs, top)
    rate = _int_setting(con, CLINIC_RATE_KEY, CLINIC_RATE_P)
    if con.in_transaction:
        con.commit()
    con.execute("BEGIN IMMEDIATE")
    made, newp, newc = [], [], []
    try:
        for i, n, spec, amt, mode in good:
            if con.execute("SELECT 1 FROM physio_session WHERE slip_no=? AND voided_at=''", (n,)).fetchone():
                raise ValueError("dup:%d" % i)
            if spec[0] == "p":
                pid = spec[1]
            elif spec[0] == "c":
                r = con.execute("SELECT id FROM physio_patient WHERE clinic_id=? ORDER BY id LIMIT 1", (spec[1],)).fetchone()
                if r:
                    pid = r["id"]
                else:
                    d = con.execute("SELECT patient FROM clinic_day_line WHERE clinic_id=? ORDER BY business_date DESC LIMIT 1", (spec[1],)).fetchone()
                    pid = con.execute("INSERT INTO physio_patient (clinic_id, name, mobile, created_by, created_at) VALUES (?,?,?,?,?)",
                                      (spec[1], ((d["patient"] if d else "") or "?").strip(), "", who, _stamp())).lastrowid
                    newp.append((pid, dict(clinic_id=spec[1])))
            else:
                r = con.execute("SELECT id FROM physio_patient WHERE mobile=? AND name=? COLLATE NOCASE ORDER BY id LIMIT 1",
                                (spec[2], spec[1])).fetchone()
                if r:
                    pid = r["id"]
                else:
                    pid = con.execute("INSERT INTO physio_patient (clinic_id, name, mobile, created_by, created_at) VALUES ('',?,?,?,?)",
                                      (spec[1], spec[2], who, _stamp())).lastrowid
                    newp.append((pid, dict(name=spec[1], mobile=_mask(spec[2]))))
            c = con.execute("SELECT id FROM physio_course WHERE patient_id=? AND kind='clinic' ORDER BY (status='closed'), id DESC LIMIT 1",
                            (pid,)).fetchone()
            if c:
                cid = c["id"]
            else:
                cid = con.execute("INSERT INTO physio_course (patient_id, kind, rate_p, status, started, changed_at, changed_by) VALUES (?,?,?,?,?,?,?)",
                                  (pid, "clinic", rate, "active", day, _stamp(), who)).lastrowid
                newc.append((cid, dict(patient_id=pid, kind="clinic", rate_p=rate)))
            sid = con.execute("INSERT INTO physio_session (course_id, day, slip_no, amount_p, mode, by_whom, at, sess) VALUES (?,?,?,?,?,?,?,?)",
                              (cid, day, n, amt, mode, who, _stamp(), sess)).lastrowid
            made.append((sid, dict(course_id=cid, day=day, slip_no=n, amount_p=amt, mode=mode, sess=sess)))
        con.commit()
    except Exception as ex:                      # noqa: BLE001 -- another tap took a slip number first: nothing kept
        con.rollback()
        m = re.match(r"dup:(\d+)", str(ex))
        return _s1066_page_again(con, u, typed, {int(m.group(1)): "dup"} if m else {}, "Kuch bhi save nahi hua — dobara dabaiye.")
    for pid, after in newp:
        _audit_safe(con, "physio_patient", pid, "insert", None, after, who)
    for cid, after in newc:
        _audit_safe(con, "physio_course", cid, "insert", None, after, who)
    for sid, after in made:
        _audit_safe(con, "physio_session", sid, "insert", None, after, who)
    resp = _back("/finance/physio/book", day=day, msg="sheet", n=len(made))
    if sess:
        resp.set_cookie(S1066_SESS_COOKIE, sess, max_age=12 * 3600, samesite="Lax", secure=True, httponly=True)
    return resp


@bp.route("/finance/physio/book/move", methods=["POST"])
def s1066_post_move():
    """'Date galat?': the slip to its right day -- the old row voided 'date', a new row with the same number, amount and mode."""
    u, who, con, err = _write_gate()
    if err:
        return err
    _s1066_ensure(con)
    f = request.form
    rid, to = f.get("id") or "", f.get("to") or ""
    r = con.execute("SELECT s.*, c.kind FROM physio_session s JOIN physio_course c ON c.id=s.course_id WHERE s.id=? AND s.voided_at=''",
                    (int(rid),)).fetchone() if rid.isdigit() else None
    if not r or r["kind"] != "clinic":
        return _back("/finance/physio/book", err="gone")
    if not _day_ok(con, to) or to == r["day"]:
        return _back("/finance/physio/book", day=r["day"], err="moveday")
    if con.in_transaction:
        con.commit()
    con.execute("BEGIN IMMEDIATE")
    try:
        con.execute("UPDATE physio_session SET voided_at=?, voided_by=?, void_why='date' WHERE id=? AND voided_at=''", (_stamp(), who, r["id"]))
        nid = con.execute("INSERT INTO physio_session (course_id, day, slip_no, amount_p, mode, by_whom, at, sess) VALUES (?,?,?,?,?,?,?,?)",
                          (r["course_id"], to, r["slip_no"], r["amount_p"], r["mode"], who, _stamp(), r["sess"] or "")).lastrowid
        con.commit()
    except Exception:                            # noqa: BLE001
        con.rollback()
        return _back("/finance/physio/book", day=r["day"], err="gone")
    _audit_safe(con, "physio_session", r["id"], "void", dict(day=r["day"], amount_p=r["amount_p"]), dict(why="date", moved_to=to, new_id=nid), who)
    _audit_safe(con, "physio_session", nid, "insert", None, dict(course_id=r["course_id"], day=to, slip_no=r["slip_no"], amount_p=r["amount_p"],
                                                                   mode=r["mode"], moved_from=r["day"], old_id=r["id"]), who)
    return _back("/finance/physio/book", day=to, msg="moved")


@bp.route("/finance/physio/book/home/tap", methods=["POST"])
def s1066_post_home_tap():
    """One tap on the Home visit list: today's visit at the patient's rate; never a second visit on the same day."""
    u, who, con, err = _write_gate(home=True)
    if err:
        return err
    c = _home_course(con, request.form)
    if not c:
        return _back("/finance/physio/book", tab="home", err="gone")
    if c["status"] != "active":
        return _back("/finance/physio/book", tab="home", err="notactive")
    day = _today().isoformat()
    if not _day_ok(con, day, c["started"]):
        return _back("/finance/physio/book", tab="home", err="start")
    if con.in_transaction:
        con.commit()
    con.execute("BEGIN IMMEDIATE")
    if day in _home_days(con, c["patient_id"]):
        con.rollback()
        return _back("/finance/physio/book", tab="home", err="twice")
    sid = con.execute("INSERT INTO physio_session (course_id, day, slip_no, amount_p, mode, by_whom, at) VALUES (?,?,NULL,?,'',?,?)",
                      (c["id"], day, c["rate_p"], who, _stamp())).lastrowid
    con.commit()
    _audit_safe(con, "physio_session", sid, "insert", None, dict(course_id=c["id"], day=day, amount_p=c["rate_p"], home=1, tap=1), who)
    return _back("/finance/physio/book", tab="home", msg="tap")


# ---------------------------------------------------------------- the owner's report, reworked
def s1066_latest_month(con):
    r = con.execute("SELECT MAX(s.day) FROM physio_session s JOIN physio_course c ON c.id=s.course_id WHERE c.kind='clinic' AND s.voided_at='' "
                    "AND s.day<=?", (_today().isoformat(),)).fetchone()
    return (r[0] or _today().isoformat())[:7]


def s1066_month(con, ym):
    """Every day of a month up to today, from the floor (or with a reception figure): (day, status, own slips) + the tally."""
    first, last = _month_bounds(ym)
    upto = min(last, _today().isoformat())
    rows, tally = [], dict(rec=0, recdays=0, bn=0, bp=0, nb=0, nbp=0, ok=0)
    d = dt.date.fromisoformat(first)
    fl = floor_day(con)
    while d.isoformat() <= upto:
        di = d.isoformat()
        d += dt.timedelta(days=1)
        if di < fl and s1066_rec(con, di) is None:
            continue
        st = s1066_status(con, di)
        own = s1066_slips(con, di)
        r = st["r"]
        if r:
            tally["rec"] += r["cash"] + r["upi"]
            tally["recdays"] += 1
        tally["bn"] += own["n"]
        tally["bp"] += own["cash"] + own["upi"]
        if st["key"] == "baaki":
            tally["nb"] += 1
            tally["nbp"] += r["cash"] + r["upi"]
        if st["key"] == "ok":
            tally["ok"] += 1
        rows.append((di, st, own))
    return rows, tally


def s1066_report():
    u, err = _require("checker", unit=_unit)
    if err:
        return _shell("Physio register — report", "<div class='card'><h2>Not permitted</h2><p>This report is for the doctors.</p></div>"), 403
    con = _db()
    _s1066_ensure(con)
    ym = request.args.get("m") or ""
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", ym):
        ym = s1066_latest_month(con)
    first, last = _month_bounds(ym)
    on = is_on(con)
    out = [S1066_CSS]
    msg = {"on": "✓ The register is open for Bhati.", "off": "✓ The register is closed for Bhati."}.get(request.args.get("msg") or "")
    if msg:
        out.append("<div class='ok'>%s</div>" % msg)
    t0 = _today()
    keys = []
    for i in range(0, 14):
        yy, mn = t0.year, t0.month - i
        while mn <= 0:
            mn += 12
            yy -= 1
        keys.append("%04d-%02d" % (yy, mn))
    if ym not in keys:
        keys.insert(0, ym)
    opts = "".join("<option value='%s'%s>%s</option>" % (k, " selected" if k == ym else "", dt.date(int(k[:4]), int(k[5:7]), 1).strftime("%B %Y"))
                   for k in keys)
    out.append("<div class='card'><h2>Physiotherapy — Bhati's register beside reception · %s</h2>"
               "<p class='mut'>Reception's daily total is the clinic's money. Bhati's slips say who it was, patient by patient.</p>"
               "<form method='get' class='row'><select name='m' class='note' aria-label='Month'>%s</select><button type='submit' class='save'>Show</button></form>"
               "<p>For Bhati the register is <b>%s</b>. Days are matched from <b>%s</b>.</p>"
               "<form method='post' action='/finance/physio/book/switch' class='inline'><input type='hidden' name='on' value='%s'>"
               "<button type='submit' class='%s'>%s</button></form> <a class='btn' href='/finance/physio/book'>Bhati's page ›</a>"
               "<a class='btn' href='/finance/physio'>Reception's physiotherapy table ›</a></div>" % (
                   dt.date.fromisoformat(first).strftime("%B %Y"), opts, "OPEN" if on else "CLOSED (only the doctors see it)", _human(floor_day(con)),
                   "0" if on else "1", "clear" if on else "save", "Close it" if on else "Open the register for Bhati"))
    rows, tally = s1066_month(con, ym)
    out.append("<div class='rt'><div class='card'><div class='mut'>Reception — month</div><b class='big'>%s</b><div class='mut'>%d days posted</div></div>"
               "<div class='card'><div class='mut'>Bhati's slips — month</div><b class='big'>%s</b><div class='mut'>%d slips</div></div>"
               "<div class='card rbad'><div>Days not entered by Bhati</div><b class='big'>%d</b><div>%s at reception</div></div>"
               "<div class='card rok'><div>Days that match</div><b class='big'>%d</b></div></div>" % (
                   _r(tally["rec"]), tally["recdays"], _r(tally["bp"]), tally["bn"], tally["nb"], _r(tally["nbp"]), tally["ok"]))
    body = []
    for di, st, own in rows:
        r = st["r"]
        pill, cls = s1066_words(st, "en")
        body.append("<tr><td class='d'>%s</td><td class='r'>%s</td><td class='r'>%s</td><td class='r'>%s</td><td class='r'>%d</td><td class='r'>%s</td>"
                    "<td><span class='pill %s'>%s</span>%s</td></tr>" % (
                        dt.date.fromisoformat(di).strftime("%a %d %b"), _r(r["cash"]) if r else "—", _r(r["upi"]) if r else "—",
                        _r(r["cash"] + r["upi"]) if r else "—", own["n"], _r(own["cash"] + own["upi"]) if own["n"] else "—", cls, _esc(pill),
                        (" <span class='mut'>with %s's slips</span>" % dt.date.fromisoformat(st["pair"]).strftime("%a %d")) if st.get("pair") else ""))
    out.append("<div class='card'><h2>Day by day</h2>%s<p class='mut'>Until reception writes Sunday under Sunday's own date, a Sunday's "
               "physio money sits in Monday's figure: Sunday reads 'in Monday's total' and Monday is matched against both days' slips. "
               "Nothing in the money is rewritten.</p></div>" % (
                   ("<table class='grid'><thead><tr><th>Day</th><th class='r'>Reception cash</th><th class='r'>Reception UPI</th>"
                    "<th class='r'>Reception total</th><th class='r'>Bhati slips</th><th class='r'>Bhati total</th><th>Status</th></tr></thead>"
                    "<tbody>%s</tbody></table>" % "".join(body)) if body else "<p class='mut'>Nothing this month.</p>"))
    pr = patient_rows(con, "clinic", first, last)
    b = "".join("<tr><td><b>%s</b>%s</td><td class='r'>%d</td><td class='r'>%s</td><td>%s</td><td>%s</td></tr>" % (
        _esc(r["name"]), (" · " + _esc(r["cid"])) if r["cid"] else " <span class='mut'>· mobile %s</span>" % _esc(_mask(r["mobile"])), r["n"],
        _r(r["received"]), _human(r["last"]) if r["last"] else "—",
        ("<a href='/finance/records/p/%s'>Open record</a>" % quote(r["cid"], safe="")) if r["cid"] else "<span class='mut'>Add clinic ID</span>")
        for r in pr)
    hr = patient_rows(con, "home", first, last)
    h = "".join("<tr><td><b>%s</b>%s</td><td class='r'>%d</td><td class='r'>%s</td><td class='r'>%s</td><td class='r'><b>%s</b></td></tr>" % (
        _esc(r["name"]), (" · " + _esc(r["cid"])) if r["cid"] else "", r["n"], _r(r["charged"]), _r(r["received"]), _r(r["due"])) for r in hr)
    out.append("<div class='card'><h2>Patient by patient — clinic</h2>%s</div>" % (
        "<table class='grid'><thead><tr><th>Patient</th><th class='r'>Sessions</th><th class='r'>Paid</th><th>Last session</th><th></th></tr></thead>"
        "<tbody>%s</tbody></table>" % b if pr else "<p class='mut'>None this month.</p>"))
    out.append("<div class='card'><h2>Home visits</h2><p class='mut'>Bhati's own money — not in the clinic's income</p>%s</div>" % (
        "<table class='grid'><thead><tr><th>Patient</th><th class='r'>Visits</th><th class='r'>Charged</th><th class='r'>Received</th>"
        "<th class='r'>Due (to date)</th></tr></thead><tbody>%s</tbody></table>" % h if hr else "<p class='mut'>None this month.</p>"))
    y0 = int(ym[:4])
    yr, ty = [], [0] * 6
    for mn in range(1, 13):
        k = "%04d-%02d" % (y0, mn)
        f1, l1 = _month_bounds(k)
        c = con.execute("SELECT COUNT(*), COALESCE(SUM(CASE WHEN s.mode='cash' THEN s.amount_p END),0), COALESCE(SUM(CASE WHEN s.mode='upi' THEN s.amount_p END),0) "
                        "FROM physio_session s JOIN physio_course c ON c.id=s.course_id WHERE c.kind='clinic' AND s.voided_at='' AND s.day BETWEEN ? AND ?",
                        (f1, l1)).fetchone()
        hh = con.execute("SELECT COUNT(*), COALESCE(SUM(s.amount_p),0) FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                         "WHERE c.kind='home' AND s.voided_at='' AND s.day BETWEEN ? AND ?", (f1, l1)).fetchone()
        p = con.execute("SELECT COALESCE(SUM(amount_p),0) FROM physio_payment WHERE voided_at='' AND day BETWEEN ? AND ?", (f1, l1)).fetchone()
        vals = [c[0], c[1], c[2], hh[0], hh[1], p[0]]
        if any(vals):
            ty = [x + y for x, y in zip(ty, vals)]
            yr.append("<tr%s><td>%s</td><td class='r'>%d</td><td class='r'>%s</td><td class='r'>%s</td><td class='r'>%d</td><td class='r'>%s</td>"
                      "<td class='r'>%s</td></tr>" % (" class='cur'" if k == ym else "", dt.date(y0, mn, 1).strftime("%B"), vals[0], _r(vals[1]),
                                                      _r(vals[2]), vals[3], _r(vals[4]), _r(vals[5])))
    out.append("<div class='card'><h2>Month totals — %d (Bhati's register)</h2>%s</div>" % (y0, (
        "<table class='grid'><thead><tr><th>Month</th><th class='r'>Clinic sessions</th><th class='r'>Clinic cash</th><th class='r'>Clinic UPI</th>"
        "<th class='r'>Home visits</th><th class='r'>Home charges</th><th class='r'>Home received</th></tr></thead><tbody>%s</tbody>"
        "<tfoot><tr><td>Year</td><td class='r'>%d</td><td class='r'>%s</td><td class='r'>%s</td><td class='r'>%d</td><td class='r'>%s</td>"
        "<td class='r'>%s</td></tr></tfoot></table>" % ("".join(yr), ty[0], _r(ty[1]), _r(ty[2]), ty[3], _r(ty[4]), _r(ty[5])))
        if yr else "<p class='mut'>Nothing this year yet.</p>"))
    out.append("<p class='mut'>Home visits are Bhati's own money: they appear only here and on his page — never in the accountants' pack, "
               "the day revenue or the morning match. Reception's figures are read from the physiotherapy table; this register never writes them.</p>")
    out.append("<style>.rt{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}.rt .card{margin:0 0 16px}.rbad{background:#fbe9e9!important;"
               "border-color:#8c2f2f!important;color:#6b1f1f}.rok{background:#dff0d8!important;border-color:#1e6b3a!important;color:#14451f}"
               "@media (max-width:820px){.rt{grid-template-columns:repeat(2,minmax(0,1fr))}}</style>")
    return _shell("Physio register — report", "".join(out), lang="en")


_s1066_init = init


def init(app, db_getter, require_fn, audit_fn=None, unit="physiobook"):   # noqa: F811 -- S1066: the reworked report on the same address
    b = _s1066_init(app, db_getter, require_fn, audit_fn, unit)
    try:
        app.view_functions["physio_book.report_page"] = s1066_report
    except Exception:                            # noqa: BLE001 -- the old report stays, nothing else changes
        pass
    return b
