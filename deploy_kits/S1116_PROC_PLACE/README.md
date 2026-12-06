# S1116_PROC_PLACE — his Procedures in one place (the parent, S622, 06-Dec-2026)

The S620 plan v1.1, K2 (his OK 08:43 IST on mock-up v1.1: "Procedures — becomes one place (3 tabs)").

**What he gets.** `https://followup.dr-manoj.in/finance/slips/proc` — his login only — three tabs under one header:

- **List** (opens): his procedure list as it is today (month or range, search, Excel, kinds), drawn inside by its own code; above it a
  month strip — each month from 1-Oct-2026: procedures · fees · casts & slabs · ILI · dressings · Docterz only — from the list's own
  `rows_for()` / `summary()` (one reader, never a second sum). A month opens the list on that month.
- **Prices & consumables**: his rate page's procedure half (owner_sheets), drawn inside by its own code; the X-ray half hidden here (it
  is on X-rays › Prices). A save made without JavaScript comes back to this tab (one after-request hook on the sheets' POSTs marked
  `from=pp`); with JavaScript the sheets answer in place, as always.
- **Procedure room**: the Scan App's own six tiles for the month (spent, procedure revenue, procedures done, Fibrecast in stock, waiting
  for you, the morning screen), read **in his browser** from the Scan App's own page `/scanapp/procroom` (`#s831tiles a[data-t]`), each
  opening the Procedure room at its place; a card to Shavez's morning screen (`/scanapp/procroom/morning`). Nothing is worked out on
  the server and no Scan App file or database is read there. If the page cannot be read, the card says so and links it.

The old address `/finance/slips/lists/proc` sends HIM there (query kept). His **Procedures** tile opens the place and reads
"List · prices & consumables · procedure room" (display only, his login). Staff pages and homes untouched.

**Files (the parent's).** `/root/finance/clinic_lists.py` 46efe805 → e754fd5a (one redirect line beside the X-ray one + one block
appended that mounts the page) · NEW `/root/finance/proc_place.py` 58ee11cc · `/root/portal/portal.py` a092b105 → 5421ed9d (one block
before `__main__`). `owner_sheets.py`, every Scan App file, every table, crontab and setting untouched. clinic-finance and clinic-portal
restart (seconds).

**Install (the VPS, one line):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1116kit && \cp -rp /root/deploy/repo/deploy_kits/S1116_PROC_PLACE /tmp/s1116kit && bash /tmp/s1116kit/install_S1116_PROC_PLACE.sh
```
`DRY=1` runs [1]–[3] only. Undo: `bash /root/deploy/repo/deploy_kits/S1116_PROC_PLACE/install_S1116_PROC_PLACE.sh --undo`.

**Proof (device VM, 06-Dec copy, clock 06-Dec 11:00 IST).** `walk_s1116.py` 18/18 (the real portal + the real list, rate page and X-rays
page on a copy, a stub of the front gate); control (the live code) red 3/18; mutants killed (the redirect, the save hook, the hook's
sheets-only guard, the strip's month bounds, the strip's fees). `js_s1116.py` 8/8 — the room card's script in jsdom against the Scan App's
own tile markup (rendered from procroom.py's template): six tiles, links, Fibrecast red, markup in a figure shown as text, the Scan App's
own month named when its clock differs, three failures and a 12-second timeout each saying so (VM only: needs jsdom).
`rehearse_s1116.sh` on a made-up root 10/10. Cold review SAFE (4 SHOULD + NITs built in) · second look SAFE (3 SHOULD + NITs built in).

**Ground.** Installs on S1110 (portal.py a092b105) and S1111 (clinic_lists.py 46efe805) — both live since 06-Dec 09:51 / 10:09 IST;
[2/6] stops cleanly on any other bytes. The strip shows the last 12 months; older months stay on the list's own month picker.

**To the Scan App (told at the close):** the Procedures place reads `/scanapp/procroom`'s `#s831tiles` tiles (`a[data-t]` with `.tl`,
`.tb`, `.ts`, `[data-fib]`) in his browser — keep those ids or tell the parent; nothing else of yours is read.

No patient name, number or clinic ID in this kit (F-185).
