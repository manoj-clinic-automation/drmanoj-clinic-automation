# START HERE — SESSION 700 — the Scan App chat (RESERVED at the S696 close, 14-Dec-2026, night)

*Written by the Scan App chat's S696 close (Opus 5.5, full EOS). The entry point of **the Scan App chat**. Custom instructions: `COMMON_START_HERE_PROMPT_v1_1`; the open `OPEN_ROUTINE_v1_1.md`; the close `CLOSE_ROUTINE_v1.md`; every kit `BUILD_NORM_v1.md`.*

## 0 · The open

1. **700 is RESERVED** — take it on `board/_numbers` as the first act (a short merge key).
2. **A write that moves a counter is pinned only to a version that came back from a READ of `board/_numbers`** (F-2125, F-2134). The document is large (~250 KB): probe with `db_query` filters that return nothing when unchanged; a refused key-only merge gives the current version.
3. Connections · the day page (`day_open.py --read` only when the page is not today's; re-run after a publish) · the canon gate (re-read each FAILED line: F-1940) · the last publish landed.
4. **Pins — DECLARED-PENDING:** `/root/assetapp/licences.py` **399d505e** (S1296, installed 01:52 14-Dec — the first bundle after it) · `due_door.py` d00f29cf · `licence_wa.py` 161e0c23 (14-Dec bundle); carried: `staff_jobs.py` 62747d09 · `scanapp_home.py` 5351b445 · `stationery.py` 53aaeb25 · `renewals_one.py` a5bc512f. Confirm each against the bundle.
5. Messages: `messages/scanapp_S677_parent` (licence alerts on his morning list) still open.

## 1 · The state

- **Nagar Nigam (row 27):** three properties, all paid 2026–27 (…417N and …418R on 10-12-2026 by the Nagar Nigam's own portal; …393N on 13-12-2026 by e-NagarSewa, ₹757, reference PT1372627N…). The year due 2027–28 by 30-06-2027; weekly reminders from 1 May. **Pay on e-NagarSewa** → `https://e-nagarsewaup.gov.in/` (home page; the login page refuses a direct link) with the steps; the Nagar Nigam's own portal second (its certificate lapsed 13-Dec).
- **The reader:** PTMS receipts (S1287 — the box's old pypdf runs words together) and e-NagarSewa receipts (S1296 — labels with any spacing; the year from the reference, marked 'check', flagged when it skips an owed year; an empty year filled with the oldest unpaid one). '2026-27' is taken as 2026-2027.
- **The licences page, paper sets, reminders, due door:** as `START_HERE_SESSION_696` §1 (unchanged by S696).

## 2 · What to do (in this order)

1. Anything he reports on the licences or Nagar Nigam pages.
2. The reception-phone messages mock-up (`FNkGRC9TtmVZ4dXPNzaL1Q`) when he says final; licence alerts on his morning list (the parent's answer); Yuvika's challan matched against the kept order.
3. F-2106 · F-1956 · F-2011; F-2143 is his.

## 3 · Before any kit

- **`licences.py` nine appended blocks since its whole read (… S1292 · S1296) — read whole and consolidate before the next licences kit.** `stationery.py` five, `renewals_one.py` five, `rm.py` nine: read whole / consolidate first.
- The offline app for walks: `$HOME/s696/live/root` in the device VM (the bundle's assetapp + shared with the pending files laid over; licences.py there is 64df54b8 — lay 399d505e from `deploy_kits/S1296_NN_ENAGARSEWA_RECEIPT/`); pypdf 3.17 at `$HOME/s696/pp317` (the box's version) — both may be gone with the VM; rebuild from the newest bundle if so.
- A document reader is tested on the box's pypdf and on every portal's layout (F-2154, F-2159).
- A device-shell background job dies with its call: run a long rehearsal in parts (2i · 2a · 2u · 2r · 2x share `REH_DIR`).
- Never `git` in the device shell (F-2153).
