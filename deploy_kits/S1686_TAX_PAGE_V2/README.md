# S1686_TAX_PAGE_V2 — the Income tax page, v2 (the parent, S800, 26-Dec-2026)

His word 21:03 IST ("very crude and difficult to read and navigate … make it proper and link it to the related pages") and his FINAL
21:24 on mock-up v4 (`https://claude.ai/artifact/P22wsFSwDGcrf9oCp5j1dw`; the plan `S799_TAX_PAGE_V2_PLAN`). On
https://followup.dr-manoj.in/finance/packs/tax, his login alone:

* **One header line** (deep-blue band): `⌂ Portal` · Income tax · Tax year · "Next: 15-Mar · n days · <state>" · `Pay on the IT site ↗` ·
  `e-Pay Tax ↗` · `Related pages ▾` — the grid of link cards (Month-end packs · Bank & card statements · Sanjeevni GST · Shavez's month
  checklist · Form 26AS / AIS · How it works; greyed "later": Accountants' Tally, the X-rays page). Only real addresses.
* **Advance tax — ONE table** for the three persons: 15-Jun · 15-Sep · 15-Dec · Next · 15-Mar (amber) · the two row buttons (`CA's figure`,
  `Mark paid`, the same dialogs and doors as before). A paid cell: `✓ paid` + date · amount · account; tap it for the challan or to undo
  (two taps). Paid-so-far in the header; "Needs you now" in the foot line. Last year's unpaid instalment stays as a red line under the name.
* **Accounts & the CA** — the 12 months Apr–Mar as tiles (received · with the CA · being asked · —); tap to mark or undo (two taps).
* **Returns filed · Tax documents · People & reminders** — each folded to one line; per person inside, each opening to its small table
  (the kept papers as links; the year grid with COUNTS — **a past year never says "0 of 4 paid", F-2495**; `Add the CA's zip ·
  Add one paper · Another year` in each person's row; the reminders-sent log).
* **How it works** folded at the end. Inter, cards, blue-bar section headers, uppercase column heads, dark-slate secondary text.

| file | from | to |
|---|---|---|
| /root/finance/income_tax.py | b829c4d2 (S1610) | see TO_PINS.md5 |

The page's HTML / JS only (`render` and its parts, `_shell`, CSS, JS) and `api/state`'s new fields (`needs`, `paid_total_p`, `next.state`,
`docs`, `itr`, `nudge_log`, `files.totals`, each strip entry's `ca_nudged`; `files_view` counts only for a past year). Every door
(`api/ca`, `api/paid`, `api/month`, `api/contact`, `api/upload`, `api/zip`, `api/itr`, `api/files`, `file/<id>`) and the 10:00 daily run are
byte-for-byte the S1610 code (walk W19 proves it function by function). No table, no crontab, no other file.

Proof: walk_s1686 21/21 on the TO (made-up database and papers, the clock pinned; W21 the LIVE-SHAPE read on a copy of the 26-Dec
finance.db in the device VM), control on the S1610 file red (1/7), 3 mutants each red on a different check; the page rendered at
1366 and 390 px and read three times by a fresh sub-agent against the nine rulings (the header one line, the table's buttons in view,
the Related grid inside the band, the phone's tables scroll with a cue); the installer rehearsed (12 cases).
**check: none** — the page is his alone; the doctor's `logins` check reads it.

Install: `publish S1686`, or after PUBLISH_ALL.bat:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1686_TAX_PAGE_V2/install_S1686_TAX_PAGE_V2.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1686_TAX_PAGE_V2/install_S1686_TAX_PAGE_V2.sh --undo`
