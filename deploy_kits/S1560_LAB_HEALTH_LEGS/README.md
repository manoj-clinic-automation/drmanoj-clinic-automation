# S1560_LAB_HEALTH_LEGS -- clean-up step p13: the DTH laptop on the health page (the parent, S758, 23-Dec-2026)

F-2185: the DTH laptop's heartbeat was watched by nothing. NK's S744 asked for the lab on the 08:00 health mail too.
One file, configuration only (no code): `/root/finance/freshness_legs.json` 1af9d5a5 -> d774446c, two legs added under "Lab":

| leg | reads | red when |
|---|---|---|
| DTH laptop heartbeat | `/root/labdata/lab_heartbeat_dth.json`, `received_ts` | nothing for 50 hours (a first estimate: the laptop is opened when the DTH lab is worked; widen it if it cries wolf) |
| lab journey tick | `/root/labdata/journey_tick.log` | the log has not moved for 30 minutes (the tick runs every 2 minutes, day and night) |

- The 54 legs already there are byte for byte the same. Nothing is restarted; the page shows the two legs from the install's own run.
- Not added: the lab reader's log -- whether it writes a line on a quiet run is not known here (lab_reader.py is in no bundle: NK's S744 point 1).
- Proof: walk_s1560.sh, 13 green, on the 23-Dec bundle's own freshness.py; controls red; forced red at [4/5] and [5/5] put the old file back.
