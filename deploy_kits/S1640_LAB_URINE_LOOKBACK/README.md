# S1640_LAB_URINE_LOOKBACK (NK Pathology, session 771, 26-Dec-2026) -- READ ONLY

His 06:51-07:02: DTH indoor patients (IPD paid, Ayushman, TPA) -- urine is booked and paid with the day's tests, its sample often comes a day or two
later and gets a new Lab No.; "go back further" than two weeks before the flow is built.
`urine_lookback_s1640.py` reads lab.db (every month it holds) and prints counts only: urine booked on an indoor bill, done on that bill or on a later Lab No.
of the same IPD (the gap in days; the later bill urine-only or not; its amount; the kind), by month, twelve examples by IPD last 4. Nothing is written but
its report, /root/deploy/S1640_lookback.txt; no service is touched; it need not be undone.
