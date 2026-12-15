# S1363_LAB_ACTIVITY_WATCH — NK Pathology, session 709, 15-Dec-2026

His "Build" 11:47 on mock-up v2 (canvas RGJRxtPVq6sSz6s6Pqz45r, "Labmate activity watch") — "everything is for me and Dr Bhawna for now". Labmate's 15 log codes from his photo of its Action details panel (11:31).

| file | from | to |
|---|---|---|
| `/root/finance/lab_door.py` | 0371f0ac (S1351) | one appended block that mounts `lab_activity.py` |
| `/root/finance/lab_activity.py` | — | NEW. Labmate's activity log (lm_activity, already on the server) read line by line beside the line before it for the same bill: the patient (name, age, sex, phone last 4 or clinic ID, referrer, lab no.) and what exactly was done (tests added / removed, discount, bill and received before → after). `/finance/lab/activity` (owner + `lab.activity.logins`, default bhawna): red lines, earlier days still waiting, Labmate's log altered, the evening list, counts by login with links, the 15 codes. OK / Check / undo on each red line. |
| crontab | — | `# S1363_LAB_ACTIVITY_PUSH` every 2 minutes (`/root/wa/venv`): each new red line once to the owner and Dr Bhawna (url = the line); the evening list once at 20:30; a vanished/changed log line of the last 3 days (more than 5 at once = one summary). First run only marks. Switches `_off/PUSH_OFF`, `_off/ACTIVITY_PUSH_OFF`. |

Red at once: D · DR · RD · RC · CR · BR · CP; money cut after the report was printed; money received reduced; Labmate's own log line vanished or changed. Evening: discount ≥ 50 % (100 % named), report printed 3+ times, work before 10:00 or from 21:00, billing / receipts under a login other than AAR/REC, a bill changed before print.

Walk `walk_s1363` 17/17 (the old lab_door 0/17); mutants m1–m4 each red; every earlier lab walk (S1291–S1351) green on the new files. Writes only `lab_act_mark`, `lab_act_sent` in lab.db. Labmate is never written. Undo: `undo_s1363.sh`.
