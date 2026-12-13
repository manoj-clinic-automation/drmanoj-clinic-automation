#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1269.py -- builds kit S1269_CONSOLE_K2A's TO files FROM THE LIVE BYTES (F-472).
    python3 make_s1269.py <live owner_console.py> <live owner_console.html> <out dir>"""
import hashlib
import os
import sys

FROM = {"owner_console.py": "dbcd4e96", "owner_console.html": "8f4aeaac"}

PY_BLOCK = r'''# ---- S1269 (kit S1269_CONSOLE_K2A . the parent S688 . 13-Dec-2026 . K2 part a, on his FINAL mock-up Gf3dwM8bLqctqmjaw7ZrU5) ------------
#  (1) NEEDS YOU, NEW AND OLDER (the mock-up: 'New' and 'Old backlog'; his 16:11 'why keep old backlog?'): his own lines waiting more
#      than 7 days go under one grey head 'Older -- N', each still with its own Open; the chip, the word and the home tile count
#      only the new ones. A line that is not from his list (a booking, the X-ray photos, Sukhveer's jobs) is new.
#  (2) The reception PC's X-ray folder line opens the X-ray photos page (it had no link).
#  The fresh reading every 4 minutes is the installer's cron line (# S1269_CONSOLE_FRESH): the home tile and the page then read the
#  same reading, never more than a few minutes old (F-2138). Fail-soft: a fault leaves the section as it was.
S1269_DAYS = 7
_sec_needs_before_s1269 = sec_needs


def s1269_split(r, cx):
    mine = [i for i in ((cx.get("aaj") or {}).get("items") or []) if i.get("person") == "manoj" and i.get("kind") == "sql"
            and int(i.get("n") or 0) > 0 and not i.get("err") and i.get("en")]

    def age(ln):
        t = str(ln.get("text") or "").strip()
        for i in mine:
            if t in (i["en"], tidy(i["en"])):                             # the whole line, never a part of one
                return i.get("days")
        return None
    new, old = [], []
    for ln in list(r.get("lines") or []):
        d = age(ln) if ln.get("dot") in ("b", "w") else None
        (old if (d is not None and d > S1269_DAYS) else new).append(ln)
    if not old:
        return r
    real = [l for l in new if l.get("dot") in ("b", "w")]
    late = [l for l in real if l.get("dot") == "b"]
    if not real:
        new = [l for l in new if not (l.get("dot") == "g" and l.get("text") == "Nothing is waiting for you.")]
        new.insert(0, L("g", "Nothing new is waiting for you."))
    new.append(L("n", "", b="Older — %d" % len(old), who="waiting more than %d days; each still opens its page" % S1269_DAYS))
    new.extend(dict(l, dot="n", sub=True) for l in old)
    tl = cx.get("tile")
    if isinstance(tl, dict):
        tl["needs_n"], tl["needs_late"], tl["needs_old"] = len(real), len(late), len(old)
    return dict(r, lines=new, chip=str(len(real)), cls=("b" if late else ("w" if real else "g")),
                word=("%d new" % len(real)) + (" · %d late" % len(late) if late else "") + " · %d older" % len(old), open=True)


def sec_needs(con, cx):                                  # noqa: F811 -- S1269
    r = _sec_needs_before_s1269(con, cx)
    try:
        return s1269_split(r, cx)
    except Exception as e:                               # noqa: BLE001
        print("S1269 needs split: %r" % (e,), file=sys.stderr)
        return r


_sec_papers_before_s1269 = sec_papers


def sec_papers(con, cx):                                 # noqa: F811 -- S1269
    r = _sec_papers_before_s1269(con, cx)
    try:
        r = dict(r, lines=[dict(l, href="/finance/records/xray-check", link="X-ray photos")
                           if "pictures on the reception PC" in str(l.get("text") or "") and not l.get("href") else l
                           for l in (r.get("lines") or [])])
    except Exception as e:                               # noqa: BLE001
        print("S1269 papers link: %r" % (e,), file=sys.stderr)
    return r


ORDER = tuple((k, sec_needs if k == "needs" else (sec_papers if k == "papers" else f)) for k, f in ORDER)
# ---- S1269 end ---------------------------------------------------------------------------------------------------------------------------
'''
PY_ANCHOR = 'if __name__ == "__main__":\n    if "--build" in sys.argv:\n'
HTML_SUBS = [
    ("    if(l.href){var a=el('a',null,/list$/.test(l.link||'')?'List':'Open');",
     "    if(l.href){var a=el('a',null,s1269name(l.link));"),
    ("  function line(l){\n",
     "  function s1269name(k){   // S1264+S1269: every button names its page ('Open Morning match'), never 'Open open'\n"
     "    k=String(k||'').trim();\n"
     "    if(/list$/.test(k))return 'List';\n"
     "    if(!k||/^open$/i.test(k)||/^[a-z]/.test(k)||k.length>26)return 'Open';   // a verb ('close it', 'approve') is no page name\n"
     "    return 'Open '+k;\n"
     "  }\n"
     "  function line(l){\n"),
]


def md5(b):
    return hashlib.md5(b).hexdigest()


def main(a):
    lpy, lhtml, out = a[:3]
    os.makedirs(out, exist_ok=True)
    py, html = open(lpy, "rb").read(), open(lhtml, "rb").read()
    for name, b in (("owner_console.py", py), ("owner_console.html", html)):
        if md5(b)[:8] != FROM[name]:
            raise SystemExit("REFUSED: live %s is %s, not %s" % (name, md5(b)[:8], FROM[name]))
    t = py.decode("utf-8")
    if t.count(PY_ANCHOR) != 1 or "S1269" in t:
        raise SystemExit("REFUSED: owner_console.py anchor count %d, or S1269 already in it" % t.count(PY_ANCHOR))
    t = t.replace(PY_ANCHOR, PY_BLOCK + PY_ANCHOR)
    h = html.decode("utf-8")
    for old, new in HTML_SUBS:
        if h.count(old) != 1:
            raise SystemExit("REFUSED: owner_console.html piece found %d times: %r" % (h.count(old), old[:60]))
        h = h.replace(old, new)
    open(os.path.join(out, "owner_console.py"), "wb").write(t.encode("utf-8"))
    open(os.path.join(out, "owner_console.html"), "wb").write(h.encode("utf-8"))
    for f in ("owner_console.py", "owner_console.html"):
        print("%s %s" % (md5(open(os.path.join(out, f), "rb").read()), f))


if __name__ == "__main__":
    main(sys.argv[1:])
