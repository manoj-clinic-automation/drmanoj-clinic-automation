# S1675_STAFF_HOME_LINKS — the parent, S792, 26-Dec-2026

From the calibrated login walk (17:37) and NK S790's answer (`messages/nk_to_parent_S792_answers`: in all four refusals the LINK was wrong, the page's access right).

- `/root/finance/staff_home.py` 3d960d72 → TO: the lab homes' **Centres / DTH row** and **DTH card** are sent only to the logins whose
  settings show them. They were in every lab home's markup, hidden — so Sukhveer's page carried `/finance/lab/c` and `/finance/lab/dth`,
  Sandeep's `/finance/lab/c`, pages they can never open. Nothing anyone sees changes.
- `/root/finance/shavez_home.py` 1577f02b → TO: Shavez's NK **Balance baaki** link starts at his own tab `/finance/lab/r/balance`
  (it started at the owner's `/finance/lab/balances` until the balance line answered).

**Proof:** walk_s1675 11/11, the live files red (4/11); rehearsal 12 cases. Restarts clinic-finance (healthz 200), then renders the placed pages on the box.
**Install:** `publish S1675` — or after the double-click:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1675_STAFF_HOME_LINKS/install_S1675_STAFF_HOME_LINKS.sh`
**check: logins** (the four refusals close at the next walk, 05:45).
