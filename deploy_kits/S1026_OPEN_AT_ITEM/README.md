# S1026_OPEN_AT_ITEM — kit S1026 · 01-Dec-2026 · the parent's session 582 · D1187 — K5's other half (open at the item)

**What it does** (his words 30-Nov 19:58 IST: "Check karein should boldly come up, opening directly where it is to be attended, additional to the
current flow"; his "go" 05:59 IST 01-Dec):
- **The red Check karein bar on the portal home** `/portal` too — the same `/finance/checks/bar.js` and `/finance/checks/api/bar` as every staff
  page of the finance server (S1022) — under the home's own dark header (`data-after=".topbar"`; every other page as before). Never for his own
  logins; never with records' setting `checks.bar` = `off`. The sign-in page `/portal/login` forgets the last bar the browser tab kept, so on
  the shared reception PC the next person never sees the one before's bar.
- **Open at the item.** A link with `?go=first` (or `?go=kal`) to Check karein (`/finance/checks`) or Report baaki (`/finance/slips/pending`)
  opens the page exactly as before and then brings the first item to attend into view with a red outline for 4 s (`/finance/checks/go.js`;
  a card from its top under the page's sticky header, a list row just into view; the outline follows the page when it redraws itself, and the
  item is put back in view once if a bar arrived above it and nobody has scrolled):
  Check karein — the selected item (PC list) / the X-ray card (phone) / the first card, else the first of "Aur sawaal"; `go=kal` — reception's
  "Kal ki X-ray" card first; Report baaki — the first late X-ray row, else the first row. The go word is then taken off the address (a reload or
  Back does not outline again). **No patient ID, name or number is in any link** — the page finds the item itself; an item already done = the
  page as before.
- **The links that now open at the item:** the red bar's *Kholo ›* (`/finance/checks?go=first`) · his console's Check karein line · the 15:00 /
  18:00 X-ray photo push (`/finance/slips/pending?t=xray&go=first`) · the 09:30 staff message (`/finance/checks?go=kal`) · the 19:00 staff message
  (`/finance/slips/pending?t=xray&go=first`, where reception's names are). His own day message opens his X-ray check page as before.

- **The words over "Aur sawaal"** on Check karein lose "blood report, lab ID, WhatsApp, X-ray file nahi aayi" (WhatsApp and, for
  reception, X-rays with no photo leave the staff lists in S1028, the same publish): now *Baaki sawaal — pehle jaise.*

**Files** (FROM → TO in `TO_PINS.md5`; `make_s1026.py` remakes every TO from the live bytes and must equal the kit's):
`/root/finance/check_screens.py` 2fafa5d4 (one appended block) · `/root/portal/portal.py` 892d5b39 (one block before `__main__`) ·
`/root/finance/owner_console.py` 55a3daa2 (one line) · `/root/finance/xray_photo_nudge.py` c15d0f68 and `/root/finance/xray_day_messages.py`
63073eef (one block each before `__main__`). No table, no crontab line, no setting written.

**Proof:** `walk_s1026.py` (made-up records module) · `jswalk_s1026.js` (go.js on a made-up page) · `livewalk_s1026.py` (the real finance modules
on the 01-Dec database copy, device VM only, counts only) · controls on the live files RED · `mut_s1026.sh` mutants · `rehearse_s1026.sh` on a
made-up root. Cold review SAFE TO INSTALL and second look SAFE (1 MUST + their SHOULDs built in), re-look after the fixes.

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1026kit && \cp -rp /root/deploy/repo/deploy_kits/S1026_OPEN_AT_ITEM /tmp/s1026kit && bash /tmp/s1026kit/install_S1026_OPEN_AT_ITEM.sh`
**Undo:** `bash /tmp/s1026kit/undo_s1026.sh` (refused if a later kit changed any of the five files).
