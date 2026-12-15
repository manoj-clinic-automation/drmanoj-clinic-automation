# S1368_LAB_STAFF_FAST — NK Pathology, session 709, 15-Dec-2026

His "start" 16:37 on the two board messages to NK: `parent_S710_nk_slow_staff_home` (the lab staff homes' lab card waited ~11 s for `/finance/lab/api/staff_home`) and `parent_S706_labbatch2_nk` (Sandeep, Surendra, Vikky).

| what | from | to |
|---|---|---|
| `/root/finance/lab_door.py` | 630c0e37 (S1363) | one appended block that mounts `lab_staff_fast.py` |
| `/root/finance/lab_staff_fast.py` | — | NEW. `lab_bhawna.staff_data` re-bound: a lean core (today's samples + the carried ones, the same functions and order as Dr Bhawna's home, without the ledger / money / criticals / SRL / alerts she needs and the staff do not), kept ready in `/root/labdata/cache/staff/core.json` (700/600) for up to 4 minutes; the off-time box read live on every call. The same answer, key for key. Any fault → S1338's own road. Switch `_off/STAFF_FAST_OFF`. |
| crontab | — | `# S1368_LAB_STAFF_FAST` every 2 minutes 07:00–22:59, `/usr/bin/python3`, nice 10 (imports lab_door so every module's wraps apply as in the service) |
| settings | `lab.staff.logins` ranjit,sukhveer · `lab.offtime.logins` absent (= sukhveer) | + sandeep,surendra,vikky · sukhveer,sandeep,surendra (values before kept in `/root/deploy/S1368_settings_before.json`; undo restores them) |

Walk `walk_s1368` 10/10 (the old lab_door 2/10 — the two checks of behaviour it leaves unchanged); mutants m1–m4 each red; every earlier lab walk (S1291–S1363) green on the new files. Labmate is never written. Undo: `undo_s1368.sh`.
