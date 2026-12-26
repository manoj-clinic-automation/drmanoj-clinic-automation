# S1674_LOGIN_WALK_CALIBRATE — the parent, S792, 26-Dec-2026 (START_HERE_792 item 3b)

The login walk (S1655) calibrated from its first run (17:11 IST, 37 findings, each read against the code that served it):

| first-run finding | count | the truth | now |
|---|---|---|---|
| /finance/subah, /scanapp/rm "does not open" | 10 | links inside a script, drawn only for the logins they are for | markup links only |
| /portal/go/call-tracker "sent elsewhere" | 3 | hands over to the Apps Script tracker | an off-host hand-over opens |
| /portal/booking "empty" | 2 | the page draws its text with its own script | a script-drawn page is not empty |
| owner-only packs pages "answer" amir | 3 | the gate sent amir to the portal, which sent him to HIS home /finance/amir | answered only by that page; a login's own home known |
| /finance/stockmatch "back to home" (alisha, shivani) | 2 | counting not switched on for them — by design | config `home_by_design` |
| "writes on open" | 8 | most were a busy database written by its own jobs | believed on a second open with a still second; the learned list re-tested |
| bhawna's masks of retired tiles; parvesh's grant | 4 | a mask of a gone tile hides nothing; a switched-off login opens nothing | not findings |
| reception /register/me, /register/review refused | 2 | REAL — the shared login has no staff row | tile_grants.json v60 masks both for reception |
| arjundev /register/me refused | 1 | REAL — no staff-register row behind the login | stays S2 |
| shavez /finance/lab/balances, sukhveer /finance/lab/dth refused | 2 | REAL — NK's message links to a page that refuses its reader | stays S2, NK's |

Severities from now: an owner-only page answering a staff login S1 · a staff login's page failing on the server (5xx, traceback) S1 ·
any other tile that does not open S2 · writes / grants S3. `calibrated: true`.

Files: `/root/portal/login_walk.py` f371c865 → TO · `login_walk_config.json` 05ff1764 → TO · `tile_grants.json` 4cc5531e → TO (v60).
**Proof:** walk_s1674 30/30 (S1655's 21 cases, W02/W04/W07/W09 moved to the calibrated rules, + N01–N09); the live file red (20/30);
a planted gate hole red. S1655's own walk now fails exactly W02/W04/W07/W09 — superseded here, by design. Rehearsal 13 cases.
**Install:** `publish S1674` — or after the double-click:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1674_LOGIN_WALK_CALIBRATE/install_S1674_LOGIN_WALK_CALIBRATE.sh`
**check: logins** (the Doctor card's row).
