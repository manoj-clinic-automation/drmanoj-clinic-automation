#!/usr/bin/env python3
"""make_s1325.py -- builds the new switches.py from the LIVE one (md5-pinned 037ef40d, S1248) by THREE exact, counted edits:
  E1  sent_rows(): the reception phone's last 30 days of the scan app's messages (supplier_msg, kinds renewal / stationery / procroom),
      read ONLY (mode=ro) from finance.db -- vendor, kind, status, queued_at, sent_at; never the number or the text.
  E2  the card's template: 'What went out' above the Claude-reading line.
  E3  card(): passes sent=sent_rows().
Refuses if the live bytes are not the pinned ones or any anchor is not found exactly once.
    python3 -B make_s1325.py <from: switches.py or the folder holding it> <out: a file or a folder>"""
import hashlib, os, sys
PIN = "037ef40d"
E1_OLD = '\n\nCARD_TPL = """<div class=card id=s551switches'
E1_NEW = '''

# ---- S1325 (Scan App S700, 14-Dec-2026): 'What went out' -- his FINAL mock-up FNkGRC9TtmVZ4dXPNzaL1Q ("a short list on your Switches
# card: date . to whom . sent or waiting"). Sanjeevni's table supplier_msg in finance.db, read ONLY; the scan app's kinds only.
S1325 = True
SENT_KINDS = ("renewal", "stationery", "procroom")
SENT_WHAT = {"renewal": "renewal reminder", "stationery": "stationery order", "procroom": "procedure room order"}
SENT_ST = {"sent": ("sent", "#2b6e4f"), "queued": ("waiting", "#a9730e"), "failed": ("not sent", "#b23a2e"), "skipped": ("skipped", "#8a97a5")}


def _dm(s):
    s = str(s or "")
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) >= 10 and s[4] == "-" and s[7] == "-" else ""


def sent_rows(days=30, n=20):
    """[{day, to, what, st, col}] newest first -- or None when finance.db cannot be read (the card then shows nothing of it)."""
    con = None
    try:
        if not os.path.isfile(FIN_DB):
            return None
        con = sqlite3.connect("file:%s?mode=ro" % FIN_DB, uri=True, timeout=3)
        since = (datetime.datetime.now(_IST) - datetime.timedelta(days=days)).strftime("%Y-%m-%d")
        q = ("SELECT vendor, kind, status, queued_at, sent_at FROM supplier_msg WHERE kind IN (%s) AND substr(queued_at,1,10) >= ? "
             "ORDER BY queued_at DESC, id DESC LIMIT ?" % ",".join("?" * len(SENT_KINDS)))
        rows = con.execute(q, SENT_KINDS + (since, int(n))).fetchall()
    except sqlite3.Error:
        return None
    finally:
        if con is not None:
            con.close()
    out = []
    for vendor, kind, status, queued_at, sent_at in rows:
        st, col = SENT_ST.get(str(status or ""), (str(status or "?"), "#5A5A55"))
        out.append({"day": _dm(sent_at if status == "sent" and sent_at else queued_at), "to": str(vendor or "?"),
                    "what": SENT_WHAT.get(str(kind or ""), str(kind or "")), "st": st, "col": col})
    return out
# ---- S1325 end


CARD_TPL = """<div class=card id=s551switches'''
E2_OLD = '''{% endfor %}</div>
<p style="margin:10px 0 0;font-size:13px"><a href="{{url_for('admin')}}#claude-reads">'''
E2_NEW = '''{% endfor %}</div>
{% if sent is defined and sent is not none %}<div id=s1325sent style="margin:12px 0 4px;font-size:12px;font-weight:700;letter-spacing:.04em;color:#5A5A55;text-transform:uppercase">What went out — the reception phone, last 30 days</div>
{% if sent %}<div style="border:1px solid #E3E6EA;border-radius:8px;overflow:hidden">
{% for m in sent %}<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:7px 12px;{{'border-top:1px solid #EEF0F2;' if not loop.first}}background:#FFFFFF">
<span style="font-size:14px;line-height:1.3">{{m.day}} · <b style="font-weight:600">{{m.to}}</b> <span style="font-size:12.5px;color:#5A5A55">{{m.what}}</span></span>
<b style="flex:none;font-size:12.5px;color:{{m.col}}">{{m.st}}</b></div>
{% endfor %}</div>{% else %}<p style="margin:2px 0 0;font-size:13px;color:#5A5A55">Nothing has gone out in the last 30 days.</p>{% endif %}{% endif %}
<p style="margin:10px 0 0;font-size:13px"><a href="{{url_for('admin')}}#claude-reads">'''
E3_OLD = "        return Markup(render_template_string(CARD_TPL, groups=groups, fin=finance_rows(), back=back or AR._here(full=True),\n"
E3_NEW = "        return Markup(render_template_string(CARD_TPL, groups=groups, fin=finance_rows(), sent=sent_rows(), back=back or AR._here(full=True),\n"
src, dst = sys.argv[1], sys.argv[2]
if os.path.isdir(src):
    src = os.path.join(src, "switches.py")
if os.path.isdir(dst):
    dst = os.path.join(dst, "switches.py")
b = open(src, "rb").read()
if hashlib.md5(b).hexdigest()[:8] != PIN:
    sys.exit("REFUSED: %s is %s, not the pinned %s" % (src, hashlib.md5(b).hexdigest()[:8], PIN))
t = b.decode("utf-8")
for nm, o, nw in (("E1", E1_OLD, E1_NEW), ("E2", E2_OLD, E2_NEW), ("E3", E3_OLD, E3_NEW)):
    if t.count(o) != 1:
        sys.exit("REFUSED: %s's anchor is found %d times (expected 1)" % (nm, t.count(o)))
    t = t.replace(o, nw, 1)
open(dst, "w", encoding="utf-8", newline="").write(t)
print("made %s: %s -> %s (3 edits)" % (dst, PIN, hashlib.md5(t.encode("utf-8")).hexdigest()[:8]))
