# S668 — The Labmate study: how the lab's data really behaves (NK Pathology, 10-Dec-2026)

*Owner: the NK Pathology chat. Status: STUDY OF RECORD for the journey build (mock-up v6, then reception → lab → Dr Bhawna). Basis: read-only job `20261210T061652_j_study_S668.py` run on the lab PC 06:26–06:27 IST 10-Dec (agent S655.3, 80 s, exit 0) on a copy of `E:\Labmate982\Lab.mdb` — 7,552 bills, 10-Jul-2023 to 09-Dec-2026. Numbers are counts only; no patient name, number or ID was read or printed. "Last 60 days" = 11-Oct to 09-Dec-2026, 710 bills. Output: Drive `FromLab\results\20261210T061652_j_study_S668.py.out.txt`; job and output copy in `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S668\study\`.*

## 1 · The short version — what the screens must live with

1. **A Lab No. is not unique by itself.** The daily series restarts at 1 every morning (first number of the day was 1 on all 60 days; the day's last number is 10 on a median day, 22 at most). The 8000-series restarts at 8001 **every month** (8001–8022 Apr, 8001–8017 May … 8001–8076 Dec). The 7000-series is rare (5 entries in Dec, 1–3 a month before). Labmate marks the series in its own `type` column (Type1 = daily, Type9 = 8000s, Type8 = 7000s). **The key is date + series + Lab No.** No gaps and no repeats were found in the daily series on any of the 60 days — the staff number cleanly.
2. **Labmate's "company" is not the origin.** The collection-centre patients are booked under **1 NKP** with the centre's doctor as "referred by" (Dr Bhatia 39, Dr Renuka 29, Dr Anju 25, Dr Mehta 16 of 371 NKP bills); the company "COLLECTION CENTRE" was used once in three years. The booking-slip number (his ranges) is the only reliable origin — as the rules already say.
3. **DTH "balance" is not money due.** DTH OPD 98 %, DTH IPD 92 %, Cashless 85 %, Ayushman 52 % of bills carry a balance; receipts against DTH work in 60 days: Rs 730. All-time, 3,356 bills show Rs 35.6 lakh "open" — a billing-to-DTH figure. The reception screen checks payment for **1 NKP only** (25 of 371 NKP bills, 7 %, had a balance; 21 of them older than a week).
4. **The IPD number is typed a dozen ways.** In Ref. No (`oth_refno`): Ayushman 49 % filled, with prefixes IPD / IPD NO / IPDN and once no digit at all; DTH IPD 86 % (IPD, R, RNO); Cashless 77 %; **DTH OPD 95 %, but with the DTH registration number (R- / RNO-), not an IPD number.** The server must read the digits out of any of these and keep the raw text. Half the Ayushman entries carry no number — the morning list earns its place.
5. **One IPD number under two companies: 5 cases in 60 days** (Ayushman ↔ DTH IPD 3, NKP ↔ IPD 1, NKP ↔ Ayushman 1) — a patient moved from cash to the scheme mid-stay, or a mis-keyed company. The discharge step must gather an admission's tests **across companies**, by the IPD number.
6. **Admissions across days are real but short:** Ayushman 15 IPD numbers seen on 2+ days (stay median 5 days, longest 9, usually 2 entries); DTH IPD 4 (3 days); Cashless 2 (4 days). The discharge compare (slip vs Labmate) spans at most ~9 days.
7. **"Money changed after entry" is normal, not a signal.** Labmate writes the first log row (A) before tests and discount are keyed, then M: 614 of ~713 bills "changed" after first entry — the commonest life of a bill is A, M, P, SR. **The real signal is an edit after the first print: 79 bills in 60 days**, plus 3 deletions (D) and 96 receipt actions (RA). The owner's activity page compares against the first-print state, not the first row.
8. **Reprints do not appear as a second P.** The patient table says 211 bills were reprinted; the log shows only 6 bills with two P rows and 155 **DP** rows — DP is almost certainly the reprint (duplicate print). To be confirmed with the Labmate engineer before the page counts it.
9. **The promised time is meaningless.** `DeliveryDateTime` is the entry day itself on 699 of 710 bills, so 677 "reported after the promised time" means nothing. "Late" is ours to define (e.g. not printed by a set hour, or by the day's end).
10. **Reporting = printing.** Reported → first print is 0 minutes for every company (median, p75, p90): the print is the act of reporting. Entry → print: all median 31 min; DTH OPD 22 min (p90 91 min); Ayushman 12 min; DTH IPD 37 min; **1 NKP 40 min but p90 12.6 h** (the next-morning reports); Cashless 103 min. 59 bills reported on a later day; 24 never printed; 14 unreported and older than 2 days; 9 printed-never cases older than 2 days. These are the lab's pending list.
11. **The day has two peaks:** entries 12:00–15:00 (427 of 710) and again 19:00–21:00 (110) — NKP's evening OPD; DTH's work is mostly 11:00–17:00. Saturday is double (190) — the Ayushman camp: one day had **76** Ayushman entries (median 2). The reception screen must take a camp day as easily as a 10-patient day.
12. **Cancellation is never used** (1 in three years); urgent flag never used (0); wrong entries are edited or, rarely, deleted. So a bill's company, name or tests can change after our first copy of it — the server re-reads every bill on every copy (as the 15-minute copy already does by content), and "urgent" comes only from our screen.
13. **Receipts live in two places.** The receipt table has 96 rows in 60 days (all NKP, all mode code 8), against 371 NKP bills: most payments are recorded only in the bill's own receipt / balance columns. Reception's payment check uses the bill (net, receipt, bal), not the receipt table. Discount is routine: 252 of 371 NKP bills (68 %), Rs 1.61 lakh in 60 days, mostly 20–49 %; 18 bills at 100 %.
14. **Clinic ID:** 142 of 371 NKP bills (38 %), all in brackets; none on DTH bills. Req. No (the slip number): 4 NKP bills — it began 08-Dec. Same name twice on one day: 34 (28 within a company) — family members and repeat samples; never a reason to merge.
15. **One login does everything:** AAR 697 of 710 bills and 3,685 of 3,776 log rows; BHA 13 bills; one PC (LABPC) since July (the second PC, DESKTOP_GG73LTC, carried half the work until June). Per-person activity needs own logins — already his decision to make.
16. **The profile names are not in `TEST`.** The top booked items print as codes G02, G08, G06, G03 (packages/profiles); "COMMENT" is booked on 644 of 710 bills (a comment line on nearly every bill); urine routine appears as 20 sub-items. The masters page needs the profile-name table (next read job). A bill carries a median of 5 items, p90 24, max 45.

## 2 · The lab in numbers (last 60 days, 710 bills, 12 a day)

| Kind | Bills | Share | Days seen | Median / busiest day | Net Rs | Received Rs | Balance Rs | Ref. No filled | Discounted |
|---|---|---|---|---|---|---|---|---|---|
| 1 NKP (walk-in + collection centres) | 371 | 52 % | 58 | 7 / 16 | 4,42,700 | 4,12,980 | 29,720 | 1 % | 68 % |
| DTH Ayushman | 194 | 27 % | 50 | 2 / 76 | 86,000 | 30 | 85,970 | 49 % | 7 % |
| DTH IPD (cash) | 72 | 10 % | 41 | 1 / 4 | 82,250 | 0 | 82,250 | 86 % | 0 |
| DTH OPD | 60 | 8 % | 37 | 1 / 5 | 63,750 | 700 | 63,050 | 95 % (R-number) | 7 % |
| DTH Cashless / TPA | 13 | 2 % | 10 | 1 / 3 | 17,700 | 0 | 17,700 | 77 % | 0 |

Referrals: NKP — Dr Manoj 158, self 40, Dr Bhatia 39, Dr Renuka 29, Dr Anju 25, Dr Mehta 16. DTH — Dr Hora 135 across kinds, Dr Romi 70 (Ayushman, spelt three ways), Dr Tomer 40 (mostly OPD), Dr Harish Gupta 41, Dr Sujoy Mukherjee 27.

Monthly volume: Jul 524 · Aug 586 · Sep 664 · Oct 408 · Nov 273 · Dec (9 days) 160. The fall in Oct–Nov is the Ayushman series going quiet (8000-series: 165 in Sep, 1 in Oct, 0 in Nov, 78 in Dec) — for his knowledge, not a screen matter.

## 3 · What this changes in the build (for mock-up v6)

- **Reception:** the Lab No. field is series-aware (daily / 7000 / 8000) and the record key is date + series + number; the slip number sets the origin; payment check only for NKP; a camp mode (many Ayushman entries, one scheme, one doctor) that takes a batch without a slip each.
- **Lab:** the pending list is "entered, not printed" with age, not Labmate's promised time; "printed" is the report-ready event; reprint shown from DP once the engineer confirms.
- **Dr Bhawna / owner:** edits after first print, deletions, receipt actions — compared against the first-print state; per login and per PC until own logins exist.
- **Server (reader):** read the IPD/R number's digits from any spelling and keep the text; treat a bill as mutable on every copy; gather an admission across companies.
- **Masters:** the profile-name table joins TEST before the rate card can show names.

## 4 · What the job did not settle (next read-only jobs, no build)

- The meaning of DP, SR, MR, BR, RM, DR, RC in `Lab_moniter` — proven on money columns, confirmed with the engineer.
- The profile/package table (names for G02, G03, G06, G08 …).
- Mode code 8 in receipts (cash?) and whether any other mode is ever used.
- Whether the 7000-series is meant for Ayushman (Dec: 5) or is a stray (Apr, Sep: NKP) — his word, since the entry point says Ayushman 7001+.

*Written at S668, 10-Dec-2026 ~06:4x IST, from the live job's counts. The S666 job's table lookup was case-sensitive and never read `Lab_moniter` or `TEST`; fixed in `j_study_S668.py` (md5 dc9f0830).*
