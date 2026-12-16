# START HERE — SESSION 723 — written at the S722 close (the parent, Opus 5.5, full EOS), 16-Dec-2026 IST

**Project: Dr Manoj Clinic — Systems & Automation (the parent).** *Session 723 is RESERVED for the parent (session_next 724).* **Model: OPUS 5.5.**

**Counters at this close:** D1480 · F-2234 · A-D292 · kit: read it at the take (S1406 or later) · session 724.
- `db_get … as_file` keeps `_numbers` out of the chat. At your close delete your own ephemeral board lines in the one batch (A-D263).

**The open**
1. `OPEN_ROUTINE_v1_4` from the clone. The first line of every reply is `PARENT chat · S723`.
2. **§4b — the plan is now the CARD on his Command console** (D1478), read from his login: `GET https://followup.dr-manoj.in/finance/console/api/plan`. His Hold / Do first / notes come before the dates. How to write it: `claude/CLEANUP_PLAN_AND_PROGRESS.md`. Three lines to him: Done 6 of 19 · Today · Remaining.
3. Work from `$HOME/s723` (`TZ=Asia/Kolkata`); remove it before the last call. **Never `git` in the device shell.**
4. **Pins:** fourteen files of the Register's §S722 table, DECLARED-PENDING to the 17-Dec bundle — confirm by hash.
5. **Project knowledge stood at 96.6 % on 16-Dec: take a tranche** (older `S###_BUILD_BRIEF` / `S###_CLOSE_REPORT` pairs; their survivors are in canon).
6. Ask whether the 07:15 line came on his phone (the server's; `/root/finance/cleanup_plan.log`).

## THE WORK — in this order

**1 · Install S1405_STAFF_CALLS_PAGE** (built, walk 14/14, placed). His publish, then on the VPS:

```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1405_STAFF_CALLS_PAGE/install_S1405_STAFF_CALLS_PAGE.sh
```

Read it from his login: `/portal/console/staff?as=shivani`, `?as=alisha`, `?as=shavez`. Its install marks step p4b on the card.

**2 · SHIVANI'S HOME: THE ROWS OPEN THE WRONG PAGES (his 12:23; F-2230, F-2231). HIS FIRST WISH.** The cause is known; `/root/finance/reception_home.py`:

| what is tapped | opens today | must open |
|---|---|---|
| Subah: any row | /finance/subah (from his preview: HIS strip 'Morning entries') | the line's own door, `morning_entry.LINES[…]["door"]`: register → /finance/clinic/register · film → /finance/slips/film/subah · scooty, bike → /scanapp/rm/vehicles/log · genset → /scanapp/rm/fuel · X-ray photos → /finance/slips/pending?t=xray · blood → /finance/checks (read it: 'Report baaki' is /finance/slips/pending) · docterz → read first. The 'nahi hua' answers live on her morning card: keep one line 'Subah ka card kholiye' → /finance/subah (`?as=reception` in the preview) |
| Aaj: 'Order ka maal nahi aaya' | /finance/porders (his preview: his Purchase hub) | /finance/porders/s454/late |
| Aaj: 'Bill scan karna baaki hai' | /finance/porders | /finance/porders/s454/scan |
| Aaj: a tick with no door (Chhutta, Naya register) | /finance/aaj (his preview: his staff-lists switch panel) | a 'Ho gaya' button in the row (`POST /finance/aaj/api/tick`, read its body first), off in the preview |
| Aaj: given tasks, 'not read' rows | /finance/aaj | /finance/aaj, with `?as=` in the preview |
| the phone-alert bar in the preview | speaks of HIS browser | not drawn in a preview (F-2231) |

Then **every number and row against its own page**, from his preview and once from HER login (he or she signs in): he said 'incorrect data' as well as pages — ask for the one example only if the sweep finds none. **Check where each link LANDS, not its status**; a page the owner sees differently is named to him as such. `STAFF_HOME_CHECKLIST_v1.md` ticked line by line — it was not, before S1403. The same two habits are in `shavez_home.py`: correct it in the same kit (with F-2232, and 'Staff Ledger — Entry' → /ledger in the Staff box, D1469).

**3 · THE LAB DATA ON THE HOMES (his 12:23; D1479).** He sees things in the lab data he does not want, or errors, and asked who does it. **Told him:** the card on a home — what it shows, its words, where a tap goes — is this project's; the lab's own pages, figures and errors are NK Pathology's. Read the lab card's every figure against its page first (samples today, 17 to give, balance 14, home collection); ask him for a photo or one line of each wrong thing; correct the card here; pass the rest to NK on the board in one message.

**4 · ALISHA'S HOME (step p5).** A mock-up for his FINAL on canvas M2RCeCApPEmLUaUe96GUxZ, beside Shivani's. The page is `reception_home.py` with her own row in WHO, HOMES and the three bars. Her differences: **D1477** — the Call Console line carries HER groups' figures (`call_groups` / `fig` in calls_staff.py, S1405), not today's and the grace period; her duty hours and how her home relates to Shivani's: his memory notes on Alisha; what she does at the lab. With it F-2233 (the 'Call again due' alerts by group). Not built before items 2 and 3 are cleared (his 15-Dec 16:01: one staff home is cleared before the next is built).

**5 · Then the card's order:** p6, p7 (the folds of owner_console.py and the notices; plans §C, step 0 first).

## First chance, small
- **From Shavez's own login:** his bars, '← Naya home', old tiles, Log out after S1401 / S1402; a real call-back clearing its line (S1394).
- `D:\Downloads\ClaudeCowork\S722\` holds drawing copies (made-up people): delete.
- aaj_seed.py's two `darpan.desk_*` notes → 'retired S1380' · F-1848 · F-2135.
- F-2227: the five-minute job (plans §D).

## Carried
- Sandeep / Surendra / Vikky: their pages not yet read from their own logins; who has the alert on (/portal/push/diag). Darpan and Bhati reviews.
- Shavez in every stock count: ON HOLD until Sanjeevni's plan V2 is complete (D1460; F-2200).
- F-2185 (step 13) · F-2152 · physio K5 · GST (first message 07-Jan-2027) · the ₹3,200 flag of 5-Dec.
- Reception's console line 'Morning match not made for N clinic days': offer its removal.
- The old advances page (?view=all) (F-2177). Shavez's month checklist and the salary flow — ON HOLD on his word. DUTY_MAP lab.subah (planned_S661_k3 item 3).
- Should the lab daily statement also be an evening job in Shivani's Aaj ka kaam? Asked 10:40, not answered; it is a button only.

**His standing words:** 28-Aug minimum involvement · 03-Sep short chat, no technical questions · 06-Dec a build waits for his FINAL mock-up · 13-Dec every day is a working day · 14-Dec 21:53 every page has its way back, every notification opens its page · 15-Dec 16:01 one staff home is cleared before the next is built · 15-Dec 18:47 compact for the phone · 15-Dec 21:09 clean-up project by project · 16-Dec 08:33 every session says the step, its model and the progress · **16-Dec 10:16 and 10:27 no description lines, one line where one line does; lists open in place · 10:40 simple English the staff already use, not Hinglish, on the lab tiles · 12:07 who calls whom is D1477 · 12:23 Shivani's corrections come before Alisha's home.**

**Standing rules:** as START_HERE 722's + D1476–D1479 · two installs a day · no new feature in a clean-up kit · before a fold, step 0 · a home is walked as a round trip (F-2223) and each link by the page it lands on (F-2230) · no patient name, number or ID in canon or the repository · D656 · his browser cannot answer confirm() / prompt().
