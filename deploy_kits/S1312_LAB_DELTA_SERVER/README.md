# S1312_LAB_DELTA_SERVER — the server takes a small update from Labmate (NK Pathology, session 701, 14-Dec-2026)

**Why.** His word 06:52 / 06:59 14-Dec: a Labmate entry should be on the lab pages within a minute or two, on the lab PC now and on the DTH laptop later today. The full copy of Lab.mdb is about 83 MB. It is read in 40–66 s and goes at most every 5 minutes, so on its own it cannot get there that fast.

**What changes.**
- `/root/finance/lab_door.py` f83a8e98 → TO (one appended block):
  - A zip holding `DELTA.json` (a *small update*: the day's bills, their tests and receipts, and the new log lines) is kept and marked `delta` in the index.
  - On receipt the reader starts at once at low priority. It waits behind a pass that is already running, and there are never two waiting (flock).
  - Updates are dropped after 6 hours and never count as a day's last copy.
  - A key labelled `dthpc` may send `dthpc_` names only, and `labpc` may send `labpc_` names only. This is ready for the DTH laptop.
- `/root/labdata/lab_reader.py` e3a5c74d → TO (one block):
  - `DELTA.json` is applied by the same `load_file` as a full copy. That is an upsert: an older update never overwrites a newer one.
  - The log is added line by line, and **nothing is marked gone**, because a partial log says nothing about the lines it leaves out.
  - Status is `delta`, or `delta_error` (never retried). `last_read` moves, so the open pages refresh.
- Nothing changes until the lab PC sends an update. That is kit S1313, a signed lab PC job sent after this install.

**Proof.**
- `walk_s1312.py` 8/8; the old files go red on D1 and R1.
- The S1311, S1308, S1304, S1291, S1293, S1295, S1297, S1301, S1302 and S1303 walks are green on the new files.
- `control_s1312.py` 6/6 red.

**Undo:** `bash undo_s1312.sh`.
