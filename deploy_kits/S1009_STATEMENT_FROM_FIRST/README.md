# S1009_STATEMENT_FROM_FIRST — kit S1009 · 30-Nov-2026 · Sanjeevni session 565

**What it does** (the owner's word 10:37, D1156; his "Ok , build" 11:13 on artboards 5 + 5a of `https://claude.ai/artifact/C6ynKK3e7wojVxjNcUuG63`):
the bill-wise statement no longer waits for Amir's month-end Marg export.

- **From the 1st** version 1 is made from the bills the system already holds (Amir's routine month-to-date exports). The pharmacy scans
  with no Marg bill stay their own group ("स्कैन हुआ, Marg में अभी नहीं"), as before. Reception and Darpan start that day.
- **Marg's month-end report** (bill-wise or supplier-wise, covering the whole month, TAKEN after the last day) only **proves** the list:
  `bws_month.proved_at`. Step 1 — and so the lock and the NEFT — waits for that proof too (new stage `proof`; his card and the lock line
  say "waiting for Marg's month-end bill-wise report to prove the list (Amir)"). From `bws.export_ask_day` (3) of the next month
  **Amir's card** carries "Bill-wise report: Marg se export karein" until the report is in.
- **When the report brings the scanned bills**, the server compares, not reception: a new Marg bill that matches a scan reception had in
  front of it when it finished (the scan's own link in `purchase_scan_link`, else the same bill no.; the amount within Rs 1) counts as
  matched (audited `bws_carried`). Every other new, changed or removed bill goes back to reception, named, as S1007 built it.

**File**: `/root/finance/purchase_statement.py` 718443fd (S1007's TO) → see `TO_PINS.md5` (v1.1). Its own table `bws_month` gains three
columns (`proved_at`, `proved_md5`, `rec_scans_json`), added by its `ensure()`; one new setting `bws.export_ask_day` (3).
Nothing else is touched (`amir_day.py`, `porders.py`, `purchase_app.py`, `scan_register.py` already call this module).

**Install** (his publish, then one server line):

    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1009kit && \cp -rp /root/deploy/repo/deploy_kits/S1009_STATEMENT_FROM_FIRST /tmp/s1009kit && bash /tmp/s1009kit/install_S1009_STATEMENT_FROM_FIRST.sh

[1/6] kit gates · [2/6] the FROM pin, compile on both pythons · [3/6] the walk on a copy of the live database twice + the control on the
live file (must go red) · [4/6] backup `*.bak_S1009_*`, staged then renamed, read back, finance restarted, the modules load, the log
clean · [5/6] the walk on the installed file · [6/6] INSTALLED. Any red after placing puts it back. Undo: `bash /tmp/s1009kit/undo_s1009.sh` (also resets a month listed before Marg's report, so S1007's file cannot complete it without that report; marks are kept).

**Proof** (built in the device VM on the 30-Nov database copy and the 30-Nov code bundle with S1007's TO files): walk_s1009 35/35 twice (incl. a bill keyed twice, another dealer's same bill no., a return, the lock gate, a newer report),
the control (S1007's file) red at A2/A4; cold review NOT SAFE (2 MUST: the walk's C1 on a database that already has the columns; one scan carrying many bills / another dealer's bill) + 8 SHOULD -- all MUST and 7 SHOULD built in (the label count left); second look 1 MUST (undo reset before the restart) + 5 SHOULD built in (reset_s1009.py after the restart, also on a put-back; FINAL months untouched; stale notes cleared; never creates a db; one proof test); S1007's own walk 68/71 on the new file — the three that differ are exactly its "not ready
without a month-end export" checks (W2b, W2c, W2f), which this kit changes on purpose.
