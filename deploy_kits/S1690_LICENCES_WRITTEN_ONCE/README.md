# S1690_LICENCES_WRITTEN_ONCE — the Scan App, session 805, 27-Dec-2026

**Why.** Plan card c2d, tidy-up 4 of 8 (S724 kit 4). `licences.py` had grown by layers: five mount functions each calling the one
before, the licence page re-pointed four times through an `OLD` dict, `renewals_one.renew_item` wrapped the same way, the receipt
reader defined three times (the first never called), four helpers wrapped once each, two portal constants set twice.

**What he sees.** Nothing changes — the Licences list, every licence page, /renewals, the hourly vendor message and the 08:42 mail
answer exactly as before.

**Files.** `/root/assetapp/licences.py` 399d505e → TO (2,592 → 2,494 lines): the five mounts are one `_s1265_mount`, in the order they
ran, each part saying "NOT mounted" when the one before it did not, as before; the licence page is one chain by name, latest first
(S1285 → S1279 → S1273 → S1265 → the page `init` registered), `renew_item` the same chain; the `OLD` dict is gone (what it held has its
own name); `parse_receipt`, `receipt_note`, `keep_receipt`, `s1285_box` bound once (the earlier bodies under their `_pre1296` names; the
dead first `parse_receipt` removed); `NN_PORTAL`, `NN_PORTAL2` and `S1285_BOX` hold their final text where they are set. `VERSION`
unchanged (S1229); a new `FOLDED = "S1690"`. Every module attribute compared old vs new: 196 equal (every reader, template and
constant); the 25 that differ are the intended ones. Restarts the scan app once. No data step.

**Proof.** `walk_s1690.py` 12/12 on the real app, made-up root, frozen clock, run twice live and once folded: made-up licences of
every kind the layers added and the kits' own data steps; 494 answers — every GET of /licences and /renewals for his login, Shavez
(switch off and on), reception and no login; every POST door with fields for Shavez and him; the whole store after each step;
`renew_item` on a licence with every mark (the chain); the 08:42 list, the /renewals top, the hourly check, the receipt reader — byte
for byte as the live file's (no noise between the two live runs). The mount's other paths on a bare app (the S1265 template refused;
the mount called twice): the same words, rules and chain. Control (`control_s1690.py`: one carry dropped) red; `mut_s1690.py` 10/10
mutants red. The installer also runs the hourly vendor-message check (`licence_wa.py --check`) on his own data with the old file and
the folded one and refuses unless they read the same. Rehearsed on a made-up box-shaped root.

## Install (the owner)
After the publish, on the phone: `publish S1690`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1690_LICENCES_WRITTEN_ONCE/install_S1690_LICENCES_WRITTEN_ONCE.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1690_LICENCES_WRITTEN_ONCE/undo_s1690.sh`

check: crawl -- no address changes; the doctor's existing checks see the pages as before.
