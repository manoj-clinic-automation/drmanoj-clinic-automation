# S1566_DTH_STAFF_HOMES (NK Pathology, session 759, 23-Dec-2026; his 11:56 / 11:57)

*"Sandeep ... should see the lab module related to DTH work only. Scan purchase not needed there. And this is the old type of console ... His and Surender should be same ... This portal is not to be shown to them when they log in."*

* Sandeep and Surendra get the lab staff's own home (the one Sukhveer and Ranjit have) instead of the old tiles: their /portal opens `/finance/mine`.
* DTH work only: **DTH lab** (sample entry, `/finance/lab/dth`) and **Pending · report · discharge** (`/finance/lab/pending`), Aaj ka kaam, Meri attendance. **Subah ki list held** for the two (his 12:09); `"subah": True` in their rows gives it back. No NK lab card, no Scan Purchase, no Forms, and no link to the old tiles (his 12:06).
* Their old tiles (one tap away at the foot) lose Scan Purchase and Forms & Downloads too.

THE PARENT'S FILES, under PLANNED take_S759_kit2: `/root/portal/home_frame.py` ea1b7f10 (their two rows and bars) . `/root/finance/staff_home.py` 2c703a82 (their two rows, a `dth` flag; Sukhveer's and Ranjit's pages the same but for a hidden card) . `/root/portal/tile_grants.json` 50eca67a (two masks). No cron, table or setting.
Install: `publish S1566`. Undo: `bash install_S1566_DTH_STAFF_HOMES.sh --undo`. The lab staff's homes all off at once, as before: `touch /root/finance/_off/S1332`.
