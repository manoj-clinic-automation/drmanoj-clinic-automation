#!/usr/bin/env python3
"""make_s1347.py -- builds the new portal_bar.py and reader_watch.py from the LIVE ones (md5-pinned) by exact, counted edits.
  portal_bar.py 5a79b4d3 (S1324):
    P1  WHO becomes the default list of nine logins + the setting portal_bar.who (names, comma or space between) read per page
    P2  the hook asks who_list() instead of WHO
  reader_watch.py 5ba95fce (S833):
    R1  the page: /scanapp/admin#claude-reads (the 'Claude reading' section the notice is about) + SITE for the ntfy link
    R2  the push carries data.url = that page (as well as url)
    R3  the ntfy copy carries Click = the full address of that page
Refuses if the live bytes are not the pinned ones or any anchor is not found exactly once.
    python3 -B make_s1347.py <from folder> <out folder>"""
import hashlib, os, sys
EDITS = {
 "portal_bar.py": ("5a79b4d3", [
  ("P1", 'WHO = ("bhawna",)                       # the logins that get the bar: Dr Bhawna (her home is the portal\'s \'mine\' page)\n',
         '# S1347 (Scan App S700, 15-Dec-2026): the parent\'s S706 ask (his word 14-Dec 21:53 + 15-Dec 05:13) -- the new staff homes: the bar\'s\n'
         '# logins are the scan app\'s setting portal_bar.who (names, comma or space between; set at the install); absent -> WHO below.\n'
         'S1347 = True\n'
         'WHO = ("bhawna", "shivani", "alisha", "shavez", "sukhveer", "ranjit", "sandeep", "surendra", "vikky")   # the default (S1347)\n'
         'WHO_KEY = "portal_bar.who"\n'),
  ("P2", '        if _who() not in WHO:\n            return resp\n',
         '        if _who() not in who_list():\n            return resp\n'),
  ("P3", 'def _after(resp):\n',
         'def who_list():\n'
         '    """The logins that get the bar: the setting portal_bar.who when it is there (an empty one = nobody), else WHO."""\n'
         '    try:\n'
         '        if AR is not None and callable(getattr(AR, "setting_or", None)):\n'
         '            v = AR.setting_or(WHO_KEY, None)\n'
         '            if v is not None:\n'
         '                return tuple(x for x in re.split(r"[\\s,]+", str(v).strip().lower()) if x)\n'
         '    except Exception as ex:                                          # noqa: BLE001\n'
         '        print("S1347 portal bar list: %s" % ex, file=sys.stderr)\n'
         '    return WHO\n\n\n'
         'def _after(resp):\n')]),
 "reader_watch.py": ("5ba95fce", [
  ("R1", 'URL = "/scanapp/admin"\n',
         'URL = "/scanapp/admin#claude-reads"                                   # S1347: the exact section the notice is about\n'
         'SITE = "https://followup.dr-manoj.in"                                 # S1347: for the ntfy copy\'s link\n'),
  ("R2", 'payload = dict(kind="owner", title=title, body=body, url=URL, tag="scanapp-reader", ttl=86400, renotify=True,\n',
         'payload = dict(kind="owner", title=title, body=body, url=URL, data=dict(url=URL), tag="scanapp-reader", ttl=86400, renotify=True,\n'),
  ("R3", 'headers={"Title": t, "Priority": "high", "Tags": "warning"})',
         'headers={"Title": t, "Priority": "high", "Tags": "warning", "Click": SITE + URL})')]),
}
src, dst = sys.argv[1], sys.argv[2]
for fn, (pin, eds) in EDITS.items():
    b = open(os.path.join(src, fn), "rb").read()
    if hashlib.md5(b).hexdigest()[:8] != pin:
        sys.exit("REFUSED: %s is %s, not the pinned %s" % (fn, hashlib.md5(b).hexdigest()[:8], pin))
    t = b.decode("utf-8")
    for nm, o, n in eds:
        if t.count(o) != 1:
            sys.exit("REFUSED: %s %s's anchor is found %d times (expected 1)" % (fn, nm, t.count(o)))
        t = t.replace(o, n, 1)
    open(os.path.join(dst, fn), "w", encoding="utf-8", newline="").write(t)
    print("made %s: %s -> %s (%d edits)" % (fn, pin, hashlib.md5(t.encode("utf-8")).hexdigest()[:8], len(eds)))
