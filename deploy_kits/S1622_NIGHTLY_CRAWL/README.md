# S1622_NIGHTLY_CRAWL — every page's addresses asked of the server, every night (the parent, S775, 25-Dec-2026; doctor plan D6; his word 18:45 "D6 build first")

**Why.** The petrol page refused every Save for six days (F-2428): it sent to an address the server did not take, and the error watch
could only see it the morning after staff had hit it. This check sees such a fault before staff do.

**What it does (05:40 nightly, `/root/finance/page_crawl.py --run`).**
* Reads the code of the five web apps (`/root/finance`, `/root/portal`, `/root/assetapp`, `/root/staff_register`, `/root/staff_ledger.py`)
  for every address a page USES — `fetch(...)` (with its method when the call states one), a form's `action` + `method`,
  `XMLHttpRequest.open`, `sendBeacon`, `href=` / `src=` / `location=` / `window.open` — under `/finance /portal /scanapp /register /ledger`.
  Never a bare constant, a comment line, a route's own definition, a self-test or a walk file. An address built at run time is skipped and
  counted, never guessed; a whole-segment placeholder becomes 1 (and a 404 on such an address is not called missing — its filler may not be
  a value the route takes).
* Also the F-2428 class itself: an address made from Jinja's reserved names (`self`, `super`, `loop`, `caller`…). On the 25-Dec 03:28
  bundle it finds the real petrol lines (`assetapp/rm.py:3252`, `:3258`); the live `rm.py` b609989a has none.
* Asks the running server ONE `OPTIONS` per address, through the web server as a phone reaches it (`https://followup.dr-manoj.in`,
  connected to this machine). Flask answers OPTIONS from its route table without running the page: nothing is read, written or counted as
  a visit (the error watch leaves OPTIONS out; the refusal log keeps only saves). The finance app's gate is passed with the box's own cron
  token, read from clinic-finance's unit file, never printed or kept. Only a slash redirect is followed — never a sign-in page.
* `200 + Allow` → the address exists; the page's way is in Allow, or it is WRONG (the petrol shape). `404` → missing. Anything else →
  NOT JUDGED, counted by app, never green by default (F-2430).
* Writes `/root/finance/logs/page_crawl.json` alone. The Doctor's new check **`crawl`** (doctor_core.py) turns it into findings: a save to
  a missing address or one that refuses POST = **S1**; a GET address missing or refusing GET = **S2**; a reserved-name address = **S1**; an
  app it could not judge (5 or more, and a quarter or more of its addresses) = **S3**; a run without the token = S3. A fixed page closes
  its finding the next night.

**Files.** NEW `page_crawl.py` a4aa6790 · `doctor_core.py` e80c2287 → 72a1d8c3 (the `crawl` check; the card's label "Pages and their
addresses") · ONE crontab line `# S1622_NIGHTLY_CRAWL` (05:40). Off: `/root/finance/_off/S1622_CRAWL_OFF`.

**Live shape (S775, before the build).** The extractor on the 25-Dec bundle: 435 files, 488 uses; the same addresses asked by OPTIONS from
his login through the web server at 18:5x: 400 answered 200, one 404 (a placeholder address — now not judged), two redirects (the slash
one now followed). No real fault today — as the error watch says.

**Proof (build VM).** `walk_s1622.py` **31/31** (a made-up server in the finance gate's shape: the right findings and only those; only
OPTIONS reached it; no page ran; the token never printed; the doctor's findings S1/S2/S3 and their closing the next night; the off switch;
no token said so); control (the live files) red 0/1; six mutants red (GET for OPTIONS, the placeholder rule, following any redirect, the
token kept, a save's severity, comments read). `rehearse_s1622.sh`: 17 cases on a made-up root.

**Install:** `publish S1622_NIGHTLY_CRAWL` — its last step runs the first crawl and the doctor at once. Undo:
`bash /root/deploy/repo/deploy_kits/S1622_NIGHTLY_CRAWL/install_S1622_NIGHTLY_CRAWL.sh --undo`.

**Not in this kit (next):** the pages as each staff login SEES them (a rendered walk needs a doctor identity that writes no "seen" or
presence — D6b). **check:** `crawl` (new) — registry `DOCTOR_CHECKS.md`.
