# S1307_WEBSITE_WA_BRAND_IMG — the website's WhatsApp widget picture from drmanojagarwal.com

**The owner, 06:07 IST 14-Dec-2026:** *"the website one, do it"* (after the board's message parent_S329_1 of 18-Oct: the widget
loads from drmanojagarwal.in, a domain he is retiring — D422).

**What was found (S697, read-only from his browser, 14-Dec 06:2x):** on all 27 pages of drmanojagarwal.com the page code holds no
address on drmanojagarwal.in. The only thing that still reaches it is the WhatsApp chat widget (`integration-plugin.js`,
`widget-id="aaauuj"`, from api-wa.co): its settings, kept at api-wa.co since 08-Jan-2026, give the brand picture as
`https://drmanojagarwal.in/wp-content/uploads/2026/01/pst.webp`. The same file is on drmanojagarwal.com (HTTP 200, 40,464 bytes).
The vendor's loader is named `widget-plugin-dev.js` on the vendor's own CDN — that is their file name, not a link to the old domain.
When drmanojagarwal.in lapses, the widget would show a broken picture; the button and the chat keep working either way.

**The change:** one must-use plugin file, `wp-content/mu-plugins/s1307-wa-brand-img.php`. In the page footer it adds a 1-line script:
any picture whose address starts `https://drmanojagarwal.in/wp-content/uploads/` is shown from the same path on drmanojagarwal.com —
now, and whenever the widget draws it later. Nothing else changes: no database row, no theme, no other plugin, no setting at api-wa.co.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1307_WEBSITE_WA_BRAND_IMG/install_S1307_WEBSITE_WA_BRAND_IMG.sh

`DRY=1` before `bash` changes nothing. `--undo` at the end removes the file (only if it is this kit's) and clears the cache.

**Steps:** [1/6] SUMS, the build lock · [2/6] the site and its file owner · [3/6] the box's own PHP checks the file (`php -l`): the website's
own CyberPanel `lsphp` (newest first), then `php`; a PHP that crashes is retried without its extensions (`-n`), then skipped
(14-Dec 06:30 the first run stopped here: `/usr/bin/php` crashed — nothing was changed); a PHP that finds a fault STOPS; none able to run, no change · [4/6] the file placed (owner as `wp-content`, 644; the folder made if
missing); the same file already there = ALREADY INSTALLED; a different file there = stop · [5/6] `wp litespeed-purge all` (as the site's own user; as root only if that fails) · [6/6] the home
page (redirects followed) must answer 200 with the new line, twice-tried; **if not, the file this run placed is taken out again by
itself** and it stops (a file that was already there before the run is left in place and the screen says so). With `DRY=1` nothing is
placed, purged or removed in any case.

**Proved before placing (S697):** the script's JavaScript passes `node --check`; the SAME script run in his browser on the live
contact page: the control (before) showed the picture from drmanojagarwal.in; after, from drmanojagarwal.com, and it loaded (1215 px);
a picture added later and a picture whose address is set later were both moved; a picture from any other site was left alone.
The installer was walked on a made-up root (see the S697 working papers): install · again (ALREADY INSTALLED) · undo · DRY ·
a broken home page (500) → the file taken out by itself (the control, red) · a foreign file in the way → stop · the PHP check
failing → stop · DRY with the file already there → nothing purged or removed · a re-run on a broken page → the file left, stop.
A cold review (sub-agent) found the DRY-when-installed hole and three SHOULDs; all four are in this version.
