# S1665_APPROVALS_PAGE_TEXT — his approvals page sent as text, so the once-only key reaches his day-entry saves

*The parent · S791 (Fable 5.1) · 26-Dec-2026 · his word 14:24 ("do whatever you are trying to convey to me now"). Found by the Sanjeevni chat at S1663 (messages/sanjeevni_S769_to_parent_d10).*

**What.** `/root/finance/finance_app.py` (6f2b21db, the 26-Dec bundle = the pin), ONE route body — `page_approvals()` at `/finance/approvals`:
the page `finance_ui/finance_approvals.html` is sent as a text answer (`app.response_class(body, mimetype="text/html")`, `Cache-Control: no-cache`)
instead of `send_file`. `once_save.after()` leaves a `send_file` answer untouched (werkzeug marks it passthrough), so the page where he adds
the pharmacy's day entries never got the once-only key although S1663 covered its doors (`/finance/sanjeevni/api/day-entry`, `/remove`).
Now the page is dressed like every other: the fetch wrapper adds `X-Once` and one retry; a double press writes once. The page's own text,
scripts and words are unchanged; it is read fresh from disk each time, as `send_file` did.

**Why in place, not a `to/` copy.** `finance_app.py` holds 10-digit references the number gate rightly refuses (D1688), so it cannot travel in
the repository. `patch_s1665.py` makes the one change from the live file's own anchor line, under the installer's hash gate (`FROM 6f2b21db`,
the result must equal `TO_PINS.md5`), which is F-472's rule: the anchor is read, not inferred.

**Proof.** `walk_s1665.py <finance_app.py> <dir with once_save.py> [<finance_approvals.html>]` — static (the block once, send_file gone,
compiles, the live page carries the day-entry mark) + live shape: the REAL `once_save.py` mounted on a loopback Flask app with S1663's cover
line; the S1665 route shape comes back dressed (`id="s1652once"`, the door in the wrapper's pattern, Content-Length right, no-cache); the
old `send_file` shape beside it does not (the fault). 15/15 on the changed file; the live file 11/15 (the control, red).
`rehearse_s1665.sh` — the installer on a made-up root: dry / install / again / undo / undo twice / red at 4 / red at 5 / killed at 4 / health
503 / a Traceback in the log / drift / no anchor / corrupt kit / no once_save / no lock left.

**Install.** `publish S1665` (his phone) — [1/5] sums · [2/5] the ground (ALREADY if the change is in) · [3/5] the change on a copy, walk green,
the live file red · [4/5] backup `.bak_S1665_6f2b21db`, place, read back, compile · [5/5] `clinic-finance` restarted, `/finance/healthz` 200,
`/finance/approvals` answers (302 to sign-in from the box), the log clean. `--undo` puts the backup back and restarts. `DRY=1` stops after [3/5].

**check:** once — the Doctor card's `once` row; and from his login `view-source:https://followup.dr-manoj.in/finance/approvals` carries `id="s1652once"`.

**Decided on reading, not built (D1699):** `job_pulse.py`'s `DB_TRACE` line for `/root/marg_ingest/logs/shadow.log` is inert once S1664 took the
shadow's cron lines out — `job_pulse` reads the live crontab and judges only lines that exist. No edit.
