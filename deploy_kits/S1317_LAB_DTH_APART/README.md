# S1317_LAB_DTH_APART — the DTH laptop's data kept apart on the server (NK Pathology, session 701, 14-Dec-2026)

**Why.** His 07:45 14-Dec: the DTH laptop's feed must not get mixed with the lab PC's on the server. Checking the server's files (07:5x) turned up four ways it would have mixed:
- The DTH laptop's heartbeat would overwrite the lab PC's. That is the file the health page reads.
- The DTH laptop could take the lab PC's server jobs.
- The nightly thinning kept one copy a day across **both** computers, so the DTH copies would be dropped.
- Several NK pages read the bill list without asking which lab a bill came from.

**What changes.**
- `/root/finance/lab_door.py` 3ea3b99c → TO (one appended block). For a key labelled `dth…`:
  - its heartbeat goes to its own file, `lab_heartbeat_dth.json`;
  - it is refused server jobs (403);
  - copies are thinned per computer;
  - every DTH copy or update that is kept starts its own reader pass (`LAB_SOURCES=dthpc`).
- `/root/labdata/lab_reader.py` 2a280baf → TO (one block):
  - The NK pass reads lab PC copies only, into `lab.db`, as today.
  - A DTH pass reads DTH copies only, into its **own database** `/root/labdata/dth/lab.db`. It has its own lock, work folder, keep folder and health file.
  - No NK page can show or count a DTH bill.
  - Asking for both at once gives the NK pass only.
- `/root/labdata/lab_keys.txt` gains the DTH laptop's public key, labelled `dthpc`. The laptop's sending stays OFF until its own job (S1318).

**Proof.**
- `walk_s1317.py` 7/7. The old files go red on all 7 checks.
- The S1312, S1311, S1308, S1304, S1291, S1293, S1295, S1297, S1301, S1302 and S1303 walks are green on the new files.
- `control_s1317.py` 8/8 red.

**Not yet in the nightly backup:** `/root/labdata/dth/lab.db` (the parent's). It can always be rebuilt from the DTH copies held in `incoming/`.

**Undo:** `bash undo_s1317.sh`.
