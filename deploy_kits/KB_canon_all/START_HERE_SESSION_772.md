# START HERE — SESSION 772 — written at the S767 close (the parent, Opus 5.5, full EOS), 25-Dec-2026 IST

**Project: Dr Manoj Clinic — Systems & Automation (the parent).** *Session 772 is RESERVED for the parent (771 is NK Pathology's; session_next 773).* **Model: FABLE.** If this chat is on Opus, the first reply says: "This session needs Fable — please switch this chat to Fable before I start."

**Counters at this close:** D1662 · F-2431 · A-D293 · kit 1617 (read it at the take) · session 773. The board's live counters win.

**The open**
1. `OPEN_ROUTINE_v1` from the clone. The first line of every reply is `PARENT chat · S772`.
2. **Read first:** project doc `claude/DOCTOR_ONE_PLACE_PLAN.md` (his words, the ruling D1659, the order), then canon `CLINIC_DOCTOR_PROTOCOL_PROPOSAL_S770.md` and `S770_NK_REVIEW_PLAN.md` (NK's proposal: the base, its per-project stages replaced). Board: `note_S767_doctor_one_place`, `installed_S767_S1616`, `messages/parent_S767_to_nk_lab_500s`.
3. Work from `$HOME/s772` (`TZ=Asia/Kolkata`); remove it before the last call. **Never `git` in the device shell.** No kit is tested inside the repository.
4. `_numbers` is read with `as_file` and looked at with a script; a number is READ from the very version the write is pinned to (F-2429). The board was trimmed at v5151 (D1660): weigh it at the close.
5. **Pins (F-2267): the 26-Dec bundle first.** Pending: `/root/finance/gst_draft.py` ecefffcb · `/root/finance/aaj_kaam.py` 4c42438b · `/root/finance/income_tax.py` b829c4d2 · `/root/assetapp/rm.py` b609989a · `/root/finance/error_watch.py` cb277f5b.
6. `GET /finance/api/whoami` first; the built-in browser may be signed in as a staff login.

## THIS SESSION'S WORK (D1659, his 13:10): INFORM, THEN THE COMPLETE REVIEW. BUILD NOTHING.
1. **Tell the other projects.** One board message to all (`messages/parent_to_all_doctor_one_place`) and one each to NK, Sanjeevni and the Scan App. It says: the parent owns all doctor work (checks, safe self-fixes, escalation, deep reviews, fixing faults it finds in their files under PLANNED lines); each project keeps building its own features; NK's 771 drops the two lab 500s and the deep review.
2. **His copy block** to paste into the NK, Sanjeevni and Scan App chats: a few lines, pointing to the plan doc and the card, saying what those chats do at open and close.
3. **The complete review, all four projects, read-only:**
   - a map of every running part: Flask apps and their routes, crontab, systemd, PC agents, phones, Apps Scripts and their mails, the other sites, backups and drills;
   - for each part, what proves it is alive today and what can't be watched yet;
   - S1616's look-back (`https://followup.dr-manoj.in/finance/packs/errors`);
   - the known faults (two NK 500s; F-list carried; the Monday audit's AF lines);
   - the gunicorn error logs for tracebacks.
   Sub-agents read screens; no screenshots in the main chat.
4. **The plan, dated and stepwise, each step marked FABLE or OPUS:**
   - the 'Doctor' console card, a mock-up first for his FINAL, on the plan card's machinery (`/finance/console/api/plan`, `cleanup_plan.py`);
   - stage 1, the doctor engine on top of `error_watch.py`: nightly crawl of every staff form and link; restart a part at most once an hour; refused save → Hindi screen, entry kept and replayed; close by itself; escalate board first, his phone only if staff are blocked or it stays broken for hours;
   - the 4xx message log, so a shown refusal isn't counted as a crash;
   - one standard for checks;
   - widening to every system;
   - the two lab 500s;
   - deep reviews, NK first;
   - the rule that no build is finished without its check.
   Write the steps to the card's data once he has OK'd the card, or as a project doc until then.

## Small, one look each
- **The three CA zips:** he adds them on `https://followup.dr-manoj.in/finance/packs/tax` from `D:\Downloads\Accounts\Tax_papers`. Then check 2025-26 reads Filed and the 2023-24 / 2024-25 rows appear.
- **His three GST portal photos:** offered for the guide's steps (GSTIN and IP cropped). Not answered.
- **1a128:** the scooty has ₹200 twice on 7-Dec; his to void one if it was one fill.

## Carried (from START_HERE 767, untouched this session)
- Betadine lotion and scrub sizes; Sceptre (ots:23); the 13 Hindi lines unticked; the case pack's pre-op / discharge edits saved with the case and its Copy button.
- p16 on FABLE with F-2365's plan and the Help centre's outline (folds into the doctor plan's order); p15, p17.
- NK's asks: the lab's `/root/labdata/*.py` into the code bundle; `ask_S756_parent_phone`. The Monday audit: AF-51, AF-42. F-2379; "Arjundev"; F-2335, F-2331, F-2340. From 1 January December's salary. His PC from the Fold (Windows password).
- F-2387 · Darpan's order card (D1539) · extra Sunday jobs · Sandeep / Surendra / Vikky's homes · Bhati's review · F-2152 · F-2268 · F-2227 · F-2229 · F-1848 · F-2135.
- His to delete: `D:\dr-manoj-git\_to_delete_S727\`, `_to_delete_S738\`, `_to_delete_S755\`, `D:\Downloads\_to_delete_S755\`, `D:\Downloads\ClaudeCowork\S722\`, `D:\Downloads\ClaudeCowork\S754\`, `D:\Downloads\ClaudeCowork\_to_delete\`.

**His standing words:** as START_HERE 767's, plus 25-Dec: "a loop of automatic resolution as far as possible and automatic detection and escalation comes only when needed"; "for all the systems… comprehensive"; "at one place"; "Fable first… then stepwise, well-planned work".

**Standing rules:** as START_HERE 767's, plus D1659 – D1661 · a walk posts through the page's own form or JS address (F-2428) · never a Jinja variable named self, loop, super, caller, varargs or kwargs · a rehearsal's red case goes red for the reason it names (F-2430) · no patient name, number or ID in canon or the repository · D656 · his browser cannot answer confirm() / prompt().
