# S1694_BACK_FORTH — the parent, S804, 27-Dec-2026 (carries S1695, Shavez's morning match)

**His words:** 13:28 "Shevz shd have proper page navigation back and forth … for my navigation also"; 13:30 "Back and forth flow shd be everywhere, please ensure"; 12:08 "make it shavez morning task, on his portal with proper navigation".

**What changes**
- `/root/portal/home_frame.py` e8d5e206 → TO: **Back · Home · Forward on every page.** His pages (finance, portal, register, ledger): a small pill at the foot-left. Staff: *Wapas · ⌂ · Aage* inside their own top bar (Dr Bhawna: Back / Forward). Forward shows only when there is a screen to go forward to; Back from the first screen goes home. The tab's trail is kept in the browser's session storage, paths only. Not inside a frame, not on paper. Switch: `/root/finance/_off/S1694`.
- `/root/portal/login_walk.py` 0c8d4b5e → TO: the 05:45 walk raises S3 *A page has no Back button* (so it stays fixed — the Scan App's pages will show here until that chat adds the strip).
- `/root/finance/aaj_seed.py` 3deb06a5 → TO: Shavez's line *Morning match: kal ka din band kijiye* ON; it opens the day itself (the page's own ‹ day › arrows kept).
- `/root/finance/clinic_money.py` a0064d19 → TO: a closed day sends a staff login back to *Aaj ka kaam* (a link, and by itself after 2.5 s).
- `claude_code_briefs/DUTY_MAP.json` v39 → v40 (with the publish): `[shavez.match_check]` counts clinic days from 26-Dec not yet closed; `[alisha.match_first_pass]` retired (reads 0). Open an hour after his punch → *Waiting on staff* (escalate.py's own cadence).

**Install:** his publish, then `publish S1694` in Termius. Finance, portal, register and the ledger restart (seconds each).
**Undo:** `bash /root/deploy/repo/deploy_kits/S1694_BACK_FORTH/install_S1694_BACK_FORTH.sh --undo` (the map stays v40).
**Proof:** walk_s1694 19/19 and walk_s1695 13/13 on the new files, the live ones red; S1687's 11/11 and S1674's 30/30 kept; the page taps walked in a real browser at the build, 19/19; the rendered owner and staff screens read by a fresh sub-agent.
