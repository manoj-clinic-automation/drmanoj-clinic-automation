# S1088_SALE_ON_SPINE — plan v2 step 2f: the sale money per item read from the one item list (Sanjeevni S609, 03-Dec-2026)

**His words:** OK on `S607_CONSOLIDATION_PLAN_v2` (09:24 IST 03-Dec) · "START" (20:44 IST 03-Dec, entry point START_HERE_SESSION_609).

| file | from → to | what |
|---|---|---|
| `/root/finance/sale_attribution.py` | 82b4f526 → TO | v2.0: a sale line's item from the evidence spine (`sp_sale_line.k20` by day/bill/line, else `item_name.key_of`); his 93 rulings found under the spine key of each ruled item's own spellings; a key with several marg items carries a ruling only when all agree (the old rule 2); the S229 spine's twin items for the sizes renamed on 10-Oct (386–396) count as the ruled item they are (rename memory, or the same words); `sale_line_discount` gains `k20`; no readable spine → the run refuses, the last tables stay. `marg_spine.Spine.resolve` no longer asked. |

No cron line, no service, no page changed. Its tables are read by nothing but the freshness pulse.

**Proof (VM, the 03-Dec copy + a spine built from the PC's MargArchive):** walk 11/11 — selftest 22/22; old and new build the same 2,280 bills / 11,225 lines / bill discount Rs 71,793.22; every line through the spine (0 with no key); no line loses his ruling; 11 twins, each one unruled S229 item → one ruled item; **9 lines differ, all on bills with a renamed size** (SHOULDER IMMOBILISE, KNEE IMMOBILISER M UNISON, L S BELT XL/XXL CONT GRAY — undecided before, now his 30%; one KNEE SUPPORT M HINGE line on the same bill moves Rs 0.66 in the spread); on a ruled line Rs 17,472.43 → Rs 20,274.21. Control on the live file red 10/11; two mutants killed (no twins → W05; first member's ruling → W01+W07). Rehearsal 9/9 on a made-up root.

**Not in this kit:** the S229 nightly build (`spine_cadence.py`, # S240_SANJEEVNI) stays ON — six other files still read its tables (`scan_register`, `hub_panels`, `item_check`, `purchase_app`, `marg_right`, `item_alias`) besides `spine_compare`; switching it off waits until they read the spine (step 5).

**Install:** his publish (`D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`) + one server line:
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1088kit && \cp -rp /root/deploy/repo/deploy_kits/S1088_SALE_ON_SPINE /tmp/s1088kit && bash /tmp/s1088kit/install_S1088_SALE_ON_SPINE.sh`
**Undo:** `bash /root/deploy/repo/deploy_kits/S1088_SALE_ON_SPINE/undo_s1088.sh`
