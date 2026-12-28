"""S1701_KAL_BAR_BACK -- darpan_kal.py: Kal ka hisaab's own green bar gains Back / Forward (argv[1] live file, argv[2] out). Anchors once or STOP."""
import sys, hashlib
src, out = sys.argv[1], sys.argv[2]
t = open(src, encoding="utf-8", newline="").read()
old = ('        with _io.open(PAGE, "r", encoding="utf-8") as _fh:\n'
       '            return _Resp(_fh.read(), mimetype="text/html", headers={"Cache-Control": "no-store"})\n')
new = ('        with _io.open(PAGE, "r", encoding="utf-8") as _fh:\n'
       '            return _Resp(_s1701_nav(_fh.read(), u), mimetype="text/html", headers={"Cache-Control": "no-store"})\n')
assert t.count(old) == 1, "anchor"
t = t.replace(old, new)
t = t.rstrip("\n") + "\n" + '''

# ---- S1701_KAL_BAR_BACK (Sanjeevni S769, 28-Dec-2026; the doctor's S3 noback:bhawna:/finance/darpan/kal, his "do all needed") -----------------
#  Kal ka hisaab keeps its own green bar with Portal home (S1323, his FINAL mock-up), so the parent's home_frame adds no bar on it (Dr Bhawna's
#  'portal home' words, Darpan's there=s1323bar) and S1694's Back / Forward never reached the staff here. The bar gains the parent's own pair
#  (home_frame.nav_pair, white on the bar's green, Forward hidden until there is one) before the title, and nav_js once. The owner is left
#  out: his pill (owner_nav) already carries Back / Home / Forward. S1694 switched off, or home_frame not readable: the page exactly as before.
def _s1701_nav(t, u):
    try:
        if str((u or {}).get("user") or "").strip().lower() == "manoj":
            return t
        import home_foot                                            # noqa: PLC0415 -- loads /root/portal/home_frame.py by path
        f = home_foot.frame()
        if f is None or not hasattr(f, "nav_pair") or not hasattr(f, "nav_js") or f.off(getattr(f, "NAV", "S1694")):
            return t
        anchor = '<span id="s1327bt">'
        if t.count(anchor) != 1 or "s1694b" in t:
            return t
        b, fw = f.nav_pair("#0E6E5C", "#fff", ("Back", "Forward"))
        t = t.replace(anchor, b + fw + anchor, 1)
        if 'id="s1694js"' not in t:
            i = t.lower().rfind("</body>")
            t = (t[:i] + f.nav_js() + t[i:]) if i >= 0 else (t + f.nav_js())
        return t
    except Exception:                                               # noqa: BLE001 -- the page exactly as it was
        return t
'''
open(out, "w", encoding="utf-8", newline="").write(t)
print(hashlib.md5(open(src, "rb").read()).hexdigest()[:8], "->", hashlib.md5(t.encode()).hexdigest())
