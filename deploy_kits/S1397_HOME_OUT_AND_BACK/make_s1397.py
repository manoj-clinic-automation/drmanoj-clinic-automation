#!/usr/bin/env python3
"""make_s1397.py <dir with the live files> <out dir> -- S1397: six files from their live bytes (pinned), exact once-only edits."""
import hashlib, os, sys
SRC, OUT = sys.argv[1], sys.argv[2]; HERE = os.path.dirname(os.path.abspath(__file__))
FROM = {"portal.py": "eb401c8fffbf4901ceb5ba379f21f86c", "shavez_home.py": "7c0cac54bff4ac53bb38c4433380e08b",
        "staff_home.py": "89a8ec979f3adc0287cb7aa9e04ac7ae", "bhawna_home.py": "46d2a679a9cb06b6f0330b093e515414",
        "staff_register.py": "23cf63ebf0b3a1c13f5fe0bed11f5719", "staff_ledger.py": "529a509259980f4192491e170ea0474a"}
FOOT = ("def _s1397_foot(lang, preview, old):\n    \"\"\"S1397: the old tiles and Log out (home_foot.py); a fault: the old tiles alone, as before.\"\"\"\n"
        "    try:\n        import home_foot                                 # noqa: PLC0415\n        return home_foot.foot(lang, preview, old)\n"
        "    except Exception:                                    # noqa: BLE001\n"
        "        return '<div class=foot><a href=\"' + old + '\">' + (\"Saare tiles\" if lang == \"hi\" else \"All my tiles\") + '</a></div>'\n\n\n")
ED = {
 "portal.py": [("if __name__ == \"__main__\":\n    # Dev only.", open(os.path.join(HERE, "portal_block_S1397.txt"), encoding="utf-8").read() + "if __name__ == \"__main__\":\n    # Dev only.")],
 "shavez_home.py": [
  ('VERSION = "S1394"      # S1394', 'VERSION = "S1397"      # S1397 (his 20:49): Log out beside the old tiles, at the foot\n# S1394'),
  ('<div class=foot><a href="__OLD_HOME__">Saare tiles</a></div>', '__FOOT__'),
  ("def page_html(preview_line=\"\", portal=\"/portal\", old_home=\"/portal?tiles=1\"):\n    return (HOME_HTML.replace(\"__PREVIEW__\", preview_line).replace(\"__OLD_HOME__\", old_home)\n",
   FOOT + "def page_html(preview_line=\"\", portal=\"/portal\", old_home=\"/portal?tiles=1\"):\n    return (HOME_HTML.replace(\"__PREVIEW__\", preview_line).replace(\"__FOOT__\", _s1397_foot(\"hi\", bool(preview_line), old_home))\n")],
 "staff_home.py": [
  ('VERSION = "S1378"\n', 'VERSION = "S1397"      # S1397 (his 20:49): Log out beside the old tiles, at the foot\n'),
  ('<div class=foot><a href="__OLD_HOME__">Saare tiles</a></div>', '__FOOT__'),
  ('("__OLD_HOME__", OLD_HOME), ', '("__FOOT__", _s1397_foot("hi", preview, OLD_HOME)), '),
  ("def page(login, preview=False):\n", FOOT + "def page(login, preview=False):\n")],
 "bhawna_home.py": [
  ('VERSION = "S1379"  # + S1379', 'VERSION = "S1397"  # + S1397 (Log out at the foot; the Labmate activity tile; her bar on Physiotherapy) + S1379'),
  ('BAR_PREFIXES = ("/finance/petty", ', 'BAR_PREFIXES = ("/finance/physio", "/finance/petty", '),
  ('<div class=foot><a href="__OLD_HOME__">All my tiles</a></div>', '__FOOT__'),
  ('    page = page.replace("__OLD_HOME__", OLD_HOME).replace("__VERSION__", VERSION)\n',
   '    page = page.replace("__FOOT__", _s1397_foot("en", lg != "bhawna", OLD_HOME)).replace("__VERSION__", VERSION)\n'),
  ('<a class="t att" href="/finance/mine/att" id=att>',
   '<a class="t" href="/finance/lab/activity" id=lact style="background:#fff;border-color:#CFE3DD;border-left:6px solid #0E6E5C;flex-direction:row;align-items:center;justify-content:space-between;min-height:44px">'
   '<span class=ttl style="color:#0E6E5C">Labmate activity</span><span class=mut>discounts · bills changed · open →</span></a>\n\n<a class="t att" href="/finance/mine/att" id=att>'),
  ('# ------------------------------------------------------------------ routes\n@bp.route("/finance/mine")\ndef home():\n',
   FOOT + 'NO_HOME = ("<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content=\\"width=device-width,initial-scale=1\\"><title>No new home yet</title></head>"\n'
   '           "<body style=\\"margin:0;background:#F4F6F5;font-family:system-ui,-apple-system,sans-serif;color:#161C1A\\"><main style=\\"max-width:480px;margin:0 auto;padding:24px 16px\\">"\n'
   '           "<h1 style=\\"font-size:20px\\">%s has no new home yet</h1><p>This login still opens the old tile page.</p><p><a href=\\"/portal\\" style=\\"color:#0E6E5C;font-weight:700\\">&#8592; Portal</a></p></main></body></html>")\n\n\n'
   'def _s1397_no_home():\n    """S1397: the owner\'s ?as=<login> for a login without a new home said nothing and drew Dr Bhawna\'s page."""\n'
   '    a = "".join(ch for ch in str(request.args.get("as") or "").strip().lower() if ch.isalnum())[:20]\n'
   '    return Response(NO_HOME % a.title(), mimetype="text/html") if a and a != "bhawna" and _login() == "manoj" else None\n\n\n'
   '# ------------------------------------------------------------------ routes\n@bp.route("/finance/mine")\ndef home():\n'),
  ("    if _off():\n        return redirect(OLD_HOME)\n    lg, err = _me()\n    if err:\n        return err\n    page = HOME_HTML",
   "    nh = _s1397_no_home()\n    if nh is not None:\n        return nh\n    if _off():\n        return redirect(OLD_HOME)\n    lg, err = _me()\n    if err:\n        return err\n    page = HOME_HTML")],
 "staff_register.py": [('S1369_USERS = ("sukhveer", "ranjit")\n', 'S1369_USERS = ("sukhveer", "ranjit", "bhawna")      # S1397: + Dr Bhawna (her register pages had no way back)\n')],
 "staff_ledger.py": [("            links = [f'<a href=\"{URL_PREFIX}/\">New entry</a>',\n",
                       "            links = ['<a href=\"https://followup.dr-manoj.in/portal\"><b>\\u2190 Portal</b></a>',     # S1397: the ledger had no way back\n                     f'<a href=\"{URL_PREFIX}/\">New entry</a>',\n")],
}
for n, eds in ED.items():
    b = open(os.path.join(SRC, n), "rb").read()
    if hashlib.md5(b).hexdigest() != FROM[n]:
        sys.exit("!! %s is %s, not %s" % (n, hashlib.md5(b).hexdigest()[:8], FROM[n][:8]))
    s = b.decode("utf-8")
    for a, z in eds:
        if s.count(a) != 1:
            sys.exit("!! %s: %d hits for %r" % (n, s.count(a), a[:80]))
        s = s.replace(a, z)
    compile(s, n, "exec")
    o = s.encode("utf-8"); open(os.path.join(OUT, n), "wb").write(o)
    print("%s  %s" % (hashlib.md5(o).hexdigest(), n))
