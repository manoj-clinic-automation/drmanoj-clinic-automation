# S1318_DTH_AGENT_DELTA — the DTH laptop sends its Labmate within ~2 minutes, kept apart (NK Pathology, session 701, 14-Dec-2026)

**Why.** His 06:52 14-Dec: the lab PC's 2-minute sender on the DTH laptop too, "later today"; his 07:45: kept apart on the server. The server half is S1317, installed 07:59.

**What changes, on the DTH laptop only (DESKTOP-LV0QQNU, site dth).**
- The agent goes from S655.7 62b884b5 to **S655.8** 67ce5e32. That is the S1313 small update (lab_delta.py d302ed4e + libs\access_libs.zip a6034769), with names `dthpc_` taken from `site`. The same file would run on LABPC as `labpc_`.
- config.json gets `direct_upload`, `snapshot_enabled` and `delta_enabled` on, and `server_jobs` off. The old file is kept as `config.json.bak_S1318`.

**How it goes.** The signed job `20261214T080518_j_dth_S1318.py` sits in Drive `NK DTH Link\ToDTH\jobs` and runs when the laptop is next on. It refuses to run on LABPC, on any agent other than S655.7, or anywhere not site dth.

**Proof.**
- `walk_s1318.py` 10/10 for site dth and 10/10 for site lab. B4 shows a DTH update read into `dth/lab.db` only.
- Mutants nosettle, nogap, nominute, keepall, nolog and notests are each red. The old file fails.
- The S1259b walk 5/6 (the version line only, by design).
- The job was rehearsed on a made-up folder: it installs, says "already" on a second run, stops on LABPC, and undoes.

**Undo:** sign `j_dth_undo_S1318.py` and put it in the same jobs folder.
