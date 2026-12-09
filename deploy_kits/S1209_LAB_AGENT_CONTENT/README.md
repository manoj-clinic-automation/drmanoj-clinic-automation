# S1209_LAB_AGENT_CONTENT — the lab PC sends a Labmate copy when its CONTENT changes (NK Pathology, session 666, 09-Dec-2026)

**Why.** After S1207/S1208 went in (11:47), the server held no slip number in a slip range: the lab PC had sent only
two copies all morning (09:38, 10:54). S1205's agent judged "unchanged" by lab.mdb's size + modified time, and Windows
does not move the modified time of a file Labmate holds OPEN — so the slip typed at 10:5x never left the PC. And the
server orders copies by the time inside SNAPSHOT.txt (the file's time), so a newer copy with a stale time would have
its changed bills logged but not applied.

**File (NK's own).** `C:\ClinicLabAgent\lab_agent.py` S655.2 e1e8817e → **S655.3** (`labpc/lab_agent.py`): "unchanged"
= the same size and sha256 of the bytes (`file_sha256`, `labmate_stamp`); each copy's SNAPSHOT.txt `modified` = the
moment the copy was taken (the file's own time kept as `file_modified`, plus `sha256`); the stamp kept after a copy is
[bytes, sha256]. config.json not changed. Nothing on the server changes.

**Proof.** `walk_agent_s1209.py` 8/8 on a made-up Labmate folder (bytes changed with size and time unchanged → sent;
unchanged → not; a copy as of its own moment; the kept stamp equals the next stamp; an S655.2 stamp after the update →
one copy, then quiet) · 3 of 3 mutants red (mtimeonly · oldasof · stampkeep) · the S1205 walk on S655.3 10/10.

**Install:** the signed job `j_agent_S1209.py` (here, and stamped in `03_WORKING_PAPERS\S666\lab_jobs\`) in Drive
`ToLab\jobs` — the agent's own update road: refuses unless S655.2 is running; `lab_agent.py.new` compiled, the old kept
as `.prev`, the guard puts `.prev` back if the new one dies. Proven by the heartbeat saying S655.3.
**Undo:** a signed job putting `was/lab_agent.py` back the same way (or the guard's `.prev`).
