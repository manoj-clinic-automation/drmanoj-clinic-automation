"""make_s1097 -- kit S1097_UNPLACED_NOT_NEEDED (the parent, S606, 05-Dec-2026). Remakes the two TO files from the LIVE bytes:
packs.py gains ONE appended block; packs.html gains one button and one function by exact, counted replacements. No patient data.

THE OWNER, 21:12 IST 05-Dec: "In my packs page it lists others for me to confirm with a drop down, there is no way to remove one
that's not needed there." Each unplaced statement file (the 'Unplaced files -- which account? (one tap)' table) now has, beside
'this one', a 'Not needed' button: two taps, no dialog. It sets the file aside exactly as S503 sets aside a locked file (never tried,
never counted, never offered again) and lists it with the set-aside files under Statement passwords, where one tap puts it back.
A file already on the shelf can never be set aside this way.
Usage: make_s1097.py <live packs.py> <live packs.html> <outdir>"""
import hashlib
import os
import sys

FROM = {"packs.py": "f14045f6b6a80a856f80333bf39e3f76", "packs.html": "4076c90b7874006c5325681ff921a0af"}

BLOCK = '''

# ---------------------------------------------------------------------------------------------------- S1097 (the parent, S606)
# THE OWNER, 21:12 IST 05-Dec-2026: the unplaced files are offered with a drop-down and nothing removes one that is not needed.
# 'Not needed' on an unplaced file = S503's set-aside (never tried, never counted, never offered), for an open file too; listed with
# the set-aside files; one tap puts it back (read_status back to empty: the next run identifies it again, as before the tap).
_s1097_set_aside = set_aside


def set_aside(con, fid, back, who, why=""):          # noqa: F811 -- api_set_aside reads this name; S503's road kept for a closed locked file
    ensure(con)
    r = con.execute("SELECT id, slot_id, locked, unlocked_path, read_status FROM stmt_file WHERE id=?", (fid,)).fetchone()
    if not r:
        return dict(ok=False, error="no_such"), 404
    if r[2] and not r[3]:
        return _s1097_set_aside(con, fid, back, who, why)
    if back:
        con.execute("UPDATE stmt_file SET read_status=NULL, note=NULL WHERE id=? AND read_status=?", (fid, SET_ASIDE))
        con.commit()
        return dict(ok=True, file=fid, set_aside=False), 200
    if r[1] is not None:
        return dict(ok=False, error="placed", message="This file is already on the shelf -- it is not set aside."), 400
    con.execute("UPDATE stmt_file SET read_status=?, note=? WHERE id=? AND slot_id IS NULL",
                (SET_ASIDE, "not needed -- set aside by %s %s%s" % (who, _now()[:16], (" -- " + why[:120]) if why else ""), fid))
    con.commit()
    return dict(ok=True, file=fid, set_aside=True), 200


_s1097_locked_list = _locked_list


def _locked_list(con):                               # noqa: F811 -- the passwords card reads this name; S1097 adds the set-aside open files
    files, aside = _s1097_locked_list(con)
    try:
        seen = {a["id"] for a in aside}
        for r in con.execute("SELECT id, name, folder, subfolder, fetched_at, note FROM stmt_file WHERE read_status=? AND NOT "
                             "(COALESCE(locked,0)=1 AND (unlocked_path IS NULL OR unlocked_path='')) ORDER BY id", (SET_ASIDE,)):
            if r[0] in seen:
                continue
            aside.append(dict(id=r[0], name=re.sub(r"\\d{6,}", lambda m: "x" + m.group(0)[-4:], r[1] or ""), what=_copy_kind(r[1], r[2]),
                              card=r[3] if r[2] == "cards" else "", arrived=(r[4] or "")[:10], why=r[5] or "not needed"))
    except sqlite3.Error:
        pass
    return files, aside
'''


def sub(src, old, new, n=1, what=""):
    c = src.count(old)
    if c != n:
        sys.stderr.write("ANCHOR %s: found %d, expected %d\n" % (what or old[:60], c, n))
        sys.exit(1)
    return src.replace(old, new)


def make_py(s):
    sub(s, "_s1062_s866_card_why = _s866_card_why\n", "_s1062_s866_card_why = _s866_card_why\n", what="the S1062 block is the tail")
    if "S1097" in s:
        sys.stderr.write("ANCHOR: S1097 already in the file\n")
        sys.exit(1)
    for need in ("\ndef set_aside(con, fid, back, who, why=\"\"):", "\ndef _locked_list(con):", "\ndef _copy_kind(", "\nimport re", "\nimport sqlite3"):
        if s.count(need) < 1:
            sys.stderr.write("ANCHOR %s: not found\n" % need.strip())
            sys.exit(1)
    return s.rstrip("\n") + "\n" + BLOCK


def make_html(s):
    s = sub(s, '''<button onclick="assign('+x.id+')">this one</button></td></tr>\'''',
            '''<button onclick="assign('+x.id+')">this one</button> <button class="ghost" onclick="notNeeded('+x.id+',this)">Not needed</button></td></tr>\'''',
            what="unplaced row")
    s = sub(s, "function assign(fid){",
            "/* S1097: an unplaced file the owner does not need -- two taps (no dialog), set aside as S503's; put back from the set-aside list */\n"
            "function notNeeded(fid,b){if(b.dataset.armed!==\"1\"){b.dataset.armed=\"1\";b.textContent=\"Tap again: not needed\";"
            "setTimeout(function(){if(b.dataset.armed===\"1\"){b.dataset.armed=\"\";b.textContent=\"Not needed\"}},6000);return}\n"
            "  b.dataset.armed=\"\";b.disabled=true;post(\"/finance/packs/api/set-aside\",{file:fid,back:false,why:\"not needed (unplaced)\"}).then(function(j){"
            "if(!j.ok){b.disabled=false;b.textContent=\"Not needed\";flash(j.message||j.error||\"not saved\");return} "
            "flash(\"Set aside as not needed. It is listed under Statement passwords, Set aside: one tap puts it back.\"); load()})}\n"
            "function assign(fid){", what="assign fn")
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
