# START HERE — SESSION 773 — written at the S772 close (the parent, Fable 5.1, EOS-light), 25-Dec-2026 IST

**Project: Dr Manoj Clinic — Systems & Automation (the parent).** *Session 773 is RESERVED for the parent (771 is NK Pathology's; session_next 774).* **Model:** FABLE for D1 (the Doctor card's mock-up — a design judgement for his FINAL); OPUS for D2 onward. If he opens on Opus, do D2 first and leave D1 for a Fable chat; if on Fable, D1 first, then D2 may follow in the same chat only if he says build.

**Counters at this close:** D1663 · F-2432 · A-D293 · kit 1617 (read it at the take) · session 774. The board's live counters win.

**The open**
1. `OPEN_ROUTINE_v1` from the clone. The first line of every reply is `PARENT chat · S773`.
2. **Read first:** canon `S772_ESTATE_REVIEW_AND_DOCTOR_PLAN.md` (§6 the plan D0–D13; §3 the eleven watchers; §5.1 the look-back triage), then `claude/DOCTOR_ONE_PLACE_PLAN.md` (his words, D1659). Board: `note_S772_doctor_plan`, `owner_S772_next`; any `messages/<project>_S###_to_parent_*` that answered the four doctor messages.
3. Work from `$HOME/s773` (`TZ=Asia/Kolkata`); remove it before the last call. **Never `git` in the device shell.** No kit is tested inside the repository.
4. `_numbers` is read with `as_file` and looked at with a script; a number is READ from the very version the write is pinned to (F-2429); the kit number BEFORE the scratch folder's name (F-2175).
5. **Pins (F-2267): the 26-Dec bundle first** — the S767 five: `/root/finance/gst_draft.py` ecefffcb · `/root/finance/aaj_kaam.py` 4c42438b · `/root/finance/income_tax.py` b829c4d2 · `/root/assetapp/rm.py` b609989a · `/root/finance/error_watch.py` cb277f5b. The bundle also brings the first `error_watch.py` and its crontab line; read `error_watch.py` whole from it before D2 (F-472).
6. `GET /finance/api/whoami` first; the built-in browser may be signed in as a staff login.

## THIS SESSION'S WORK — the plan's D1 and D2 (S772 §6)
**D1 (FABLE) — the Doctor card's mock-up, for his FINAL.** One canvas, phone and laptop: (a) "Needs you" on top (an S1 open, or a step waiting on him); (b) open findings newest first — severity S1/S2/S3, state, the check that found it, first/last seen, one plain line, no patient data; (c) "treated by itself" folded (restarts, re-runs, re-sends, each with its time); (d) the plan's steps below, as the clean-up card draws them (done folded, next first, model letter). English, his font rules (no big fonts; italics / underline for emphasis — 20-Dec), collapsible sections, two-tap buttons (no confirm()). Publish the canvas; one line to him; **build nothing until his FINAL.**
**D2 (OPUS) — the cause reader + the refusal log** (kit, PLANNED line not needed: the parent's files): `/root/finance/error_watch.py` (26-Dec bundle bytes) also reads `journalctl -u clinic-finance -u clinic-portal -u assetapp -u staff-register --since <30 d>` and keeps each traceback's last frame by address (no request bodies; nothing after '?'); the apps' `_bad()` helpers (lab_staff, lab_journey_web, lab_register, lab_pay, check_screens, phone_rec, phone_copy — NK's and the parent's; the NK ones under a PLANNED line) write `refused <addr> <message>` to `/root/finance/logs/refused.log`, so a 400 with a logged message shows as *designed* on `/finance/packs/errors` and one without as *crash*. The page and the ntfy line say which. Walk on made-up logs with a control that goes red; rehearsal with a real Traceback (F-2430); his `publish S####`; then read the two lab 500s' tracebacks from the page and record them on the board for D3.
**Then, if he says go:** D3 (the two lab 500s, F-2427; the five older 500 addresses confirmed gone) and D3b (AF-50 / F-2365: `slip_lookup.book_check`'s `seen` bound to the book's day-span).

## Small, one look each
- **1a128:** the scooty has ₹200 twice on 7-Dec; his to void one if it was one fill.
- Answers from the other chats to the four doctor messages: read, mark read, carry any fault they report into the findings list (as a line in the review paper's §5 until the table exists).

## Carried (from START_HERE 772, untouched)
- Betadine lotion and scrub sizes; Sceptre (ots:23); the 13 Hindi lines unticked; the case pack's pre-op / discharge edits saved with the case and its Copy button.
- p16 (the Help centre outline; folds into D1's card as "what to do when a page is wrong"); p15, p17.
- NK's asks: the lab's `/root/labdata/*.py` into the code bundle; `ask_S756_parent_phone`. The Monday audit: AF-51 (D8f), AF-42. F-2379; "Arjundev"; F-2335, F-2331 (D8f), F-2340 (D8i). From 1 January December's salary. His PC from the Fold (Windows password).
- F-2387 · Darpan's order card (D1539) · extra Sunday jobs · Sandeep / Surendra / Vikky's homes · Bhati's review · F-2152 · F-2268 · F-2227 (D8g) · F-2229 · F-1848 · F-2135.
- His to delete: `D:\dr-manoj-git\_to_delete_S727\`, `_to_delete_S738\`, `_to_delete_S755\`, `D:\Downloads\_to_delete_S755\`, `D:\Downloads\ClaudeCowork\S722\`, `D:\Downloads\ClaudeCowork\S754\`, `D:\Downloads\ClaudeCowork\_to_delete\`.

**His standing words:** as START_HERE 772's: "a loop of automatic resolution as far as possible and automatic detection and escalation comes only when needed"; "for all the systems… comprehensive"; "at one place"; "Fable first… then stepwise, well-planned work".

**Standing rules:** as START_HERE 772's, plus D1662 · a walk posts through the page's own form or JS address (F-2428) · never a Jinja variable named self, loop, super, caller, varargs or kwargs · a rehearsal's red case goes red for the reason it names (F-2430) · a restart's burst of 503s is one event · a 400 with a logged message is designed, one without is a crash (from D2) · no patient name, number or ID in canon, the repository or a finding's evidence · D656 · his browser cannot answer confirm() / prompt().
