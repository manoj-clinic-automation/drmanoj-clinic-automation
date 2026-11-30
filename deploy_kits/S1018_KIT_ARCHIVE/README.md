# S1018_KIT_ARCHIVE — estate housekeeping, the repository half (S573, D1172 A0)

**Installed on manojz 30-Nov-2026 ~18:0x IST by the file tools** (no publish, no server line): NEW `D:\Downloads\_kbtools\kit_archive.py` (v1.3) · `NIGHTLY.bat` a3d095c4 → 0a0fe04a (step 3c) · `day_open.py` 05281b17 → e4248597 (section 8). Backups `.bak_S1018_*` beside them.

**What it does — two nights, never one.** Inside the 03:10 nightly:

- **Night 1 (once a month; the first is the one-time clean-up):** chooses every `deploy_kits\S<number>_*` folder whose newest file (modified or created) is older than **30 days**, and every `_to_delete_*` folder; zips them into ONE `kits_archived_<date>.zip` on `F:\ClinicBackup\DrManojClinic_Automation\kit_archive\` **and** `H:\My Drive\Clinic_Kit_Archive\`; proves both (CRC, every member's bytes against the source, nothing missing or extra, the two zips identical); writes `pending_<zip>.json` (every member's hash). **Removes nothing.**
- **Night 2 (any later night, ≥ 20 h on):** reads the keep rules and guards again; re-proves both zips (members + night 1's zip hash); re-hashes each folder; removes only a folder that is unchanged and still not pointed at. Writes `deploy_kits\KIT_ARCHIVE_INDEX.txt` (name · zip · files · date) and the SSD's `KIT_ARCHIVE_INDEX.tsv`. The next `PUBLISH_ALL.bat` carries the removal; tracked files stay in git history too; untracked / ignored files (the `_to_delete` folders) live on only in the two zips.

**Kept, never archived:** a kit named in a still-pending row of the CURRENT pin list (the day page's test: the bundle does not yet hold its hash); any folder pointed at as `deploy_kits/<name>` (any letter case; also `"deploy_kits", "<name>"` and `"deploy_kits" / "<name>"`) by the server bundle (crontab included), `_kbtools` scripts, every canon doc the manifest marks CURRENT (a row without `.md` resolved), `OWNER_TODO_LIVE.md`, and the repository's instructions (root files, `.claude\`, `claude_code_briefs\`, `tools\`, `docs\`); `KB_canon_all · PC_KITS · GAS_CURRENT · S229_ITEM_SPINE · S230_GAS_EXPORT`; names holding AGENT; anything not `S<number>_*`; a folder with a file or subfolder that cannot be read.

**Any doubt = nothing removed:** no SSD or Drive, the two the same place, a bundle older than 48 h or unreadable, no pin list, the CURRENT Register or Runbook unreadable, a git lock, too little space, another run holding `kit_archive.lock`, a copy that does not prove. A failed night 1 is retried after 7 days; a zip list that never re-proves is set aside as ABANDONED after 14 days (a WARN).

**The 30-Nov plan on the real repository:** 490 folders (486 kits + the four `_to_delete` folders; 3,840 files, 85 MB) to archive; 663 kept (517 pointed at, 90 young, 28 pending, 3 agent kits, 22 not kits, 2 fixed, 1 young `_to_delete`).

**Report:** `D:\Downloads\_kbtools\KIT_ARCHIVE_LATEST.txt` (day page section 8: OK · NOT DUE · ZIPPED = OK; HELD · FAILED · PARTIAL · ABANDONED, a page older than 48 h, or no OK run in 40 days = WARN) + `reports\KIT_ARCHIVE_LOG.txt`.

**See what night 1 would do, changing nothing:**

```
python D:\Downloads\_kbtools\kit_archive.py --plan
```

**Put a folder back** (never over an existing one):

```
python D:\Downloads\_kbtools\kit_archive.py --restore F:\ClinicBackup\DrManojClinic_Automation\kit_archive\kits_archived_2026-12-01.zip --only S714_MARG_FLOWS
```

**Undo the kit:** put back `NIGHTLY.bat` and `day_open.py` from `D:\Downloads\_kbtools\*.bak_S1018_*`, remove `kit_archive.py`, restore any folder with `--restore`.

**Proof:** walk 36/36 on a made-up repository (`python walk_s1018.py kit_archive.py`); controls red — the pending keep, the bundle-confirm test, the night-2 re-hash, the name pattern, the pointer scan, the night-2 keep re-check, the unlistable-folder rule, the case-insensitive match, the extension-less CURRENT row. Cold review NOT SAFE (2 MUST) → second look NOT SAFE (3 MUST) → re-look SAFE (5 SHOULD) — all built in.

**Not in this kit:** the server half of D1172 (weekly `.bak_S*` tidy; 30-Nov counts: 2,231 files 5.1 GB, 1,636 older than 30 days 4.5 GB, database backups 221 files 4.8 GB) — its own kit.
