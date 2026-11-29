# S1003_REPEAT_ASKS_ONCE — a repeated line on one slip asks once (the parent, S562, 29-Nov-2026)

**His words (D1109, 28-Nov 13:10–13:42, "ok" on the six screens, FINAL) — screen 5:** when Shavez writes the same X-ray or procedure a second time on one slip, the slip asks once, before Save: both sides, or written twice by mistake. "Both sides" writes Left and Right on the slip. The next morning's match then knows a double bill in Docterz is right, with no question to anyone. A repeat on a body part with no sides, such as the spine, asks "Do baar hua?" instead.

**The screen:** Shavez's X-ray / Proc slip on `https://followup.dr-manoj.in/finance/slips/desk` — the repeated line is highlighted and asks:
- a study with sides (two copies): **"Yeh line do baar hai — dono taraf ka X-ray hua?"** [Haan — Left + Right] [Ek hi tha — doosri hatao], with "Haan dabane par parchi par likha jaayega: … — Left · … — Right"; and, smaller, [Ek hi taraf — do baar] — one button beyond his mock, so that two films of the same side (before and after a reduction) can still be saved;
- no sides, a third copy, or a line marked B (both on one film): **"Yeh line do baar hai — do baar hua?"** [Haan — do baar] [Ek hi tha — doosri hatao].
Save stays grey — **"Save (pehle upar jawab dein)"** — until it is answered, and while a save is on its way. His English login sees the same in English. The mock's "dono ghutne" is written "dono taraf" (the question serves every X-ray, not the knee only).

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/parchi_desk.py | the parent | fd60dc09 (S1002) | the slip page's own script and words only (no server code, no table, no setting) |

**The morning:** with Left and Right written, a double Docterz bill matches the slip (evening_check and day_check skip an equal sum) — nothing is asked. "Haan — do baar" saves two identical lines exactly as today.

**Real data (60 days to 28-Nov, from the copy, counts only):** 22 slips carried a line twice — 11 on X-rays with sides (6 already written L + R), 11 with no side flag (10 of them one procedure). Those 11 will meet "do baar hua?". If that procedure is done on a side, its tile needs the side flag set — a price-list setting, not this kit.

**Proof (device VM, the 29-Nov copy):** walk_s1003 36/36 on the TO — the page rendered through Flask from a copy (nothing written), then its own script driven by taps in a browser engine (jsdom), in Hindi and English: both answers, the grey Save and its words, the first line already Right, x on the first line, a side tapped on the repeat, the same side twice, three copies, a B line, a line with no side, a save in flight; the control on the FROM red (20/36). On the server the installer repeats the page checks (the browser engine is not there). Cold review + second look + a re-check by sub-agents, every MUST fixed before placing.

**Install (any hour; seconds of clinic-finance restart):** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1003kit && \cp -rp /root/deploy/repo/deploy_kits/S1003_REPEAT_ASKS_ONCE /tmp/s1003kit && bash /tmp/s1003kit/install_S1003_REPEAT_ASKS_ONCE.sh`
**Undo:** `bash /tmp/s1003kit/install_S1003_REPEAT_ASKS_ONCE.sh --undo`
**After the install:** a page already open on the PC keeps the old script until it is reloaded (F5).
