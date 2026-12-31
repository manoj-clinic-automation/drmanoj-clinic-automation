# S1771_OT_ALMIRAH_COUNT — the Scan App, session 826, 31-Dec-2026

**Why.** His 15:36: Shavez wants to enter the OT almirah and it is not opening for him. The OT store's count page drew the iron almirah only,
and its save door refused any left / middle / right shelf of the OT almirah (his own page has them since S1689). No line stood there.

**What changes.** A bar at the top of the count page, always in sight: which almirah one is standing at, लोहे वाली or OT वाली. Every line's
drawing follows it; the page remembers it. Saved as his own page saves it (`rack`, `L-T` … `R-L`).

**File.** `/root/assetapp/ot_count.py` ec4afe6d → TO.

**Proof.** `walk_s1771.py` (Shavez through a made-up portal; 27 other OT pages byte for byte; the live file red) and a real browser, 8 checks.

## Install (the owner, in Termius)
`publish S1771`

## Undo
`bash /root/deploy/repo/deploy_kits/S1771_OT_ALMIRAH_COUNT/undo_s1771.sh`

check: crawl -- no new address.
