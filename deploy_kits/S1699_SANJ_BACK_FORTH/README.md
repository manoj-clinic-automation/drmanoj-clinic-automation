# S1699_SANJ_BACK_FORTH — Back / Home / Forward on the pharmacy pages that had none (Sanjeevni S769, 27-Dec-2026)

His 15:21 ("check and do the needful"), on the parent's S1694 ("back and forth flow shd be everywhere", 13:30). S1694's `home_frame.owner_nav()` and the staff bars dress every HTML page of the finance app — but an after-hook cannot dress a page sent by `send_file` (Werkzeug's `direct_passthrough`) nor a page with no `<body>` tag. Read live from his login 15:4x: 17 pharmacy pages carried the strip; **ten did not**. This kit is Sanjeevni's own files only.

| page | file | change |
|---|---|---|
| `/finance/darpan/corrections`, `/finance/pipeline` | darpan_app.py | sent as text (no-store), `send_file` only if unreadable |
| `/finance/darpan/kal/month`, `/finance/darpan/kal/card` | darpan_kal.py | same |
| `/finance/salecheck` | sale_check.py | same |
| `/finance/stockmatch/count` | section_count.py | same |
| `/finance/stockmatch` | stockmatch.py | same (F-2204's "never kept by the browser" kept: no-store) |
| `/finance/approvals/old` | sanjeevni_approvals.py | same (was `send_from_directory`) |
| `/finance/stock/page/count`, `/finance/stock/page/diffs` | stock_app.py | one `<body>` before the first `<div class="wrap">` (`_s1699_body`); a page with a body untouched |

Staff bars (Darpan's *Wapas · ⌂ · Aage*) reach these pages the same way. **Found, for the parent (its file):** `home_frame.py` has no entry for Amir's login in `BARS['finance']`, so Amir gets no Wapas / Home / Aage on his pages (`/finance/stock/page/amir` and the rest) — told on the board, as NK did for 'vikky'.

Install (phone): `publish S1699` — or after PUBLISH_ALL.bat on the PC:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1699_SANJ_BACK_FORTH/install_S1699_SANJ_BACK_FORTH.sh`
Needs S1694 live. About a minute; restarts clinic-finance once. Undo: `bash /root/deploy/repo/deploy_kits/S1699_SANJ_BACK_FORTH/undo_s1699.sh`.

**Proof (offline, Python 3.9, the 27-Dec copy):** `walk_s1699.py` mounts the real seven modules on a Flask app whose after-hook is the parent's own `owner_nav` (S1694's file), signed in as the owner, a guard refusing any database but the copy: 29/29 — all ten pages carry the pill once, each page's own text unchanged, the count page keeps its data. Control (the live files): 20 red — exactly the ten pages found bare live. Installer rehearsed on a made-up root: dry, install, again, undo, red at [4/5] and [5/5], a page 500, drift STOP, S1694 absent STOP — every red put back; no stray file, the lock released.

**check: none of mine** — the parent's 05:45 walk raises S3 "A page has no Back button" and reads these pages.
