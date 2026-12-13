# S1259_DTH_OWN_ACCOUNT — the DTH laptop off the clinic Drive (NK Pathology, session 672, 13-Dec-2026)

**Why.** His "make it safer" (13-Dec 12:33): with Drive for desktop signed in as drmka.ortho, anyone at the DTH laptop
could open the whole clinic Drive (Clinic Records, Docterz exports, X-rays). The agent needs one folder.

**Changes.** Drive: a new folder `NK DTH Link` (drmka.ortho's) with `ToDTH\jobs` and `FromDTH`, shared (Editor) with
**nkpathology@gmail.com** only. Agent S655.5 b7b62418 → **S655.6** (`dthpc/lab_agent.py`): on site "dth" `find_my_drive`
takes only a My Drive that holds `archive_rel` (`NK DTH Link`) — never the clinic Drive; LABPC (site "lab") unchanged.
The laptop's config.json gets `archive_rel = ["NK DTH Link"]`. `INSTALL_DTH_AGENT.bat` / `config_dth.json.kit` updated
for a reinstall (they now look for `My Drive\NK DTH Link`).

**Proof.** `walk_dth_s1259.py` 6/6 twice (made-up G:/H: drives) · mutant fallback red · control S655.5 red ·
S1205 10/10 · the S1258 walk 5/7 and the S1250 walk 21/22 by design (version lines; S1258's D2 assumed the clinic
folder) · the job rehearsed: config merged + .new placed; refuses on LABPC.

**Install.** The signed job `j_dth_S1259.py` through the OLD road (clinic Drive `Clinic Data Archive\ToDTH\jobs`)
while drmka.ortho is still signed in; then at the laptop: Drive for desktop → sign drmka.ortho out; in Chrome as
nkpathology, Shared with me → `NK DTH Link` → Add shortcut to My Drive. Proof: `NK DTH Link\FromDTH\heartbeat.json`
with S655.6. **Undo:** a signed job putting S655.5 back and archive_rel to Clinic Data Archive (needs drmka on the laptop).
