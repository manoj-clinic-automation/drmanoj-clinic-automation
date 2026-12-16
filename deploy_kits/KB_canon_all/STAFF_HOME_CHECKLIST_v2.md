# STAFF HOME CHECKLIST — v2 — the one place for how a staff home is made (the parent, S723, 16-Dec-2026; D1487)

**For:** Alisha next, then Sandeep, Surendra, Vikky, and every later change to a home that is live. **Read it whole before the mock-up; tick it before he is told "ready"; tick it again after the install.** It replaces v1 (S717) and gathers what he, or a staff member, had to point out from 14 to 16-Dec. A new correction is added HERE, in its section, at the close of the session that earned it; no other paper holds these rules.

**The cost of not using it:** v1 was not ticked before Shivani's home went live. The next day needed five more kits (S1407, S1409, S1411, S1414, S1417).

---

## A · Before the mock-up
1. Read the person's own work list line by line, from **their own login**; what is done, doubled or not theirs comes off first. The owner's login shows other pages and other answers.
2. Ask the owner only for what no record holds: duty hours, who does what. Never a technical choice.
3. Ask every other project (board, one message) what it will show on this home: the fields, the words, the page behind each. **Their half is settled before the mock-up**, not after the install.
4. The portal login and the register name match (F-2208); their phone is joined for alerts, or a bar on the home joins it (F-2207, F-2213).
5. The mock-up stands beside the last home he approved, on canvas `M2RCeCApPEmLUaUe96GUxZ`, with the same parts in the same order. Only what differs is new. Built only on his FINAL; one home is cleared before the next is built.

## B · The look (his words)
6. **Most of the page without scrolling on the phone.** One line where one line does. No description lines, no legends.
7. Lists open **in place**, under their own line; what is only looked at sometimes is folded (Sanjeevni, WhatsApp, 'Aur').
8. **Two neighbouring cards never share a background.** Red is for missed calls and critical values only; yellow is an earlier day, with its date; blue-green is Subah ki entries; each band keeps its colour on every home.
9. Text is strengthened by a darker colour and a heavier weight, never by a new size.
10. Patients are narrow rows of one box: name and tag · Lab No. and date · tests and **the doctor, always**. A date is written once, as `14 Dec`.
11. 360 and 390 px wide, no sideways scroll; the laptop view if they use one.

## C · The words
12. Simple English the staff already use, in Roman letters: *balance, pehle se, baaki, late, Scan karein*. Not heavy Hinglish, not a translation. **The name is his:** "Purchase return", not "Dealer ka credit note"; "Agilus", not "SRL". The button, the row and the page it opens carry the same name.
13. **A button says what to do, never what has been done.** "Ho gaya" was read as *already done*. Use **"Tick karein"** → "Pakka?"; "Approve" → "Sure? Approve".
14. **A state is said once and counted once.** "1 baaki 1 late" was one line counted twice; it is "1 baaki (late)". The number in the banner equals the rows under it.
15. Nothing shown twice on one page. Nothing empty is drawn. Old items are folded into one line with their day.

## D · Every row and button
16. **A row opens its own job, not a general page** (F-2230). The doors come from one list: `morning_entry.LINES` through `home_foot.doors()`; Sanjeevni's from its `url_*` fields; the lab's from NK's.
17. A link is checked by **the page it lands on, from the login that taps it** — not by its status 200.
18. Work with no page of its own has its tick in the row: two taps, and the first goes back by itself after a few seconds.
19. No link to a page that is the owner's or Dr Bhawna's only. Every page opened has its way back; every notification opens its page.
20. **Who may act is decided per button.** Ranjit and Sukhveer see a critical value; only Dr Bhawna or the owner approves it.
21. The round trip is walked: sign in → home → old tiles → back → a page → back → log out → sign in. Old page and new are laid side by side; what the person had is there, or he has said it goes.

## E · The figures
22. **Every figure is compared with the page behind it** before he sees it, and again live.
23. A part that cannot be read says so; never a green tick for it.
24. What the person has just done shows within 30 seconds. **Ask where the figure is written:** some tables are rewritten every ten minutes (the X-ray day list), so a correct fix looks wrong until then. Wait for it, then read.
25. **"Late" or "missing" may be a wrong record, not undone work.** Read one real case to its end before the screen is corrected: the two "late" X-rays had been taken and sent; they lay in other patients' records.
26. **An ID typed by hand is checked against the name** (`xray_name_guard.py`). What does not match waits for a person; it is never filed on the ID alone.
27. **Read the live list itself, not only that it opens.** Twelve false critical values were on the homes while every check was green. A value without its unit is never judged.
28. A waiting alert ends by its own rule, written down with it: a corrected report printed again, or an approval. Never by the day changing.

## F · The owner's preview (`?as=`)
29. It never answers for HIM: lines that wait in the person's own name are not asked from his login; a tap keeps `?as=`, or first says what that login would see; no phone-alert bar (F-2231). `home_foot.preview()` does all three.
30. His preview is not their login. Read once from theirs; until then the close says "not seen from their own login".

## G · Alerts
31. The home renews the person's phone alert by itself (F-2232); the alarm reads the same source as the page; an alert goes to the one who does that work (F-2233, open).

## H · Building
32. One frame: a row in `HOMES` and three rows in `BARS` of `/root/portal/home_frame.py`, a module with `page(login, preview)` and `api(login, today)`. Shared pieces are in `home_foot.py`. A home that is nearly another's is **the same file with its own row in `WHO`**, not a copy.
33. A local name in the page's script never hides a helper (`var ag` hid `ag()` and emptied the lab card). Only drawing the page finds this.
34. Another project's fields are optional: the home works before they come and after. The names are agreed on the board; two homes that show the same thing change in the same kit.
35. The walk: every other login's answers equal, byte for byte; the old file goes red; each button tapped in a made-up browser; drawn at 360 and 390 px. A finding of one home is looked for in all the others **in the same kit**.
36. A test never leaves `__pycache__` in the repository (his publish refuses).
37. His corrections of one sitting go into **one** kit, with one publish and one line.

## I · Before "ready", and after the install
38. Tick A to H. What is not ticked is said to him in one line.
39. Live: the version, every figure against its page, every row's landing, the homes it shares code with, then the person's own login.

---

## What he had to say, and the line that now catches it

| his words (14 to 16-Dec) | line |
|---|---|
| no log out; no way back from the old tiles | 21 |
| rows open the wrong page; "incorrect data" in his preview | 16, 17, 29 |
| missed calls and Subah ki entries have the same background | 8 |
| "if ho gaya, then why write them like this?" · 6 baaki in the banner, 4 listed | 13, 14 |
| "why 1 baaki 1 late?" — and the X-rays were not late at all | 14, 24, 25, 26 |
| scans asked for papers that are not bills | 22, 3 |
| keep the doctor on patient cards | 10 |
| critical values also for the lab staff; "Approve", not "Called" | 20, 28, 13 |
| "purchase return is better name" | 12 |

---

## ALISHA — the start sheet (plan step p5; only on his word)

**Known (his words):** reception, beside Shivani; on duty from after 11 am to closing; largely Shivani's page, with the differences her hours bring; she calls the **lower** follow-up groups, not today's and not the grace period (D1477).

**What follows for her page — to be shown in the mock-up, not asked:**

| part | Shivani | Alisha |
|---|---|---|
| Call Console line | today's and the grace period | **her own groups' figures.** The door `/portal/console/staff/api/line` counts only today's and grace: it needs her groups (`call_groups` in `calls_staff.py`) |
| Missed calls | everybody's | the same |
| Subah ki entries | open work of the morning | she comes after 11: one line, and only what is still open |
| **Jaane se pehle (night)** | — | **her band:** the two Docterz reports (`reception.night_exports`) and the counter sheet (`reception.night_counter_sheet`), from the evening on. They are in the reception list today, with no place of their own on a home |
| Lab, Sanjeevni order, Scan, Slips, Purchase return | as live | the same parts, from the same file |
| 'Call again due' alert | goes to whoever is on duty | by group (F-2233), in the same kit |

**To settle with him at the mock-up, at most these two:** who closes the day when both are on duty · whether the Sanjeevni order card is hers too.
**To check first from her own login:** her tiles, her Check karein, her Day check name, her phone's alert.
**The change:** her row in `WHO` (`reception_home.py`), in `HOMES` and in the three `BARS`, her night band, the line's door. Her home's own switch beside Shivani's.

## SANDEEP, SURENDRA, VIKKY — after Alisha
Their pages have not been read from their own logins. They are lab staff: `staff_home.py` with their own rows; NK is asked first (line 3). The three phones still need one tap each for the alert.

## Where the homes stand (16-Dec, evening)

| home | file | state |
|---|---|---|
| Dr Bhawna | `bhawna_home.py` | live (S1414): Approve in two taps. Not yet used on a real value. |
| Sukhveer, Ranjit | `staff_home.py` | live (S1414): critical values seen, no button. Not read from their own logins since S1409. |
| Shavez | `shavez_home.py` | live (S1411). His round trip from his own login is still to be walked. |
| Shivani | `reception_home.py` | live (S1417), cleared by him 16-Dec; read from her login up to S1411. |
| Alisha, Sandeep, Surendra, Vikky | — | the old tiles. |

*Open, others':* Sanjeevni's page still says "Dealer ka credit note" (asked on the board) · NK's balance door says 14 where its page starts at 13 (F-2246) · Scan Purchase 420 px wide (the Scan App).
