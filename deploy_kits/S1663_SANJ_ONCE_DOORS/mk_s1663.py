"""S1663_SANJ_ONCE_DOORS -- builds the six new files from the live bytes (argv[1] = a folder holding the live files, argv[2] = out folder).
Every anchor must occur exactly once or the build stops."""
import os, sys, hashlib
SRC, OUT = sys.argv[1], sys.argv[2]
HEAD = ("    try:                                                           # S1663_SANJ_ONCE_DOORS (D10 item 1): these money doors written ONCE\n"
        "        import once_save                                           # noqa: PLC0415 -- S1659's cover(); a second send gets the first answer\n")
TAIL = ("    except Exception:                                              # noqa: BLE001 -- the doors work exactly as before\n"
        "        pass\n")
def block(line):
    return HEAD + "        " + line + "\n" + TAIL
COVER = {
 "hub_cash.py": ("    app.register_blueprint(bp)\n",
   'once_save.cover(r"^/finance/sanjeevni/api/day-entry(?:/remove)?$", marks=("/finance/sanjeevni/api/day-entry",), owner="sanj")'),
 "darpan_kal.py": ("    app.register_blueprint(bp)\n",
   'once_save.cover(r"^/finance/darpan/kal/api/(?:handover|claim-answer)$", marks=("/finance/darpan/kal/api/handover", "/finance/darpan/kal/api/claim-answer"), owner="sanj")'),
 "darpan_app.py": ("    app.register_blueprint(bp)\n",
   'once_save.cover(r"^/finance/darpan/api/handover$", marks=("/finance/darpan/api/handover",), owner="sanj")'),
 "stock_app.py": ("    app.register_blueprint(bp, url_prefix=url_prefix)\n",
   'once_save.cover("^" + (url_prefix or "") + r"/api/(?:voucher|pad/vouchers/[0-9]+/(?:make|entered)|pad/commit|pad/decide)$", marks=(\'"/api/voucher"\', \'"/api/pad/vouchers/"\', \'"/api/pad/commit"\', \'"/api/pad/decide"\'), owner="sanj")'),
 "purchase_app.py": ("    app.register_blueprint(bp, url_prefix=url_prefix)\n",
   'once_save.cover("^" + (url_prefix or "") + r"/api/(?:order|pay-verify)$", marks=("\'/api/order\'", "\'/api/pay-verify\'"), owner="sanj")'),
 "returns_desk.py": ("    app.register_blueprint(bp, url_prefix=url_prefix)\n",
   'once_save.cover("^" + (url_prefix or "") + r"/api/slip(?:/settle|/void)?$", marks=("API+\'/slip",), owner="sanj")'),
}
def page(var):
    return ("    try:                                                           # S1663: sent as text so the once-only key reaches its saves\n"
            "        import io as _io                                           # noqa: PLC0415 -- (a send_file answer is never dressed by once_save)\n"
            "        from flask import Response as _Resp                        # noqa: PLC0415\n"
            "        with _io.open(%s, \"r\", encoding=\"utf-8\") as _fh:\n"
            "            return _Resp(_fh.read(), mimetype=\"text/html\", headers={\"Cache-Control\": \"no-store\"})\n"
            "    except OSError:\n"
            "        return send_file(%s)\n") % (var, var)
PAGES = {
 "darpan_kal.py": [("    return send_file(PAGE)\n", page("PAGE"), "def page_kal(")],
 "darpan_app.py": [('    return send_file(os.path.join(HERE, "darpan_card.html"))\n', page('os.path.join(HERE, "darpan_card.html")'), "def page_card(")],
}
os.makedirs(OUT, exist_ok=True)
for f, (anchor, line) in COVER.items():
    t = open(os.path.join(SRC, f), encoding="utf-8").read()
    i = t.find("\ndef init(")
    j = t.find(anchor, i)
    assert i > 0 and j > 0 and t.count("\ndef init(") == 1 and t.count(anchor) == 1, (f, "init/anchor")
    t = t[:j + len(anchor)] + block(line) + t[j + len(anchor):]
    for old, new, fn in PAGES.get(f, []):
        k = t.find(fn)
        m = t.find(old, k)
        assert k > 0 and m > 0 and t.count(fn) == 1 and t.find("\ndef ", k + 1) > m, (f, "page anchor")
        t = t[:m] + new + t[m + len(old):]
    open(os.path.join(OUT, f), "w", encoding="utf-8", newline="").write(t)
    print(f, hashlib.md5(open(os.path.join(SRC, f), "rb").read()).hexdigest(), "->", hashlib.md5(t.encode("utf-8")).hexdigest())
