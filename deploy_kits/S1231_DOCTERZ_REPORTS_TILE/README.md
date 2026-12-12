# S1231_DOCTERZ_REPORTS_TILE — a "Docterz reports" tile on his portal

The parent, session 663, 12-Dec-2026. His word 16:35 IST, with a photo of the page: "This is Docterz report upload page, but need flow
from portal" (board item 11-Dec: "the page is buried deep").

**What he sees — https://followup.dr-manoj.in/portal**
- In **Docterz & clinic day**, last: **📥 Docterz reports** — "Upload a Docterz report · clinical data · any period". The tile opens
  the one door for any Docterz CSV (https://followup.dr-manoj.in/finance/console/docterz-reports): consultation report, follow-up log,
  clinical data report, patient list.
- His folder's line: "Collections · morning match · physio · petty · reports upload".
- Every other login: no tile; their home byte-for-byte as it was. The page's own gate (the owner console's) is unchanged.

**Files:** `/root/portal/portal.py` c8a2b261 (S1224's TO) → `to/portal.py` (one block before `__main__`: the tile, the grant by name in
the fallback dict, the folder line). `/root/portal/tile_grants.json` v54 199f8b80 → v55 (manoj's `extra` + "Docterz reports"; one
sentence on `_note`). `make_s1231.py` remakes both from the live bytes on the box; the installer refuses if they differ from the kit's.

**Proof (device VM, the 12-Dec bundle's portal with S1224's two files in — the live bytes):** `walk_s1231.py` 10/10 on the real portal,
nine made-up logins; the control (live code) 5/10; 3 mutants killed (no fallback grant; the tile by role 'doctor' — Dr Bhawna would see
it; the wrong folder). Rehearsal on a made-up root (dry · install · again · undo · install · undo · red at [5/6] · kill at [4/6] · a
traceback in the log · a drifted FROM).

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1231kit && \cp -rp /root/deploy/repo/deploy_kits/S1231_DOCTERZ_REPORTS_TILE /tmp/s1231kit && bash /tmp/s1231kit/install_S1231_DOCTERZ_REPORTS_TILE.sh`

**Undo:** `bash /root/deploy/repo/deploy_kits/S1231_DOCTERZ_REPORTS_TILE/install_S1231_DOCTERZ_REPORTS_TILE.sh --undo`

S1231_DOCTERZ_REPORTS_TILE · the parent S663 · 12-Dec-2026
