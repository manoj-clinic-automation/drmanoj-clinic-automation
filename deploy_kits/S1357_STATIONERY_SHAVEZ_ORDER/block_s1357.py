# ============================================================================================== S1357_STATIONERY_SHAVEZ_ORDER
# S1357 (Scan App S711, 15-Dec-2026). The owner's words 08:16-09:16 IST and his FINAL 09:16 on mock-up v8 (canvas
# WqiLTYFAqp3btu5QHHM8Xg: IssueLaptop . OrderLaptop . VerifyLaptop + the console note). Re-bound here as every block above:
#  1 THE ISSUE SCREEN (while stationery.page_on is ON; laptop first, a phone still works): one table -- Regular stationery (Issue
#    − n + and Order) and Printed & numbered (Order only, tracked by use; numbered items in books left: 400 a slip book, 100 a
#    booking / receipt book; the Lab's booking slip and receipt book are issued in the NK Pathology system). Stock-nil items
#    listed too (Order only). The right side: Issue (who, the line, ONE Save -- S585's own post) and the Order list
#    (Order banao -> the order made and shown).
#  2 THE ORDER PAGE /stationery/order/<id>: the order (Order . Came . Still to come) and its message; the steps -- 1 send it
#    (the reception phone through Sanjeevni's door, or Copy / Print), 2 the order came: the challan / bill reception scanned
#    waits here to be checked, 3 the order closes itself when the scanned papers bring everything (a manual close for a refusal).
#  3 THE CHECK /stationery/check/<paper>: the scanned paper's lines (S674's own form: correct the item or quantity, a new item
#    right there, Clinic / NK), one Save (S674's own post) -> back to the order with "Order updated".
#  4 THE ORDER for Shavez: the demand order page, Keep and Close, and 1-3 above, while stationery.order_on is ON (the owner always).
#  5 PHYSIO SLIPS read from Bhati's physiotherapy register (finance.db physio_session, READ ONLY); the data step enters the running
#    book 3801-4200 and points the Physio slip at the register.
#  6 HIS COMMAND CONSOLE: GET /stationery/api/console -- order made not sent, sent, came short, received in full today, scans to
#    check, stock nil -- each with its page (the parent places the lines on his console).
#  The owner sees every new screen in English; Shavez in Roman Hinglish.
S1357 = "S1357"
VERSION = "S1357"                                                     # noqa: F811
ORDER_SWITCH_S1357 = "stationery.order_on"                            # absent = OFF
BOOK_S1357 = {"opd": 400, "xp": 400, "physio": 400, "lab_booking": 100, "nk_receipt": 100}
SLIP_SRC_S1214["physio"] = "physio"                                   # Bhati's register (read below, not the slip book)
DONE_HOW_S1357 = ("sent", "copied", "printed")


def _W(en, hi):
    return en if _role() == "owner" else hi


def s1357_order_ok(db=None, role=None):
    role = _role() if role is None else role
    if role == "owner":
        return True
    if role != "manager":
        return False
    db = db if db is not None else AR.get_db()
    return (_setting(db, ORDER_SWITCH_S1357, "off") or "").strip().lower() == "on"


# ---------------------------------------------------------------- 5 the physio register (read only)
_s1357_slips_old = s1214_slips


def s1214_slips(today):                                               # noqa: F811  (S1357: re-bound -- the slip book, then Bhati's register)
    out = _s1357_slips_old(today)
    c = _s1214_fin()
    if c is None:
        return out
    try:
        last = [r[0] for r in c.execute("SELECT slip_no FROM physio_session WHERE voided_at='' AND slip_no IS NOT NULL "
                                        "ORDER BY day DESC, id DESC LIMIT 11").fetchall()]
        if last:
            mid = sorted(last)[len(last) // 2]
            near = [n for n in last if abs(n - mid) <= 400]
            since = (today - datetime.timedelta(days=30)).isoformat()
            used = c.execute("SELECT COUNT(DISTINCT slip_no) FROM physio_session WHERE voided_at='' AND slip_no BETWEEN ? AND ? AND day>?",
                             (mid - 2000, mid + 2000, since)).fetchone()[0]
            out["physio"] = (int(max(near)), int(used or 0))
    except sqlite3.Error:
        pass
    finally:
        c.close()
    return out


def _s1357_book(src, name):
    if src in BOOK_S1357:
        return BOOK_S1357[src]
    return 100 if ("receipt" in (name or "").lower() or "booking" in (name or "").lower()) else 400


def _s1357_books_text(rem, size):
    if rem is None:
        return "—"
    if rem <= 0:
        return "nil"
    b = rem / float(size)
    return "< 1 book" if b < 1 else ("≈ %d book%s" % (round(b), "" if round(b) == 1 else "s"))


# ---------------------------------------------------------------- the owner's page: books left; Issue only on regular rows
_s1357_rows_old = s1356_rows


def s1356_rows(db, m):                                                # noqa: F811  (S1357: re-bound)
    rows = _s1357_rows_old(db, m)
    meta = s1214_meta(db)
    num = m.get("num") or []
    for r, n in zip(rows[:len(num)], num):
        src = _s1214_kind(meta, n["id"])[2]
        size = _s1357_book(src, n["name"])
        r["stock"] = _s1357_books_text(n.get("rem"), size)
        r["sub"] = ("%s slips left · %d a book" % (_s1214_n(n["rem"]), size) if n.get("rem") is not None else "") + \
                   ((" · " + r["sub"]) if r.get("sub") else "")
    for r in rows:
        if r["kind"] != "reg":
            r["iid"] = None
    return rows


# ---------------------------------------------------------------- orders: one order's state, the auto-close
def _s1357_order_state(db, o, paper=None, extra=None, prints=None):
    paper = received_rows(db) if paper is None else paper
    extra = _s1214_rows(db, "SELECT * FROM stk_recv WHERE voided_at=''") if extra is None else extra
    prints = _s1214_rows(db, "SELECT * FROM stk_print WHERE voided_at=''") if prints is None else prints
    t0 = _s1215_ts_of(o["day"])
    ls = []
    for l in json.loads(o["lines"] or "[]"):
        i = l.get("item_id")
        if l.get("num"):
            came = sum(p["to_no"] - p["from_no"] + 1 for p in prints if p["item_id"] == i and p["day"] >= o["day"])
            want = l.get("count")
        else:
            came = sum(x["qty"] or 0 for x in paper if x["item_id"] == i and x["ts"] >= t0) + \
                sum(x["qty"] or 0 for x in extra if x["item_id"] == i and x["ts"] >= t0)
            want = l.get("qty")
        left = (want - came) if (want is not None and want - came > 0) else (None if want is None else 0)
        ls.append({"item_id": i, "name": l.get("name", "?"), "want": l.get("text") or (_s1214_n(want) if want is not None else ""),
                   "wantn": want, "came": came, "left": left})
    return ls


def s1357_settle(db):
    """Every open order whose lines have all come (by the scanned papers) closes itself. Returns the ids closed now."""
    shut = []
    paper = received_rows(db)
    extra = _s1214_rows(db, "SELECT * FROM stk_recv WHERE voided_at=''")
    prints = _s1214_rows(db, "SELECT * FROM stk_print WHERE voided_at=''")
    for o in _s1214_rows(db, "SELECT * FROM stk_order WHERE closed_at='' ORDER BY id"):
        ls = _s1357_order_state(db, o, paper, extra, prints)
        if ls and all(l["wantn"] is not None and l["left"] == 0 for l in ls):
            if db.execute("UPDATE stk_order SET closed_at=?, closed_by=? WHERE id=? AND closed_at=''",
                          (_now(), "auto (everything came)", o["id"])).rowcount:
                _audit(db, "stationery_order_auto_closed", {"id": o["id"]})
                shut.append(o["id"])
    if shut:
        db.commit()
    return shut


def _s1357_msg(lines, day):
    out = []
    for k, l in enumerate(lines, 1):
        out.append("%d. %s — %s" % (k, l["name"], ("numbers " + l["text"].replace("–", " to ")) if l.get("num") else l["text"]))
    return "%s\nDate - %s\n\n%s" % (ORDER_HEAD_S1215, day, "\n".join(out))


# ---------------------------------------------------------------- 1 the issue screen
def s1357_issue_rows(db, ok):
    items = item_rows(db, active_only=True)
    meta = s1214_meta(db)
    book = stock_book(db) if ok else {}
    often = _s1356_often(db) if ok else {}
    m = s1214_model(db)
    num = {r["id"]: r for r in m.get("num") or []}
    cnt = {r["id"]: r for r in m.get("cnt") or []}
    reg, prn = [], []
    for i in items:
        k, w, src, _s = _s1214_kind(meta, i["id"])
        if k == "regular":
            st = book.get(i["id"], {"stock": 0.0})["stock"]
            reg.append({"id": i["id"], "name": i["name"], "unit": i["unit"], "stock": st, "nil": st is None or st <= 0,
                        "stock_text": ("nil" if (st is None or st <= 0) else "%s %s" % (_plain(st), i["unit"] or "")).strip(),
                        "often": json.dumps(often.get(i["id"], {})), "sub": ""})
        elif k == "numbered":
            n = num.get(i["id"], {})
            size = _s1357_book(src, i["name"])
            lab = src in LAB_SRC_S1214 or w == "lab"
            sub = ("%s slips left · " % _s1214_n(n["rem"]) if n.get("rem") is not None else "") + \
                  ("No. %s in use · " % n["now"] if n.get("now") is not None else "") + "%d a book" % size + \
                  (" · %s a month" % _s1214_n(n["used"]) if n.get("used") else "")
            prn.append({"id": i["id"], "name": i["name"], "stock_text": _s1357_books_text(n.get("rem"), size), "sub": sub,
                        "why": _W("NK system", "NK system") if lab else _W("tracked by use", "use se track")})
        else:
            c = cnt.get(i["id"], {})
            now = c.get("now")
            prn.append({"id": i["id"], "name": i["name"], "stock_text": ("%s %s" % (_s1214_n(now), i["unit"] or "")).strip() if now is not None else "—",
                        "sub": _W("monthly count", "monthly count"), "why": _W("tracked by use", "use se track")})
    return reg, prn


S1357_ISSUE_TPL = """<style>
#s1357{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1C1C1A;max-width:1200px}
#s1357 h2{margin:0 0 12px;font-size:26px}
#s1357 .wrap{display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start}
#s1357 .tbl{flex:999 1 640px;min-width:0;background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px}
#s1357 .side{flex:1 1 320px;display:flex;flex-direction:column;gap:12px;position:sticky;top:70px}
#s1357 .bar{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;padding:12px 14px;border-bottom:1px solid #ECECE6}
#s1357 .bar input{min-height:42px;font-size:16px;padding:0 12px;border:1px solid #CFCFC8;border-radius:10px;flex:1 1 280px;max-width:420px;margin:0}
#s1357 .bar span{font-size:13px;color:#5C5C57}
#s1357 table{width:100%;border-collapse:collapse;font-size:15px;min-width:620px}
#s1357 th{text-align:left;color:#2A2A27;font-size:15px;font-weight:700;padding:10px 8px;background:none;border-bottom:1px solid #ECECE6}
#s1357 th:first-child,#s1357 td:first-child{padding-left:14px}
#s1357 td{padding:8px;border-top:1px solid #F0F0EA;vertical-align:middle}
#s1357 tr.g td{background:#F4F4F1;font-size:14px;font-weight:700;color:#3A3A36;padding-top:10px;padding-bottom:10px}
#s1357 tr.g span{font-weight:400;color:#5C5C57}
#s1357 td.r{text-align:right}#s1357 td.c{text-align:center}
#s1357 .sub{font-size:12px;color:#5C5C57}
#s1357 tr.nil td.nm{color:#6B6B66}#s1357 tr.nil .st{color:#8A8A85}
#s1357 .sp{display:inline-flex;align-items:center;gap:6px}
#s1357 .sp button{width:36px;height:36px;min-height:36px;padding:0;border-radius:8px;border:1px solid #CFCFC8;background:#FFFFFF;color:#1C1C1A;font-size:18px;font-weight:600;cursor:pointer}
#s1357 .sp input{width:48px;max-width:48px;min-height:36px;margin:0;padding:2px;text-align:center;font-size:15px;font-weight:600;border:1px solid #E2E2DC;border-radius:8px}
#s1357 .sp.i button.p{border-color:#0F5F5F;background:#E6F2F2;color:#0F5F5F}
#s1357 .sp.o button.p{border-color:#C8792E;background:#FFF7ED;color:#8A4B0B}
#s1357 .sp.o input{color:#8A4B0B}
#s1357 tr.oi td{background:#FFFBF5}#s1357 tr.ii td{background:#F2F8F8}
#s1357 .no{font-size:12px;color:#8A8A85}
#s1357 .box{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:10px}
#s1357 .box.o{background:#FFF7ED;border-color:#F2D3AE}
#s1357 .box b.h{font-size:16px}#s1357 .box.o b.h{color:#8A4B0B}
#s1357 .pl{display:flex;flex-wrap:wrap;gap:6px}
#s1357 .pl label{position:relative;margin:0}
#s1357 .pl input{position:absolute;opacity:0;width:1px;height:1px;margin:0}
#s1357 .pl span{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border-radius:999px;border:1px solid #CFCFC8;background:#FFFFFF;font-size:15px;font-weight:500;cursor:pointer}
#s1357 .pl input:checked+span{background:#0F5F5F;border-color:#0F5F5F;color:#FFFFFF}
#s1357 .pl input:focus-visible+span{outline:2px solid #0F5F5F;outline-offset:2px}
#s1357 .line{font-size:14px;color:#3A3A36;white-space:pre-line}
#s1357 .go{display:block;width:100%;min-height:48px;border:0;border-radius:12px;color:#FFFFFF;font-size:16px;font-weight:700;cursor:pointer}
#s1357 .go.i{background:#0F5F5F}#s1357 .go.o{background:#C8792E}#s1357 .go:disabled{background:#B5B9B9}
</style>
<div id=s1357>
<h2>{{w.title}}</h2>
{% if not ok %}<div class=card><p style="font-size:17px">{{off}}</p></div>{% else %}
<form method=post action="{{url_for('s585_issue_many')}}" id=s1357iss autocomplete=off></form>
{% if order_ok %}<form method=post action="{{url_for('s1357_make')}}" id=s1357ord autocomplete=off></form>{% endif %}
<div class=wrap>
<div class=tbl>
<div class=bar><input type=search id=s1357q placeholder="{{w.search}}" aria-label="{{w.search}}"><span>{{w.rule}}</span></div>
<div style="overflow-x:auto"><table>
<tr><th>{{w.item}}</th><th style="text-align:right">{{w.stock}}</th><th style="text-align:center">{{w.issue}}</th>{% if order_ok %}<th style="text-align:center;color:#8A4B0B">{{w.order}}</th>{% endif %}</tr>
<tr class=g><td colspan=4>{{w.g_reg}} <span>{{w.g_reg2}}</span></td></tr>
{% for i in reg %}<tr class="it{{' nil' if i.nil}}" data-id="{{i.id}}" data-name="{{i.name}}" data-often='{{i.often}}'>
<td class=nm><b style="font-weight:500">{{i.name}}</b></td><td class="r st">{{i.stock_text}}</td>
<td class=c>{% if not i.nil %}<span class="sp i"><button type=button class=m aria-label="{{w.less}}">−</button><input name="q{{i.id}}" form=s1357iss inputmode=decimal placeholder=0 aria-label="{{i.name}}: {{w.issue}}" data-max="{{i.stock}}"><button type=button class=p aria-label="{{w.more}}">+</button></span>{% else %}<span class=no>{{w.nil}}</span>{% endif %}</td>
{% if order_ok %}<td class=c><span class="sp o"><button type=button class=m aria-label="{{w.less}}">−</button><input name="o{{i.id}}" form=s1357ord inputmode=decimal placeholder=0 aria-label="{{i.name}}: {{w.order}}"><button type=button class=p aria-label="{{w.more}}">+</button></span></td>{% endif %}</tr>
{% endfor %}
<tr class=g><td colspan=4>{{w.g_prn}} <span>{{w.g_prn2}}</span></td></tr>
{% for i in prn %}<tr class=it data-id="{{i.id}}" data-name="{{i.name}}">
<td class=nm><b style="font-weight:500">{{i.name}}</b>{% if i.sub %}<div class=sub>{{i.sub}}</div>{% endif %}</td><td class="r st">{{i.stock_text}}</td>
<td class=c><span class=no>{{i.why}}</span></td>
{% if order_ok %}<td class=c><span class="sp o"><button type=button class=m aria-label="{{w.less}}">−</button><input name="o{{i.id}}" form=s1357ord inputmode=decimal placeholder=0 aria-label="{{i.name}}: {{w.order}}"><button type=button class=p aria-label="{{w.more}}">+</button></span></td>{% endif %}</tr>
{% endfor %}
<tr id=s1357none style="display:none"><td colspan=4 class=no>{{w.none}}</td></tr>
</table></div></div>
<div class=side>
<div class=box><b class=h>{{w.issue}}</b><span style="font-size:14px;font-weight:600;color:#3A3A36">{{w.who}}</span>
<div class=pl role=radiogroup aria-label="{{w.who}}">{% for k, v in places %}<label><input type=radio name=place value="{{k}}" form=s1357iss><span>{{v}}</span></label>{% endfor %}</div>
<span class=line id=s1357il>{{w.inone}}</span><button class="go i" id=s1357is form=s1357iss disabled>{{w.isave}}</button></div>
{% if order_ok %}<div class="box o"><b class=h>{{w.olist}} — {{vendor}}</b><span class=line id=s1357ol>{{w.onone}}</span>
<button class="go o" id=s1357os form=s1357ord disabled>{{w.omake}}</button>
{% if open_n %}<a href="{{url_for('stationery_order')}}" style="font-size:13px">{{w.open}} ({{open_n}}) ›</a>{% endif %}</div>{% endif %}
</div></div>
<p style="margin:12px 2px 0;font-size:13px;color:#5C5C57">{{w.oldscr}} <a href="{{url_for('s568_issue', one=1)}}">{{w.old}}</a></p>
<script>(function(){var R=document.getElementById('s1357');if(!R)return;var W={{wjs|tojson}};
var FI=document.getElementById('s1357iss'),FO=document.getElementById('s1357ord'),IL=document.getElementById('s1357il'),IS=document.getElementById('s1357is'),
OL=document.getElementById('s1357ol'),OS=document.getElementById('s1357os'),Q=document.getElementById('s1357q'),NO=document.getElementById('s1357none');
var rows=Array.prototype.slice.call(R.querySelectorAll('tr.it'));
function val(i){var s=String(i.value||'').replace(/,/g,'').trim();if(!s)return 0;var v=Number(s);return (isFinite(v)&&v>=0)?v:NaN;}
function place(){var p=R.querySelector('input[name=place]:checked');return p?p.nextElementSibling.textContent:'';}
function upd(){var iss=[],ord=[],bad=false;rows.forEach(function(r){var nm=r.getAttribute('data-name'),qi=r.querySelector('.sp.i input'),qo=r.querySelector('.sp.o input');
var a=qi?val(qi):0,b=qo?val(qo):0;if(isNaN(a)||isNaN(b)){bad=true;return;}r.classList.toggle('ii',a>0);r.classList.toggle('oi',b>0);if(a>0)iss.push(nm+' '+a);if(b>0)ord.push(nm+' — '+b);});
var p=place();IL.textContent=bad?W.bad:(iss.length?(iss.join(', ')+(p?' → '+p:'')):W.inone);
IS.disabled=bad||!iss.length||!p||!!FI.getAttribute('data-sent');IS.textContent=FI.getAttribute('data-sent')?W.saving:(!iss.length?W.isave:(!p?W.pickwho:W.isave+' — '+iss.length+' '+W.items+', '+p));
if(OL){OL.textContent=ord.length?ord.join('\\n'):W.onone;OS.disabled=bad||!ord.length||!!(FO&&FO.getAttribute('data-sent'));OS.textContent=(FO&&FO.getAttribute('data-sent'))?W.making:(ord.length?W.omake+' — '+ord.length+' '+W.items+' ›':W.omake);}}
R.addEventListener('click',function(e){var b=e.target.closest?e.target.closest('.sp button'):null;if(!b)return;var i=b.parentNode.querySelector('input'),v=val(i);if(isNaN(v))v=0;
v=v+(b.classList.contains('p')?1:-1);var mx=Number(i.getAttribute('data-max'));if(i.getAttribute('data-max')&&isFinite(mx)&&v>mx)v=mx;i.value=v>0?String(v):'';upd();});
R.addEventListener('input',upd);R.addEventListener('change',upd);
Q.addEventListener('input',function(){var q=String(Q.value||'').trim().toLowerCase(),n=0;rows.forEach(function(r){var ok=!q||r.getAttribute('data-name').toLowerCase().indexOf(q)>=0;r.style.display=ok?'':'none';if(ok)n++;});NO.style.display=n?'none':'';});
[FI,FO].forEach(function(f){if(!f)return;f.addEventListener('submit',function(e){var bt=f===FI?IS:OS;if(bt.disabled||f.getAttribute('data-sent')){e.preventDefault();return;}f.setAttribute('data-sent','1');upd();});});
window.addEventListener('pageshow',function(){if(FI)FI.removeAttribute('data-sent');if(FO)FO.removeAttribute('data-sent');upd();});
var pre=new URLSearchParams(location.search).get('item');if(pre){var r=rows.filter(function(x){return x.getAttribute('data-id')===pre;})[0];if(r){var i=r.querySelector('.sp.i input');if(i){i.value='1';}r.scrollIntoView&&r.scrollIntoView({block:'center'});}}
upd();})();</script>{% endif %}
</div>"""

WORDS_S1357 = {
    "title": ("Stationery issue", "Stationery issue"), "search": ("Find an item — register, copy, A4…", "Item dhoondo — register, copy, A4…"),
    "rule": ("Issue only regular stationery · printed and numbered: order only", "Issue sirf regular stationery ka · printed aur numbered ka sirf Order"),
    "item": ("Item", "Item"), "stock": ("Stock", "Stock"), "issue": ("Issue", "Issue"), "order": ("Order", "Order"),
    "g_reg": ("Regular stationery", "Regular stationery"), "g_reg2": ("— issue and order", "— issue aur order"),
    "g_prn": ("Printed & numbered", "Printed & numbered"), "g_prn2": ("— no issue, order only · tracked by use", "— issue nahi hota, sirf order · use se track"),
    "nil": ("stock nil", "stock nil"), "less": ("One less", "Ek kam"), "more": ("One more", "Ek zyada"), "none": ("Nothing matches.", "Kuch nahi mila."),
    "who": ("Issued to?", "Kisko issue kiya?"), "inone": ("Nothing chosen to issue", "Issue ke liye kuch nahi chuna"),
    "isave": ("Save the issue", "Issue save karo"), "olist": ("Order list", "Order list"),
    "onone": ("Nothing yet — press + in the Order column", "Abhi kuch nahi — Order column mein + dabao"),
    "omake": ("Make the order", "Order banao"), "open": ("Orders open", "Khule order"),
    "oldscr": ("One item at a time:", "Ek-ek item dena ho to:"), "old": ("the old screen", "purana screen"),
}
WJS_S1357 = {"bad": ("Fix a number", "Number theek karo"), "saving": ("Saving…", "Save ho raha hai…"), "pickwho": ("Choose who first", "Pehle chuno: kisko"),
             "items": ("item(s)", "item"), "making": ("Making the order…", "Order ban raha hai…")}


def _s1357_words(d):
    i = 0 if _role() == "owner" else 1
    return {k: v[i] for k, v in d.items()}


_s1357_many_page_old = many_page


def many_page(db, ok, flow):                                          # noqa: F811  (S1357: re-bound -- the laptop issue screen with Order)
    if not _s1356_on(db):
        return _s1357_many_page_old(db, ok, flow)
    try:
        reg, prn = s1357_issue_rows(db, ok)
        w = _s1357_words(WORDS_S1357)
        wjs = dict(_s1357_words(WJS_S1357), inone=w["inone"], onone=w["onone"], isave=w["isave"], omake=w["omake"])
        if isinstance(flow, dict):
            flow = dict(flow, name="Stationery issue")
        oo = s1357_order_ok(db)
        open_n = db.execute("SELECT COUNT(*) FROM stk_order WHERE closed_at=''").fetchone()[0] if oo else 0
        return AR.page(S1357_ISSUE_TPL, ok=ok, off=OFF_LINE, reg=reg, prn=prn, places=PLACES, w=w, wjs=wjs, order_ok=oo,
                       vendor=S1235_VENDOR, open_n=open_n, flow=flow)
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1357: the issue screen failed (%r) -- S1356's screen is served" % ex, file=sys.stderr)
        return _s1357_many_page_old(db, ok, flow)


# ---------------------------------------------------------------- 2 the order: made from the issue screen, shown with its steps
def s1357_make_post():
    db = AR.get_db()
    if not s1357_order_ok(db):
        abort(403)
    meta = s1214_meta(db)
    m = s1214_model(db)
    num = {r["id"]: r for r in m.get("num") or []}
    act = {i["id"]: i for i in item_rows(db, active_only=True)}
    lines, bad = [], []
    for k, v in request.form.items():
        if not (k.startswith("o") and k[1:].isdigit()) or not str(v).strip():
            continue
        n = _num(v)
        iid = int(k[1:])
        if n is None or n < 0:
            bad.append(v)
            continue
        if n <= 0 or iid not in act:
            continue
        it = act[iid]
        kind, _w, src, _s = _s1214_kind(meta, iid)
        if kind == "numbered":
            size = _s1357_book(src, it["name"]) * int(math.ceil(n))
            nx = (num.get(iid) or {}).get("next") or ""
            text = ("%d–%d" % (int(nx), int(nx) + size - 1)) if nx else "%d book%s" % (int(math.ceil(n)), "" if n == 1 else "s")
            lines.append({"item_id": iid, "name": it["name"], "num": True, "text": text, "count": size, "books": int(math.ceil(n))})
        else:
            lines.append({"item_id": iid, "name": it["name"], "num": False, "text": "%s%s" % (_plain(n), (" " + it["unit"]) if it["unit"] else ""), "qty": n})
    if bad or not lines:
        flash(_W("Nothing ordered — " + ("“%s” is not a number." % bad[0] if bad else "press + in the Order column first."),
                 "Order nahi bana — " + ("“%s” number nahi hai." % bad[0] if bad else "pehle Order column mein + dabao.")))
        return redirect(url_for("s568_issue"))
    order_key = sorted(request.form.items())
    day = _today().isoformat()
    lj = json.dumps(lines, ensure_ascii=False)
    same = db.execute("SELECT id FROM stk_order WHERE day=? AND lines=? AND closed_at=''", (day, lj)).fetchone()
    if same:
        oid = same["id"]
    else:
        oid = db.execute("INSERT INTO stk_order(day, lines, text, how, by_whom, at) VALUES(?,?,?,?,?,?)",
                         (day, lj, _s1357_msg(lines, _today().strftime("%d-%m-%Y")), "made", _who(), _now())).lastrowid
        _audit(db, "stationery_order_made", {"id": oid, "lines": len(lines), "from": "issue screen", "n": len(order_key)})
        db.commit()
    return redirect(url_for("s1357_order_view", oid=oid))


S1357_ORDER_TPL = """<style>
#s1357v{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1C1C1A;max-width:1200px}
#s1357v h2{margin:0;font-size:26px}#s1357v .who{font-size:14px;color:#5C5C57;margin:2px 0 14px}
#s1357v .wrap{display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start}
#s1357v .l{flex:999 1 560px;min-width:0;display:flex;flex-direction:column;gap:12px}
#s1357v .r{flex:1 1 360px;display:flex;flex-direction:column;gap:12px}
#s1357v .card2{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:8px}
#s1357v table{width:100%;border-collapse:collapse;font-size:15px}
#s1357v th{text-align:left;font-size:15px;font-weight:700;color:#2A2A27;padding:8px;background:none;border-bottom:1px solid #ECECE6}
#s1357v td{padding:9px 8px;border-top:1px solid #F0F0EA}#s1357v .n{text-align:right}
#s1357v .msg{background:#E6F2EE;border-radius:14px;padding:12px 14px;font-size:14px;white-space:pre-line}
#s1357v .done{background:#E8F4EC;border:1px solid #A9D3B5;border-radius:14px;padding:14px 16px;display:flex;flex-direction:column;gap:6px;margin-bottom:14px}
#s1357v .done b{font-size:17px;color:#1E6B3A}
#s1357v .b1{min-height:46px;border:0;border-radius:12px;background:#0F5F5F;color:#FFFFFF;font-size:15px;font-weight:600;cursor:pointer}
#s1357v .b1:disabled{background:#B5B9B9}
#s1357v .b2{flex:1;min-height:42px;border-radius:10px;border:1px solid #0F5F5F;background:#FFFFFF;color:#0F5F5F;font-size:14px;font-weight:600;cursor:pointer}
#s1357v .b3{display:flex;align-items:center;justify-content:center;min-height:42px;border-radius:10px;background:#C8792E;color:#FFFFFF;font-size:14px;font-weight:700;text-decoration:none}
#s1357v .st{font-size:14px;font-weight:700}#s1357v .s{font-size:13px;color:#5C5C57}
@media print{body *{visibility:hidden}#s1357msg,#s1357msg *{visibility:visible}#s1357msg{position:absolute;left:0;top:0;width:100%}}
</style>
<div id=s1357v data-order="{{o.id}}">
{% if checked %}<div class=done><b>{{w.updated}} ✓</b><span>{% for l in lines %}{{l.name}} — {{n(l.came)}} {{w.of}} {{l.want}} {{w.came}}{% if l.left %}, <b style="color:#8A4B0B;font-size:14px">{{n(l.left)}} {{w.left}}</b>{% endif %}{{' · ' if not loop.last}}{% endfor %}</span>
<span class=s>{{w.stockup}}{% if closed %} {{w.allcame}}{% endif %}</span></div>{% endif %}
<h2>{% if closed %}{{w.closed}}{% elif o.how in done_how %}{{w.sent_t}}{% else %}{{w.made}} ✓{% endif %}</h2>
<p class=who>{{vendor}} · {{day}} · {{o.by_whom}}{% if o.how in done_how %} · {{w['how_' ~ o.how]}}{% endif %}{% if closed %} · {{o.closed_by}}{% endif %}</p>
<div class=wrap><div class=l>
<div class=card2 style="padding:4px 6px"><table><tr><th>{{w.item}}</th><th class=n>{{w.order}}</th><th class=n>{{w.came_h}}</th><th class=n>{{w.left_h}}</th></tr>
{% for l in lines %}<tr><td style="font-weight:500">{{l.name}}</td><td class=n>{{l.want}}</td><td class=n>{{n(l.came)}}</td><td class=n{% if l.left %} style="color:#8A4B0B;font-weight:600"{% endif %}>{{n(l.left) if l.left is not none else '—'}}</td></tr>{% endfor %}</table></div>
<div class=msg id=s1357msg>{{o.text}}</div>
</div>
<div class=r>{% if not closed %}
<span style="font-size:16px;font-weight:700">{{w.next}}</span>
<div class=card2><span class=st>1 · {{w.s1}}</span>
{% if send_to %}<button type=button class=b1 id=s1357send>{{w.send}}</button>{% else %}<button type=button class=b1 disabled>{{w.send}}</button><span class=s>{{w.nophone}}</span>{% endif %}
<div style="display:flex;gap:8px"><button type=button class=b2 id=s1357copy>{{w.copy}}</button><button type=button class=b2 id=s1357print>{{w.print}}</button></div>
<span class=s id=s1357said>{{w.s1note}}</span></div>
<div class=card2><span class=st>2 · {{w.s2}}</span><span class=s>{{w.s2note}}</span>
{% for p in waiting %}<a class=b3 href="{{url_for('s1357_check', bid=p.b.id, order=o.id)}}">{{w.check}} — {{p.stamp}}{% if p.b.bill_no %} · {{p.b.bill_no}}{% endif %} ›</a>{% else %}<span class=s style="color:#8A8A85">{{w.nowait}}</span>{% endfor %}</div>
<div class=card2><span class=st>3 · {{w.s3}}</span><span class=s>{{w.s3note}}</span>
<form method=post action="{{url_for('s1215_close')}}" style="margin:4px 0 0"><input type=hidden name=id value="{{o.id}}"><input type=hidden name=back value=view>
<button style="background:none;border:0;padding:0;color:#5C5C57;font-size:12px;text-decoration:underline;cursor:pointer">{{w.refused}}</button></form></div>
{% else %}<div class=card2><span class=s>{{w.closed_note}}</span></div>{% endif %}
<a href="{{url_for('s568_issue')}}" style="font-size:14px">‹ {{w.back}}</a></div></div>
</div>
<script>(function(){var R=document.getElementById('s1357v');if(!R)return;var ID=R.getAttribute('data-order'),TXT={{o.text|tojson}},VEND={{vendor|tojson}},TO={{send_to|tojson}},W={{wjs|tojson}};
var said=document.getElementById('s1357said');function say(s){if(said)said.textContent=s;}
function mark(how){var fd=new FormData();fd.append('id',ID);fd.append('how',how);return fetch({{url_for('s1357_mark')|tojson}},{method:'POST',body:fd,credentials:'same-origin',headers:{'X-Requested-With':'fetch'}}).catch(function(){});}
var c=document.getElementById('s1357copy');if(c)c.addEventListener('click',function(){if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(TXT);}else{var t=document.createElement('textarea');t.value=TXT;document.body.appendChild(t);t.select();document.execCommand('copy');document.body.removeChild(t);}mark('copied');say(W.copied);});
var p=document.getElementById('s1357print');if(p)p.addEventListener('click',function(){mark('printed');window.print();});
function poll(id,k){if(k>40)return;setTimeout(function(){fetch('/finance/api/supplier-msg/status?id='+id,{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){
if(j.status==='sent'){say(W.sent);}else if(j.status==='failed'){say(W.failed);poll(id,k+1);}else{poll(id,k+1);}}).catch(function(){poll(id,k+1);});},15000);}
var sb=document.getElementById('s1357send');if(sb)sb.addEventListener('click',function(){if(sb.disabled)return;sb.disabled=true;say(W.sending);
fetch('/finance/api/supplier-msg/queue',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-Requested-With':'fetch'},body:JSON.stringify({kind:'stationery',vendor:VEND,to:TO,text:TXT})})
.then(function(r){return r.json().catch(function(){return {ok:false,message:'('+r.status+')'};});}).then(function(j){if(j.ok){mark('sent');say(W.queued);poll(j.id,0);}else{say(W.notsent+' '+(j.message||j.error||''));sb.disabled=false;}})
.catch(function(){say(W.notsent);sb.disabled=false;});});})();</script>"""

WORDS_V_S1357 = {
    "made": ("Order made", "Order ban gaya"), "sent_t": ("Order sent — waiting for it", "Order bhej diya — aane ka intezaar"),
    "closed": ("Order closed", "Order band"), "how_sent": ("sent from the reception phone", "reception phone se bheja"),
    "how_copied": ("copied", "copy kiya"), "how_printed": ("printed", "print kiya"),
    "item": ("Item", "Item"), "order": ("Order", "Order"), "came_h": ("Came", "Aaya"), "left_h": ("Still to come", "Baaki"),
    "next": ("What to do now", "Ab kya karna hai"), "s1": ("Send the order", "Order bhejo"), "send": ("Send from the reception phone", "Reception phone se bhejo"),
    "nophone": ("No WhatsApp number for the supplier on the Vendors page — Copy and send it.", "Vendors page par supplier ka WhatsApp number nahi — Copy karke bhejo."),
    "copy": ("Copy", "Copy karo"), "print": ("Print", "Print"), "s1note": ("WhatsApp goes from the reception phone to the supplier.", "WhatsApp reception phone se supplier ko jaata hai."),
    "s2": ("The order came — check the scanned challan or bill", "Order aaya — scan hua challan ya bill check karo"),
    "s2note": ("Reception scans it; its lines wait here to be checked: correct them, add a new item, Save — the order updates.",
               "Reception scan karti hai; uski lines yahan check ke liye aati hain: theek karo, naya item jodo, Save — order update ho jata hai."),
    "check": ("Check the lines", "Lines check karo"), "nowait": ("No scanned paper waiting yet.", "Abhi koi scan check ke liye nahi."),
    "s3": ("The order closes itself", "Order apne aap band hoga"),
    "s3note": ("When the scanned challans / bills bring every item, the order closes by itself. Anything short stays under 'Still to come'.",
               "Jab scan hue challan / bill se sab item aa jayenge, order khud band ho jayega. Kuch kam aaya to 'Baaki' mein dikhta rahega."),
    "refused": ("The supplier refused? Close the order without the goods", "Supplier ne mana kar diya? Order bina maal ke band karo"),
    "closed_note": ("Closed — kept in the history.", "Band — history mein rakha hai."), "back": ("Stationery issue", "Stationery issue"),
    "updated": ("Order updated", "Order update ho gaya"), "of": ("of", "of"), "came": ("came", "aaya"), "left": ("still to come", "baaki"),
    "stockup": ("The stock went up.", "Stock badh gaya."), "allcame": ("Everything came — the order closed itself.", "Sab aa gaya — order apne aap band ho gaya."),
}
WJS_V_S1357 = {"copied": ("Copied — paste it in WhatsApp.", "Copy ho gaya — WhatsApp mein paste karo."), "sending": ("Sending…", "Bhej rahe hain…"),
               "queued": ("Queued for the reception phone — it goes out within a few minutes.", "Reception phone ki line mein — kuch minute mein chala jayega."),
               "sent": ("Sent from the reception phone ✓", "Reception phone se chala gaya ✓"),
               "failed": ("The reception phone could not send it yet — it tries again; or Copy and send it.", "Reception phone abhi nahi bhej paaya — phir koshish karega; ya Copy karke bhejo."),
               "notsent": ("Not sent — Copy and send it.", "Nahi gaya — Copy karke bhejo.")}


def _s1357_waiting(db):
    try:
        return to_sort(db)
    except Exception:                                                # noqa: BLE001
        return []


def s1357_order_view(oid):
    db = AR.get_db()
    if not s1357_order_ok(db):
        abort(403)
    s1357_settle(db)
    o = db.execute("SELECT * FROM stk_order WHERE id=?", (oid,)).fetchone()
    if o is None:
        abort(404)
    lines = _s1357_order_state(db, o)
    closed = bool(o["closed_at"])
    w = _s1357_words(WORDS_V_S1357)
    return AR.page(S1357_ORDER_TPL, o=o, lines=lines, closed=closed, w=w, wjs=_s1357_words(WJS_V_S1357), vendor=S1235_VENDOR,
                   send_to=supplier_phone(db, _skey(S1235_VENDOR)), day=_dmy(o["day"]), done_how=DONE_HOW_S1357,
                   waiting=[] if closed else _s1357_waiting(db), checked=request.args.get("checked"),
                   n=lambda x: _s1214_n(x) if x is not None else "—", flow=AR._flow("Order", url_for("s568_issue")))


def s1357_mark_post():
    db = AR.get_db()
    if not s1357_order_ok(db):
        abort(403)
    how = (request.form.get("how") or "").strip()
    try:
        oid = int(request.form.get("id") or 0)
    except ValueError:
        oid = 0
    if how in DONE_HOW_S1357:
        rank = {"made": 0, "printed": 1, "copied": 2, "sent": 3}
        o = db.execute("SELECT how FROM stk_order WHERE id=?", (oid,)).fetchone()
        if o is not None and rank.get(how, 0) >= rank.get(o["how"] or "made", 0):
            db.execute("UPDATE stk_order SET how=? WHERE id=?", (how, oid))
            _audit(db, "stationery_order_" + how, {"id": oid})
            db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- 3 the check of a scanned paper (S674's own form and post)
S1357_CHECK_TPL = SORT_CSS + PAPER_FORM + """<h2 style="margin-bottom:4px">{{w.title}}</h2>
<p class=muted style="margin-top:0">{{w.lead}} <a href="{{paper_url}}">{{w.see}} ›</a></p>
<datalist id=s674items>{% for i in f.products %}<option value="{{i.name}}">{% endfor %}</datalist><datalist id=s568units>{% for u in units %}<option value="{{u}}">{% endfor %}</datalist>
{% if p %}<div class=card>{{paperform(p, url_for('s674_sort_save'), owner, words, f.products, back)}}</div>{% else %}<div class=card><p class=muted>{{w.gone}}</p></div>{% endif %}
<p style="font-size:14px"><a href="{{back_url}}">‹ {{w.back}}</a></p>"""
WORDS_C_S1357 = {"title": ("The order came — check the scanned lines", "Order aaya — scan ki lines check karo"),
                 "lead": ("Each line: the item (pick ours, or type a new one), the quantity, Clinic or NK. One Save.",
                          "Har line: item (hamari list se chuno, ya naya likho), kitna, Clinic ya NK. Ek Save."),
                 "see": ("See the paper", "Paper dekho"), "gone": ("This paper is already checked — nothing waits.", "Yeh paper check ho chuka — kuch baaki nahi."),
                 "back": ("The order", "Order")}


def s1357_check(bid):
    db = AR.get_db()
    if not s1357_order_ok(db) or not may_sort(db):
        abort(403)
    oid = request.args.get("order") or ""
    f = flow_view(db, _ym())
    p = next((x for x in f.get("to_sort") or [] if x["b"]["id"] == bid), None)
    owner = _role() == "owner"
    back = ("order:%s:%d" % (oid, bid)) if str(oid).isdigit() else "sort"
    back_url = url_for("s1357_order_view", oid=int(oid)) if str(oid).isdigit() else url_for("s568_issue")
    return AR.page(S1357_CHECK_TPL, f=f, p=p, owner=owner, words=OWNER_WORDS if owner else STAFF_WORDS, units=UNITS, dmy=_dmy, plain=_plain,
                   rs=rs, href=_href, statepill=_statepill, back=back, back_url=back_url, paper_url=_href(bid), w=_s1357_words(WORDS_C_S1357),
                   flow=AR._flow("Check", back_url))


_s1357_back_old = _back


def _back(form):                                                      # noqa: F811  (S1357: re-bound -- back to the order after a check)
    v = form.get("back") or ""
    mm = re.fullmatch(r"order:(\d+):(\d+)", v)
    if mm:
        return url_for("s1357_order_view", oid=int(mm.group(1)), checked=mm.group(2))
    if v == "view":
        try:
            return url_for("s1357_order_view", oid=int(form.get("id") or 0))
        except Exception:                                            # noqa: BLE001
            pass
    return _s1357_back_old(form)


_s1357_may_sort_old = may_sort


def may_sort(db, role=None):                                          # noqa: F811  (S1357: re-bound -- Shavez checks his orders' papers)
    role = _role() if role is None else role
    return _s1357_may_sort_old(db, role) or (role == "manager" and s1357_order_ok(db, role))


def s1357_order_page():
    """S1215's demand order page with its back link by role (the owner: the Stationery page; Shavez: the issue screen)."""
    db = AR.get_db()
    if not s1357_order_ok(db):
        abort(403)
    s1357_settle(db)
    if S1357_DEMAND_TPL is None:
        return s1215_order_page()
    back = url_for("s568_stock") if _role() == "owner" else url_for("s568_issue")
    rows = s1215_order_rows(db)
    return AR.page(ORDER_ROW_S1215 + S1357_DEMAND_TPL, rows=rows, low_n=len([r for r in rows if r["is_low"]]), kept=s1215_kept(db),
                   send_vendor=S1235_VENDOR, send_to=supplier_phone(db, _skey(S1235_VENDOR)),
                   head=ORDER_HEAD_S1215, day=_today().strftime("%d-%m-%Y"), n=lambda x: _s1214_n(x) if x is not None else "—",
                   back_url=back, flow=AR._flow("Demand order", back))


def _s1357_demand_tpl():
    o = ORDER_TPL_S1215
    a = "<p style=\"margin:0 0 4px\"><a href=\"{{url_for('s568_stock')}}\">‹ Stationery</a></p>"
    if o.count(a) != 1:
        raise ValueError("S1357 cut: the order page's back link")
    return o.replace(a, "<p style=\"margin:0 0 4px\"><a href=\"{{back_url}}\">‹ Stationery</a></p>", 1)


try:
    S1357_DEMAND_TPL = _s1357_demand_tpl()
except ValueError as _ex1357:
    S1357_DEMAND_TPL = None
    print("stationery S1357: %s -- the owner's order page is served as it is" % _ex1357, file=sys.stderr)


def s1357_keep_post():
    if not s1357_order_ok():
        abort(403)
    return s1215_keep_post()


def s1357_close_post():
    if not s1357_order_ok():
        abort(403)
    if (request.form.get("back") or "") == "view":
        db = AR.get_db()
        try:
            oid = int(request.form.get("id") or 0)
        except ValueError:
            oid = 0
        if db.execute("UPDATE stk_order SET closed_at=?, closed_by=? WHERE id=? AND closed_at=''", (_now(), _who() + " (without the goods)", oid)).rowcount:
            _audit(db, "stationery_order_closed", {"id": oid, "why": "refused"})
            db.commit()
        return redirect(url_for("s1357_order_view", oid=oid))
    return s1215_close_post()


# ---------------------------------------------------------------- 6 his command console
def s1357_console_lines(db):
    s1357_settle(db)
    out = []
    today = _today().isoformat()
    paper = received_rows(db)
    extra = _s1214_rows(db, "SELECT * FROM stk_recv WHERE voided_at=''")
    prints = _s1214_rows(db, "SELECT * FROM stk_print WHERE voided_at=''")
    for o in _s1214_rows(db, "SELECT * FROM stk_order WHERE closed_at='' ORDER BY id"):
        ls = _s1357_order_state(db, o, paper, extra, prints)
        url = url_for("s1357_order_view", oid=o["id"])
        came = [l for l in ls if l["came"]]
        short = [l for l in ls if l["left"]]
        d = _dmy(o["day"])[:5]
        if came and short:
            out.append({"level": "flag", "url": url, "text": "Stationery SHORT — %s (order %s)" % (
                "; ".join("%s: %s of %s came" % (l["name"], _s1214_n(l["came"]), l["want"]) for l in short[:3]), d)})
        elif (o["how"] or "made") not in DONE_HOW_S1357:
            out.append({"level": "flag", "url": url, "text": "Stationery order %s made, not sent yet — %d item%s" % (d, len(ls), "" if len(ls) == 1 else "s")})
        else:
            out.append({"level": "info", "url": url, "text": "Stationery order sent %s — %s, %d item%s, waiting" % (d, S1235_VENDOR, len(ls), "" if len(ls) == 1 else "s")})
    for o in _s1214_rows(db, "SELECT * FROM stk_order WHERE closed_at LIKE ? AND closed_by LIKE 'auto%'", (today + "%",)):
        out.append({"level": "info", "url": url_for("s1357_order_view", oid=o["id"]), "text": "Stationery order %s received in full" % _dmy(o["day"])[:5]})
    ws = _s1357_waiting(db)
    if ws:
        out.append({"level": "flag", "url": url_for("s674_sort") if "s674_sort" in AR.app.view_functions else url_for("s568_stock"),
                    "text": "Stationery: %d scanned challan%s to check" % (len(ws), "" if len(ws) == 1 else "s")})
    reg, _prn = s1357_issue_rows(db, True)
    nil = [r["name"] for r in reg if r["nil"]]
    if nil:
        out.append({"level": "flag", "url": url_for("s568_issue"), "text": "Stationery stock nil — %s" % ", ".join(nil[:4]) + (" +%d" % (len(nil) - 4) if len(nil) > 4 else "")})
    return out


def s1357_console():
    db = AR.get_db()
    if _role() != "owner":
        abort(403)
    try:
        return {"ok": True, "lines": s1357_console_lines(db)}
    except Exception as ex:                                          # noqa: BLE001
        return {"ok": False, "error": repr(ex)[:200], "lines": []}


def _s1357_reg():
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register(ORDER_SWITCH_S1357, "Stationery orders for Shavez", "Stock & procedure room",
                        "Shavez makes, sends and checks stationery orders (you always can).", "off")
    except Exception:                                                # noqa: BLE001
        pass


_s1357_init_old = init


def init(ar):                                                         # noqa: F811  (S1357: re-bound -- the whole mount, then the order doors)
    v = _s1357_init_old(ar)
    app, vf = ar.app, ar.app.view_functions
    if all(k in vf for k in ("stationery_order", "s1215_keep", "s1215_close", "s674_sort_save")):
        vf["stationery_order"] = ar.checker_required(s1357_order_page)
        vf["s1215_keep"] = ar.checker_required(s1357_keep_post)
        vf["s1215_close"] = ar.checker_required(s1357_close_post)
        app.add_url_rule("/stationery/order/make", "s1357_make", ar.checker_required(s1357_make_post), methods=["POST"])
        app.add_url_rule("/stationery/order/<int:oid>", "s1357_order_view", ar.checker_required(s1357_order_view))
        app.add_url_rule("/stationery/order/mark", "s1357_mark", ar.checker_required(s1357_mark_post), methods=["POST"])
        app.add_url_rule("/stationery/check/<int:bid>", "s1357_check", ar.checker_required(s1357_check))
        app.add_url_rule("/stationery/api/console", "s1357_console", ar.checker_required(s1357_console))
    else:
        print("stationery S1357: the order routes are not mounted -- left as before", file=sys.stderr)
    _s1357_reg()
    return v
