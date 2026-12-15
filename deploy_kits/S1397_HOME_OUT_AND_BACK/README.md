# S1397_HOME_OUT_AND_BACK (the parent, S717, 15-Dec-2026)
**His words, 20:49.** On the new app the button at the bottom goes to the old tiles; there is no place to log out, and from the old tiles no way back to the new
page. **20:53** (through the NK chat, messages/nkpath_S709_activity_links): a tile 'Labmate activity' of its own on his portal, always there, and the same on
Dr Bhawna's home; the Command console's lab line stays as it is.
**Cause.** Log out stood only at the foot of the old tile page; the new homes were checked link by link, never as a round trip (in, across, back, out).
1. NEW `home_foot.py`: 'Saare tiles' and 'Log out' side by side at the foot of Shavez's, Sukhveer's, Ranjit's and Dr Bhawna's homes. Log out asks once more on the
   same button. In the owner's preview it does nothing.
2. `portal.py`: the old tiles of a login with a new home carry a fixed line '<- Naya home' ('My home' for Dr Bhawna). His own tile 'Labmate activity' stands in a
   section of its own, NK Pathology, outside the folders; carried by the doctor's role, tile_grants.json unchanged.
3. `bhawna_home.py`: the tile 'Labmate activity'; her bar on Physiotherapy; the owner's preview of a login without a new home says so (it drew her page).
4. `staff_register.py`: the Home bar for Dr Bhawna too. `staff_ledger.py`: '<- Portal' first in its menu, for everyone (it had no way back).
No data, no cron. Off: each home's own switch, as before.
Proof: walk_s1397.py 12/12 (control 3/12) on the real portal.py and homes with made-up sign-ins . the Log out button run offline (one tap asks, two go, five seconds
forget) . pictures at 390 px, no sideways scroll . the ledger's menu read for its three roles . rehearsal dry / install / again / undo / red4 / red5 / drift.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1397_HOME_OUT_AND_BACK/install_S1397_HOME_OUT_AND_BACK.sh
