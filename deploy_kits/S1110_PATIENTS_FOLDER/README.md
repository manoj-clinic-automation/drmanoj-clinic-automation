# S1110_PATIENTS_FOLDER — his Patients folder, 11 tiles to 6; one Slip desk; English names on his home (the parent, S622, 06-Dec-2026)

**His words (06-Dec, 08:33 IST):** "I don't like Hindi names in my portal" · the slip desk and the check as ONE tile · his "ok" 08:43 on mock-up v1.1 (https://claude.ai/artifact/U4hf4wjTds7xUSCUojT94X). This is K1 of `S620_XRAY_PROC_PAGES_REVIEW_AND_PLAN.md` v1.1.

**What changes (his login only):**

- His **Patients** folder shows six tiles, in this order: **X-rays · Procedures · Patient records · Slip desk · Online booking · Vitals & Plan**.
- **Slip desk** is new: https://followup.dr-manoj.in/finance/slips/deskplace. It has two tabs under one header. **Slips** is the parchi desk (OPD · X-ray/Proc · Blood), and **Check** is his X-ray photos & lab reports page. A **Reports pending** link sits beside the tabs. Each tab is drawn by the page's own code, so nothing is copied. Only his login can open the page.
- Six tiles leave his home only: *Procedures & prices*, *X-ray photos*, *Check karein*, *Parchi desk*, *Report baaki* and *Kal ke procedures*. Every page still answers at its old address, and every staff tile is unchanged.
- Every tile name on his home is shown in English. The tiles' Hindi lines and the Patients folder's line are shown in English too. This is display only: no tile's internal name, grant or mask changes, and Sanjeevni's tiles are only display-mapped.

| file | FROM | TO |
|---|---|---|
| /root/portal/portal.py | 23505ad4 | TO_PINS.md5. One block just before `__main__`: the Slip desk tile (no role, given to manoj by name, also in the fallback dict); the English maps `S1110_LABEL_EN` / `S1110_DESC_EN` / `S1110_GROUP_DESC_EN`, applied to his home through a wrapper of `_home_blocks`. |
| /root/portal/tile_grants.json | v50 325a7655 | v51. manoj's mask gains the six names and his extra gains *Slip desk*; one sentence is added to `_note`. Nothing else moves. |
| /root/finance/parchi_desk.py | 374a818b | TO_PINS.md5. One block appended: `init` wrapped so that it mounts desk_place.py after the desk's own doors (a failure prints `desk_place NOT mounted`). |
| /root/finance/desk_place.py | — (new) | the Slip desk page (the xray_place pattern; `?desk=slips|check`). |

**Proof (device VM, the 06-Dec bundle + database copy):** walk_s1110 passed 15/15. It runs the real portal (made-up user store) and the real slips + records modules (a test Flask app over a copy of the database, the clock pinned):

- his folder is the six tiles, in order;
- nobody else is shown the Slip desk;
- his other folders hold the same pages;
- every name is in English, and no mapped Hindi name is left;
- Dr Bhawna's and every staff home are byte-equal to the live code's;
- a lost grants file still shows him the Slip desk;
- a fault in the map leaves the home as before;
- the Slips tab is the desk's own body byte-equal (its Check karein links still open the staff queue they count);
- the Check tab is his photos page byte-equal under the header (aside from the staff-bar script tag, whose door answers "no bar" for his login);
- other logins get 403;
- `?day=` passes through;
- the desk, his photos page, Check karein and Reports pending are unchanged;
- healthz reports S1110, with nothing "NOT mounted";
- the files are the live bytes plus one block.

The control on the live code goes red (3/15). Four mutants were killed. Rehearsal on a made-up root ran: dry, install, again, undo, install after undo, a red at 5 and a kill at 4 (each put everything back), and a drift that stops.

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1110kit && \cp -rp /root/deploy/repo/deploy_kits/S1110_PATIENTS_FOLDER /tmp/s1110kit && bash /tmp/s1110kit/install_S1110_PATIENTS_FOLDER.sh` · **Undo:** `bash /tmp/s1110kit/install_S1110_PATIENTS_FOLDER.sh --undo`

## Cold review (S622) — SAFE TO INSTALL, no MUST; SHOULDs built in
1. [5/6] now requires the finance log to say `desk_place mounted S1110` (the doors alone cannot see a 404 behind the login redirect).
2. The log check reads only this kit's own lines (`desk_place`, `S1110`, a traceback naming portal.py / parchi_desk.py / desk_place.py) — another module's boot message can no longer turn every install red.
3. The walk's finance half runs under the service's own python (`/usr/bin/python3`, `WALK_FIN_PY`).
4. A lost grants file: the six names are folded away in the code's own mask too — never two "Slip desk" tiles (W07, mutant killed).
5. The undo line names the repository copy: `bash /root/deploy/repo/deploy_kits/S1110_PATIENTS_FOLDER/install_S1110_PATIENTS_FOLDER.sh --undo`.
6. ACCEPTED, recorded: a few tiles fill a line after the page loads (e.g. the packs checklist line); that live line can still read in Hindi on his home. A manoj-only English line on that door is later work.
7. The desk's links to Check karein are no longer rewritten — they open the staff queue the strip counts; his photos page is the Check tab.

Second look (S622): SAFE, no MUST. Its notes built in: the log check anchored to /portal.py, /parchi_desk.py, /desk_place.py; walk W14 also needs the mounted line; desk_place.py docstring matches SHOULD 7.
