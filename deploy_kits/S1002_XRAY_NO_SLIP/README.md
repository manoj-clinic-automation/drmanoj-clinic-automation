# S1002_XRAY_NO_SLIP — "X-ray hua, parchi nahi" on Shavez's slip desk (the parent, S562, 29-Nov-2026)

**His words (D1109, 28-Nov 13:10–13:42, "ok" on the six screens, FINAL) — screen 4:** during the day, not the next morning. A photo arriving in the X-ray folder with no X-ray slip that day makes a card on Shavez's desk, with Docterz's visit beside it so the patient is clear. One tap closes it: write the slip, Free X-ray (his word), or it belongs to another slip. Evening X-rays, whose photos come only the next afternoon, are caught next morning: the film log's morning count tells how many films the day used, and more films than X-ray slips plus Free X-rays makes one card.

**The screen:** `https://followup.dr-manoj.in/finance/slips/desk` — a box "X-ray hua, parchi nahi" (only when there is a card): "Aaj: X-ray photo N aayi · X-ray parchi M ki"; per patient: name · study · time, "Docterz: ID …1234, aaj OPD hua · X-ray ki parchi nahi", and **X-ray parchi likho** (puts the ID in the X-ray slip; the card goes when the slip is saved) · **Free X-ray** (not offered where Docterz billed the X-ray) · **Kisi aur parchi ka hai**. Next morning: "Kal (27-11): 1 film zyada lagi" / "Subah ki film ginti se: …" with **Film kharab / dobara li** · **Photo baad mein aayegi**.

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/parchi_desk.py | the parent | 7dfc0aab (S998) | one box on the desk, its two doors mounted (guarded: the desk as it was if the module fails) |
| /root/finance/xray_noslip.py | the parent | absent | NEW — the cards, the answers, one table (xray_noslip_answer) on first write |

**One answer, every list:** "Free X-ray" and "Kisi aur parchi ka hai" also close the same patient-day on his "X-ray hua, parchi nahi" list (nx:) and Shavez's Check karein (xb:), noted "Shavez desk (S1002)", in one transaction with the answer; on a Free X-ray a photo still waiting in the check folder is filed under the card's patient and explained as free (pg:). **Note for him:** a tap here closes the line on his own list too (the audit row and the note say who).

**His 31-Oct ruling** ("no reason is asked" on a film gap) is overtaken by his FINAL 28-Nov screens, which put two answers on the film card.

**Proof (device VM, the 29-Nov copy):** walk_s1002 34/34 on the TO (made-up photos, slips and film counts on future days of a copy, IDs made at run time; through the desk's own page and doors in Flask); the control on the FROM red (0/1); on 14 real days the box shows the two real no-slip X-rays of the month (14-Nov, 20-Nov) and no film card. Cold review + second look + a re-check of the fixes by sub-agents, every MUST fixed before placing.

**Install (any hour; seconds of clinic-finance restart):** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1002kit && \cp -rp /root/deploy/repo/deploy_kits/S1002_XRAY_NO_SLIP /tmp/s1002kit && bash /tmp/s1002kit/install_S1002_XRAY_NO_SLIP.sh`
**Undo:** `bash /tmp/s1002kit/install_S1002_XRAY_NO_SLIP.sh --undo` (the table stays, unread).
**Switch:** `XNS_ON=0` (portal config or the environment) hides the box.
**Known limits:** a card appears after reception's upload (mostly 17:00–19:00), not the minute the X-ray is taken; photos uploaded two or more days late never reach the box (Check karein still has them); a Free X-ray counts one film on the film card.
