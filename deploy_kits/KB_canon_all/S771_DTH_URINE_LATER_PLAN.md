# DTH indoor urine done on a later day — findings and build plan (S771, 26-Dec-2026)

**His ask (06:51–07:02):** for DTH admitted patients (IPD paid, Ayushman, TPA), urine is booked and paid with the day's tests but the sample often comes a day or two later and gets a new Lab No. Make provision, staff-friendly: the urine's date stays current and the money is not affected. DTH staff and reception never fill money fields for indoor patients. The DTH app entry is not always made, so reception can be the only entry point.

## What the look-back found (S1640_LAB_URINE_LOOKBACK, read only, 26-Dec 07:08 IST)

Labmate's bills on the lab PC, 11-Jul-2023 to 25-Dec-2026: **3,739 indoor bills** (Ayushman 1,640 · IPD paid 1,304 · TPA 795).

| | count |
|---|---|
| Urine booked on an indoor bill | 812 |
| … its values on that same bill | 541 |
| … no values on that bill | 278 |
| … of those, urine on a later Lab No. of the same IPD within 14 days | **43** |
| … of those, no later urine found | 235 |

- **Gap:** same day 1 · **1 day 31** · 2 days 4 · 3 days 4 · 4–7 days 3. None after 7 days.
- **The later bill always carries other tests too** (43 of 43). It is the patient's next day's tests with the urine added, never a urine-only bill.
- **The later bill's amount:** Rs 0 in 19 cases, more than 0 in 24. Whether the urine itself is charged again on the later bill is not yet known: that needs test-by-test amounts.
- **The kind changes in 14 of 43** (e.g. IPD paid to Ayushman or TPA during the stay), so matching must be by IPD number across all three kinds.
- About 2–3 a month in recent months.
- **The 235** (urine booked, no values on the bill, no later urine found): **his word 07:12, not needed** — not analysed, not built for.

## The flow to build (decisions taken)

1. **Pending urine.** The app marks "Urine pending" on an IPD when an indoor bill books urine and has no urine values, or when the lab's hand-over says one test is still to come. It shows on the DTH staff screen, reception's DTH tab and Dr Bhawna's list.
2. **DTH staff (when they use the app):** the IPD card shows "Urine pending · Lab No. X · date". One tap, "Urine sample taken", and the sample goes to NK as usual. No money anywhere.
3. **NK reception:**
   - Normal case: under "रास्ते में" the card reads "IPD …1234 · Urine of Lab No. X". The receptionist taps "आ गए → Lab No.", types the new Labmate Lab No. and saves.
   - Only reception enters it: the form for that IPD asks once, "Urine pending from Lab No. X (date). Is this that urine?" with Yes / No.
4. **Labmate:** as now. The new Lab No. is dated today and carries the day's other tests plus the urine.
5. **The app links only the urine line** of the later Lab No. to the booking-day bill. It matches on the same IPD (any of the three kinds), within 7 days, the later bill holding urine. The rest of the later bill is that day's own work.
6. **Money:** the urine is counted once, on the booking-day bill, in the DTH account, the month work and the day report. If the later bill charges the urine again, it is shown as a difference for the lab to correct in Labmate. Labmate is never written.
7. **Never came:** after 3 days a reminder goes to the DTH staff and appears on Dr Bhawna's list. After 7 days the case shows as "urine booked, not done".

## After the build: watched automatically (his 07:12)

"This needs to be monitored closely automatically for any errors or issues." Under D1659 the watching is the clinic doctor's (the parent's). At the build's close, NK posts on the board for the parent the things to watch:
- a later urine Lab No. left unlinked (same IPD, urine, within 7 days, no link)
- a link made to the wrong bill (kind or IPD mismatch)
- urine charged twice (the booking-day bill and the later bill both carry the urine amount)
- "Urine pending" older than 7 days
- the new screens' errors (reception's question, the DTH tap)

The feature's own 3-day reminder to the staff and Dr Bhawna stays in the build.

**Where:** a fresh NK Pathology session (his 07:12 question; decided: fresh, as S771 had run long), from this plan.

## Files (NK's own, plus PLANNED lines where another project's)

lab_collect.py (DTH screen tap, रास्ते में card), lab_journey_web.py (reception's question; **changed by the parent's S1620_LAB_BUSY_ANSWER on 25-Dec: rebuild on the newest bundle's bytes**), lab_journey.py (pending urine, the link), lab_day_report.py / lab_month / DTH account (urine counted once). A walk over made-up data, including an IPD whose kind changes and a later bill with other tests.
