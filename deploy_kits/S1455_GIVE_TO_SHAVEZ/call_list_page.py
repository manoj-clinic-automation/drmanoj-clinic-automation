# -*- coding: utf-8 -*-
"""call_list_page.py -- S1448_CALL_LIST_LIVE (the parent, S733, 18-Dec-2026; the owner's FINAL 08:16 IST, canvas FSqZrW5RBzM24KiHXMz62J). NEW.

THE SCREENS OF THE CALL LIST (call_rules.py makes the list; nothing is decided here).
HIS CALL CONSOLE (screens 1 and 2): under the strip, 'Waiting for a call back' and the four sections, each folded with its live counts and the arrows of today's
  calls; opened in place it lists every patient with his calls; opened again, a patient shows each call with time, who, the AI's word, Play and the transcript.
  Below: Needs you (Keep calling / Close) . Call not clear . Resting . Closed by a call (Put back) . Came back. A section's patients are fetched when it is
  opened, so the page stays light; the tiles read themselves again every minute.
THE STAFF CALL PAGE (screens 3 and 4, in Hindi): the missed calls on top with a Call button, 'X is calling' for the others; 'was the talk clear' asked to the one
  who called; this login's own twenty; the how-are-you calls with the words to say.
Routes (his login): GET /portal/console/api/fu/hub . GET /portal/console/api/fu/body/<part> . POST /portal/console/api/fu/act {pid, due, act}
Routes (staff): POST /portal/console/staff/api/clear {jk, ans}. Nothing but call_rules.py's own store is written.
S1449_CALL_PAGE_TOUCHES (18-Dec-2026, read live 09:03): a procedure row says his diagnosis again; a missed call of an earlier day carries its date on his tile;
Alisha's grace period stands before Overdue, as it did.
S1450_PROCEDURE_DIAGNOSIS (18-Dec-2026): a procedure patient with no diagnosis on record is said so, never an empty line.
S1453_NEEDS_YOU_FOUND (18-Dec-2026, the owner 09:58: "I had trouble locating it"): 'Needs you' stands at the top, under 'Waiting for a call back', in its own colour;
the address /portal/console#fu-needs opens it and goes to it.
S1455_GIVE_TO_SHAVEZ (18-Dec-2026, the owner 10:20 and 10:32: "automatic escalation should be there for Shavez ... after resolution a flow that I am updated"): a patient
who told of a problem, a complaint, the cost, or that he will not come goes to Shavez by itself (call_rules.auto_give); he stands in the red bar of Shavez's home and on
his call page until Shavez writes what was said and says 'settled' or 'the doctor should see'. Settled: the owner gets a notification and nothing to do. The other: the
patient stands in 'Needs you' with Shavez's words. 'Give to Shavez' with a note is there for the rest."""
import datetime as _dt
import re
import sys

from flask import abort, jsonify, render_template_string, request

import call_rules as CR

KIT = "S1448_CALL_LIST_LIVE"
HAND_TO = "shavez"
PARTS = ("today", "grace", "overdue", "lapsed", "needs", "given", "ask", "rest", "closed_call", "came")
WHO = {"today": "Shivani", "grace": "Shivani, then Alisha", "overdue": "Alisha · 20 a day, the newest first", "lapsed": "Shavez · 20 a day: 12 newest + 8 oldest, until the backlog is over"}
CC = None
CFG = None

CSS = """<style>
.hb{font-size:14px;line-height:1.4;margin:10px 0}.hb *{box-sizing:border-box}.hb .ic{width:17px;height:17px;display:inline-block;vertical-align:-3px}
.hb .hcard{background:#fff;border:1px solid #dbd8cf;border-radius:10px;padding:10px}.hb .htop{padding:2px 4px 8px;font-size:15px;display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap}.hb .mut{color:#4A5562;font-size:13px}
.hb details{border:1px solid #D5DBE1;border-radius:12px;background:#fff;margin:0 0 8px;overflow:hidden}.hb details.sec[open]{border:2px solid #1F5FBF}
.hb summary{list-style:none;cursor:pointer;padding:11px 14px;display:flex;flex-direction:column;gap:3px}.hb summary::-webkit-details-marker{display:none}
.hb .ft{display:flex;justify-content:space-between;gap:8px;font-weight:600}.hb .ft>span:last-child{color:#4A5562;font-weight:500;white-space:nowrap}
.hb .big{font-size:21px;font-weight:700;line-height:1.2}.hb .r{color:#B3261E}.hb .a{color:#8A5A00}.hb .g{color:#1E6B3A}
.hb .nums{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:14px}.hb .ch{display:inline-flex;flex-wrap:wrap;gap:3px 10px;font:12.5px ui-monospace,Consolas,monospace;color:#1d211f}.hb .ch>span{white-space:nowrap}
.hb .need{border-color:#efc3be}.hb .need>summary{background:#fbe1de}.hb .how{padding:8px 14px;font-size:13px;color:#3f4541;background:#fffaf0;border-top:1px solid #ebd3a0}.hb .setl{padding:10px 14px;border-top:1px solid #e3e0d6}
.hb .gnote{display:flex;gap:6px;flex-wrap:wrap;padding:8px 14px;background:#fffaf0;border-top:1px solid #ebd3a0}.hb .gnote[hidden]{display:none}.hb .gnote input{flex:1;min-width:200px;min-height:44px;font:inherit;padding:0 10px;border:1px solid #c5b68a;border-radius:8px}.hb .say{background:#eef4fb;border-left:3px solid #1F5FBF;padding:6px 10px;border-radius:6px;font-size:14px;overflow-wrap:anywhere}
.hb .need.ask{border:2px solid #d9a441}.hb .need.ask>summary{background:#fdf1c7}.hb .line>summary{flex-direction:row;justify-content:space-between;align-items:center;gap:10px;min-height:44px;padding:8px 14px}
.hb .row{border-top:1px solid #E3E7EB;padding:9px 14px;display:flex;gap:10px;align-items:center}.hb .row>div:first-child{flex:1;min-width:0}.hb .nm{font-weight:600;overflow-wrap:anywhere}
.hb .tag{display:inline-block;border-radius:999px;padding:1px 9px;font-size:12.5px;font-weight:600;background:#ecebe4;color:#3f4541}.hb .tag.r{background:#fbe1de;color:#B3261E}.hb .tag.a{background:#fdf1c7;color:#7a5200}.hb .tag.g{background:#e3f0e7;color:#1E6B3A}
.hb .b{font:600 13px "Segoe UI",system-ui,sans-serif;min-height:44px;border-radius:8px;padding:0 12px;border:1px solid #1f5f4a;background:#1f5f4a;color:#fff;cursor:pointer;white-space:nowrap}.hb .b.s{background:#fff;color:#1f5f4a}.hb .b.sure{background:#FDF1C7;border-color:#8A5A00;color:#5a3700}.hb .b:disabled{opacity:.6}
.hb .bs{display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end}
.hb details.pt{border-radius:0;border-width:1px 0 0;margin:0}.hb .pt>summary{gap:4px;padding:10px 14px}.hb .pl0{display:flex;gap:10px;align-items:center}.hb .pl1{flex:1;min-width:0;display:flex;flex-direction:column;gap:4px}
.hb .tlx{display:grid;grid-template-columns:104px 20px minmax(0,1fr) auto;gap:8px;padding:8px 14px;border-top:1px solid #ecebe4;background:#faf9f5;align-items:start}.hb .tmx{font:12.5px ui-monospace,Consolas,monospace;color:#3f4541}
.hb .txx{background:#fff;border:1px solid #ecebe4;border-radius:6px;padding:6px 8px;margin-top:4px;font-size:13px;overflow-wrap:anywhere}.hb .txx .full{white-space:pre-wrap;display:block;margin-top:4px}
.hb .playx{border:1px solid #1F5FBF;color:#1F5FBF;background:#fff;border-radius:999px;min-height:36px;padding:0 10px;font:600 12.5px "Segoe UI",system-ui,sans-serif;cursor:pointer;white-space:nowrap}.hb .playx.on{background:#1F5FBF;color:#fff}
.hb .live{background:#e3f0e7;color:#1E6B3A;border-radius:999px;padding:1px 10px;font-size:13px}.hb .ldg{padding:10px 14px;color:#4A5562;font-size:13px;border-top:1px solid #E3E7EB}.hb .cut{padding:7px 14px;background:#faf9f5;border-top:1px solid #E3E7EB;font-size:13px;font-weight:600;color:#3f4541}
@media (max-width:560px){.hb .tlx{grid-template-columns:20px minmax(0,1fr) auto}.hb .tlx .tmx{grid-column:1/-1}.hb .need.ask .pl0{flex-direction:column;align-items:stretch}.hb .need.ask .bs{justify-content:flex-start}}
</style>"""

MAC = """{% macro ch(its) %}<span class="ch">{% for t in its %}<span>{{ I[t.kind]|safe }}{% if t.day != today %}{{ t.day[8:] }}/{{ t.day[5:7] }} {% endif %}{{ t.t_h }}</span>{% endfor %}</span>{% endmacro %}"""

SUMS = MAC + """{% macro sec(k, title, n, L, left) %}<span class="ft"><span>{{ title }}</span><span>{{ n }} ▾</span></span><span class="big {{ {'green':'g','amber':'a'}.get(L.tone,'r') }}">Called {{ L.ct }} of {{ L.goal }}</span>
<span class="nums"><span>Reached <b>{{ L.rt }}</b></span><span>Coming <b>{{ L.coming }}</b></span><span>No answer <b>{{ L.na }}</b></span><span>{{ left }} <b>{{ L.left }}</b></span></span><span class="mut">{{ WHO[k] }}</span>{% if L.last %}{{ ch(L.last) }}{% endif %}{% endmacro %}"""

HUB = """{% macro fold(k, name, words, n) %}<details class="line" data-fu="{{ k }}"><summary><span><b>{{ name }}</b> <span class="mut">{{ words }}</span></span><b style="white-space:nowrap">{{ n }} ▾</b></summary><div class="bd"><div class="ldg">Reading…</div></div></details>{% endmacro %}
{{ css|safe }}<section class="hb" id="followups" aria-label="Follow-ups">
{% if miss is not none %}<details class="need" data-fu="miss"><summary>{{ S.miss|safe }}</summary><div class="bd">{{ missbody|safe }}</div></details>{% endif %}
<details class="need ask" data-fu="needs" id="fu-needs"><summary>{{ S.needs|safe }}</summary><div class="how"><b>Close</b>: no more calls. <b>Keep calling</b>: the staff call again. <b>Give to Shavez</b>: he calls and writes back. Your tap takes the patient off this list and off the command console.</div><div class="bd"><div class="ldg">Reading…</div></div></details>
<details class="need ask" data-fu="given" id="fu-given"><summary>{{ S.given|safe }}</summary><div class="bd"><div class="ldg">Reading…</div></div></details>
<div class="hcard"><div class="htop" id="fuTop">{{ S.top|safe }}</div>
{% for k in ('today','grace','overdue','lapsed') %}<details class="sec" data-fu="{{ k }}" id="fu-{{ k }}"><summary>{{ S[k]|safe }}</summary><div class="bd"><div class="ldg">Reading…</div></div></details>{% endfor %}
{% for k in ('ask','rest','closed_call','came') %}<details class="line" data-fu="{{ k }}"><summary>{{ S[k]|safe }}</summary><div class="bd"><div class="ldg">Reading…</div></div></details>{% endfor %}
{% if not visits_ok %}<div class="mut" style="padding:2px 4px">The Docterz visits could not be read in full just now; some patients who came may still show.</div>{% endif %}
</div></section>
<script>
/* S1448: the call list -- a section's patients come when it is opened; the tiles read themselves again every minute */
(function(){
var B='/portal/console/api/fu/', root=document.getElementById('followups');
function load(d){ var k=d.dataset.fu, b=d.querySelector('.bd'); if(k==='miss') return;
  fetch(B+'body/'+k,{credentials:'same-origin',cache:'no-store'}).then(function(r){ if(!r.ok) throw 0; return r.text(); }).then(function(h){ b.innerHTML=h; d.dataset.got='1'; })
  .catch(function(){ b.innerHTML='<div class="ldg">Could not be read just now. Close and open it again.</div>'; d.dataset.got=''; }); }
root.querySelectorAll('details[data-fu]').forEach(function(d){ d.addEventListener('toggle',function(e){ if(e.target===d&&d.open&&!d.dataset.got) load(d); }); });
function tick(again){ if(document.hidden) return;
  fetch(B+'hub',{credentials:'same-origin',cache:'no-store'}).then(function(r){ if(!r.ok) throw 0; return r.json(); }).then(function(j){
    if(!j.ok) return; Object.keys(j.s).forEach(function(k){ if(k==='top'){ document.getElementById('fuTop').innerHTML=j.s.top; return; }
      var d=root.querySelector('details[data-fu="'+k+'"]'); if(!d) return; var s=d.querySelector('summary'); if(s.innerHTML!==j.s[k]){ s.innerHTML=j.s[k]; if(!d.open) d.dataset.got=''; else if(again) load(d); } });
    var m=root.querySelector('details[data-fu="miss"] .bd'); if(m&&j.missbody!==undefined) m.innerHTML=j.missbody;
  }).catch(function(){ var l=root.querySelector('.live'); if(l) l.textContent='not updated'; }); }
function go(){ if(location.hash!=='#fu-needs'&&location.hash!=='#fu-given') return; var d=document.getElementById(location.hash.slice(1)); if(!d) return; d.open=true; var f=function(){ d.scrollIntoView({block:'start'}); }; f(); setTimeout(f,400); setTimeout(f,1200); }
go(); window.addEventListener('hashchange',go);
setInterval(tick,60000); document.addEventListener('visibilitychange',function(){ if(!document.hidden) tick(); });
window.fuAct=function(b,act,ev){ if(ev) ev.preventDefault(); var now=Date.now(), r=b.closest('[data-pid]');
  if(act==='close'){ if(b.dataset.sure!=='1'){ b.dataset.l=b.textContent; b.dataset.sure='1'; b.dataset.t=now; b.textContent='Tap again to close'; b.classList.add('sure');
      setTimeout(function(){ if(b.isConnected&&!b.disabled&&b.dataset.sure==='1'){ b.dataset.sure=''; b.classList.remove('sure'); b.textContent=b.dataset.l; } },6000); return; }
    if(now-(+b.dataset.t||0)<700) return; }
  var nt=r.querySelector('.gnote input'), o={pid:r.dataset.pid,due:r.dataset.due,act:act};
  if(act==='give'){ var g=r.querySelector('.gnote'); if(g.hidden){ g.hidden=false; nt.focus(); return; } o.note=nt.value.trim(); }
  b.disabled=true;
  fetch(B+'act',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-Call-Console':'1'},body:JSON.stringify(o)})
  .then(function(x){ return x.json(); }).then(function(j){ if(j.ok){ r.querySelectorAll('.b').forEach(function(x){ x.disabled=true; }); b.textContent=j.msg; tick(true); setTimeout(function(){ fetch('/finance/console/api/state?refresh=1',{credentials:'same-origin'}).catch(function(){}); },4000); } else { b.disabled=false; toast(j.msg||'Not saved.'); } })
  .catch(function(){ b.disabled=false; toast('Not saved. The server did not answer, try again.'); }); };
})();
</script>"""

BODY = MAC + """{% macro call(t) %}<div class="tlx"><span class="tmx">{{ t.dh }}, {{ t.t_h }}</span><span>{{ I[t.kind]|safe }}</span><div><div>{{ t.w }}</div>{% if t.sub %}<div class="mut">{{ t.sub }}</div>{% endif %}
{% if t.ch == 'wa' %}<div class="txx">{{ t.body }}</div>{% elif t.tx_head and t.jk %}<div class="txx">“{{ t.tx_head }}”{% if t.tx_head|length >= 200 %} …{% endif %} <a href="#" onclick="return wholeTx(this,'{{ t.jk }}')">whole transcript</a></div>{% endif %}</div>
{% if t.has_rec and t.jk and t.answered %}<button class="playx" type="button" data-jk="{{ t.jk }}" onclick="playJk('{{ t.jk }}',this)">▶ {{ t.dur_h or 'Play' }}</button>{% else %}<span></span>{% endif %}</div>{% endmacro %}
{% if not rows %}<div class="ldg">{{ 'Nobody is with Shavez now.' if part == 'given' else 'Nobody here now.' }}</div>{% endif %}
{% for r in rows %}{% if r.cut %}<div class="cut">{{ r.cut }}</div>{% endif %}<details class="pt"{% if part == 'needs' %} open{% endif %} data-pid="{{ r.pid }}" data-due="{{ r.due }}"><summary><span class="pl0"><span class="pl1"><span><span class="nm">{{ r.name or r.phone_h or 'no name' }}{% if r.cid %} · {{ r.cid }}{% endif %}</span> <span class="a" style="font-weight:600">{{ r.late }}</span></span>
<span class="mut">{{ r.phone_h or 'no mobile' }}{% if r.dx %} · {{ r.dx }}{% endif %} · due {{ r.due_h }}</span>{% if r.also %}<span class="mut">Same number: <b>{{ r.also }}</b></span>{% endif %}{% if r.away %}<span class="mut"><b>Dr Manoj was away that day: offer a new date</b></span>{% endif %}
{% if r.cs %}{{ ch(r.cs[-8:]) }}{% endif %}<span><span class="tag {{ r.tagc }}">{{ r.tag }}</span>{% if r.tag2 %} <span class="tag a">{{ r.tag2 }}</span>{% endif %}{% if r.hand %}<span class="say" style="display:block;margin-top:4px">{{ r.hand }}</span>{% endif %} <span class="mut">{{ r.cnt }} ▾</span></span></span>
<span class="bs">{% if part == 'needs' %}<button class="b s" type="button" onclick="fuAct(this,'give',event)">{{ 'Give again' if r.given else 'Give to Shavez' }}</button>{% elif part == 'given' %}<button class="b s" type="button" onclick="fuAct(this,'takeback',event)">Take back</button>{% endif %}{% if part == 'needs' %}<button class="b s" type="button" onclick="fuAct(this,'keep',event)">Keep calling</button><button class="b s" type="button" onclick="fuAct(this,'close',event)">Close</button>{% elif part == 'closed_call' %}<button class="b s" type="button" onclick="fuAct(this,'back',event)">Put back</button>{% endif %}{% if r.phone and part != 'came' %}<button class="b" type="button" onclick="event.preventDefault();callBack('{{ r.phone }}',this)">Call</button>{% endif %}</span></span></summary>
{% if part == 'needs' %}<div class="gnote" hidden><input type="text" maxlength="300" placeholder="What should Shavez do?" aria-label="Note to Shavez"><button class="b" type="button" onclick="fuAct(this,'give',event)">Send to Shavez</button></div>{% endif %}{% for t in r.hist %}{{ call(t) }}{% else %}<div class="ldg">No call or WhatsApp since the due date.</div>{% endfor %}</details>{% endfor %}{% for g in settled %}<div class="setl"><b>{{ g.name }}</b>{% if g.cid %} · {{ g.cid }}{% endif %} <span class="mut">settled by {{ g.to_whom|title }}, {{ g.w }}</span><span class="say" style="display:block;margin-top:4px">{{ g.reply }}</span></div>{% endfor %}"""

MISS = """{% macro ch(its) %}<span class="ch">{% for c in its %}<span>{{ c.svg|safe }}{{ c.t_h }}</span>{% endfor %}</span>{% endmacro %}{% for r in rows %}<div class="row"><div><span class="nm">{{ r.line.who if r.line else r.name }}</span>{% if r.phone_h and r.line and r.line.who != r.phone_h %} <span class="mut">{{ r.phone_h }}</span>{% endif %}<br>{% if r.line %}{{ ch(r.line.chain) }} {% endif %}<span class="mut">{{ r.w }}</span></div>{% if r.busy %}<span class="tag a">{{ r.busy }}</span>{% elif r.phone %}<button class="b" type="button" onclick="callBack('{{ r.phone }}',this)">Call</button>{% endif %}</div>{% else %}<div class="ldg">Nobody is waiting.</div>{% endfor %}"""


def _n(n, w, many=None):
    return "%d %s" % (n, w if n == 1 else (many or w + "s"))


def _cfg(key, default):
    return CC._cfg_path(key, default)


def waiting(conn, now):
    """The missed calls nobody has called back yet, today's and yesterday's: the staff page's own rows."""
    import calls_staff
    key = (calls_staff.allowed_keys() or ["shivani"])[0]
    d = calls_staff.build_lists(conn, key, now=now, inbox_path=_cfg("PORTAL_INBOX_DB", CC.INBOX_DB_DEFAULT), fin_db=_cfg("FINANCE_DB_PATH", None))
    rows = sorted((r for k in ("missed", "again", "eve") for r in d["tabs"][k] if r["kind"] == "missed"), key=lambda r: (r.get("day") or "", r.get("sort") or ""))
    for r in rows:
        day = r.get("day") or now.strftime("%Y-%m-%d")
        for c in (r.get("line") or {}).get("chain") or []:           # the staff page names the day on the row; here each arrow of another day carries it
            m = re.match(r"aaj (\d\d:\d\d)$", c.get("t_h") or "")
            if m:
                c["t_h"] = m.group(1)
            elif day < now.strftime("%Y-%m-%d") and re.match(r"\d\d:\d\d$", c.get("t_h") or ""):
                c["t_h"] = "%s/%s %s" % (day[8:10], day[5:7], c["t_h"])
        r["w"] = ("tried %s, not reached" % ("once" if r["tries"] == 1 else "%d times" % r["tries"])) if r.get("tries") else (r.get("line") or {}).get("sub", "")
        r["busy"] = (d["calling"].get(r["phone"]) or "").title() and "%s is calling" % d["calling"][r["phone"]].title()
    return rows


def _why(rows, names=None):
    c = {}
    for r in rows:
        w = re.sub(r"on \d+ days", "on 3 days", r["st"]["why"])
        if w in ("on medicines", "feeling better", "not coming", "already seen"):
            w = "soft call later" if r["st"]["kind"] == "soft" else ("how-are-you call later" if r["st"]["kind"] == "care" else w)
        elif w.endswith("for the message"):
            w = "no answer, for the message"
        c[w] = c.get(w, 0) + 1
    return " · ".join("%s %d" % x for x in sorted(c.items(), key=lambda x: -x[1]))


def summaries(fu, miss, now):
    """{part: the inside of its folded line}"""
    ctx = dict(I=CC.ICONS, today=now.strftime("%Y-%m-%d"), WHO=WHO)
    out = {}
    titles = {"today": "Today", "grace": "Grace period · 1–3 days late", "overdue": "Overdue · 4–14 days late", "lapsed": "Lapsed · 15–60 days late"}
    for b in fu["bands"]:
        out[b[0]] = render_template_string(SUMS + "{{ sec(k, title, n, L, left) }}", k=b[0], title=titles[b[0]], n=b[4], L=fu["fl"][b[0]], left="Left today" if b[0] in CR.SHARE else "Left", **ctx)
    asked = {}
    for r in fu["ask"]:
        w = r["st"]["who"] or "staff"
        asked[w] = asked.get(w, 0) + 1
    sc = fu["sc"]
    line = lambda name, words, n: render_template_string('<span><b>{{ a }}</b> <span class="mut">{{ b }}</span></span><b style="white-space:nowrap">{{ n }} ▾</b>', a=name, b=words, n=n)      # noqa: E731
    out["needs"] = render_template_string('<span class="ft"><span class="{{ "r" if n else "g" }}">Needs you</span><span>{{ n }} ▾</span></span><span class="{{ "big a" if n else "mut" }}" style="font-size:16px">{{ w }}</span>',
                                          n=len(fu["needs"]), w=_why(fu["needs"]) or "Nobody on the call list needs you now")
    late = [r for r in fu["given"]]
    out["given"] = render_template_string('<span class="ft"><span>With Shavez</span><span>{{ n }} ▾</span></span><span class="mut">{{ w }}</span>', n=len(late),
                                          w=" · ".join(x for x in (", ".join(r["name"] for r in late[:4]) if late else "Nobody is with him now",
                                                              "settled today: " + ", ".join(g["name"] for g in fu.get("settled") or [] if g["reply_at"][:10] == now.date().isoformat())) if not x.endswith(": ")))
    out["ask"] = line("Call not clear", ("asked to the one who called: " + ", ".join("%s %d" % x for x in sorted(asked.items()))) if asked else "", len(fu["ask"]))
    out["rest"] = line("Resting", _why(fu["rest"]), len(fu["rest"]))
    out["closed_call"] = line("Closed by a call", "last 7 days; you can put one back", len(fu["closed_call"]))
    out["came"] = line("Came back", "last 7 days" + (" · said coming %d: came %d, did not %d, time left %d" % (sc["n"], sc["came"], sc["no"], sc["left"]) if sc["n"] else ""), len(fu["came"]))
    out["top"] = render_template_string('<span><b>Follow-ups: {{ n }} not back</b> <span class="mut">the whole list, nobody left out</span></span><span class="live">live · {{ t }}</span>', n=fu["whole"], t=now.strftime("%H:%M"))
    if miss is not None:
        ic = [c for r in miss for c in ((r.get("line") or {}).get("chain") or []) if c.get("kind") == "in_miss"][-6:]
        out["miss"] = render_template_string('<span class="ft"><span class="{{ "r" if n else "g" }}">Waiting for a call back</span><span>{{ n }} ▾</span></span>{% if ic %}<span class="ch">{% for c in ic %}<span>{{ c.svg|safe }}{{ c.t_h }}</span>{% endfor %}</span>{% endif %}', n=len(miss), ic=ic)
    return out


def hub_html(conn, fu, now):
    """Screen 1, for the page. None when the new list is not the one shown (the page then draws the old sections)."""
    if not fu.get("new"):
        return ""
    try:
        miss = waiting(conn, now)
    except Exception as ex:                                          # noqa: BLE001 -- the tile alone is missing, never the list
        print("S1448 waiting: %r" % (ex,), file=sys.stderr)
        miss = None
    return render_template_string(HUB, css=CSS, S=summaries(fu, miss, now), miss=miss, missbody=render_template_string(MISS, rows=miss or []), visits_ok=fu.get("visits_ok"))


def _tag(r, part, today):
    """(the patient's tag, its colour)"""
    s = r["st"]
    if part == "came":
        return ("Here today, slip made" if s["why"] == "slip today" else "Came " + r["closed_day"].strftime("%-d %b")), "g"
    if part == "given":
        return s["why"][:1].upper() + s["why"][1:], "a"
    if part == "ask":
        return "Call not clear, asked to " + (s["who"] or "staff"), "a"
    if part == "rest":
        back = (" · back on " + s["back"].strftime("%-d %b")) if s["back"] and s["back"] > today else ""
        return s["why"][:1].upper() + s["why"][1:] + back, "g" if s["said"] == "coming" else "a"
    if part in ("needs", "closed_call"):
        return s["why"][:1].upper() + s["why"][1:], "r" if part == "needs" else ""
    if s["why"]:
        w = {"said coming, not come": "Said coming, not come", "talk not clear": "Talk not clear, call again", "call not clear": "Call not clear, call again"}.get(s["why"], s["why"][:1].upper() + s["why"][1:])
        k = {"soft": " · soft call now", "care": " · how-are-you call now"}.get(s["kind"], "") if s["said"] in CR.BYDX else ""
        return w + k, "r" if s["why"].startswith("said coming") else "a"
    if s["tries"]:
        return "Tried on %s" % _n(s["tries"], "day"), "a"
    if r["tries_n"] or r["his_n"]:
        return "Spoken to, nothing decided" if any(t.get("answered") for t in r["hist"]) else "Not reached yet", "a"
    return "Not called yet", "r"


def _at(ts, today):
    t = _dt.datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
    return t.strftime("%H:%M") if t.date() == today else t.strftime("%-d %b %H:%M")


def body_html(fu, part, now):
    """Screen 2: the patients of one section."""
    today, rows = now.date(), []
    src = next((b[3] for b in fu["bands"] if b[0] == part), None)
    lst = list(src if src is not None else fu[part])
    if part in CR.SHARE:                                             # today's twenty first, in the order the caller has them; then the rest
        lst.sort(key=lambda r: not r["share"])
    cut = 0
    for i, r in enumerate(lst):
        x = dict(r)
        x["cut"] = ""
        if part in CR.SHARE:
            if i == 0 and r["share"]:
                x["cut"] = "To call today · %d" % sum(1 for y in lst if y["share"])
            elif not r["share"] and not cut:
                x["cut"], cut = "On the next days · %d" % sum(1 for y in lst if not y["share"]), 1
        x["late"] = "" if r["age"] <= 0 else _n(r["age"], "day") + " late"
        x["tag"], x["tagc"] = _tag(r, part, today)
        x["tag2"] = "Staff wrote “%s”, the call says %s" % (r["differs"].lower(), CR.WORDS.get(r["st"]["said"], "")) if r.get("differs") else ""
        g = r.get("given") or r.get("settled")
        x["hand"] = "" if not g else (("%s, %s: %s" % (g["to_whom"].title(), _at(g["reply_at"], today), g["reply"])) if g["reply_at"] else
                                      "%s %s %s%s" % ("Went by itself to" if g["by_whom"] == "auto" else "Given to", g["to_whom"].title(), _at(g["at"], today), (": " + g["note"]) if g["note"] else ""))
        his = [t for t in r["hist"] if t.get("ch") != "wa" and t["direction"] == "In"]
        ours = [t for t in r["hist"] if t.get("ch") != "wa" and t["direction"] == "Out"]
        lost = sum(1 for t in his if not t["answered"])
        x["cnt"] = " · ".join(w for w in (_n(len(ours), "try", "tries") if ours else "", ("%d missed call%s from him" % (lost, "" if lost == 1 else "s")) if lost and lost == len(his)
                                          else (_n(len(his), "call") + " from him" if his else "")) if w) or "no calls"
        x["cs"] = [t for t in r["hist"] if t.get("ch") != "wa"]
        hs = []
        for t in r["hist"]:
            t = dict(t)
            t["dh"] = t["t"].strftime("%a %-d") if t["t"] else ""
            if t.get("ch") == "wa":
                t["w"], t["sub"] = CC.item_words(t)
            else:
                t["w"] = ("He called" if t["direction"] == "In" else "Called") + (", answered" if t["answered"] else (", nobody picked up" if t["direction"] == "In" else ", no answer"))
                t["sub"] = " · ".join(w for w in (t["agent_h"] if (t["direction"] == "Out" or t["answered"]) else "", ("rang %d s" % t["ring"]) if (not t["answered"] and t["ring"]) else "",
                                                  ("AI: " + t["ai_h"]) if t["ai_h"] else "", ("staff: " + t["claimed_h"]) if t["claimed_h"] else "", ("you: " + t["final"]) if t["final"] else "") if w)
            hs.append(t)
        x["hist"] = hs
        rows.append(x)
    done = [dict(g, w=_at(g["reply_at"], today)) for g in fu.get("settled") or []] if part == "given" else []
    return render_template_string(BODY, rows=rows, part=part, I=CC.ICONS, today=today.isoformat(), settled=done)


# ---------------------------------------------------------------------------------------------- the staff page, in Hindi
DX = {"Inflammatory Arthritis": "जोड़ों की सूजन, गठिया", "Trauma / Fracture": "चोट", "Knee Osteoarthritis": "घुटने का दर्द", "Bilateral Knee Osteoarthritis": "दोनों घुटनों का दर्द",
      "Lumbar Radiculopathy / Sciatica": "कमर से पैर में दर्द", "General Musculoskeletal Pain": "बदन या जोड़ का दर्द", "Lumbar Mechanical Pain Syndrome": "कमर का दर्द",
      "Foot / Heel Pain Syndrome": "एड़ी या पैर का दर्द", "Cervical Degenerative Disease": "गर्दन का दर्द", "Elbow Soft Tissue Disorder": "कोहनी का दर्द", "Hand / Wrist Disorder": "हाथ या कलाई का दर्द",
      "Cervical Mechanical Pain Syndrome": "गर्दन का दर्द", "Lumbar Degenerative Disease": "कमर का दर्द", "Inflammatory Spondyloarthropathy": "कमर और जोड़ों की सूजन", "Infection / Osteomyelitis": "इन्फेक्शन",
      "Knee Internal Derangement": "घुटने की चोट", "Shoulder Degenerative Disorder": "कंधे का दर्द", "Cervical Radiculopathy": "गर्दन से हाथ में दर्द", "Gouty Arthritis": "गठिया (यूरिक एसिड)",
      "Hip Degenerative Disease": "कूल्हे का दर्द", "Osteoporosis / Metabolic Bone Disease": "हड्डी की कमज़ोरी", "Post-Operative Follow-Up": "ऑपरेशन के बाद", "Pediatric Orthopedic Disorder": "बच्चे की हड्डी", "Other / Unclassified": "", "Tumor / Suspected Tumor": "गाँठ"}
SAID = {"coming": "आएँगे", "on_medicines": "दवा चल रही है", "already_seen": "दिखा चुके हैं", "better": "आराम है", "refuses": "नहीं आएँगे", "call_later": "बाद में बात करें", "not_that_day": "उस दिन नहीं आ सकते",
        "out_of_town": "बाहर हैं", "cost_distance": "दूरी या खर्च", "unhappy": "आराम नहीं मिला", "problem": "तकलीफ़ है"}
SAY = {"soft": "नमस्ते, डॉ. मनोज अग्रवाल के क्लिनिक से बोल रहे हैं। आपका हाल जानने के लिए फोन किया है। दर्द अब कैसा है? दवा चल रही है या खत्म हो गई? एक बार डॉक्टर साहब को दिखा लें, कौन सा दिन ठीक रहेगा?",
       "care": "नमस्ते, डॉ. मनोज अग्रवाल के क्लिनिक से बोल रहे हैं। बस आपका हाल जानना था। अब कैसी तबियत है? कोई तकलीफ़ हो तो बताइए।"}
KIND = {"soft": "दिखाने को कहें", "care": "सिर्फ़ हाल पूछें"}
TIMES = {1: "एक बार", 2: "दो बार", 3: "तीन बार"}


def dx_hi(dx):
    return DX.get(str(dx or "").replace("(Suspected)", "").strip(), str(dx or ""))


def _dm(d):
    return "%d %s" % (d.day, d.strftime("%b")) if d else ""


def row_extra(r):
    """What one row of the list carries to the staff page."""
    s = r["st"]
    return {"hi_": {"kind": s["kind"], "said": s["said"], "why": s["why"], "on": _dm(s["on"]), "old": bool(r.get("old")), "age": int(r["age"]), "dx": dx_hi(r["dx"]), "days": int(s["tries"]),
                    "away": bool(r.get("away"))}}


WHY_HI = {"has a problem": "तकलीफ़ बताई है", "not satisfied": "शिकायत है", "cost or distance": "खर्च या दूरी की बात", "not coming": "नहीं आएँगे कहा", CR.WORDS["staff_problem"]: "तकलीफ़ बताई है"}
GUIDE = {"has a problem": "पूछें क्या तकलीफ़ है, पूरी बात सुनें।", "not satisfied": "शांति से पूरी बात सुनें, क्या शिकायत है।", "cost or distance": "पूछें क्या दिक्कत है, कब आ सकते हैं।",
         "not coming": "पूछें क्यों नहीं आना, इलाज बीच में न छोड़ें।", CR.WORDS["staff_problem"]: "पूछें क्या तकलीफ़ है, पूरी बात सुनें।"}


def given_rows(fu, key):
    """The patients the owner handed to this login, until it writes back."""
    out = []
    for r in fu.get("given") or []:
        g = r["given"]
        if g["to_whom"] != key:
            continue
        m = re.match(r"no answer on (\d+) days", g["said"])
        out.append({"id": g["id"], "name": r["name"] or r["phone_h"], "cid": str(r["cid"] or ""), "phone": r["phone"], "phone_h": r["phone_h"], "dx": dx_hi(r["dx"]),
                    "why": ("%s दिन फ़ोन नहीं उठाया" % m.group(1)) if m else WHY_HI.get(g["said"], ""), "note": g["note"] or GUIDE.get(g["said"], ""), "at": _at(g["at"], _dt.date.fromisoformat(g["at"][:10]))})
    return out


def ask_rows(fu, key, allowed, first, reception=None):
    """The calls of today whose talk was not clear, for the one who made them; one made on the reception mobile, or by nobody known, goes to the first caller."""
    out = []
    for r in fu.get("ask") or []:
        who = re.sub(r"[^a-z]", "", (r["st"]["who"] or "").split(" ")[0].lower())
        own = who in allowed and who != reception
        if (who if own else first) != key:
            continue
        t = next((t for t in reversed(r["hist"]) if t.get("jk") == r["st"]["jk"]), None)
        out.append({"name": r["name"] or r["phone_h"], "jk": r["st"]["jk"], "t": t["t_h"] if t else "", "dur": (t or {}).get("dur_h") or "", "own": bool(own and t and t["has_rec"])})
    return out


def _wait_hi(day, hms, now):
    try:
        m = int((now - _dt.datetime.strptime(day + " " + hms.strip()[:8], "%Y-%m-%d %H:%M:%S")).total_seconds() // 60)
    except ValueError:
        return ""
    return "अभी-अभी" if m < 1 else ("%d मिनट से इंतज़ार" % m if m < 60 else "%d घंटे से इंतज़ार" % (m // 60))


def staff_groups(d, key, S):
    """calls_staff.call_groups' own shape, in Hindi and by the new list."""
    t, today, now = d["tabs"], str(d["now"])[:10], _dt.datetime.strptime(d["now"], "%Y-%m-%d %H:%M")
    rows = t["missed"] + t["again"] + t["eve"] + t["due"]
    role, fig = S.calls_role(key), d.get("fig") or {}
    ev = "शाम को"

    def say(r):
        n, hi, h = int(r.get("tries") or 0), bool(r.get("hi")), r.get("hi_") or {}
        tag = say_ = ""
        if r["kind"] == "missed":
            day, ln = r.get("day") or today, r.get("line") or {}
            tag = "आज" if day >= today else _dm(_dt.date.fromisoformat(day))
            if n:
                w = ["%s कोशिश हुई" % TIMES.get(n, "%d बार" % n), "अब फिर कॉल करें" if hi else (r["again_h"] + " के बाद फिर" if r.get("again_h") else ev + " फिर")]
            else:
                w = [_wait_hi(day, r.get("sort") or "", now) if day >= today else ("रात की कॉल" if "after hours" in (ln.get("sub") or "") else "कल से इंतज़ार"), "%d बार कॉल आई" % ln["n"] if int(ln.get("n") or 1) > 1 else ""]
            who = ("नया नंबर " + r["phone_h"]) if r["name"] == "New number" else (r["name"] if r["name"] != "Patient" else r["phone_h"])
        else:
            who = r["name"] if r["name"] not in ("New number", "Patient") else r["phone_h"]
            tag = _dm(_dt.date.fromisoformat(r["due"])) if r.get("due") and r.get("band") != "today" else ""
            said = SAID.get(h.get("said") or "", "")
            if n:
                w = [(r.get("tried_h") or "").replace("No answer", "उठाया नहीं").replace("Switched off", "फ़ोन बंद"), "अब फिर कॉल करें" if (hi and n == 1) else ("आज की आखिरी कोशिश" if hi else (r["again_h"] + " के बाद फिर" if r.get("again_h") else ev + " आखिरी कोशिश"))]
            elif h.get("why") == "said coming, not come":
                w = ["%s को कहा आएँगे, नहीं आए" % h["on"]]
            elif h.get("why") in ("talk not clear", "call not clear"):
                w = ["बात साफ़ नहीं हुई, फिर कॉल करें", h.get("dx")]
            elif said and h.get("why"):
                w = [h.get("dx"), "%s को कहा: %s" % (h["on"], said)]
            else:
                w = ["पुरानी लिस्ट" if h.get("old") else "", "हाल पूछें" if h.get("kind") in SAY else ("आज आना है" if r.get("band") == "today" else ""), h["dx"] if "dx" in h else (dx_hi(r.get("dx")) or ("बीमारी नहीं लिखी है" if r.get("band") == "proc" else "")),
                     ("%d दिन" % h["age"]) if h.get("age", 0) > 0 and not h.get("old") else "", ("%d दिन उठाया नहीं" % h["days"]) if h.get("days") else ""]
            if h.get("away"):
                w.append("उस दिन डॉक्टर साहब नहीं थे, नई तारीख दें")
            if not r.get("phone"):
                w.append("नंबर नहीं है")
            if r.get("also"):
                w.append("इसी नंबर पर: " + r["also"].replace(", due ", " · "))
            if h.get("kind") in SAY:
                say_ = SAY[h["kind"]]
        b = d.get("calling", {}).get(r.get("phone") or "")
        return dict(r, act="call", lit=bool(n and hi), who=who, tag=tag, say=" · ".join(x for x in w if x), script=say_,
                    busy=("%s कॉल कर रह%s हैं" % (b.title(), "े" if b in ("shavez", "surender", "darpan") else "ी")) if b and b != key else "")

    def grp(k, name, tone, rs, fig_=None, hint="", empty="", fold=False, cnt="", heads=True, **x):
        new, old = [r for r in rs if not r.get("tries")], sorted((r for r in rs if r.get("tries")), key=lambda r: (not r.get("lit"), r.get("sort") or ""))
        subs = [(h % len(v), v) for h, v in (("अभी कॉल नहीं हुई · %d", new), ("कॉल हुई, बात नहीं हुई · %d", old)) if v] if (heads and old) else [("", new + old)]
        return dict(dict(k=k, name=name, tone=tone, n=len(rs), fig=fig_, fold=fold, hint=hint, warn="", empty=empty, subs=subs, cnt=cnt), **x)
    miss = sorted((say(r) for r in rows if r["kind"] == "missed"), key=lambda r: (bool(r.get("tries")) and not r.get("lit"), -int((r.get("day") or today).replace("-", "")), r.get("sort") or ""))
    out = [grp("missed", "पहले इन्हें कॉल करें", "red", miss, empty="कोई मिस्ड कॉल बाकी नहीं ✓", heads=False)]
    if d.get("given"):
        out.append(grp("given", "डॉक्टर साहब ने दिया", "red", [], hint="आपको", given=d["given"]))
        out[-1]["n"] = len(d["given"])
    if d.get("ask"):
        out.append(grp("ask", "बात साफ़ नहीं हुई", "old", [], hint="आपकी कॉल", ask=d["ask"]))
        out[-1]["n"] = len(d["ask"])
    fu = [say(r) for r in rows if r["kind"] == "fu"]
    back = [r for r in fu if r.get("group") == "Sent back by the doctor"]
    if back:
        out.append(grp("back", "डॉक्टर साहब ने वापस भेजे", "red", back))
    fu = [r for r in fu if r not in back]
    proc = S.newest([r for r in fu if r.get("band") == "proc"])
    if proc or d.get("proc_ok") is False:
        g = grp("proc", "कल के procedure" + (" · " + proc[0]["tag"] if proc else ""), "vi", proc, fig.get("proc"))
        g["warn"] = "" if d.get("proc_ok") is not False else "कल के procedure अभी पढ़े नहीं जा सके। थोड़ी देर में फिर देखें।"
        out.append(g)
    fu = [r for r in fu if r.get("band") != "proc"]
    B = {k: S.newest([r for r in fu if r.get("band") == k]) for k in ("today", "grace", "overdue", "lapsed")}
    later = lambda r: (r.get("hi_") or {}).get("kind") in SAY and bool((r.get("hi_") or {}).get("said"))      # noqa: E731 -- he was spoken to once; this is the how-are-you call
    mine = {"near": ("today", "grace"), "overdue": ("grace", "overdue"), "lapsed": ("lapsed",)}[role]
    soft = [r for k in mine for r in B[k] if later(r)]
    own = {k: [r for r in B[k] if not (k in mine and later(r))] for k in B}
    left = lambda k: "%d बाकी" % len([r for r in B[k]])              # noqa: E731
    if role == "near":
        out.append(grp("today", "आज के follow-up", "fu", own["today"], fig.get("today"), empty="आज के follow-up पूरे ✓"))
        out.append(grp("grace", "Grace period", "vi", own["grace"], fig.get("grace"), empty="Grace period में कोई बाकी नहीं ✓", fold=True))
    elif role == "overdue":
        out.append(grp("grace", "Grace period · बात नहीं हुई", "vi", [r for r in own["grace"] if not r.get("before")], fig.get("grace_left") or fig.get("grace"), empty="Grace period में कोई बाकी नहीं ✓"))
        out.append(grp("overdue", "Overdue · आज की 20", "fu", own["overdue"], fig.get("overdue"), empty="Overdue की आज की 20 पूरी ✓", cnt=left("overdue")))
    else:
        out.append(grp("lapsed", "Lapsed · आज की 20", "fu", own["lapsed"], fig.get("lapsed"), empty="Lapsed की आज की 20 पूरी ✓", cnt=left("lapsed")))
    if soft:
        out.append(grp("soft", "हाल पूछने की कॉल", "vi", soft, hint="आज की 20 में से" if role != "near" else "", heads=False, soft=True))
    for k, name, rs, who_, m in (("near", "आज के follow-up" if role == "overdue" else "आज और grace period", B["today"] + ([] if role == "overdue" else B["grace"]), "Shivani", "near"),
                                 ("odue", "Overdue", B["overdue"], "Alisha", "overdue"), ("low", "Lapsed", B["lapsed"], "Shavez", "lapsed")):
        if rs and role != m:
            out.append(grp(k, name, "gy", rs, hint=who_, fold=True, heads=False))
    for g in out:
        g["col"] = 1 if g["k"] in ("missed", "given", "ask", "back") or (g["k"] == "proc" and role != "near") else (3 if g["tone"] == "gy" or g["k"] in ("soft", "proc") or (g["k"] == "grace" and role == "near") else 2)
    if not d.get("fu_ok"):
        out = [g for g in out if g["k"] in ("missed", "given", "ask")] + [dict(grp("fu", "Follow-up", "gy", []), warn="Follow-up की लिस्ट अभी पढ़ी नहीं जा सकी। थोड़ी देर में फिर देखें।")]
    if d.get("carry_ok") is False:
        out[0]["warn"] = "कल की मिस्ड कॉल अभी पढ़ी नहीं जा सकीं। थोड़ी देर में फिर देखें।"
    elif d.get("carry_visits_ok") is False and d.get("carry_n"):
        out[0]["warn"] = "Docterz की visit अभी पूरी नहीं आई हैं। कल कॉल करने वाला शायद आ चुका हो, कॉल से पहले देख लें।"
    return out


# ---------------------------------------------------------------------------------------------- the routes
def register(app, gate, who, cc):
    """His routes; calls_console.register() calls it, after call_rules.go_live()."""
    global CC
    CC = cc

    def _with(fn):
        conn = CC._H["console_conn"]() if CC._H.get("console_conn") else None
        if conn is None:
            return None
        try:
            now = CC.now_ist(None)
            return fn(conn, CC.followup_list(conn, now, fin_db=_cfg("FINANCE_DB_PATH", None), inbox_path=_cfg("PORTAL_INBOX_DB", CC.INBOX_DB_DEFAULT)), now)
        finally:
            conn.close()

    def _plain(body, code=200, kind="text/html; charset=utf-8"):
        from flask import make_response
        r = make_response(body, code)
        r.headers["Content-Type"], r.headers["Cache-Control"] = kind, "no-store"
        return r

    @app.route("/portal/console/api/fu/hub", endpoint="s1448_hub")
    @gate
    def _hub():
        def go(conn, fu, now):
            if not fu.get("new"):
                return {"ok": False}
            try:
                miss = waiting(conn, now)
            except Exception:                                        # noqa: BLE001
                miss = None
            d = {"ok": True, "s": summaries(fu, miss, now)}
            if miss is not None:
                d["missbody"] = render_template_string(MISS, rows=miss)
            return d
        d = _with(go)
        r = jsonify(d or {"ok": False})
        r.headers["Cache-Control"] = "no-store"
        return r, (200 if d else 503)

    @app.route("/portal/console/api/fu/body/<part>", endpoint="s1448_body")
    @gate
    def _body(part):
        if part not in PARTS:
            abort(404)
        h = _with(lambda conn, fu, now: body_html(fu, part, now) if fu.get("new") else None)
        return _plain(h) if h is not None else _plain("", 503)

    @app.route("/portal/console/api/fu/act", methods=["POST"], endpoint="s1448_act")
    @gate
    def _act():
        if request.headers.get("X-Call-Console") != "1":
            return jsonify({"ok": False, "msg": "Open the page again and retry."}), 400
        b = request.get_json(silent=True)
        b = b if isinstance(b, dict) else {}
        pid, due, act = str(b.get("pid") or ""), str(b.get("due") or ""), str(b.get("act") or "")
        part = {"keep": "needs", "close": "needs", "back": "closed_call", "give": "needs", "takeback": "given"}.get(act)
        if not part:
            return jsonify({"ok": False, "msg": "Not saved."}), 400
        seen = _with(lambda conn, fu, now: next((r for r in fu[part] if r["pid"] == pid and r["due"] == due), None) if fu.get("new") else None)
        if not seen:
            return jsonify({"ok": False, "msg": "He is not in this section any more. Open it again."}), 409
        path, t = CR.store_path(CC), CC.now_ist(None).replace(microsecond=0)
        if act == "give":                                            # S1455
            note = " ".join(str(b.get("note") or "").split())[:300]
            CR.give(path, {"pid": pid, "due": due, "name": seen["name"], "cid": str(seen["cid"] or ""), "phone": seen["phone"], "said": seen["st"]["why"]}, HAND_TO, note, str(who() or ""), t)
            CR.tell(HAND_TO, "डॉक्टर साहब ने एक मरीज़ दिया", "%s: %s" % (seen["name"], note or WHY_HI.get(seen["st"]["why"], "फ़ोन करके बात करें")), "/portal/console/staff", "calls-given")
            CR.forget()
            return jsonify({"ok": True, "msg": "Given to Shavez ✓"})
        if act == "takeback":
            CR.take_back(path, pid, due)
            CR.forget()
            return jsonify({"ok": True, "msg": "Taken back ✓"})
        CR.put_act(path, pid, due, act, str(who() or ""), t)
        CR.forget()
        return jsonify({"ok": True, "msg": {"keep": "Back on the list ✓", "close": "Closed ✓", "back": "Back on the list ✓"}[act]})
    return True


def register_staff(app, staff_gate, S, login, doc, data):
    """The staff's answer to 'was the talk clear', and (S1455) the words Shavez sends back; calls_staff.register() calls it."""
    @app.route("/portal/console/staff/api/given", methods=["POST"], endpoint="s1455_given")
    @staff_gate
    def _given():
        if request.headers.get("X-Staff-Console") != "1":
            return jsonify({"ok": False, "msg": "bad request"}), 400
        key = S.CC.login_key(login())
        if doc() or not key or key not in S.allowed_keys():
            return jsonify({"ok": False, "msg": "यह जवाब उसी का है जिसे मरीज़ दिया गया।"}), 403
        b = request.get_json(silent=True)
        b = b if isinstance(b, dict) else {}
        text = " ".join(str(b.get("text") or "").split())[:500]
        if len(text) < 2:
            return jsonify({"ok": False, "msg": "पहले लिखें कि क्या बात हुई।"}), 400
        d = data(key)
        it = next((x for x in (d or {}).get("given") or [] if str(x["id"]) == str(b.get("id"))), None)
        how = str(b.get("how") or "")
        if how not in CR.HOW:
            return jsonify({"ok": False, "msg": "bad request"}), 400
        if it is None or not CR.answer_given(CR.store_path(S.CC), it["id"], text, key, S.CC.now_ist(None), how):
            return jsonify({"ok": False, "msg": "यह मरीज़ अब आपकी लिस्ट में नहीं है। पेज फिर से खोलें।"}), 409
        CR.forget()
        CR.tell(CR.OWNER, ("Settled by %s: %s" if how == "settled" else "%s asks you to decide: %s") % (key.title(), it["name"]), text,
                "/portal/console#fu-given" if how == "settled" else "/portal/console#fu-needs", "calls-given-%s" % it["id"])
        return jsonify({"ok": True, "msg": "डॉक्टर साहब को भेज दिया ✓"})

    @app.route("/portal/console/staff/api/clear", methods=["POST"], endpoint="s1448_clear")
    @staff_gate
    def _clear():
        if request.headers.get("X-Staff-Console") != "1":
            return jsonify({"ok": False, "msg": "bad request"}), 400
        key = S.CC.login_key(login())
        if doc() or not key or key not in S.allowed_keys():
            return jsonify({"ok": False, "msg": "यह सवाल कॉल करने वाले के लिए है।"}), 403
        b = request.get_json(silent=True)
        b = b if isinstance(b, dict) else {}
        jk, ans = str(b.get("jk") or ""), str(b.get("ans") or "")
        if ans not in ("no", "coming", "later", "medicines", "notcoming"):
            return jsonify({"ok": False, "msg": "सेव नहीं हुआ, फिर से करें।"}), 400
        d = data(key)
        if d is None or not any(x["jk"] == jk for x in d.get("ask") or []):
            return jsonify({"ok": False, "msg": "यह कॉल अब लिस्ट में नहीं है। पेज फिर से खोलें।"}), 409
        CR.put_answer(CR.store_path(S.CC), jk, ans, key, S.CC.now_ist(None))
        CR.forget()
        return jsonify({"ok": True, "msg": "ठीक है, यह मरीज़ फिर से लिस्ट में आ गया।" if ans == "no" else "सेव हो गया ✓"})
    return True
