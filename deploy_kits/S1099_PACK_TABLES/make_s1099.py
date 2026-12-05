"""make_s1099 -- kit S1099_PACK_TABLES (the parent, S606, 06-Dec-2026). Remakes the two TO files from the LIVE bytes (S1098's TO):
packs.py gains ONE appended block; packs.html four exact, counted edits. No patient data.

THE OWNER, 00:18 IST 06-Dec: "Bank and card statements to be sent by default, and the page doesn't look like your mockup."
(1) The bank statements (3.x), the card statements (4.1-4.3) and the cards' sheet (4.4) are ticked to go by default every month; an
    untick is kept for that month ('nosend:<key>'); every other item stays unticked until he ticks it (S1098). Send refuses only when
    nothing at all would go.
(2) The accountant pack is laid out as the mock-up's table (https://claude.ai/artifact/T2EM9D7nAFHDqco2sbyJeR, part 1): # . Item .
    Status . What is left . Send; lines that need something first, red (missing) / amber (waiting); the 12 bank statements one line
    and the card papers one line, each with 'Show the N' and a 'send all' box; counts at the top; the section open.
Usage: make_s1099.py <live packs.py> <live packs.html> <outdir>"""
import hashlib
import os
import sys

FROM = {"packs.py": "c011ce0a9429958d55b3810249305cbc", "packs.html": "3347f9ed06354851c0a4d1a8761be170"}

BLOCK = '''

# ---------------------------------------------------------------------------------------------------- S1099 (the parent, S606)
# THE OWNER, 00:18 IST 06-Dec-2026: "Bank and card statements to be sent by default." The bank statements (stmt:*), the card
# statements (card:*) and the cards' sheet ('cards') go unless he unticks them for the month ('nosend:<key>'); every other item goes
# only when ticked ('send:<key>', S1098); a scanned-bill bundle keeps S875's own tick ('send8:<lane>'). Send refuses only when
# nothing at all would go.
def _s1099_default(k):
    return k.startswith(("stmt:", "card:")) or k == "cards"


def pack_rows(con, month, light=False):              # noqa: F811 -- the page, the mail and the checklist read this name
    rows, att = _s1098_pack_rows(con, month, light)
    try:
        items = {str(x[0]) for x in con.execute(
            "SELECT item FROM pack_tick WHERE month=? AND (item LIKE 'send:%' OR item LIKE 'nosend:%')", (month,))}
    except sqlite3.Error:
        items = set()
    on_names, off_names = set(), set()
    for r in rows:
        if _s1098_skip(r):
            continue
        k = str(r.get("key") or "")
        if k.startswith("bundle:"):
            o = dict(r.get("optin") or {})
            o["key"] = k
            r["optin"] = o
            continue
        names = list(r.get("files") or [])
        if ("nosend:" + k) in items:
            on = False
        elif ("send:" + k) in items:
            on = True
        else:
            on = _s1099_default(k)
        r["optin"] = dict(key=k, lane=None, on=on, can=bool(names), default=_s1099_default(k))
        (on_names if on else off_names).update(names)
    att = [a for a in att if (a[0] in on_names) or (a[0] not in off_names)]
    return rows, att


def send_pack(con, u, month):                        # noqa: F811 -- api_send reads this name
    ensure(con)
    _rows, att = pack_rows(con, month)
    if not att:
        return dict(ok=False, error="nothing_ticked", message="Nothing is ticked to send -- tick the items that should go, then Send."), 409
    return _s1098_send_pack(con, u, month)


def _s1099_set(con, m, k, on, who, now):
    if k.startswith("bundle:"):
        if on:
            con.execute("INSERT OR REPLACE INTO pack_tick (month, item, done_by, done_at) VALUES (?,?,?,?)", (m, "send8:" + k[7:], who, now))
        else:
            con.execute("DELETE FROM pack_tick WHERE month=? AND item=?", (m, "send8:" + k[7:]))
        return
    con.execute("DELETE FROM pack_tick WHERE month=? AND item IN (?,?)", (m, "send:" + k, "nosend:" + k))
    con.execute("INSERT INTO pack_tick (month, item, done_by, done_at) VALUES (?,?,?,?)", (m, ("send:" if on else "nosend:") + k, who, now))


@bp.route("/finance/packs/api/sendpick", methods=["POST"])
def api_sendpick():
    """S1099: his send tick for some items (keys) or all (all: true) -- on = it goes with this month's pack, off = it does not."""
    u, err = _owner()
    if err:
        return err
    b = request.get_json(silent=True) or {}
    m = str(b.get("month") or "")
    if not _good_month(m):
        return jsonify(ok=False, error="bad_month"), 400
    on = b.get("on") is True
    con = _db()
    ensure(con)
    who, now = _who(u), _now()
    if b.get("all"):
        rows, _att = _s1098_pack_rows(con, m, True)
        keys = [str(r.get("key") or "") for r in rows if not _s1098_skip(r) and (r.get("status") == "ready" or not on)]
        if not on:
            con.execute("DELETE FROM pack_tick WHERE month=? AND (item LIKE 'send:%' OR item LIKE 'send8:%')", (m,))
    else:
        keys = b.get("keys")
        if not isinstance(keys, list) or not keys or len(keys) > 60 \\
                or not all(isinstance(k, str) and re.fullmatch(r"[a-z0-9_:.-]{1,80}", k) for k in keys):
            return jsonify(ok=False, error="bad_key"), 400
    for k in keys:
        _s1099_set(con, m, k, on, who, now)
    con.commit()
    return jsonify(ok=True, on=on, n=len(keys))
'''

CSS = ("tr.r-miss>td{background:#fdecea}tr.r-wait>td{background:#fdf6e0}\n"
       ".c99{display:inline-block;padding:1px 9px;border-radius:10px;font-size:13px;font-weight:600}.cm{background:#f6c9c3;color:#7d1d14}"
       ".cw{background:#f5df9e;color:#6b4b00}.cr{background:#d8efd8;color:#1d5c1d}\n"
       "table.sub{margin-top:6px}table.sub td{font-size:13.5px}label.snd{white-space:nowrap;font-weight:600}   /* S1099 */\n"
       "</style></head>")

JS = r'''
/* S1099: the accountant pack as one table (the mock-up's part 1) -- lines that need something first, coloured; the bank statements
   one line and the card papers one line, each opening to its items; bank and card statements ticked to go by default */
function s1099Rows(j){
  var rows=j.rows||[], m=j.month;
  function num(r){var x=/^([\d.]+) · /.exec(r.title||"");return x?x[1]:(r.status==="tick"?"P":"")}
  function nm(r){return (r.title||"").replace(/^[\d.]+ · /,"")}
  function rk(s){return s==="missing"?0:(s==="ready"?2:1)}
  function chip(s){return s==="ready"?'<span class="c99 cr">Ready</span>':(s==="missing"?'<span class="c99 cm">Missing</span>':'<span class="c99 cw">'+(s==="late"?"Late":(s==="partial"?"Part":"Waiting"))+'</span>')}
  function pv(r){var p=r.preview?dlink(r.preview,'open'):'';
    if(r.key==="income")p+=(p?' · ':'')+dlink('/finance/packs/preview/income?month='+m,'the sheet');
    if(r.key==="upi")p+=(p?' · ':'')+dlink('/finance/packs/preview/upi?month='+m,'the sheet')+' · '+dlink('/finance/packs/preview/bankcheck?month='+m,'the clinic bank check (yours only)');
    if(r.key==="digest")p=dlink('/finance/packs/preview/digest?month='+m,'the sheet');
    if(r.key==="neft")p+=(p?' · ':'')+'<a href="/finance/packs/preview/neft_letter?month='+m+'" target="_blank">the letter (PDF)</a>';
    if(r.key.indexOf("bundle:")===0)p='<a href="/finance/packs/preview/bundle_'+r.key.slice(7)+'?month='+m+'" target="_blank">the bundle</a>';
    return p}
  function left(r){if(r.status==="tick")return '<button class="ghost" onclick="tick(\''+esc(r.key)+'\')">Tick — handed over</button> <span class="mut">'+esc(r.why||"")+'</span>';
    var t=r.status==="ready"?'':esc(r.why||""), f=(r.files&&r.files.length)?'<span class="mut">'+r.files.map(esc).join(", ")+'</span>':'', p=pv(r);
    return [t,f,p].filter(function(x){return x}).join('<br>')||'<span class="mut">—</span>'}
  function okey(r){return r.optin?(r.optin.key||("bundle:"+r.optin.lane)):""}
  function box(r){if(!(r.optin&&r.optin.can))return '<span class="mut">—</span>';
    return '<label class="snd"><input type="checkbox" '+(r.optin.on?'checked ':'')+'onchange="sendPick([\''+esc(okey(r))+'\'],this.checked)"> send</label>'}
  var rc=["r-miss","r-wait",""];
  function line(r){return '<tr class="'+rc[rk(r.status)]+'"><td class="mut">'+esc(num(r))+'</td><td>'+esc(nm(r))+'</td><td>'+chip(r.status)+'</td><td>'+left(r)+'</td><td>'+box(r)+'</td></tr>'}
  var items=[], seen={};
  rows.forEach(function(r){var g=/^stmt:/.test(r.key)?"3":((/^card:/.test(r.key)||r.key==="cards")?"4":"");
    if(!g){items.push({r:r});return}
    if(!seen[g]){seen[g]={g:g,rs:[]};items.push(seen[g])} seen[g].rs.push(r)});
  items.forEach(function(it,i){it.i=i; if(it.rs){var w=2; it.rs.forEach(function(r){w=Math.min(w,rk(r.status))}); it.k=w}else it.k=rk(it.r.status)});
  items.sort(function(a,b){return a.k-b.k||a.i-b.i});
  var n=[0,0,0]; rows.forEach(function(r){n[rk(r.status)]++});
  var h='<div style="margin:2px 0 8px"><span class="c99 cr">Ready '+n[2]+'</span> <span class="c99 cw">Waiting '+n[1]+'</span> <span class="c99 cm">Missing '+n[0]+'</span> <span class="mut">· lines that need something come first</span></div>'+
    '<table class="t99"><tr><th>#</th><th>Item</th><th>Status</th><th>What is left</th><th>Send</th></tr>';
  items.forEach(function(it){
    if(it.r){h+=line(it.r);return}
    var rs=it.rs, rd=rs.filter(function(r){return r.status==="ready"}), cn=rs.filter(function(r){return r.optin&&r.optin.can}), on=cn.filter(function(r){return r.optin.on}), nr=rs.filter(function(r){return r.status!=="ready"});
    var title=it.g==="3"?"Bank statements":"Card statements and the cards' sheet";
    var gk=cn.map(function(r){return "\'"+esc(okey(r))+"\'"}).join(",");
    h+='<tr class="'+rc[it.k]+'"><td class="mut">'+it.g+'</td><td>'+title+' <span class="mut">('+rs.length+')</span><details><summary class="mut">Show the '+rs.length+'</summary><table class="sub">'+rs.map(line).join("")+'</table></details></td><td>'+chip(it.k===2?"ready":(it.k===0?"missing":"tick"))+'</td><td>'+rd.length+' of '+rs.length+' ready'+(nr.length?'<br><span class="mut">'+nr.map(function(r){return esc(nm(r))}).join(" · ")+'</span>':'')+'</td><td>'+(cn.length?'<label class="snd"><input type="checkbox" '+(on.length===cn.length?'checked ':'')+'onchange="sendPick(['+gk+'],this.checked)"> send all</label><br><span class="mut">'+on.length+' of '+cn.length+' ticked</span>':'<span class="mut">—</span>')+'</td></tr>'});
  h+='</table><div class="mut" style="margin-top:6px">Ticked to go: '+j.attachments.length+' attachment(s), '+(j.attachments.reduce(function(a,x){return a+x.bytes},0)/1048576).toFixed(1)+' MB · bank and card statements are ticked by default · <a href="#" onclick="sendPickAll(true);return false">tick every ready item</a> · <a href="#" onclick="sendPickAll(false);return false">clear all ticks</a> · a pack over '+esc(j.limit_mb)+' MB goes as part 1 / part 2.</div>';
  return h}
function sendPick(keys,on){post("/finance/packs/api/sendpick",{month:$("m").value,keys:keys,on:!!on}).then(function(j){if(!j.ok){flash(j.message||j.error||"not saved");load();return} flash(on?"Ticked -- it goes with the pack.":"Unticked -- it will not go."); load()})}
function sendPickAll(on){post("/finance/packs/api/sendpick",{month:$("m").value,all:true,on:!!on}).then(function(j){if(!j.ok){flash(j.message||j.error||"not saved");return} flash(on?("Ticked "+j.n+" ready item(s)."):"All ticks cleared -- nothing will go until you tick."); load()})}
function tick(k){'''

ROWS_START = "    $(\"rows\").innerHTML='<table><tr><th>Item</th><th>Status</th><th>Why / detail</th><th>Preview</th></tr>'"
ROWS_END = " MB goes as part 1 / part 2.</div>';"


def sub(src, old, new, n=1, what=""):
    c = src.count(old)
    if c != n:
        sys.stderr.write("ANCHOR %s: found %d, expected %d\n" % (what or old[:60], c, n))
        sys.exit(1)
    return src.replace(old, new)


def make_py(s):
    if "S1099" in s or "S1098 (the parent, S606)" not in s:
        sys.stderr.write("ANCHOR: the S1098 block must be the tail and S1099 absent\n")
        sys.exit(1)
    for need in ("\n_s1098_pack_rows = pack_rows\n", "\n_s1098_send_pack = send_pack\n", "\ndef _s1098_skip(r):", "\ndef _owner():",
                 "\ndef _good_month(", "\ndef _who(", "\ndef _now("):
        if s.count(need) != 1:
            sys.stderr.write("ANCHOR %s: found %d\n" % (need.strip(), s.count(need)))
            sys.exit(1)
    return s.rstrip("\n") + "\n" + BLOCK


def make_html(s):
    if "S1099" in s:
        sys.stderr.write("ANCHOR: S1099 already in the page\n")
        sys.exit(1)
    s = sub(s, "</style></head>", CSS, what="style end")
    s = sub(s, '<details class="sec" id="d_pack">', '<details class="sec" id="d_pack" open>', what="pack section")
    if s.count(ROWS_START) != 1 or s.count(ROWS_END) != 1:
        sys.stderr.write("ANCHOR the rows table: start %d, end %d\n" % (s.count(ROWS_START), s.count(ROWS_END)))
        sys.exit(1)
    i = s.index(ROWS_START)
    j = s.index(ROWS_END, i) + len(ROWS_END)
    if s[i:j].count("\n") != 10:
        sys.stderr.write("ANCHOR the rows table spans %d lines, not 11\n" % (s[i:j].count("\n") + 1))
        sys.exit(1)
    s = s[:i] + "    $(\"rows\").innerHTML=s1099Rows(j);   /* S1099: the mock-up's table (was S875/S1098's one row per item) */" + s[j:]
    s = sub(s, "\nfunction tick(k){", JS, what="functions")
    return s


def main():
    py_in, html_in, outd = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(outd, exist_ok=True)
    for path, name, fn in ((py_in, "packs.py", make_py), (html_in, "packs.html", make_html)):
        raw = open(path, "rb").read()
        h = hashlib.md5(raw).hexdigest()
        if h != FROM[name]:
            sys.stderr.write("FROM %s is %s, not %s\n" % (name, h[:8], FROM[name][:8]))
            sys.exit(1)
        out = fn(raw.decode("utf-8")).encode("utf-8")
        with open(os.path.join(outd, name), "wb") as fh:
            fh.write(out)
        print("MADE %s %s" % (name, hashlib.md5(out).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
