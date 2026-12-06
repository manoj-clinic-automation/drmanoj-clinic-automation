# S1111_FILM_DAY_TABLE — the film log by day and size, his wastage, a count is the morning's opening (the parent, S622, 06-Dec-2026)

The S620 plan K3 (S620_XRAY_PROC_PAGES_REVIEW_AND_PLAN v1.1), his rulings 08:33 IST and his OK 08:43 on mock-up v1.1
(https://claude.ai/artifact/U4hf4wjTds7xUSCUojT94X, boards "Film & stock" and "X-ray list").

## What he sees
- **X-rays › Film & stock** (https://followup.dr-manoj.in/finance/slips/xray?tab=film) opens on **Daily film consumption**: one row a
  day from the 1st to today, newest first — 8×10 / 11×14 billed (the slips), 8×10 / 11×14 wasted (his lines), the machine's reading on
  a counted morning (who, when), and on the morning a count opens, that span's gap `used − billed − wasted` worked out at the next
  count. A month foot: billed, wasted, counted N of M working mornings, days with a gap, films bought.
- **Wasted films — yours only**: day / size / films / why (repeat exposure · printer jam · blank / fogged · other), a list with a
  two-tap Void. His login only (xray_film's own owner test); audited; nothing deleted.
- The S981 count-to-count table folded below as **Machine check — count to count**, its difference net of wastage.
- **Morning counts saved**: a double tap (same day, same figures, same person, within a minute) is one line.
- The study-size pointer reads "X-rays › Prices & films per X-ray".
- The Excel (Download Excel) opens on a **Daily films** sheet; the old sheets follow.
- **Today**: the month card's machine figure only from spans that START this month; a span across the 1st is its own muted line
  ("… counted with November"); his wasted films beside it; "so far" the same; each size card has "Write wasted films".
- **X-ray list**: each day line adds "wasted n · machine 17 / 110 at 09:40" or "machine: not counted".
- **Income & costs**: a month with wastage carries "Films wasted — n films · Rs X at this year's cost per film" (information only —
  the films' money is already in the bills; the rate is the year's film rupees / films from the Scan App's own feed, in his browser).

## The count rule (K3e, his ruling 08:33)
A count saved on day D is D's opening figure, whatever the clock. late_count is never true; spans run count day to count day; nothing is
held back. "check" stays only for a span with a box load across more than 3 uncounted working mornings. 28-Nov, 30-Nov, 03-Dec are
ordinary mornings again (the figures are worked out afresh; no data rewritten). Staff see this too: the morning-count page's last span
now reads 03→04 used 1 / billed 1 (it was joined to 02→03).

## Files (the parent's own)
| file | FROM | change |
|---|---|---|
| /root/finance/xray_film.py | 75daa7b7 | one block appended: ensure (+xf_waste), late_count, spans (net of waste), log_spans, _gapw, _s981_daily, daily(), the waste door, log_page, _xlsx, init (Excel view) |
| /root/finance/xray_place.py | 57c9fe9e | five exact edits (_month_card / _month_so_far: spans that start this month; the straddle line; wasted) + one block (_size_card link, Income & costs line) |
| /root/finance/clinic_lists.py | b6a0e88a | one exact edit (the X-ray day line) + one block (_s1111_dayx) |
| /root/finance/xray_noslip.py | 7539343a | three exact edits: Shavez's desk card B (films over the slips) net of his wastage, its line naming the films he wrote off |
NEW table xf_waste (made on the first request). No crontab, no setting. clinic-finance restarted.

Readers of log_spans elsewhere (xray_noslip, month_read) now get the same spans (no late join; gaps net of wastage). month_log
(the staff log and month_read's gap days) still files a span under its END day; the daily table and Today count gap days by the day a
span starts — the two differ only for a span across the 1st.

## Proof
walk_s1111 20/20 on the 06-Dec copy (clock Sun 06-Dec 11:00; one read-only copy for both halves), control 1/20 red on the live code; mutants killed: no net (W08), card by
end day (W10), staff words (W09), late rule kept (W01/W03/W16b — K3e is held twice: late_count and log_spans; either alone holds it);
rehearsal 11/11 on a made-up root (dry, install, again, undo, install, undo, red at 5, kill at 4, no mount line, drifted FROM); a DRY
run through the real walk.

## Install
His publish (D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat), then on the server:
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1111kit && \cp -rp /root/deploy/repo/deploy_kits/S1111_FILM_DAY_TABLE /tmp/s1111kit && bash /tmp/s1111kit/install_S1111_FILM_DAY_TABLE.sh
Undo: bash /root/deploy/repo/deploy_kits/S1111_FILM_DAY_TABLE/install_S1111_FILM_DAY_TABLE.sh --undo

## Cold review (S622) — SAFE TO INSTALL, no MUST; SHOULDs built in
S1 his page shows one "days with a gap" (by the day a span starts) · S2 the Excel's daily sheet for his login only · S3 Shavez's card B
net of his wastage (xray_noslip.py added) · S4 staff's Hindi table says the wastage is taken out of Farq · S5 a double tap on Save
wastage writes one line · S6 both walk halves start from ONE copy; W06 follows the data (a double tap shown twice by the live code ->
one line here). The walk still names 02–04 Dec facts: if a slip or count of those days is changed before the install, [3/6] stops
and nothing is installed (safe; tell Claude). Nit: the void id must be ASCII digits.

Second look (S622): SAFE, no MUST. Built in: card B's second line names his wasted films (EN/HI, proven by a render on the copy); the log check also catches 'xray_noslip NOT mounted'. Left: the owner Excel's old Summary sheet counts gap days by end day (noted above).
