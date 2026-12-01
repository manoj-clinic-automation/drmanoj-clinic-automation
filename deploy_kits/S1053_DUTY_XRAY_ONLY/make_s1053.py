import json, sys, os
S = sys.argv[1]
src = open(os.path.join(S, "from/DUTY_MAP.json"), encoding="utf-8").read()
d = json.loads(src)
assert d["version"] == 27 and d["kit"] == "S1025_XRAY_TRUTH", (d["version"], d["kit"])
old = "AND c.answer = 'not_done'))"
new = "AND c.answer IN ('not_done', 'xray_only')))"
hit = [x for x in d["duties"] if x["id"] == "alisha.xray_photo"]
assert len(hit) == 1
assert hit[0]["due_sql"].count(old) == 1 and hit[0]["due_sql"].endswith(old)
hit[0]["due_sql"] = hit[0]["due_sql"].replace(old, new)
hit[0]["duty"] += "; an X-ray answered 'Sirf X-ray -- Docterz mein nahi' on Check karein (record_check 'xray_only') counts as answered, like 'not_done' (S1053, F-1907)"
d["version"] = 28
d["kit"] = "S1053_DUTY_XRAY_ONLY"
d["_note"] += " | v28 (S1053_DUTY_XRAY_ONLY, the parent S590, 01-Dec-2026, F-1907): alisha.xray_photo also reads record_check answer 'xray_only' (S1049's 'Sirf X-ray' on Check karein) as answered, like 'not_done' -- the one answer now closes the X-ray in every reader (S1051: Report baaki, the nudge, the date strip; this: Aaj ka kaam)."
# keep the file's own layout: indent 1, ensure_ascii as the source was written
ea = "\\u" in src
out = json.dumps(d, indent=1, ensure_ascii=ea) + ("\n" if src.endswith("\n") else "")
open(os.path.join(S, "to/DUTY_MAP.json"), "w", encoding="utf-8").write(out)
md = open(os.path.join(S, "from/DUTY_MAP.md"), encoding="utf-8").read()
anchor = "\n\n**How to read a row.**"
assert md.count(anchor) == 1
para = ("\n\n**01-Dec-2026 · kit S1053_DUTY_XRAY_ONLY (F-1907; the parent, S590 — map v27 → v28):** `[alisha.xray_photo]` takes an X-ray "
        "answered *Sirf X-ray — Docterz mein nahi* on Check karein (record_check `xray_only`, S1049) as answered, like *not done* — so the one "
        "answer closes the X-ray on Aaj ka kaam too, as S1051 made it close on Report baaki, the 3 pm / 6 pm nudge and Shavez's date strip. "
        "The floor's own pieces (`aaj_seed.REWRITE`) are untouched and still fit.")
md = md.replace(anchor, para + anchor)
row_old = "not filed by the one rule (`xray_match.py`, read from `xray_day_state`; S1025)"
assert md.count(row_old) == 1
md = md.replace(row_old, row_old + ", not answered 'not done' or 'Sirf X-ray' (S1053)")
open(os.path.join(S, "to/DUTY_MAP.md"), "w", encoding="utf-8").write(md)
print("ok")
