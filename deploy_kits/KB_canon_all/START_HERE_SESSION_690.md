# START HERE — SESSION 690 — written at the S688 close (the parent, Opus 5.5, full EOS), 13-Dec-2026 evening IST

**Project: Dr Manoj Clinic — Systems & Automation (the parent).** *Session 690 is RESERVED for the parent (session_next is already 691; 689 is the Scan App's).*

**Counters at this close:** D1394 · F-2143 · kit S1270 · session 691.
- Probe ONE counter per query with `>` on the value the LATEST claim recorded (empty = unchanged; F-2123). A db_get of `_numbers` costs ~25k tokens — probe instead.
- Take by a pinned write. A-D263: at your close, delete your own ephemeral board lines in the one batch.

**The open**
1. `OPEN_ROUTINE_v1_1` from the clone. The first line of every reply is `PARENT chat · S690`.
2. Work from `$HOME/s690` (`TZ=Asia/Kolkata`); remove it before the last call. **Never `git` in the device shell.**
3. Read the messages and `tracker` where seen == false (A-D282).
4. The day page (`day_open.py` v1.1).
5. **The parent's pins** — DECLARED-PENDING to the 14-Dec bundle; confirm:
   - `/root/finance/escalate.py` 0c3ad615 (new)
   - `/root/finance/owner_console.py` c993e18d
   - `/root/finance/owner_console.html` e9bf5ce5
   - S682's two: `/root/wa/clinic_health_report.py` 648608c8 · `/root/portal/docterz_missing_alert.py` e9090c62
   - and the crontab lines `# S1264_ESCALATE` (every day) and `# S1269_CONSOLE_FRESH`.
6. **First look at Waiting on staff working for real (Mon 14-Dec):** `esc_push` rows of the 14th (one per list, at punch + 1 h), `escalate.log`, `console_build_cron.log` (builds every 4 min, no traceback). Read-only, from the newest database copy in the device VM (D656) and his console from his login.

## THE WORK — K2b, the console layout (his FINAL mock-up `https://claude.ai/artifact/Gf3dwM8bLqctqmjaw7ZrU5`, boards Console + ConsoleFold + PortalTiles)

**Read first:** `claude/S682_CONSOLE_REVIEW.md` (what is still open: §3 the December sum, §4 the money wording, §6 duplicates, §8 links, §9 Sanjeevni ~35 lines); memory `areas/staff-escalations.md` (his rulings on the cards).

**Read whole before the first kit** (drift):
- `/root/finance/owner_console.py` (S1269's TO c993e18d — S1264 and S1269 blocks at its end) — especially `sec_money` (lines ~800–950), `sec_sanj` / `_sanj_pages`, `sec_month`;
- `owner_console.html` (S1269's TO e9bf5ce5);
- `/root/portal/portal.py` (7,277 lines, S1245's 3cc83689 or newer) — only before the Docterz Revenue tile line.

**K2b — what his FINAL shows:**
- the top bar: date · "as of" · "refreshes every …" · chips System / Sources N of M / needs + staff late;
- summary cards: Clinic (last day, matched / not, **bank SMS and MPR email status**) · Sanjeevni (filed / not, SMS / MPR) · Physio · Staff (N of M working, late, **names of who punched in**, Amir remote, Bhati no biometric); **no "December so far" card** (his word; F-2139 closes with the month view's sum checked);
- two columns on the laptop (Needs you + Waiting on staff left; Clinic day, **Yesterday at a glance** (calls → the tracked call list, WhatsApp → the WhatsApp inbox — two buttons), Due soon, Sanjeevni folded, The month · Scans & papers folded right); the fold phone at ~840 px;
- **"Sanjeevni days to approve" and "Darpan cash not received" at the bottom of Needs you**;
- the money line: a cash↔UPI swap is "same total, not a gap", never a flag (his 27-Nov ruling);
- de-duplication between Needs you and the Sanjeevni section; Sanjeevni's info-only lines folded;
- the Docterz Revenue tile's own status line (portal.py) — red when the report is late.

**K3 after K2b** — the five sources (licences, renewals — the Scan App; GST — packs.py whole read owed, F-2002; machine service / R&M — the Scan App; NK lab staff lines — NK), each a read-only door, a PLANNED line each; "Sources: N of M connected".

**Every kit:** walk on a made-up root with a red control, a live-shape walk on the newest database copy, a cold review by a sub-agent, his publish + one line.

## Carried
- Shavez's checklist (mock-up v6) and the Decrypted folder — **ON HOLD on his word (13-Dec 08:22).**
- `planned_S661_k3` (3): DUTY_MAP `lab.subah` — K3.
- F-2135 (gen_live_pins cuts DECLARED-PENDING) — the next `_kbtools` kit. F-2002 · F-1848 · physio K5 (Bhati's finger) · the salary flow on his word · GST (Hemant's number; 07-Jan-2027).
- Stand-ins for "Give to" (alisha↔shivani, reception→shivani, shavez→shivani, amir→darpan, others→shavez) — his to change if he says.

**Remind him every session until done (D713):** the packs page — the 25 card shops, the card and ICICI passwords, Hemant's number.

**His standing words:** 28-Aug minimum involvement · 03-Sep short chat, no technical questions · 06-Dec a build waits for his FINAL mock-up (given 15:32 13-Dec) · 13-Dec the console takes every source; a notification opens the job's page; most on one laptop screen and the fold phone · 13-Dec 16:02 every day is a working day · 16:11 no old backlog on his flags.

**Standing rules:** as START_HERE 688's + D1391 – D1393 · no patient name, number or ID — and no staff or vendor phone number — in canon or the repository · D656 · a cold review by a sub-agent before every install · his browser cannot answer confirm() / prompt().
