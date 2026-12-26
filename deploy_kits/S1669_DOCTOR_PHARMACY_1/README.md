# S1669_DOCTOR_PHARMACY_1 — the parent, S792, 26-Dec-2026

**What:** eight read-only doctor checks from the deep reviews D10 (Sanjeevni) and D11 (the Scan App), and F-2464's accept rule.
One file: `/root/finance/doctor_core.py` 5fee6703 → TO_PINS (416bea46). No Sanjeevni, Scan App or NK file is touched: their own
readers are imported by path under the doctor's own names and run on their databases opened read only.

| check | reads | S2 | S3 |
|---|---|---|---|
| pharm-bank (sanj) | `sanjeevni_approvals.bank_view` (the bank card's own matching) | a 'bad' row older than 3 days — needs him (record or name it) | — |
| pharm-cash (sanj) | `darpan_kal._pending_days` kind 'unlogged' | over 7 clinic days | over 3 clinic days (Sundays not counted) |
| medical-pc (sanj) | `/root/marg_ingest/medical_seen.json` + owner_notice's window settings; manojz's newest pull (2 h) | silent past quiet_min after today's first beat; not heard by first_by | reports waiting 1 h; agent not up to date; kit behind; stick 2–3 d; offsite not complete |
| order-day (sanj) | `order_day_watch`'s last row before today, judged again by its own `state()` | told 'nothing recorded' and still nothing | — |
| spine-compare (sanj) | `spine_state.json`, `spine_compare_latest.txt` | gate below full; last failure after last success | EXCEPT up >10 in 7 days (history in `clinic_kv`); a sale day of the last 30 with line counts differing. MRP: information only (D1701) |
| scan-reader (scan) | `claude_reader.state()`; `otherdoc_read.candidates`; `reader_watch.log`'s age | stopped / no key | documents waiting >1 day; the watcher's log >15 min while on |
| scan-stationery (scan) | `stk_numbers.pending`, `stk_give.items/give_from`, `stk_book_issue`, `stk_numbers.booking_state` | give_from gone; a book given twice | numbers to enter >3 days; the Booking slip's silent fallback |
| scan-widget (scan) | `scanner_widget.js`: both public addresses, `node --check` where node is on the box (it is not today: that step left out), six surfaces' code | — | any miss |

**F-2464's rule** (errors adapter): a GET 405 to a save-only door is accepted by rule as an install's read-back — the six known keys,
or once within 2 minutes after its app's gunicorn start (the journal). **D10 K:** the medical PC's two 'busy' 503s accepted by rule.

**Decided on reading:** the reader's watcher is judged by its log's age (its state file is written only when it tells); the widget is
fetched at `followup.dr-manoj.in/finance/scan/widget.js` and `/scanapp/scan/widget.js` (both read 200, 102,726 bytes, 26-Dec);
the leg *Sale bills from Marg* stays at 50 h (a Sunday or holiday gap would turn 26 h red every Monday; medical-pc and reports_watch
catch a dead road inside the day).

**Proof:** walk_s1669 68/68 (finance side on a copy of finance.db, Scan App side on a made-up assets.db made by the real asset_register,
a loopback server for the widget); control (the live file) red; S1652 34 · S1650 28 · S1647 14 · S1645 16 · S1637 16 · S1636 16 ·
S1632 20 · S1627 43 · S1623 22 = live. The installer reads step 0 and runs the eight checks once on the live data (read only).

**Install:** `publish S1669` (phone) — or after the double-click of PUBLISH_ALL.bat:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1669_DOCTOR_PHARMACY_1/install_S1669_DOCTOR_PHARMACY_1.sh`
**check: pharm-bank, pharm-cash, medical-pc, order-day, spine-compare, scan-reader, scan-stationery, scan-widget.**
