

# ====================================================================================================== S1238_PROC_ORDER_YUVIKA
# The owner, 17:57 IST 12-Dec-2026 (plan final 17:59; Sanjeevni's door opened for kind 'procroom' 18:19): when anything of the
# procedure room falls under his reorder level, his Procedure room page shows 'Order from Yuvika' -- the order message ready (items and
# quantities, NO rate), editable; 'Send from the reception phone' (Sanjeevni's door /finance/api/supplier-msg/queue, kind 'procroom',
# from his browser, on his tap -- never by itself) or 'Copy'. The order is kept first (proc_wa_order), listed under the card.
#   suggested quantity: twice the reorder level less the stock now, at least 1, whole units -- he edits the message as he likes.
#   Yuvika's number: the Vendors page (the first supplier named Yuvika... with a phone), read only; none -> the button stays off.
#   POST /procroom/order/keep   the owner: the order kept (the same text the same day is kept once; how copied / sent).
# One block, appended after S1236's; nothing above it is changed. Absent, the page is as before.
K_S1238 = "S1238"
S1238_VENDOR = "Yuvika Surgicals"
S1238_DDL = ("CREATE TABLE IF NOT EXISTS proc_wa_order(id INTEGER PRIMARY KEY, day TEXT NOT NULL, text TEXT NOT NULL, how TEXT NOT NULL "
             "DEFAULT '', by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '')")
_s1238_init_was = init
PAGE_TPL = PAGE_TPL.replace("{{ s1236_fillnow() if s1236_fillnow is defined else '' }}",
                            "{{ s1236_fillnow() if s1236_fillnow is defined else '' }}{{ s1238_order() if s1238_order is defined else '' }}", 1)


def _s1238_phone(db):
    """Yuvika's WhatsApp number from the Vendors page (read only): 91 + ten digits, or ''."""
    try:
        for r in db.execute("SELECT name, phone FROM vendors WHERE LOWER(name) LIKE 'yuvika%' AND COALESCE(phone,'')<>'' ORDER BY id"):
            d = re.sub(r"\D", "", r["phone"] or "")
            if len(d) == 10:
                d = "91" + d
            if 11 <= len(d) <= 15:
                return d
    except sqlite3.Error:
        pass
    return ""


def _s1238_lines(db):
    """[(name, qty, unit)] -- each product under its reorder level: twice the level less the stock now, at least 1, whole units."""
    v = owner_view(db, ym=_ym())
    out = []
    for s in v["stock"]:
        if s.get("order") and s.get("stock") is not None and s.get("reorder") is not None:
            need = max(1, int(math.ceil(2 * float(s["reorder"]) - float(s["stock"]))))
            out.append((s["name"], need, s.get("unit") or ""))
    return out


def s1238_message(db):
    lines = _s1238_lines(db)
    if not lines:
        return ""
    body = "\n".join("%d. %s — %d %s" % (i, n, q, u) for i, (n, q, u) in enumerate(lines, 1))
    return "Dr Manoj Agarwal Clinic — procedure room order\nDate - %s\n\n%s" % (_today().strftime("%d-%m-%Y"), body)


def _s1238_kept(db, n=5):
    try:
        db.execute(S1238_DDL)
        return [dict(r) for r in db.execute("SELECT * FROM proc_wa_order ORDER BY id DESC LIMIT ?", (n,))]
    except sqlite3.Error:
        return []


S1238_JS = r"""<script>(function(){var ta=document.getElementById('s1238text'),sb=document.getElementById('s1238send'),cp=document.getElementById('s1238copy'),said=document.getElementById('s1238said');
if(!ta)return;var VEND=%(vend)s,TO=%(to)s,KEEP=%(keep)s;function say(s){if(said)said.textContent=s;}
function keep(how,then){var fd=new FormData();fd.append('text',ta.value);fd.append('how',how);fetch(KEEP,{method:'POST',body:fd,credentials:'same-origin',headers:{'X-Requested-With':'fetch'}})
.then(function(r){return r.json();}).then(function(j){then(j);}).catch(function(){then({ok:false});});}
function poll(id,k){if(k>40)return;setTimeout(function(){fetch('/finance/api/supplier-msg/status?id='+id,{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){
if(j.status==='sent'){say('Sent from the reception phone ✓');}else if(j.status==='failed'){say('The reception phone could not send it ('+(j.error||'?')+') — it tries again; or Copy and send it.');poll(id,k+1);}else{poll(id,k+1);}}).catch(function(){poll(id,k+1);});},15000);}
if(cp){cp.addEventListener('click',function(){var s=ta.value;if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(s);}keep('copied',function(j){say(j.ok?'Copied — the order is kept.':'Copied (not kept: '+(j.error||'?')+').');});});}
if(sb){sb.addEventListener('click',function(){if(sb.disabled)return;if(!ta.value.trim()){say('The message is empty.');return;}sb.disabled=true;say('Sending…');
keep('sent',function(){fetch('/finance/api/supplier-msg/queue',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-Requested-With':'fetch'},
body:JSON.stringify({kind:'procroom',vendor:VEND,to:TO,text:ta.value})}).then(function(r){return r.json().catch(function(){return {ok:false,message:'the finance app did not answer ('+r.status+') — sign in to it once'};});})
.then(function(j){if(j.ok){say((j.already?'Already queued a moment ago':'Queued')+' for the reception phone — it goes out within a few minutes.');poll(j.id,0);}
else{say('Not sent: '+(j.message||j.error||'?')+' — Copy and send it.');sb.disabled=false;}}).catch(function(){say('Not sent (no answer) — Copy and send it.');sb.disabled=false;});});});}
})();</script>"""


def _s1238_order():
    """His page: 'Order from Yuvika' when anything is under its reorder level. '' otherwise."""
    from markupsafe import Markup, escape
    try:
        db = AR.get_db()
        msg = s1238_message(db)
        if not msg:
            return Markup("")
        to = _s1238_phone(db)
        kept = _s1238_kept(db)
    except Exception as ex:                                          # noqa: BLE001
        print("S1238 order card: %s" % ex, file=sys.stderr)
        return Markup("")
    h = ['<section class=box id=s1238order aria-labelledby=s1238h><h3 id=s1238h>Order from Yuvika — under your reorder level</h3>',
         '<textarea id=s1238text rows=%d style="width:100%%;font:inherit;font-size:14px;padding:8px;border:1px solid #c9d2dc;border-radius:8px">%s</textarea>'
         % (min(14, msg.count("\n") + 2), escape(msg)),
         '<div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:8px">']
    if to:
        h.append('<button type=button class=btn id=s1238send>Send from the reception phone</button>')
    else:
        h.append('<button type=button class=btn disabled>Send from the reception phone</button>')
    h.append('<button type=button class="btn small" id=s1238copy>Copy the message</button></div>')
    h.append('<div class=muted style="font-size:13px;margin-top:6px" id=s1238said>%s</div>' % (
        "Goes on WhatsApp from the reception phone to Yuvika on your tap; the order is kept first. No rates in it." if to
        else "No WhatsApp number for Yuvika on the Vendors page — add it there, or Copy and send it."))
    if kept:
        h.append('<div style="font-size:13px;margin-top:8px"><b>Orders kept:</b> %s</div>' % " · ".join(
            "%s (%s)" % (escape(_dmy(k["day"])[:5]), escape(k["how"] or "kept")) for k in kept))
    h.append(S1238_JS % {"vend": json.dumps(S1238_VENDOR), "to": json.dumps(to), "keep": json.dumps(url_for("s1238_keep"))})
    h.append("</section>")
    return Markup("".join(h))


def s1238_keep_post():
    db = AR.get_db()
    text = (request.form.get("text") or "").replace("\r\n", "\n").strip()[:2000]
    how = (request.form.get("how") or "")[:20]
    if not text:
        return jsonify(ok=False, error="empty")
    db.execute(S1238_DDL)
    day = _today().isoformat()
    same = db.execute("SELECT id FROM proc_wa_order WHERE day=? AND text=?", (day, text)).fetchone()
    if same:
        db.execute("UPDATE proc_wa_order SET how=? WHERE id=?", (how, same["id"]))
        oid = same["id"]
    else:
        oid = db.execute("INSERT INTO proc_wa_order(day, text, how, by_whom, at) VALUES(?,?,?,?,?)", (day, text, how, _who(), _now())).lastrowid
    db.commit()
    return jsonify(ok=True, id=oid)


def init(ar):                                                        # noqa: F811 -- S1238: the keep door, the order card
    v = _s1238_init_was(ar)
    ar.app.add_url_rule("/procroom/order/keep", "s1238_keep", ar.owner_required(s1238_keep_post), methods=["POST"])
    ar.app.jinja_env.globals["s1238_order"] = _s1238_order
    return v
