# S1668_GENSET_RM_TOTAL — the Scan App, session 789, 26-Dec-2026

**F-2106(a).** A machine's page has a totals line under its top block — "Spent since ₹N on N repairs/services". It counted only
Service-log rows, so the genset read **₹0** while its R&M job of Rs 5,200 showed in the R&M block on the same page.

## What changes
`/root/assetapp/asset_machine.py` 2effeec5 → **47f9bf05**, one counted edit in `totals_line`: the machine's R&M jobs are added — the
same rows and amounts its R&M block shows (`rm.jobs`, not voided, made on THIS machine), only for a login that may see R&M (the owner;
Shavez while R&M is on, never an "MK" job). If R&M is not running, the line is exactly as before. The words stay as they were.

## Proof (`walk_s1668.py`)
The real app on a made-up assets.db: the genset with a Rs 800 service log and a Rs 5,200 job reads "Spent since ₹6,000 on 2
repairs/services"; a voided job, another machine's job and a job of an earlier machine with the same id are not counted; an MK job
counts for the owner, not for Shavez; Shavez with R&M off sees the service log alone; the printer counts only its own Rs 700 job.
6/6 green; the control (the live file) 4 red. S1654's walk (S1415's checks inside) 29/29 green on the new file.

## Install (the owner)
After the publish, on the phone: `publish S1668`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1668_GENSET_RM_TOTAL/install_S1668_GENSET_RM_TOTAL.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1668_GENSET_RM_TOTAL/undo_s1668.sh`

check: none -- no new door; the machine pages show the R&M spend in their totals.
