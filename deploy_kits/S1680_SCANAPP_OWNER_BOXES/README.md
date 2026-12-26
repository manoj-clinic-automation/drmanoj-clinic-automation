# S1680_SCANAPP_OWNER_BOXES — the Scan App, session 794, 26-Dec-2026

**Why.** His Claude-app browser cannot answer the browser's own boxes — `confirm()` (yes/no), `prompt()` (type a word), `alert()` (a
notice): a scan-app button that asks one ("Void this issue?", "Take Digital X-ray off the list?") does nothing and says nothing for him.
The parent's S1661 answers them inside his finance, portal, register and ledger pages; its note `parent_S788_to_scanapp_popups`
offered the same for the scan app. **Decided:** take the parent's one helper (`home_frame.dialogs()`), not a page-by-page change
(~25 boxes across asset_register, stationery, sorting_desk, rm, procroom, batteries, asset_machine, clinic_papers, licences).

**What he sees** (his login only — the scan app's owner, the portal's doctor; Shavez, reception and every staff screen exactly as
before): a yes/no button turns yellow and a bar at the foot asks the question with **Yes, go ahead** / **Cancel** (or the same button
tapped again); type-a-word shows a text box in the bar; a notice shows its words in the bar. The house's two taps, as on his other pages.

**Files.** NEW `/root/assetapp/owner_boxes.py` (loads the parent's `/root/portal/home_frame.py` READ-ONLY by its path; one
`after_request`). `/root/assetapp/switches.py` 76e5721f → TO: one guarded block in `init` mounts it (fails → the app as before, one log
line). Restarts the scan app once. **Switch:** `touch /root/finance/_off/S1661` — the parent's, his pages as before everywhere, no restart.

**Proof.** `walk_s1680.py` 11/11 on the real app, made-up root: 656 probes — every GET page for the owner, Shavez, reception and no login,
some POST doors; every staff and no-login answer byte for byte as before; each of his 70 HTML pages as before plus exactly one script right
after `<body>`; his JSON, files, redirects and saves as before; route table and views as before; one after_request more; the switch off and
`home_frame.py` missing: every answer as before and the app loads. Control (`control_s1680.py`, the live switches.py) red; 4 mutants red.
In the session, his real stationery and batteries pages in jsdom: the first tap on "Void this issue?" / "Take … off the list?" shows the
bar with the question and sends nothing (before: nothing at all in his browser). Rehearsal on a made-up root.

## Install (the owner)
After the publish, on the phone: `publish S1680`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1680_SCANAPP_OWNER_BOXES/install_S1680_SCANAPP_OWNER_BOXES.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1680_SCANAPP_OWNER_BOXES/undo_s1680.sh`

check: crawl -- no address changes; the doctor's existing checks see the pages as before.
