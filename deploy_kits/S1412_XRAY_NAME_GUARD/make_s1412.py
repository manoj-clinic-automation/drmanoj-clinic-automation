"""make_s1412.py <old dir> <new dir> -- records.py and check_screens.py of S1412 from the live ones; every piece there exactly once."""
import sys
O, N = sys.argv[1:3]
def edit(f, pairs):
    s = open(O + "/" + f, encoding="utf-8").read()
    for a, b in pairs:
        if s.count(a) != 1: raise SystemExit("%s: %d times: %s" % (f, s.count(a), a[:100]))
        s = s.replace(a, b)
    open(N + "/" + f, "w", encoding="utf-8").write(s)
edit("records.py", [
 ("kind=\"check\")\n            continue\n        same = len(studies) == len(grp)\n",
  "kind=\"check\")\n            continue\n"
  "        for r in [x for x in grp if _s1412_stranger(con, x[\"orig\"], cid)]:   # S1412: the name on the photo is not this ID's patient -- never into his record\n"
  "            r.update(verdict=\"the name on the photo is not the patient of ID %s \\u2192 check folder\" % cid, kind=\"check\")\n"
  "        grp = [x for x in grp if x[\"kind\"] != \"check\"]\n        if not grp:\n            continue\n        same = len(studies) == len(grp)\n"),
 ("def xray_plan(con, files):\n",
  "def _s1412_stranger(con, photo, cid):\n    \"\"\"S1412 (xray_name_guard.py): is the name on this photo nothing like that of the ID's patient? Missing or faulty: no, the rule as it was.\"\"\"\n"
  "    try:\n        import xray_name_guard                           # noqa: PLC0415\n        return xray_name_guard.stranger(_s757_sys.modules[__name__], con, photo, cid)\n"
  "    except Exception:                                    # noqa: BLE001\n        return False\n\n\ndef xray_plan(con, files):\n"),
])
edit("check_screens.py", [
 ("        if not clash and (own in film or own in cands or any(_s791_first(toks, n) for n in ppl[own][\"names\"])):",
  "        if not clash and ((own in film and not R._s1412_stranger(con, r[\"orig_name\"], own)) or own in cands or any(_s791_first(toks, n) for n in ppl[own][\"names\"])):   # S1412"),
])
