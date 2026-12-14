# S1308_LAB_LABMATE_LEADS — Labmate leads, reception supplements (NK Pathology, session 701, 14-Dec-2026)

**Why.** His word 06:25–06:28 14-Dec: "Reception does not lead, but it supplements"; Labmate's panel company (and the
referring doctor) identify the patient; the server must be up to date within a minute or two of an entry; Dr Bhawna's
desk and his check page stay active.

**What changes.**
- **S1308** — the crontab's `# S1190_LAB_READER` line: every 15 minutes with a 10-minute settle → **every 2 minutes,
  `--now`, at low priority** (`cron_s1308.py`). The copy's size and sha256 are still checked against the door's index;
  `lab_reader.py` itself is not changed. With the lab PC's copy about a minute after typing stops (at most one per 5
  minutes, the agent as it is), a Labmate entry now reaches the pages in about 3–8 minutes instead of up to ~30.
  The 2-minute push of the small tables (the lab PC agent, S668's design) is the next step and needs his word.
- **S1309** — `lab_journey.py` (one block): his check page treats a Labmate bill with no reception entry as normal (grey
  "Labmate"); it lists every sample taken at a centre, at DTH or at a home with no Labmate bill 3 hours later (amber;
  red from an earlier day; once to his alerts). Setting `lab.journey.lead` = `reception` brings the old rule back.
  The check page's title reads "Labmate, with what reception and the staff added".
- **S1310** — the same block + `lab_collect.py`: a self-paying Labmate bill with no slip is placed at the centre its
  referring doctor names (Bhatia · Mehta · Anju · Renuka); a centre's entry whose slip Labmate did not carry links to
  the one unclaimed bill of that centre's doctor with the same amount (two such bills → none).

**Proof.** `walk_s1308.py` 6/6 (the old files 2/6); the S1304 · S1291 (S1308 copy: its W16 now expects a no-entry row
grey, by design) · S1293 · S1295 · S1297 · S1301 · S1302 · S1303 walks green on the new files; `control_s1308.py` 7/7
red. **Undo:** `bash undo_s1308.sh`.
