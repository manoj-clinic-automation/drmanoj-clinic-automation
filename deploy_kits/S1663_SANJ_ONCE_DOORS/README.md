# S1663_SANJ_ONCE_DOORS — the pharmacy's money doors written once (Sanjeevni S769, 26-Dec-2026)

The parent's D10 review, item 1 (board `parent_S791_to_sanj_d10`, correcting `parent_S788_to_sanj_once`). Needs **S1659_ONCE_COVER** live.

* **One `once_save.cover()` line at each module's mount** (inside `init`, after its blueprint is registered; try/except — without
  once_save the doors work exactly as before). A save sent twice with the same key — a second press after the network dropped, the
  page's own retry — is written ONCE and the second send gets the first answer (`X-Once: replayed`); the same key with other details 409.
  A save with no key (agents, old pages, the doctor) works exactly as before.

| module | doors (anchored, browser-readable) | marks |
|---|---|---|
| hub_cash.py | `/finance/sanjeevni/api/day-entry`, `/day-entry/remove` | the door's address |
| darpan_kal.py | `/finance/darpan/kal/api/handover`, `/claim-answer` | the two addresses |
| darpan_app.py | `/finance/darpan/api/handover` | the address |
| stock_app.py | `/finance/stock/api/voucher`, `/pad/vouchers/<n>/make`, `/entered`, `/pad/commit`, `/pad/decide` | `"/api/voucher"` `"/api/pad/vouchers/"` `"/api/pad/commit"` `"/api/pad/decide"` |
| purchase_app.py | `/finance/purchase/api/order`, `/api/pay-verify` | `'/api/order'` `'/api/pay-verify'` |
| returns_desk.py | `/finance/returns/desk/api/slip`, `/slip/settle`, `/slip/void` | `API+'/slip` |

* **Darpan's two old pages** (`/finance/darpan/kal`, `/finance/darpan`) were sent by `send_file`, whose answer once_save never dresses;
  they are now sent as text (no-store), the same bytes. His home (`/finance/mine`) is dressed already (its text carries the marks).
* **Found, for the parent:** `finance_approvals.html` (the parent's page, where the owner adds day entries) is sent by `send_file`, so it
  never gets the key: the day-entry doors are covered, the page needs dressing on the parent's side (board line at the close).
  `/api/pad/commit` has no live page (stock_pad.html sits behind a redirect since S226) — covered for any sender's key.

Install (phone): `publish S1663` — or after PUBLISH_ALL.bat on the PC:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1663_SANJ_ONCE_DOORS/install_S1663_SANJ_ONCE_DOORS.sh`
About a minute. Restarts clinic-finance once (seconds). Undo: `bash /root/deploy/repo/deploy_kits/S1663_SANJ_ONCE_DOORS/undo_s1663.sh`.

**Proof (offline, Python 3.9, the 26-Dec copy):** `walk_s1663.py` — the real six modules mounted on a Flask app with the real once_save
(S1659), on a copy of finance.db, a guard refusing any other database: 50/50 (every door real and covered, nine neighbours not, the
browser's regex read by node alike, every page that saves to a door dressed, a day entry sent twice written once / other details 409 /
no key as before, the two pages' bytes unchanged). Control (the live files): 35 red — the double day entry written twice. Four mutants
all red. Installer rehearsed on a made-up root: dry, install, again, undo, red at [4/5] and [5/5], a Traceback in the log, a page 404,
drift STOP, once_save without cover() STOP — every red put back; no stray file, the lock released.

**check: once** (the parent's; it watches these doors from the install).
