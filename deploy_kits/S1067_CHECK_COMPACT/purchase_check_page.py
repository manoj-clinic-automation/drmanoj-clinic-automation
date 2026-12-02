# -*- coding: utf-8 -*-
"""purchase_check_page.py -- kit S1067_CHECK_COMPACT (02-Dec-2026, Sanjeevni session 596) · K5 of S594_PURCHASE_PAGES_FINAL_PLAN (D1214).

His Purchase check (/finance/purchase/page/check), dressed on its way out (order_flow's bar hook; READ ONLY -- nothing is read or written
beyond the page itself): only the rows with something open stay; the rows with nothing open become ONE line under the step's heading
("Nothing open in: 1 Paper matches 0 / 0 · 2 Differences → Amir · ..."), each name a tap that shows its row in place. Row 8 (Lock & NEFT)
always stays. The old blue BACK bar goes (the purchase bar's Back replaces it).
A row is "nothing open" when its count reads 0, "none", or all matched ("77 / 77", "0 / 0"); a row the page itself marks open (s857open)
always stays. Fail-soft: the page as it was on any fault, or when the rows are not found whole.
"""
import html as _html
import re
import sys

KIT = "S1067_CHECK_COMPACT"
MARK = 'id="s1067z"'
ROW_RE = re.compile(r'<details id="s857r(\d)" class="row([^"]*)" data-row="\d"><summary><span class="l"><b>\d</b> (.*?)<span class="s749sub">.*?</span></span>'
                    r'<span class="n">(.*?)</span></summary>', re.S)
BAR_RE = re.compile(r'<div id="s440bar"[^>]*>(?:(?!</div>).)*s440back(?:(?!</div>).)*</div>', re.S)
CSS = ("<style>#s1067z{margin:6px 0 10px;padding:8px 12px;background:#f3f5f8;border:1px solid #d9dee6;border-radius:10px;font-size:14px;"
       "color:#444}#s1067z a{color:#1d4f91;cursor:pointer;text-decoration:none;white-space:nowrap}#s1067z a:hover{text-decoration:underline}"
       "#s1067z .sep{color:#9aa4b2;margin:0 6px}</style>")
JS = ("<script>function s1067show(n,a){var r=document.getElementById('s857r'+n);if(!r)return;var h=r.hasAttribute('hidden');"
      "if(h){r.removeAttribute('hidden');r.open=true;a.style.fontWeight='700';}else{r.setAttribute('hidden','');a.style.fontWeight='';}}</script>")


def log(where, e):
    print("S1067 check page %s: %r" % (where, e), file=sys.stderr)


def zero(n, cls):
    """Nothing open in this row?"""
    if "s857open" in cls:
        return False
    t = re.sub(r"<[^>]+>", "", _html.unescape(n)).strip().lower()
    if t in ("0", "none", "nothing", "—"):
        return True
    m = re.match(r"^(\d+)\s*/\s*(\d+)$", t)
    return bool(m and m.group(1) == m.group(2))


def dress(html):
    """The page dressed; the page as it was on any fault or when it is already dressed."""
    try:
        if MARK in html or 'id="s857r1"' not in html:
            return html
        rows = list(ROW_RE.finditer(html))
        if [int(m.group(1)) for m in rows] != list(range(1, 9)):
            return html
        quiet = [m for m in rows if m.group(1) != "8" and zero(m.group(4), m.group(2))]
        out = html
        if quiet:
            names = []
            for m in quiet:
                n = m.group(1)
                cnt = re.sub(r"<[^>]+>", "", m.group(4)).strip()
                names.append('<a onclick="s1067show(%s,this)">%s %s%s</a>' % (n, n, m.group(3).strip(), (" " + cnt) if "/" in cnt else ""))
            line = ('<div %s>Nothing open in: %s</div>' % (MARK, '<span class="sep">·</span>'.join(names)))
            for m in reversed(quiet):                          # hide from the end so the earlier offsets stay right
                tag = '<details id="s857r%s" class="row' % m.group(1)
                at = out.find(tag)
                out = out[:at] + '<details hidden id="s857r%s" class="row' % m.group(1) + out[at + len(tag):]
            k = out.find('id="s857r1"')
            first = out.rfind("<details", 0, k) if k >= 0 else -1
            if first < 0:
                return html
            out = out[:first] + line + out[first:]
        out = BAR_RE.sub("", out, count=1)
        if out == html:
            return html
        i = out.find("</body>")
        add = CSS + JS
        return (out[:i] + add + out[i:]) if i >= 0 else out + add
    except Exception as e:                                        # noqa: BLE001
        log("dress", e)
        return html
