# S1697_SCANAPP_BACK_FORTH — the Scan App, session 805, 27-Dec-2026

**Why.** The parent's note `parent_S804_to_scanapp_back_forth`: his word 13:30 "back and forth flow shd be everywhere"; S1694 gave every
finance, portal, register and ledger page Back / Home / Forward, the scan app's pages had none, and from the 28-Dec 05:45 walk the doctor
raises S3 "A page has no Back button" for each of them. His word 14:52: "check and do what is required".

**What he sees.** On every scan-app page of his: the parent's own small pill at the foot-left — **‹ Back · ⌂ Home · Forward ›** — the same
as on his finance pages. It comes from the parent's `home_frame.py` through `owner_boxes.py` (S1680) as soon as the scan app restarts; this
kit's restart does it. Forward shows only when there is a screen to go forward to; Back from the first screen goes home.

**What the staff see.** The green "Portal home" bar at the top of their scan-app pages gains **‹ Wapas** and **Aage ›** (Dr Bhawna: Back /
Forward). A login that has no bar there gets a small **‹ Wapas · ⌂ · Aage ›** pill at the foot-left. Never on paper, never inside a frame.
The tab's trail is kept in the browser's session storage (paths only), shared with the finance pages, so Back from a scan-app page returns
to the finance page the person came from.

**Files.** `/root/assetapp/portal_bar.py` 7d622677 → TO: loads the parent's `/root/portal/home_frame.py` READ-ONLY by its path (its
`nav_pair` and `nav_js`, S1694) and adds them to the bar, or the pill. `home_frame.py` is the parent's and is not changed. Restarts the
scan app once. **Switch:** `touch /root/finance/_off/S1694` — the parent's, every page as before, no restart.

**Proof.** `walk_s1697.py` 15/15 on the real app, made-up root, frozen clock: 989 answers for his login, Shavez, reception, Dr Bhawna, a staff
login not on the bar's list and no login — his and no login's byte for byte as before (his 69 pages carry the parent's pill once after the
restart, with or without the kit); 106 listed-login pages with Back / Forward on the bar, 54 unlisted-login pages with the pill, nothing else
changed; no new door, no new hook; every logged-in page now offers a way back as the parent's walk reads it (61 did not); with S1694 off
and with `home_frame.py` missing, every answer as before. Control (the live `portal_bar.py`) red; `mut_s1697.py` 7/7 mutants red. In the
session: Chrome at 390 and 1366 px, 35/35 (Back shown, Forward hidden until needed, the bar stays one line, the pills at the foot-left,
nothing wider than the screen, no script error, Back → the screen it came from → Forward back again); the screens read by a separate
reviewer. Rehearsed on a made-up box-shaped root.

## Install (the owner)
After the publish, on the phone: `publish S1697`. Or the PC fallback:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1697_SCANAPP_BACK_FORTH/install_S1697_SCANAPP_BACK_FORTH.sh`

## Undo
`bash /root/deploy/repo/deploy_kits/S1697_SCANAPP_BACK_FORTH/undo_s1697.sh`

check: crawl -- no new door, no new POST.
