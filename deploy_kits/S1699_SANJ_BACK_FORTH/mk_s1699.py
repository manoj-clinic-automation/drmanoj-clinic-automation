"""S1699_SANJ_BACK_FORTH -- builds the seven new files from the live bytes (argv[1] live folder, argv[2] out). Each anchor once, or STOP."""
import os, sys, hashlib
SRC, OUT = sys.argv[1], sys.argv[2]
def page(var, fallback):
    return ("    try:                                                           # S1699: sent as text, so the parent's Back / Home / Forward (S1694) reaches it\n"
            "        import io as _io                                           # noqa: PLC0415 -- (a send_file answer is never dressed by an after-hook)\n"
            "        from flask import Response as _Resp                        # noqa: PLC0415\n"
            "        with _io.open(%s, \"r\", encoding=\"utf-8\") as _fh:\n"
            "            return _Resp(_fh.read(), mimetype=\"text/html\", headers={\"Cache-Control\": \"no-store\"})\n"
            "    except OSError:\n"
            "        return %s\n") % (var, fallback)
J = 'os.path.join(HERE, "%s")'
EDITS = {
 "darpan_app.py": [('    return send_file(os.path.join(HERE, "darpan_corrections.html"))\n', page(J % "darpan_corrections.html", 'send_file(os.path.join(HERE, "darpan_corrections.html"))')),
                   ('    return send_file(os.path.join(HERE, "pipeline_status.html"))\n', page(J % "pipeline_status.html", 'send_file(os.path.join(HERE, "pipeline_status.html"))'))],
 "darpan_kal.py": [('    return send_file(MONTH_PAGE)\n', page("MONTH_PAGE", "send_file(MONTH_PAGE)")),
                   ('    return send_file(CARD_PAGE)\n', page("CARD_PAGE", "send_file(CARD_PAGE)"))],
 "sale_check.py": [('    return send_file(PAGE)\n', page("PAGE", "send_file(PAGE)"))],
 "section_count.py": [('    return send_file(PAGE)\n', page("PAGE", "send_file(PAGE)"))],
 "stockmatch.py": [('    return send_file(PAGE)\n', page("PAGE", "send_file(PAGE)"))],
 "sanjeevni_approvals.py": [('    return send_from_directory(UI_DIR, "finance_approvals_old.html")\n',
                             page('os.path.join(UI_DIR, "finance_approvals_old.html")', 'send_from_directory(UI_DIR, "finance_approvals_old.html")'))],
 "stock_app.py": [('        with io.open(PAGE_COUNT, "r", encoding="utf-8") as fh:\n            t = fh.read()\n',
                   '        with io.open(PAGE_COUNT, "r", encoding="utf-8") as fh:\n            t = _s1699_body(fh.read())          # S1699: a <body> for the page, so Back / Home / Forward reaches it\n'),
                  ('        with io.open(PAGE_DIFFS, "r", encoding="utf-8") as fh:\n            t = fh.read()\n',
                   '        with io.open(PAGE_DIFFS, "r", encoding="utf-8") as fh:\n            t = _s1699_body(fh.read())          # S1699: a <body> for the page, so Back / Home / Forward reaches it\n')],
}
TAIL = {"stock_app.py": ("\n\n# ---- S1699_SANJ_BACK_FORTH (Sanjeevni S769, 27-Dec-2026; his 15:21, the parent's S1694) ---------------------------------------------------\n"
                         "#  stock_check_live.html and stock_diffs.html carry no <body> tag, so no after-hook could put the parent's Back / Home / Forward (or a staff\n"
                         "#  bar) on them. One <body> goes in before the first <div class=\"wrap\">; a page that has one is left exactly as it is.\n"
                         "def _s1699_body(t):\n"
                         "    if \"<body\" in t.lower():\n"
                         "        return t\n"
                         "    return t.replace('<div class=\"wrap\">', '<body>\\n<div class=\"wrap\">', 1)\n")}
os.makedirs(OUT, exist_ok=True)
for f, eds in EDITS.items():
    t = open(os.path.join(SRC, f), encoding="utf-8", newline="").read()
    for a, b in eds:
        assert t.count(a) == 1, (f, a[:60], t.count(a))
        t = t.replace(a, b)
    if f in TAIL:
        t = t.rstrip("\n") + "\n" + TAIL[f]
    open(os.path.join(OUT, f), "w", encoding="utf-8", newline="").write(t)
    print(f, hashlib.md5(open(os.path.join(SRC, f), "rb").read()).hexdigest()[:8], "->", hashlib.md5(t.encode()).hexdigest())
