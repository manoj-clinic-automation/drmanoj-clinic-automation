# S988_XRAY_INCOME_COSTS — the X-rays page's Income & costs tab (the parent, S551, 29-Nov-2026)

**His words:** 07:34 "where to see xray income and expenses together, monthly, cumulative, expandable, collapsed"; 07:36 "yes please"; 07:43 "mockups ok" (D1124; the screen: https://claude.ai/artifact/L3cSz1BeUtyfjnXSprnTaW#artboard-Income).

**What changes (display only, his X-rays page):** the Costs tab becomes **Income & costs** (`?tab=costs` kept). The year from April (a year picker once there is more than one), month by month, every month a closed row with X-rays · Income · Costs · Net · Running net, the running month open. Income = the X-ray list's own figures (fees on the slips + billed in Docterz only, less any radd line Docterz still bills); it begins 1-Oct-2026 with the list. Costs = the Scan App's own figures (films with the boxes per size, marked papers, service/AMC, batteries), read in his browser from ONE new read-only Scan App route `/scanapp/xray/api/fy` — never a second sum. The Scan App's own X-ray costs page stays below, closed.

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/xray_place.py | the parent | 07dc6007 (S987) | see TO_PINS.md5 |
| /root/assetapp/xray_costs.py | the Scan App (PLANNED on the board, D646) | 0a296116 | see TO_PINS.md5 — one function `api_fy` + one route, nothing else |

**Proof before placing (in the device VM, the 29-Nov copy):** S985's walk 35/35 and check_s987 6/6 on the new file; check_s988 14/14 (control red 2/14); js_s988 12/12 (the tab's browser script in jsdom on a made-up feed: costs, net, running net, year, sizes, the sign-in and missing-month roads; node is not on the server, so this one runs at build only); walk_s988_app 11/11 on the real Scan App with made-up rows (control red 3/11); S633's walk 11 green on old and new. **On the server the installer repeats** S985 / check_s987 / check_s988 on a copy of finance.db, walk_s988_app on a COPY of the real assets.db and on a fresh one, its control red, and S633's walk.

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s988kit && \cp -rp /root/deploy/repo/deploy_kits/S988_XRAY_INCOME_COSTS /tmp/s988kit && bash /tmp/s988kit/install_S988_XRAY_INCOME_COSTS.sh`
**Undo:** `bash /tmp/s988kit/install_S988_XRAY_INCOME_COSTS.sh --undo`
