#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1798.py <to> <live> -- S1798. Made-up data (walk_s1643's own), the real DTH page as a DTH login on its four tabs: every text of the urine
strip is read against the background it stands on, by the page's own CSS (contrast at least 4.5). With the old file: red."""
import os
import re
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "walk_s1643.py"), encoding="utf-8").read()
exec(compile(src[:src.index("\ndef u01():")], "walk_s1643_setup", "exec"))  # noqa: S102 -- the made-up lab and the real pages
tick()
VOID = ("br", "input", "img", "meta", "link", "hr")


def rules(h):
    css, out = re.sub(r"(?s)/\*.*?\*/", "", "".join(re.findall(r"(?s)<style[^>]*>(.*?)</style>", h))), []
    while re.search(r"@[^{}]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", css):
        css = re.sub(r"@[^{}]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", css)
    for n, (sel, body) in enumerate(re.findall(r"([^{}]+)\{([^{}]*)\}", css)):
        d = decl(body)
        for s in sel.split(","):
            if d and not re.search(r"[:>+~\[]", s):
                parts = [re.findall(r"[.#]?[\w-]+|\*", p) for p in s.split()]
                fl = [x for p in parts for x in p]
                out.append(((sum(x[0] == "#" for x in fl), sum(x[0] == "." for x in fl), sum(x[0] not in ".#*" for x in fl)), n, parts, d))
    return sorted(out, key=lambda r: r[:2])


def decl(body):
    d = {}
    for p in body.split(";"):
        k, _, v = p.partition(":")
        c = re.search(r"#[0-9a-fA-F]{3,6}\b", v)
        if k.strip() == "color" and c:
            d["c"] = c.group(0)
        if k.strip() in ("background", "background-color") and (c or "none" in v):
            d["b"] = c.group(0) if c else None
    return d


fits = lambda e, p: all(x == "*" or (x[1:] in e["cl"] if x[0] == "." else x[1:] == e["id"] if x[0] == "#" else x == e["t"]) for x in p)  # noqa: E731


def hit(chain, parts):
    if not fits(chain[-1], parts[-1]):
        return False
    i = len(chain) - 2
    for p in reversed(parts[:-1]):
        while i >= 0 and not fits(chain[i], p):
            i -= 1
        if i < 0:
            return False
        i -= 1
    return True


def lum(x):
    x = x[1:] if len(x) == 7 else "".join(2 * y for y in x[1:])
    v = [int(x[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    v = [y / 12.92 if y <= .03928 else ((y + .055) / 1.055) ** 2.4 for y in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


class Look(HTMLParser):
    def __init__(self, h):
        super().__init__()
        self.r, self.st, self.out = rules(h), [], []
        self.feed(re.sub(r"(?s)<(script|style)\b.*?</\1>", "", h))

    def handle_starttag(self, t, at):
        if t in VOID:
            return
        at = dict(at)
        e = dict(t=t, cl=(at.get("class") or "").split(), id=at.get("id") or "", c=self.st[-1]["c"] if self.st else "#000000", b=self.st[-1]["b"] if self.st else "#ffffff")
        self.st.append(e)
        for _sp, _n, parts, d in self.r:
            if hit(self.st, parts):
                e.update((k, v) for k, v in d.items() if v)
        e.update((k, v) for k, v in decl(at.get("style") or "").items() if v)

    def handle_endtag(self, t):
        while self.st and t not in VOID:
            if self.st.pop()["t"] == t:
                break

    def handle_data(self, s):
        if s.strip() and any("ul" in e["cl"] and e["t"] == "section" for e in self.st):
            a, b = sorted((lum(self.st[-1]["c"]), lum(self.st[-1]["b"])), reverse=True)
            self.out.append((round((a + .05) / (b + .05), 1), self.st[-1]["c"], self.st[-1]["b"], s.strip()[:30]))


def page(t):
    def go():
        code, h = raw("sandeep", "/finance/lab/dth?t=" + t) if "/finance/lab/dth" == LC_DTH else raw("sandeep", LC_DTH + "?t=" + t)
        if os.environ.get("KEEP_HTML"):
            open(os.path.join(os.environ["KEEP_HTML"], "dth_%s.html" % t), "w", encoding="utf-8").write(h)
        L = Look(h).out
        bad = [x for x in L if x[0] < 4.5]
        return code == 200 and len(L) >= 1 and "यूरिन बाकी" in h and "cd red" in h and not bad, (code, len(L), bad[:4])
    return go


import lab_collect                                                        # noqa: E402

LC_DTH = lab_collect.DTH if lab_collect.DTH.startswith("/finance") else "/finance" + lab_collect.DTH
for t_, w_ in (("opd", "OPD"), ("ipd", "IPD paid"), ("ayushman", "Ayushman"), ("tpa", "TPA")):
    safe("S%s the DTH page, tab %s: every word of the urine strip can be read" % (t_[0], w_), page(t_))
print("WALK %d/%d" % (sum(RES), len(RES)))
