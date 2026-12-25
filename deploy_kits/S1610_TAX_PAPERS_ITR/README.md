# S1610_TAX_PAPERS_ITR — the CA's papers filed, and the returns (the parent, S767, 25-Dec-2026)

His word 09:38 IST ("Yes") to: file the CA's three zips of papers; a reminder for the returns. On
https://followup.dr-manoj.in/finance/packs/tax:

* **Add the CA's zip** (in Tax files): pick a zip; every paper is filed into its person (HUF / Bhawna / Manoj from the folder and
  file names), year (the folder's "FY 23-24", "TY 26-27", "FY 2026-27"; else the name's "AY 24-25" = FY 2023-24) and kind
  (ADV TAX → Advance tax paid · SAT → Self-assessment · 26AS / AIS → 26AS / AIS · ITR ACK / ITR FULL → ITR filed + ack · COMP /
  COMPUTATION → Computation · NOTICE / ORDER / INTIMATION → Notices). A paper already kept under the same name is skipped, so a zip
  can be sent again safely; anything it cannot place is listed with why. Up to 150 MB. His three zips: 25 + 29 + 27 = 81 papers,
  all placed (tried on a copy of the 25-Dec database).
* The table now carries a row for every older year that holds papers (2023-24, 2024-25).
* **Returns — FY 2025-26** card: each person Filed (the acknowledgement kept, or "Mark filed" with the date — two taps to take back),
  not filed yet, or NOT FILED after the due date. All three file ITR-3, no audit (the AY 2026-27 acknowledgements): due 31 August
  (Finance Act 2026), a late return to 31 December.
* **The returns' nudges**, in the existing 10:00 run, from the FY 2026-27 returns on (2025-26 was filed 26-Aug-2026): the CA on 1-Jul,
  1-Aug, 15-Aug, then daily from 25-Aug (and after the due date to 31-Dec); him daily from 25-Aug; stops for a person once marked
  filed or the acknowledgement is kept. The advance-tax nudges are unchanged.

| file | from | to |
|---|---|---|
| /root/finance/income_tax.py | 7e26b62e (S1319) | see TO_PINS.md5 |

One new table tax_itr in finance.db (made at the first request). No crontab or other file changes.
Proof: walk_s1610 22/22 (S1319's walk inside it, 9/10 with only its version-name check, which runs S1280's 24/24), control on
S1319's file red; the page driven at 1366/1920/390 px, empty and filled (45/45); a sub-agent look (wrapping of a long message,
the year kept in one piece, the late wording: fixed); installer rehearsed.

Install: `publish S1610`, or after PUBLISH_ALL.bat:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1610_TAX_PAPERS_ITR/install_S1610_TAX_PAPERS_ITR.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1610_TAX_PAPERS_ITR/install_S1610_TAX_PAPERS_ITR.sh --undo`
