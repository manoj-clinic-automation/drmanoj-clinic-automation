# S1030_XRAY_NAME_FLAG — the reception PC flags a badly named X-ray photo at once (S582, 01-Dec-2026)

**The owner, 01-Dec:** "Instant flag." An X-ray photo put in the X-ray inbox (desktop shortcut *X-ray upload* =
`My Drive\Clinic Records\X-ray inbox`) with no clinic ID in its name — or two numbers — used to be found only later, on
Check karein. Now the reception agent itself shows a Hindi message box on the reception screen within about half a minute.

**What changes:** one file on the reception PC, `C:\ClinicAgent\reception_agent.py`, S961.1 (5896d665) → S1030.1 (TO_PINS.md5).
Nothing on the server. Every 10 s the agent lists the inbox (names, sizes, times; nothing opened or sent). When the folder has
stood still 20 s, each photo not yet judged is judged by the server's own rule (`records.xray_id` / `xray_stem`: one standalone
run of 1–8 digits; a no-number second view is fine only when its same-day sisters with that name stem carry exactly ONE ID). A failing photo: one box naming it, with the
fix (rename in *X-ray upload*, or — if the mailbox has already moved it — type the ID on Check karein). Each name once per agent
run; a renamed photo is judged again. The log keeps counts only, never names. Off switch: `"xray_name_flag": false` in config.json.

**How it reaches the PC:** a signed server job, the agent's own update path (as j48/S961): `jobs/j_send_S1030_1.py` writes
`reception_agent.py.new` ONLY if S961.1 is running and nothing is waiting; the agent compiles it, keeps `.prev`, and the guard
puts S961.1 back if the new one dies. Read-back: `jobs/j_read_S1030.py` (read-only, counts). Undo: `jobs/j_undo_S1030.py`
(S1030.1 → S961.1 the same way). Sent only on the owner's YES (S528).

**Proof (VM, made-up roots):**
- `python walk_s1030.py to/reception_agent.py <records.py>` — 22/22 GREEN: the rule agrees with the server's on 16 names and on
  the sister rule (two IDs, another day); boxes asked for while one is open all come in turn; a bad config number falls back; "false" as text is off; a thread that cannot start leaves no box stuck;
  the pass waits for the folder to settle, flags once, stays silent after a rename, flags again a bad photo moved away and put
  back, honours the switch, survives no Drive; the
  agent's REAL main() loop flags a planted photo by itself, no name and no FAILED line in the log. CONTROL: on S961.1 → RED.
- The S448 agent suite (158 checks: guard, updates, roll-back, signed heartbeat, jobs) on S1030.1: 158/158 once its
  version literal reads S1030.1 (on the literal "S961.1" six checks go red — the literal, nothing else).
- The S961 walks: the fast-upload main loop 3/3; the S961 unit walk 30/31, the one red being "the agent says S961.1".
- The three jobs walked on a made-up `C:\ClinicAgent`: unknown agent → NOTHING WRITTEN; S961.1 → .new written, md5 right;
  sent twice → refused; already S1030.1 → nothing; undo writes S961.1 back.

Files: `from/` S961.1 · `blocks/agent_xn.block.py` · `make_s1030.py` (`python make_s1030.py from/reception_agent.py blocks/agent_xn.block.py to/reception_agent.py`;
refuses on a wrong FROM md5 or a lost anchor) · `to/reception_agent.py` · `make_jobs_s1030.py` · `jobs/` · `walk_s1030.py` · TO_PINS.md5 · SUMS.md5.

Cold review (S582): one MUST (a box asked for while two waited was lost) and three SHOULDs (sister rule, walk gaps, config
cleaning) — all built in; four mutants (sister, queue, seen, config) each turn the walk RED.
