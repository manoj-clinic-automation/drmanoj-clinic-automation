# S1053_DUTY_XRAY_ONLY — the parent, S590, 01-Dec-2026 (F-1907)

**What:** reception's Aaj ka kaam line "X-ray photo baaki" (`alisha.xray_photo` in `claude_code_briefs/DUTY_MAP.json`) now takes an
X-ray answered *Sirf X-ray — Docterz mein nahi* on Check karein (record_check answer `xray_only`, S1049) as answered, like *not done*.
S1051 made that answer close the X-ray on Report baaki, the 3 pm / 6 pm nudge and Shavez's date strip; this is the fourth reader.

**The change:** one clause of one duty's SQL — `c.answer = 'not_done'` → `c.answer IN ('not_done', 'xray_only')`; the map v27 → v28
(`kit`, `_note`, the duty's text); `DUTY_MAP.md` gets the matching paragraph and row words. Built by `make_s1053.py` from the v27 file
byte for byte (every other duty identical). The map is shared with the Sanjeevni chat (D646; PLANNED line on the board, v2961).

**Install:** none on the server. The map ships as the repository file itself (`DUTY_MAP_v28.json` → `claude_code_briefs/DUTY_MAP.json`,
`DUTY_MAP.md` → `claude_code_briefs/DUTY_MAP.md`): live at the box's own pull after his publish. `check_s1053.sh` (read-only; need not
be run) says which map the box holds.

**Proven:** `walk_s1053.py` on a copy of the 01-Dec database: 9/9 — v28; only this duty changed; `aaj_seed.REWRITE` still fits exactly
once and every duty's SQL runs (F-1024); the real copy reads as before; a made-up X-ray slip day is counted, leaves on 'xray_only',
leaves on 'not_done', stays on 'asked'; the old map still counts it. Control (v27 passed as the new map): RED 6/9.

**Undo:** put `DUTY_MAP_v27.json` back as `claude_code_briefs/DUTY_MAP.json` (and the v27 `DUTY_MAP.md` from git history) and publish.
