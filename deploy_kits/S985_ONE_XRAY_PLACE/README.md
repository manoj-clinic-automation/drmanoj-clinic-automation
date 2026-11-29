# S985_ONE_XRAY_PLACE — the owner's X-rays page (the parent, S549, 29-Nov-2026; D1120)

**His word:** 00:39 IST 29-Nov "Ok" on the X-ray screen (https://claude.ai/artifact/L3cSz1BeUtyfjnXSprnTaW) and on the old pages; 00:34 "film bills are scanned and fill in by themselves, some wait in the sorting desk"; 06:30 "find every X-ray page first" (A0 sweep: 66 items, nothing beyond the design he would see changed).

**What he gets:** one tile **X-rays** (Patients group) opening `https://followup.dr-manoj.in/finance/slips/xray` — Today · Film & stock · X-ray list · Costs · Prices & films per X-ray. Today: films left / days left / spare boxes / order line per size; the last counted morning (X-rays, films on the slips vs the machine, gap, who counted); Needs you (film bills waiting in the sorting desk, X-ray kinds with no film size, X-ray photos waiting > 7 days); the month so far. Each other tab is that page's own code under one header (byte-equal below the header in the walk). Costs frames the Scan App's own `/scanapp/xray` page, read only. The tile **X-ray & procedures** becomes **Procedures** (opens the procedures list).

**Old addresses:** his login only — `/finance/slips/film/log` → Film tab, `/finance/slips/lists/xray` → List tab, the query kept (month, saved banners). Dr Bhawna and staff see their film log and morning count exactly as before.

| file | FROM | TO |
|---|---|---|
| /root/finance/xray_film.py | 8f2f9080 (S981) | see TO_PINS.md5 — mounts xray_place (guarded); his /log → Film tab |
| /root/finance/clinic_lists.py | 58d754fb (S842) | his /lists/xray → List tab |
| /root/finance/xray_place.py | absent | NEW |
| /root/portal/portal.py | 9061ac17 | tiles: NEW 'X-rays'; 'X-ray & procedures' → 'Procedures' |

No table, no setting, no audit row. `finance_app.py` not touched (mounted from xray_film.init). The Scan App's `assets.db` read with `mode=ro`; no Scan App file changes. tile_grants.json not touched (Dr Bhawna's 'only' list keeps both tiles off her home).

**Install (one server line):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s985kit && \cp -rp /root/deploy/repo/deploy_kits/S985_ONE_XRAY_PLACE /tmp/s985kit && bash /tmp/s985kit/install_S985_ONE_XRAY_PLACE.sh
```
**Undo:** `bash /tmp/s985kit/install_S985_ONE_XRAY_PLACE.sh --undo`
