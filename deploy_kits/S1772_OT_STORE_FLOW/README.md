# S1772_OT_STORE_FLOW — the Scan App, session 826, 31-Dec-2026

**Why.** His 15:36 (the OT store "is not very clear, flow is not good"); the mock-up of six screens FINAL at his 15:46 (D1784).

**What changes.** The OT store's new screens: a first screen with one search and four places; the almirah drawn as it stands, with "all correct
here"; one thing with its count, expiry (or split) and place; used in a case (patient, kits, our store or DTH pharmacy, one Save); stock came
(photo, lines, place); his page as four lists in English. The kits' two pages in the same look.
**Who sees it.** The owner at once. The team only while `ots.flow` is ON (the Switches card); it is installed OFF. The old pages stand behind
`?old=1`, his full page behind `?all=1`.

**Files.** NEW `/root/assetapp/ot_flow.py`; `/root/assetapp/asset_register.py` 5a94a60a → TO (one guarded mount block at its end). Tables of its
own: `otf_shelf`, `otf_once`. It writes stock through ot_store / ot_count / ot_cases' own functions.
**Differs from before.** A case saved here holds the patient's name only: no clinic ID, no type (his mock-up asks neither).

**Proof.** `walk_s1772.py` (29 checks on the real app, made-up root; the live files red) and a real browser, 26 checks, two phone sizes.

## Install (the owner, in Termius)
`publish S1772`

## Undo
`bash /root/deploy/repo/deploy_kits/S1772_OT_STORE_FLOW/undo_s1772.sh`

check: crawl -- new addresses /ot/store/place and /ot/store/thing/<id>, reached from /ot/store.
