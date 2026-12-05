"""make_s1098 -- kit S1098_PACK_SEND_CHOICE (the parent, S606, 05-Dec-2026). Remakes the two TO files from the LIVE bytes (S1097's TO):
packs.py gains ONE appended block; packs.html three exact, counted replacements and two functions. No patient data.

THE OWNER, 22:54 IST 05-Dec: "in my accountant pack i want to make sending the various sheets and scanned bundles optional, default
being unticked, and I shd be able to select whatever i want to."
Every item of the accountant pack (the sheets, each statement, the card papers, the digest, the NEFT papers -- and the scanned-bill
bundles, whose S875 tick is kept) carries a 'send' tick, OFF by default every month. The mail carries and names only the ticked items;
'tick every ready item' and 'clear all ticks' do it in one tap; Send with nothing ticked says so and sends nothing. The physical
hand-over lines are unchanged.
Usage: make_s1098.py <live packs.py> <live packs.html> <outdir>"""
import hashlib
import os
import sys

FROM = {"packs.py": "223c85b17e1ce56d82ba8894e2af666b", "packs.html": "2d54a6df21ab59e175c65e5769ac597a"}

BLOCK = '''

# ---------------------------------------------------------------------------------------------------- S1098 (the parent, S606)
# THE OWNER, 22:54 IST 05-Dec-2026: every item of the accountant pack goes only when he ticks it -- none by default; he picks what
# goes. A sheet / statement / paper item's tick is pack_tick 'send:<key>' for the month; a scanned-bill bundle keeps S875's own tick
# ('send8:<lane>'). The mail (send_pack) already names only the items carrying a tick that is on (S875's rule, now for all items).
_s1098_pack_rows = pack_rows


def _s1098_skip(r):
    return r.get("status") == "tick" or bool(r.get("tick"))


def pack_rows(con, month, light=False):              # noqa: F811 -- the page, the mail and the checklist read this name
    rows, att = _s1098_pack_rows(con, month, light)
    try:
        ticks = {str(x[0])[5:] for x in con.execute("SELECT item FROM pack_tick WHERE month=? AND item LIKE 'send:%'", (month,))}
    except sqlite3.Error:
        ticks = set()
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
        on = k in ticks
        r["optin"] = dict(key=k, lane=None, on=on, can=bool(names))
        (on_names if on else off_names).update(names)
    att = [a for a in att if (a[0] in on_names) or (a[0] not in off_names)]
    return rows, att


_s1098_send_pack = send_pack


def send_pack(con, u, month):                        # noqa: F811 -- api_send reads this name
    ensure(con)
    try:
        n = con.execute("SELECT COUNT(*) FROM pack_tick WHERE month=? AND (item LIKE 'send:%' OR item LIKE 'send8:%')", (month,)).fetchone()[0]
    except sqlite3.Error:
        n = 0
    if not n:
        return dict(ok=False, error="nothing_ticked", message="Nothing is ticked to send -- tick the items that should go, then Send."), 409
    return _s1098_send_pack(con, u, month)


@bp.route("/finance/packs/api/sendopt", methods=["POST"])
def api_sendopt():
    """S1098: his tick for one item (key) or for all (all: true) -- on = it goes with this month's pack; off = it does not (the default)."""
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
        if not on:
            con.execute("DELETE FROM pack_tick WHERE month=? AND (item LIKE 'send:%' OR item LIKE 'send8:%')", (m,))
            con.commit()
            return jsonify(ok=True, on=False, n=0)
        rows, _att = _s1098_pack_rows(con, m, True)
        keys = [str(r.get("key") or "") for r in rows if not _s1098_skip(r) and r.get("status") == "ready"]
    else:
        k = str(b.get("key") or "")
        if not re.fullmatch(r"[a-z0-9_:.-]{1,80}", k):
            return jsonify(ok=False, error="bad_key"), 400
        keys = [k]
    for k in keys:
        item = ("send8:" + k[7:]) if k.startswith("bundle:") else ("send:" + k)
        if on:
            con.execute("INSERT OR REPLACE INTO pack_tick (month, item, done_by, done_at) VALUES (?,?,?,?)", (m, item, who, now))
        else:
            con.execute("DELETE FROM pack_tick WHERE month=? AND item=?", (m, item))
    con.commit()
    return jsonify(ok=True, on=on, n=len(keys))
'''

OLD_ROW_START = "      if(r.optin&&r.optin.can){pv+=' · <button class=\"ghost\" onclick=\"send8("
NEW_ROW = ("      if(r.optin&&r.optin.can){pv+=' · <label style=\"white-space:nowrap;font-weight:600\"><input type=\"checkbox\" '"
           "+(r.optin.on?'checked ':'')+'onchange=\"sendOpt(\\''+esc(r.optin.key||(\"bundle:\"+r.optin.lane))+'\\',this.checked)\"> send</label>'; "
           "if(!r.optin.on&&r.status===\"ready\")st='<span class=\"ok\">ready</span> <span class=\"mut\">· not ticked</span>'}"
           "   /* S875 . S1098: every item goes only when ticked -- none by default */")


def sub(src, old, new, n=1, what=""):
    c = src.count(old)
    if c != n:
        sys.stderr.write("ANCHOR %s: found %d, expected %d\n" % (what or old[:60], c, n))
        sys.exit(1)
    return src.replace(old, new)


def make_py(s):
    if "S1098" in s or "S1097 (the parent, S606)" not in s:
        sys.stderr.write("ANCHOR: the S1097 block must be the tail and S1098 absent\n")
        sys.exit(1)
    for need in ("\ndef pack_rows(con, month, light=False):", "\ndef send_pack(con, u, month):", "\ndef _owner():", "\ndef _good_month(",
                 "\ndef _who(", "\ndef _now(", "from flask import Blueprint, jsonify"):
        if s.count(need) < 1:
            sys.stderr.write("ANCHOR %s: not found\n" % need.strip())
            sys.exit(1)
    return s.rstrip("\n") + "\n" + BLOCK


def make_html(s):
    if s.count(OLD_ROW_START) != 1:
        sys.stderr.write("ANCHOR the S875 row line: found %d\n" % s.count(OLD_ROW_START))
        sys.exit(1)
    i = s.index(OLD_ROW_START)
    j = s.index("/* S875 */", i) + len("/* S875 */")
    if "\n" in s[i:j]:
        sys.stderr.write("ANCHOR the S875 row line spans lines\n")
        sys.exit(1)
    s = s[:i] + NEW_ROW + s[j:]
    s = sub(s, "'<div class=\"mut\" style=\"margin-top:6px\">'+j.attachments.length+' attachment(s), '",
            "'<div class=\"mut\" style=\"margin-top:6px\">Ticked to go: '+j.attachments.length+' attachment(s), '", what="attachments line")
    s = sub(s, "' MB · a pack over '+esc(j.limit_mb)",
            "' MB · <a href=\"#\" onclick=\"sendAll(true);return false\">tick every ready item</a> · <a href=\"#\" onclick=\"sendAll(false);"
            "return false\">clear all ticks</a> · a pack over '+esc(j.limit_mb)", what="tick all links")
    s = sub(s, "\nfunction tick(k){",
            "\n/* S1098: each item goes only when ticked (none by default); one tap ticks every ready item or clears all */\n"
            "function sendOpt(k,on){post(\"/finance/packs/api/sendopt\",{month:$(\"m\").value,key:k,on:!!on}).then(function(j){if(!j.ok){flash(j.message||j.error||\"not saved\");load();return} "
            "flash(on?\"Ticked -- it goes with the pack.\":\"Unticked -- it will not go.\"); load()})}\n"
            "function sendAll(on){post(\"/finance/packs/api/sendopt\",{month:$(\"m\").value,all:true,on:!!on}).then(function(j){if(!j.ok){flash(j.message||j.error||\"not saved\");return} "
            "flash(on?(\"Ticked \"+j.n+\" ready item(s).\"):\"All ticks cleared -- nothing will go until you tick.\"); load()})}\n"
            "function tick(k){", what="functions")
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
