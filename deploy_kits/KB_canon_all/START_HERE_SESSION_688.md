# START HERE — SESSION 688 — written at the S682 close (the parent, Opus 5.5, full EOS), 13-Dec-2026 afternoon IST

**Project: Dr Manoj Clinic — Systems & Automation (the parent).** *Session 688 is RESERVED for the parent (session_next is already 689).*

**Counters at this close:** D1391 · F-2142 · kit S1264 · session 689.
- Probe ONE counter per query with `>` on the value the LATEST claim recorded (empty = unchanged; F-2123).
- Take by a pinned write. A-D263: at your close, delete your own ephemeral board lines in the one batch.

**The open**
1. `OPEN_ROUTINE_v1_1` from the clone. The first line of every reply is `PARENT chat · S688`.
2. Work from `$HOME/s688` (`TZ=Asia/Kolkata`); remove it before the last call. **Never `git` in the device shell.**
3. Read the messages and `tracker` where seen == false (A-D282).
4. The day page (`day_open.py` v1.1 S1248: section 3 re-reads flakes; section 4b shows freshness).
5. **The parent's pins** — S1252's two DECLARED-PENDING to the 14-Dec bundle; confirm:
   - `/root/wa/clinic_health_report.py` 648608c8
   - `/root/portal/docterz_missing_alert.py` e9090c62
6. **The other projects' changes on the parent's files** (their closes carry them): S1245's `portal.py` 3cc83689 · `tile_grants.json` v56 cd58f026 · `aaj_duties.json` 85b575a7 · `aaj_seed.py` 95eef21a · `owner_console.py` d841c472; S1263's `pc_kits.py` 410c9d5c.

## THE WORK — the console build, on his FINAL (15:32 13-Dec)

**Read first:**
- `claude/S682_ESCALATIONS_PLAN.md` (the 104 lines, the five classes, the buttons);
- `claude/S682_CONSOLE_REVIEW.md` (what the live console showed, the refinement, the kits);
- the FINAL mock-up `https://claude.ai/artifact/Gf3dwM8bLqctqmjaw7ZrU5` — boards Main (Waiting on staff), Notification, Console (laptop), ConsoleFold, PortalTiles.

**Read whole before the first kit** (drift):
- `/root/finance/owner_console.py` (~2,050 lines; S1245's block on it);
- `aaj_kaam.py`;
- `aaj_duties.json` + `claude_code_briefs/DUTY_MAP.json` (a `due_sql` change re-runs the REWRITE fit, F-1024; DUTY_MAP is shared with Sanjeevni — a PLANNED line).

**K1 — the escalation engine + "Waiting on staff" + the pushes.**
- Engine: a new `escalate.py` plus one cron line.
- Fields per line: `flag_class`, `flag_at`.
- Flag time: 1 h after that person's punch.
  - Biometric punches come from the attendance store. Amir's start is the "AnyDesk se kaam (remote)" step of `amir_day` — Sanjeevni's S1256; read it, never write it.
  - No punch → the stand-in; nobody by noon → noon; no biometric (Bhati) → 10:30.
  - Sundays and `clinic_off_day` days do not count.
- Pushes: one per person per day through `callback_clock.push`. A tap opens the job's door; two or more jobs open a short list. Lines that `owner_notice`, `docterz_missing_alert`, `xray_photo_nudge` or `export_watch` already pushed today are left out.
- Buttons: Open · Remind now (a loud push to that staff member) · Tomorrow · I've handled it · Give to stand-in. Each is recorded with his name and time.
- F-1957 closes here.

**K2 — the console refinement** (F-2138 one reading for tile and page; F-2139 the sum):
- the cards with SMS / MPR status and punched names;
- Needs you new / old, with Sanjeevni days and Darpan cash last;
- act-in-place buttons;
- de-duplication;
- button names;
- the dead links (Bhati's 25-Oct, as=alisha, "Open open", the X-ray line);
- Yesterday at a glance (calls → the call list, WhatsApp → the inbox);
- the Docterz Revenue tile's own status line (`portal.py` — read whole first).

**K3 — the five sources**, each project's own read-only door, a PLANNED line each, with "Sources: N of M connected":
- licences (Scan App);
- renewals (Scan App);
- GST (packs.py — the whole read is owed; F-2002 rides it);
- machine service / R&M (Scan App);
- NK lab staff lines (NK).

**Every kit:** walk on a made-up root with a red control, a live-shape walk, a cold review by a sub-agent, his publish + one line.

## Carried
- Shavez's checklist (mock-up v6) and the Decrypted folder — **ON HOLD on his word (13-Dec 08:22).**
- Licence reminders (`messages/scanapp_S677_parent`) fold into K3.
- Bhati's 08-Dec (app Rs 2,150 vs reception Rs 1,100) and 11-Dec not entered — shown by the escalation, not chased by hand.
- `planned_S661_k3` (3): DUTY_MAP `lab.subah` — still open; K3.
- F-2002 (packs.py, before 01-Apr-2027) · F-1848 · physio K5 (Bhati's finger) · the salary flow on his word · GST (Hemant's number; 07-Jan-2027).

**Remind him every session until done (D713):** the packs page — the 25 card shops, the card and ICICI passwords, Hemant's number.

**His standing words:**
- 28-Aug: minimum involvement.
- 03-Sep: short chat, no technical questions.
- 06-Dec: a build waits for his FINAL mock-up (given 15:32 13-Dec).
- 13-Dec: the console must take every source; a notification opens the job's page; most on one laptop screen and on the fold phone.

**Standing rules:** as START_HERE 682's + D1389 – D1390 · no patient name, number or ID — and no staff or vendor phone number — in canon or the repository · D656 · a cold review by a sub-agent before every install · a kit carrying a `.json` gets its exact `.gitignore` line before the publish is named (F-2048) · his browser cannot answer confirm() / prompt().
