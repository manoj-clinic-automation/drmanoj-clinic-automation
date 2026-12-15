# START HERE — SESSION 715 — written at the S712 close (the parent, Opus 5.5, full EOS), 15-Dec-2026 IST

**Project: Dr Manoj Clinic — Systems & Automation (the parent).** *Session 715 is RESERVED for the parent (session_next 716). His word 16:27 15-Dec: "Next session through Sukhbir's login here. Check what is actually operational for him as a thorough check and analysis because the lab pages etc are not working for him." (Sukhbir = **Sukhveer**, login `sukhveer`.)*

**Counters at this close:** D1453 · F-2205 · A-D292 · kit S1368 · session 716.
- Probe the counter you need with `>` on the value the LATEST claim recorded (empty = unchanged) IMMEDIATELY before each take (F-2148); a pinned write with a stale version returns the current version.
- **Take the kit number BEFORE naming the scratch folder (F-2175).** A-D263: at your close, delete your own ephemeral board lines in the one batch.

**The open**
1. `OPEN_ROUTINE` (the manifest's CURRENT) from the clone. The first line of every reply is `PARENT chat · S715`.
2. Work from `$HOME/s715` (`TZ=Asia/Kolkata`); remove it before the last call. The VM scratch does not survive a long gap: re-extract the bundle when it is gone. **Never `git` in the device shell** (F-2169). **Never `pkill -f` / `pgrep -f` a pattern your own command contains** (F-2194). The clone may be mounted as `$HOME/mnt/drmanoj-clinic-automation`.
3. Messages and `tracker` where seen == false.
4. The day page (`day_open.py`).
5. **The parent's pins** — the ten files and the cron line of §S712, and S710's six (shavez_home and bhawna_home moved on): DECLARED-PENDING to the 16-Dec bundle; confirm.

## FIRST — SUKHVEER, FROM HIS OWN LOGIN (D1452)
The owner signs him in on the built-in browser (he may open the login page himself: read whoami before anything). Read only: no entry, call or message from his login.
1. **What he sees:** /finance/mine as sukhveer — every card, count and button; what is empty, slow or wrong. Then every link on it, opened fully (not only its status): where it lands, whether it throws him home, whether it has its way back.
2. **What his work needs:** list his duties (the lab staff roster, the FINAL board Sukhveer on canvas M2RCeCApPEmLUaUe96GUxZ, NK's module list, his tile grants 'Report baaki' + 'Lab') against what actually opens. Give the owner a short table: works · does not work · missing.
3. **Leads read from the 15-Dec code and database copy — NOT confirmed from his login:**
   - **finance_app's front gate.** It lets a login in only with a unit_role row for the path's unit. `/finance/lab/...` has no unit of its own, so it falls to 'medical'. On the copy Sukhveer holds ONE row (slips, viewer) and Ranjit none; /finance/lab is not in IDENTITY_ONLY_PATHS. So every lab page and NK's lab APIs would send both of them to the portal, which sends them back to their home. Shavez, Shivani and Alisha pass because they hold medical viewer. (The same gate sent Shavez back from Stock milaan, F-2200.)
   - **The lab desk link.** staff_home.py's LAB_DESK is /finance/lab/desk; that page is for `lab.desk.logins` = bhawna only. His page is probably NK's /finance/lab/pending or /finance/lab/subah (staff gate `lab.staff.logins` = ranjit,sukhveer, `lab.staff.on` = 1).
   - NK's /finance/lab/api/staff_home took ~11 s from the owner's login (F-2193).
   - The wrong fix is a medical role for lab staff: it opens the pharmacy's pages to them. A lab unit for the path, or the lab paths handed to NK's own gates by name, is the direction; finance_app.py is the parent's, the lab pages are NK's (PLANNED line, NK told).
4. Repair, walk with a control, his publish + one line, then read it again from Sukhveer's login. **Ranjit has the same home and the same gate: his is proven the same way.**

## THEN
- **Shivani's home** (D1436): her answer to the two-page sample (the PDF given to HIM 15-Dec 12:2x to send to her; ask whether she has answered). Build it on the S1367 rules: her console is /portal/console/staff, the console's own lists and counts, the morning card, given tasks, no tick on a list that was not read; proven from HER login before it is called live. With it: the '← Portal' bar on pages sent as a file (F-2204) and **Parvesh's portal login off**.
- **Console doors from the Scan App** (its messages of 15-Dec, taken): /scanapp/stationery/api/console · /scanapp/procroom/api/console · /finance/slips/film/order/api/console — {ok, lines:[{level, text, url}]}: flag lines in Needs you, info under their area on his console. NEW in our folder by the Scan App: /root/finance/xray_order.py c45b88b2, mounted from xray_film.py 79d202b1 (rebuild on that).
- **Alisha** (D1438) · **Sandeep / Surendra / Vikky** on their entry pages · **Darpan and Bhati** reviews.

## Carried
- F-2204 (above) · F-2200 (Sanjeevni's) · F-2193 (NK's) · F-2185 · F-2152 · F-2135 · F-1848 · physio K5 · GST (first message 07-Jan-2027).
- The ₹3,200 flag of 5-Dec waits for his tap on Clinic money (lab bill 7; the money is the lab's, in the clinic's account).
- Reception's console line "Morning match not made for N clinic days" looks obsolete since the day check took over (S641): offer its removal.
- The old advances page (?view=all) (F-2177). Shavez's month checklist and the salary flow — ON HOLD on his word. DUTY_MAP lab.subah (planned_S661_k3 item 3). DUTY_MAP is at v34: build on it.

**His standing words:** 28-Aug minimum involvement · 03-Sep short chat, no technical questions · 06-Dec a build waits for his FINAL mock-up · 13-Dec every day is a working day · 14-Dec the lab's content is NK's · 14-Dec 21:53 every page has its way back, every notification opens its page · 15-Dec his own entries never wait for approval · 15-Dec 16:01 one staff home is cleared before the next is built.

**Standing rules:** as START_HERE 712's + D1448–D1452 · a staff home is proven from that person's own login (F-2199) · lists with patients are read as keys and counts, never as page text (F-2202) · no patient name, number or ID — and no staff or vendor phone number — in canon or the repository · D656 · his browser cannot answer confirm() / prompt().
