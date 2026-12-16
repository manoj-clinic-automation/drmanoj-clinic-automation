import sys,hashlib
p=sys.argv[1]; s=open(p,encoding="utf-8").read()
assert hashlib.md5(s.encode()).hexdigest()=="7315e5b4d2d9a41113b8482fc4d68206"
def one(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a[:70]); s=s.replace(a,b)
one("""       (SELECT 1 FROM recordings rr WHERE rr.join_key=c.join_key AND c.join_key<>'' AND COALESCE(rr.recording_link,'')<>'' LIMIT 1) AS has_rec
""","""       (c.join_key IN (SELECT rr.join_key FROM recordings rr WHERE rr.join_key<>'' AND COALESCE(rr.recording_link,'')<>'')) AS has_rec
""")
one("""# ---------------------------------------------------------------------------------------------- the reading
_CALLS_SQL = \"""","""# ---------------------------------------------------------------------------------------------- the reading
# S1400 (F-2228): `recordings` has no index on join_key, and it was searched whole once for every call of 60 days -- about half
# of the 0.9 s each open of the page took. The keys that hold a recording are now read once per question (has_rec: 1 / 0 / NULL,
# read as yes / no by call_item alone).
_CALLS_SQL = \"""")
one("""        for row in conn.execute(sql, (min(lo, lo_c).isoformat(), today.isoformat())):
            it = call_item(row, pats, now)
            if it["phone"] in phones:
                by.setdefault(it["phone"], []).append(it)
""","""        for row in conn.execute(sql, (min(lo, lo_c).isoformat(), today.isoformat())):
            if phone_of(row) not in phones:                      # S1400: another caller's call is not built only to be dropped
                continue
            it = call_item(row, pats, now)
            by.setdefault(it["phone"], []).append(it)
""")
one("""    for r in rows:
        it = wa_item(r)
        if 10 <= len(it["phone"]) <= 15 and (phones is None or it["phone"] in phones):   # S871: a number abroad too
            if it["kind"] == "wa_in":
                it["wa_np"] = it["phone"] in dz["np"]
                it["wa_dones"] = dz["done_t"].get(it["phone"], ())
            out.append(it)
""","""    for r in rows:
        key = _s871_key(r["phone"])
        if 10 <= len(key) <= 15 and (phones is None or key in phones):   # S871: a number abroad too. S1400: asked before the item is built
            it = wa_item(r)
            if it["kind"] == "wa_in":
                it["wa_np"] = it["phone"] in dz["np"]
                it["wa_dones"] = dz["done_t"].get(it["phone"], ())
            out.append(it)
""")
one("from flask import request, redirect, make_response, render_template_string, jsonify, abort","from flask import request, redirect, make_response, render_template, render_template_string, jsonify, abort, current_app")
one("""def render(conn, args, now=None):
""","""_S1400_TPL = {}            # the page's template, compiled once per app: render_template_string compiled it again at every open


def _s1400_page():
    env = current_app.jinja_env
    if _S1400_TPL.get("env") is not env or _S1400_TPL.get("src") is not PAGE:
        _S1400_TPL.update(tpl=env.from_string(PAGE), src=PAGE, env=env)
    return _S1400_TPL["tpl"]


def render(conn, args, now=None):
""")
one("    return render_template_string(PAGE, d=d, m=m, I=ICONS, words=item_words, vocab=REVIEW_VOCAB, rw=REVIEW_WORDS,","    return render_template(_s1400_page(), d=d, m=m, I=ICONS, words=item_words, vocab=REVIEW_VOCAB, rw=REVIEW_WORDS,")
open(p,"w",encoding="utf-8",newline="").write(s)
