# S1250_LAB_AGENT_SETTLE_COPY — the evening's last Labmate entries reach the server the same night (NK Pathology, session 672, 13-Dec-2026)

**Why.** The lab PC sent a Labmate copy at most every 15 minutes. On 12-Dec the last copy left at 20:49; Labmate changed
until 20:55 and the PC was off before the next turn — those minutes reached the server at 08:24 next morning (the
agent's own log, job j_since_S672). His word 13-Dec 08:35: update what is needed, e.g. the closing-time data.

**File (NK's own).** `C:\ClinicLabAgent\lab_agent.py` S655.3 5f0872ba → **S655.4** c536ee02 (`labpc/lab_agent.py`):
a new `snapshot_look` every 30 s (config `snapshot_look_seconds`): once Labmate's content has changed since the copy
the server last kept and then stayed the same for 60 s (`snapshot_settle_seconds`), a copy goes at once — never two
within 300 s (`snapshot_min_gap_seconds`), not while it keeps changing, not inside the start delay, not while a copy is
pending or inside the retry wait, not when snapshots are off. The 15-minute pass is unchanged. The heartbeat gains
`sent_when_still`. config.json not changed. Nothing on the server changes (it already thins a day's copies to the last).

**Proof.** `walk_agent_s1250.py` 22/22 twice on a made-up Labmate folder (no real file) · 3 of 3 mutants red
(nosettle · nogap · noskip) · control: the S655.3 file has no look (red) · the S1209 walk on S655.4 7/8 (B0 the version,
by design) · the S1205 walk 10/10 · the install job rehearsed on a made-up folder: places / ALREADY / STOP on a wrong md5.

**Install:** the signed job `j_agent_S1250.py` in Drive `ToLab\jobs` — the agent's own update road (refuses unless
S655.3 is running; `.new` compiled, the old kept as `.prev`, the guard puts `.prev` back if the new one dies). Proven by
the heartbeat saying S655.4 and the log line "Labmate still for … s after a change — sending now".
**Undo:** `j_undo_S1250.py` signed the same way (S655.4 → S655.3), or the guard's `.prev`.
