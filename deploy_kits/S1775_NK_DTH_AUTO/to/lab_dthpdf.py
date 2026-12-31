#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_dthpdf.py -- S1762_NK_DTH_PDFS (NK Pathology, session 829, 31-Dec-2026; his 10:52: "For each statement is very cumbersome. The file names are saved properly, like Ayushman TPA with
the month they are for, and it means that the payment is in the subsequent month only. So keep minimal manual work"). DTH'S STATEMENTS, ALL THE PDFs AT ONCE.

On /finance/lab/dthpay, on top: one button takes many PDFs together. The kind (Ayushman, TPA, or both) and the month of the work come from each file's name; it was paid the month after.
Only a file whose name does not say it is asked about. The PDFs stay in lab.db (dthpay_in, carried by the nightly encrypted copy) and are read by this server's own pdftotext alone: nothing
is sent out. Nothing here is a payment: no case is marked paid and no total moves by a PDF being added.
  POST /finance/lab/dthpay/in          one PDF, its bytes as the body, its name in the header X-File-Name
  POST /finance/lab/dthpay/in/do       {"a": "set", id, kind, month} or {"a": "gone", id}
  GET  /finance/lab/dthpay/in/file?id= the PDF
S1763: each PDF is read and matched by lab_dthread.py; this list says where each stands and leads to the one button.
WHO: as the page itself (lab_dthpay): Shavez and he add, Dr Bhawna sees. A file taken off is marked, never deleted."""
import difflib
import hashlib
import os
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_dthpay as P                                                     # noqa: E402
import lab_dthread as X                                                    # noqa: E402
import lab_journey as J                                                    # noqa: E402
import lab_staff as LS                                                     # noqa: E402

KIT = "S1763_NK_DTH_MATCH"
BIG = 20 * 1000 * 1000                                                     # one PDF
KINDS = {"ayushman": "Ayushman", "tpa": "TPA", "both": "Ayushman + TPA"}
SCHEMA = ("CREATE TABLE IF NOT EXISTS dthpay_in (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, sha TEXT NOT NULL, data BLOB NOT NULL, size INTEGER, pages INTEGER, text TEXT, locked INTEGER,"
          " scheme TEXT, month TEXT, stmt INTEGER, who TEXT, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)")
esc = P.esc
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")


def ensure(c):
    c.execute(SCHEMA)


def after(m):
    """The month after m: when DTH paid it."""
    y, n = int(m[:4]), int(m[5:7])
    return "%04d-%02d" % ((y, n + 1) if n < 12 else (y + 1, 1))


# ------------------------------------------------------------------------------------------------------------ what a file's name says
def guess(name, now):
    """(kind, month) by the file's name; None for what it does not say for certain. now = this month, YYYY-MM."""
    s = re.sub(r"\.[A-Za-z]{2,4}$", "", str(name or ""))
    s = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", s).lower()
    a, t = re.search(r"a+yu?sh\w*?(?:man|mann|maan)?|pm\s*-?\s*jay", s), re.search(r"(?<![a-z])tpa|tpa(?![a-z])", s)
    kind = "both" if a and t else "ayushman" if a else "tpa" if t else None
    s = re.sub(r"a+yu?shm?a*n*|pm\s*-?\s*jay|tpa", " ", s)
    found = []
    for x in re.finditer(r"[a-z]+", s):
        w = x.group(0)
        n = next((i for i, m in enumerate(MONTHS) if w == m or w == m[:3] or (w == "sept" and i == 8)), None)
        if n is None and len(w) >= 5:
            near = difflib.get_close_matches(w, MONTHS, 1, 0.85)
            n = MONTHS.index(near[0]) if near else None
        if n is not None:
            found.append((n + 1, x.start(), x.end()))
    if len(set(f[0] for f in found)) > 1:
        return kind, None                                                  # two months in one name: asked
    y = None
    if found:
        n, i, j = found[0]
        fy = re.search(r"(?<!\d)20(\d\d)\s*[-_/ ]\s*(?:20)?(\d\d)(?!\d)", s)
        full = re.search(r"(?<!\d)(20\d\d)(?!\d)", s)
        near = re.match(r"[\s'’_.,-]*(\d\d)(?!\d)(?![\s_.-]*(?:20)?\d\d(?!\d))", s[j:])
        if fy and int(fy.group(2)) == int(fy.group(1)) + 1:                # a financial year: 2026-27
            y = 2000 + int(fy.group(1)) + (0 if n >= 4 else 1)
        elif full:
            y = int(full.group(1))
        elif near and 23 <= int(near.group(1)) <= int(now[2:4]):
            y = 2000 + int(near.group(1))
    else:
        if re.search(r"(?<!\d)\d{1,2}[-_./ ]\d{1,2}[-_./ ](?:20)?\d\d(?!\d)|(?<!\d)20\d\d[-_./ ]\d{1,2}[-_./ ]\d{1,2}(?!\d)|\d{8}", s):
            return kind, None                                              # a whole date: the day of what, it does not say
        x = re.search(r"(?<!\d)(0?[1-9]|1[0-2])[-_./ ](20\d\d)(?!\d)", s)
        z = re.search(r"(?<!\d)(20\d\d)[-_./ ](0?[1-9]|1[0-2])(?!\d)", s)
        if not x and not z:
            return kind, None
        n, y = (int(x.group(1)), int(x.group(2))) if x else (int(z.group(2)), int(z.group(1)))
    if y is None:                                                          # no year written: the last such month
        y = int(now[:4]) - (1 if n > int(now[5:7]) else 0)
    m = "%04d-%02d" % (y, n)
    return kind, m if "2023-04" <= m <= now else None


# ------------------------------------------------------------------------------------------------------------ the PDF, read on this server
def look(b):
    """(pages, its text, 1 when it is locked with a password), by this server's own pdftotext and pdfinfo."""
    f = tempfile.NamedTemporaryFile(prefix="nkdth_", suffix=".pdf", delete=False)
    try:
        os.chmod(f.name, 0o600)
        f.write(b)
        f.close()
        r = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", f.name, "-"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=25)
        if r.returncode:
            return None, "", 1 if b"assword" in r.stderr else 0
        t = r.stdout.decode("utf-8", "replace")
        return max(1, t.count("\f")), t, 0
    except (OSError, subprocess.SubprocessError):
        return None, "", 0
    finally:
        os.unlink(f.name)


# ------------------------------------------------------------------------------------------------------------ the doors
def put():
    u = LS.user()
    en = P.eng(u) if u else True
    bad = lambda h, e, code=400: (jsonify(ok=False, error=e if en else h), code)                                                  # noqa: E731
    if not P.may_enter(u):
        return bad("ये आपके लिए नहीं है।", "You can see this, not change it.", 403)
    if "X-File-Name" not in request.headers:
        return bad("सेव नहीं हुआ।", "Not saved.", 415)
    if (request.content_length or 0) > BIG:
        return bad("ये फ़ाइल बहुत बड़ी है (20 MB तक)।", "too big (up to 20 MB)", 413)
    b = request.get_data(cache=False)
    if b"%PDF" not in b[:1024] or len(b) > BIG:
        return bad("ये PDF नहीं है।", "not a PDF")
    name = re.sub(r"[\x00-\x1f\x7f/\\]+", " ", unquote(request.headers["X-File-Name"])).strip()[:150] or "statement.pdf"
    sha = hashlib.sha256(b).hexdigest()
    c = J.con()
    try:
        ensure(c)
        if c.execute("SELECT 1 FROM dthpay_in WHERE sha=? AND gone_at IS NULL", (sha,)).fetchone():
            return jsonify(ok=True, had=1)
        pages, text, locked = look(b)
        kind, month = guess(name, J.today()[:7])
        c.execute("BEGIN IMMEDIATE") if not c.in_transaction else None
        if not c.execute("SELECT 1 FROM dthpay_in WHERE sha=? AND gone_at IS NULL", (sha,)).fetchone():
            c.execute("INSERT INTO dthpay_in (name, sha, data, size, pages, text, locked, scheme, month, who, at) VALUES (?,?,?,?,?,?,?,?,?,?,?)", (name, sha, b, len(b), pages, text, locked, kind, month, u, J.stamp()))
        c.commit()
        new = c.execute("SELECT id FROM dthpay_in WHERE sha=? AND gone_at IS NULL AND COALESCE(locked,0)=0", (sha,)).fetchone()
        if new:
            X.start(c, new[0])                                             # S1763: read behind the page
        return jsonify(ok=True)
    finally:
        c.close()


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    en = P.eng(u) if u else True
    bad = lambda h, e, code=400: (jsonify(ok=False, error=e if en else h), code)                                                  # noqa: E731
    if not isinstance(j, dict):
        return bad("सेव नहीं हुआ।", "Not saved.", 415)
    if not P.may_enter(u):
        return bad("ये आपके लिए नहीं है।", "You can see this, not change it.", 403)
    c = J.con()
    try:
        ensure(c)
        i = J.as_int(j.get("id")) or 0
        if not c.execute("SELECT 1 FROM dthpay_in WHERE id=? AND gone_at IS NULL AND stmt IS NULL", (i,)).fetchone():
            return bad("ये फ़ाइल नहीं मिली। पेज फिर से खोलें।", "This file was not found. Please open the page again.")
        if j.get("a") == "gone":
            c.execute("UPDATE dthpay_in SET gone_at=?, gone_by=? WHERE id=?", (J.stamp(), u, i))
        elif j.get("a") == "set":
            k, m = j.get("kind"), str(j.get("month") or "")
            if k not in KINDS or not P.YM.match(m) or not "2023-04" <= m <= J.today()[:7]:
                return bad("Ayushman या TPA, और महीना चुनें।", "Please choose Ayushman or TPA, and the month.")
            c.execute("UPDATE dthpay_in SET scheme=?, month=? WHERE id=?", (k, m, i))
        else:
            return bad("सेव नहीं हुआ।", "Not saved.")
        c.commit()
        if X.LATER and j.get("a") == "set":                                # S1775: its kind and month are known now
            X.LATER()
        return jsonify(ok=True)
    finally:
        c.close()


def get_file(c, u):
    ensure(c)
    r = c.execute("SELECT data FROM dthpay_in WHERE id=? AND gone_at IS NULL", (J.as_int(request.args.get("id")) or 0,)).fetchone()
    if not r:
        return Response("", 404, {"Cache-Control": "no-store"})
    return Response(bytes(r[0]), mimetype="application/pdf", headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff", "Content-Disposition": "inline; filename=statement.pdf"})


# ------------------------------------------------------------------------------------------------------------ on the page
JS = r"""<script>(function(){var g=document.getElementById('pdfin'),s=document.getElementById('pdfsay');if(!s)return;
function tell(t,c){s.textContent=t;s.className=c||'sm'}
if(g)g.addEventListener('change',function(){var fs=[].slice.call(g.files||[]),n=fs.length,i=0,had=0,no=[];g.value='';if(!n)return;g.disabled=true;
function nx(){if(i>=n){g.disabled=false;if(!no.length&&!had){location.reload();return}
s.innerHTML='';s.className=no.length?'bad':'ok';(no.length?[(n-no.length)+' / '+n+' ✓'].concat(no):[HADW.replace('#',had)]).forEach(function(x){var d=document.createElement('div');d.textContent=x;s.appendChild(d)});
var b=document.createElement('button');b.className='b';b.textContent=SHOWW;b.addEventListener('click',function(){location.reload()});s.appendChild(b);return}
var f=fs[i];i++;tell(ADDW+' '+i+' / '+n);
fetch(INB,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/pdf','X-File-Name':encodeURIComponent(String(f.name||'').slice(0,150))},body:f}).then(function(r){return r.json()}).then(function(j){if(!j.ok)no.push(f.name+': '+(j.error||NO));else if(j.had)had++;nx()}).catch(function(){no.push(f.name+': '+NC);nx()})}
nx()});
function send(b,el){el.disabled=true;fetch(INB+'/do',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){if(j.ok){location.reload();return}el.disabled=false;tell(j.error||NO,'bad')}).catch(function(){el.disabled=false;tell(NC,'bad')})}
[].forEach.call(document.querySelectorAll('[data-in]'),function(b){b.addEventListener('click',function(){var i=+b.getAttribute('data-in'),d=b.closest('.inx');
if(b.getAttribute('data-a')==='gone')send({a:'gone',id:i},b);else send({a:'set',id:i,kind:d.querySelector('[name=k]').value,month:d.querySelector('[name=m]').value},b)})})})();</script>"""


def section(c, u, T):
    """The top of the statements page: one button for all the PDFs, and what has come."""
    import json                                                            # noqa: PLC0415
    ensure(c)
    can = P.may_enter(u)
    rows = c.execute("SELECT id, name, size, pages, LENGTH(TRIM(COALESCE(text,''))), locked, scheme, month FROM dthpay_in WHERE gone_at IS NULL AND stmt IS NULL ORDER BY month IS NOT NULL AND scheme IS NOT NULL, month DESC, scheme, id").fetchall()
    X.ensure(c)
    past = c.execute("SELECT id, scheme, month FROM dthpay_in WHERE gone_at IS NULL AND stmt IS NOT NULL ORDER BY month DESC, scheme LIMIT 40").fetchall()
    if not can and not rows and not past:
        return ""
    xs = X.pool(c) if rows else []
    h = "<section id=pdfs><h2>%s</h2>" % T("DTH के statement — सब PDF एक साथ", "DTH's statements: add all the PDFs together")
    if can:
        h += ("<div class=sm>%s</div><label class='b g big' style='flex-direction:row'>%s<input id=pdfin type=file accept='application/pdf,.pdf' multiple hidden></label>") % (
            T("किस्म और महीना फ़ाइल के नाम से अपने आप आ जाता है। जो मिल जाए वो system पक्का करता है, बाकी पूछता है।", "The kind and the month come from each file's name. The system confirms what agrees, and asks only the rest."), T("सब PDF चुनें", "Choose all the PDFs"))
    h += "<div id=pdfsay role=status class=sm></div>"
    ms, y = [], J.today()[:7]
    while y >= "2023-04":
        ms.append(y)
        y = "%04d-%02d" % ((int(y[:4]), int(y[5:]) - 1) if y[5:] != "01" else (int(y[:4]) - 1, 12))
    ask = sum(1 for r in rows if not (r[6] and r[7]))
    if rows:
        h += "<div><b>%s</b>%s</div>" % (T("%d फ़ाइल आ गई", "%d file%s received") % (len(rows) if not P.eng(u) else (len(rows), "" if len(rows) == 1 else "s")),
                                         " · <span class=bad>%s</span>" % (T("%d का नाम साफ़ नहीं, नीचे बताएँ", "%d to ask about: the name does not say it") % ask) if ask else "")
    for i, nm, size, pages, n, locked, k, m in rows:
        now = "" if locked else X.one_line(c, X.load(c, i), T, xs)
        say = "<b>%s</b> · %s · %s" % (KINDS[k], P.mn(m), T("पैसा %s में", "paid in %s") % P.mn(after(m))) if k and m else "<span class=bad>%s</span>" % T("किस्म या महीना बताएँ", "Which kind, and which month?")
        bits = [esc(nm)] + ([T("%d पेज", "%d page%s") % (pages if not P.eng(u) else (pages, "" if pages == 1 else "s"))] if pages else [])
        more = "<div class=bad>%s</div>" % T("इस PDF पर password लगा है। बिना password की फ़ाइल जोड़ें।", "This PDF is locked with a password. Please add one without it.") if locked else ""
        form = "" if not can else ("<div class=f><label>%s<select name=k><option value=''>%s</option>%s</select></label><label>%s<select name=m><option value=''>%s</option>%s</select></label><button class='b g' data-in=%d data-a=set>%s</button><button class='b r' data-in=%d data-a=gone>%s</button></div>" % (
            T("किसका", "Kind"), T("चुनें", "Choose"), "".join("<option value=%s%s>%s</option>" % (a, " selected" if a == k else "", w) for a, w in KINDS.items()),
            T("किस महीने का काम", "Month of the work"), T("चुनें", "Choose"), "".join("<option value=%s%s>%s</option>" % (x, " selected" if x == m else "", P.mn(x)) for x in ms), i, T("सेव करें", "Save"), i, T("फ़ाइल हटाएँ", "Take the file off")))
        if form and k and m:
            form = "<details><summary class=sm style='cursor:pointer;min-height:36px'>%s</summary>%s</details>" % (T("बदलें या हटाएँ", "Change it or take it off"), form)
        h += "<div class='kd inx' style='grid-template-columns:minmax(0,1fr)'><div class=t style='align-items:center'><span style='font-weight:400'>%s</span><a class=b href='%s/in/file?id=%d' target=_blank rel=noopener>%s</a></div><div class=sm style='overflow-wrap:anywhere'>%s</div>%s%s%s</div>" % (say, P.BASE, i, T("खोलें", "Open"), " · ".join(bits), more, now, form)
    if rows:
        h += "<div class=sm>%s</div>" % T("ये फ़ाइलें यहीं clinic के server पर हैं।", "The files are kept on the clinic's own server.")
    if past:
        h += "<details><summary style='cursor:pointer;min-height:36px'>%s</summary><div class=f>%s</div></details>" % (T("पक्के हो चुके: %d", "Confirmed: %d") % len(past), "".join("<a class=b href='%s/in/see?id=%d'>%s · %s</a>" % (P.BASE, i, KINDS.get(k, "—"), P.mn(m)) for i, k, m in past))
    w = "<script>var INB=%s,ADDW=%s,HADW=%s,SHOWW=%s;</script>" % tuple(json.dumps(x) for x in (P.BASE + "/in", T("जुड़ रही है", "Adding"), T("हो गया। # पहले से यहाँ थी।", "Done. # of them were here already."), T("दिखाएँ", "Show")))
    return h + "</section>" + w + JS + X.JS


def top(c, u, T):
    """Never the reason the page does not open."""
    try:
        return section(c, u, T)
    except Exception as ex:                                                # noqa: BLE001
        print("lab_dthpdf: the PDFs' part is left out: %s" % type(ex).__name__, file=sys.stderr)
        return "<section class=bad>%s</section>" % T("PDF वाला हिस्सा अभी नहीं खुल रहा। नीचे हाथ से लिख सकते हैं।", "The PDFs' part cannot be shown now. A statement can still be typed below.")


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_dthpay."""
    P.TOP = top
    X.attach(bp)
    import lab_dthsum as S                                                 # noqa: PLC0415 -- S1773: where every unpaid case stands, above the PDFs
    S.attach(bp)
    bp.add_url_rule(P.BASE + "/in", "s1762_put", put, methods=["POST"])
    bp.add_url_rule(P.BASE + "/in/do", "s1762_do", do, methods=["POST"])
    bp.add_url_rule(P.BASE + "/in/file", "s1762_file", P.frame(get_file))
    return bp
