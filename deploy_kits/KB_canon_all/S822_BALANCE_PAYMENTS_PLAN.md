# S822_BALANCE_PAYMENTS_PLAN — balance payments on clinic slips (the parent, D1756)

**Written at session 822 (Fable 5.1), 30-Dec-2026 05:4x IST, on his FINAL 05:36 of mock-up v2:**
`https://claude.ai/artifact/SXmG9fqcjeo6F2bczrvWzk` (a Design canvas, five boards). **The build is OPUS's, a fresh parent chat.**

## 1 · His rulings, word for word (29-Dec 21:09; 30-Dec 05:06, 05:34, 05:36)

- 21:09: "a balance is marked ONLY on the slip desk; every balance is flagged to me; when the money comes it is reconciled on the slip desk and that updates the system's data; Docterz is NEVER entered at a later date (staff cannot after the day)."
- 05:06: "The balance slips can be made by me or shavez, change to simple English for all, if shavez makes them, it needs my approval on slip desk, and the balances stand on slips desk, for me and shavez, to see, and accept payment when it comes, the payment, when accepted by shavez comes to me on slips desk."
- 05:34: the red explanation box and the Reason row under the line: "not needed, remove". "I want very simple language to be there." His own edits on board 4: the evening line shortened to "Balances: slip … · slip …"; "still owed" made a link.
- 05:35 (answered, taken as his rule): part payments are accepted; no part on the slip's own day; the remainder is forgiven only by him.
- 05:36: **Final.**

Today's two: slip 1828 (HBK fibre slab, ₹3,000 − ₹600 discount = ₹2,400 owed) and slip 1829 (shoulder X-ray ₹500), both 'not in Docterz' on the 29-Dec check — the build's data step marks them (section 7).

## 2 · What is built (one new file, small guarded changes elsewhere)

**NEW `/root/finance/slip_balance.py`** — mounted from `parchi_desk.init()` in a try/except, as `slip_correct` and `desk_money` are (a failed mount prints `slip_balance NOT mounted`, the desk stands as it is). Flask + the standard library. Its own tables, created on first request (F-303). No patient name, number or secret in the file (F-185).

Who may: **manoj and shavez only** (`slip_adjust.owner_logins` for the owner; the login `shavez` by name, as `EVCHK_TO` names him). Reception's desk shows no Balances button and its doors refuse (403 in words). Dr Bhawna not included (not asked).

### Tables

```
slip_balance      id, slip_id, item_id (NULL = the whole X-ray/procedure slip), amount_p, day (the slip's day),
                  made_by, made_at, state (pending | open | paid | forgiven | back), ok_by, ok_at, note,
                  paid_p (sum of accepted + unaccepted payments, kept current), closed_at
slip_balance_pay  id, balance_id, amount_p, mode (cash | upi), day (received), taken_by, taken_at,
                  state (taken | accepted | queried | undone), acc_by, acc_at, query, undone_by, undone_at
```

States: Shavez marks → `pending`; his OK → `open`; his *Send back…* → `back` (one note, Shavez's phone rings; the line is a plain slip again — the evening check names it that evening as now). The owner's own mark → `open` at once (D1441's rule). A payment: `taken` (counted at once in the day it is taken); the owner's *Accept* → `accepted`; *Ask Shavez…* → `queried` (stays counted; Shavez answers in one line; the owner accepts or undoes). *Undo* on a payment the same day by the one who took it (audited) → `undone`. When `paid_p == amount_p` → `paid`. *Forgive…* (owner only) → `slip_adjust.add_discount` for the remainder, `own_ok` at once (the Discounts page carries it as now) → `forgiven`.

### Doors (all under `/finance/slips/desk/api/balance/…`, the desk's own gate `_gate()`, JSON in / out, the house two-tap — no confirm())

`list` (the box: pending / to-accept / open / taken today / the month folded) · `mark` (from the save — section 3) · `ok` · `back` · `pay` {balance_id, amount, mode} · `accept` · `query` · `answer` (Shavez's one line) · `undo` · `forgive` {balance_id, reason, note} · `month` (Excel: `?m=YYYY-MM`, his login).

Every write audited through `_audit` as slip_adjust does. `once_save` cover on `pay` and `mark` (a double tap writes one row).

## 3 · The slip desk (`parchi_desk.py` 2fb2a49d — read whole from the 30-Dec bundle; S1438/S1465 are the current shape)

- **The X-ray/Procedure line** (board 1): beside *Discount · Free* a third button **Pay later — balance** (`it.balance = 1` in the save body). No explanation box, no reason row (his 05:34). The line's amount owed = rate − discount. One per line; a line with a live chhoot/refund/radd is refused as desk_money refuses (one money change per line).
- **`api_save`**: after `log_slip` returns, for each item with `balance`, `slip_balance.mark(con, who, sid, item_id, amount_p)` — pending for shavez, open for manoj. The saved message adds "· balance ₹N (waiting Dr Manoj's OK)" / "· balance ₹N".
- **The day's list row**: `balance ₹N · waiting OK` / `balance ₹N` in red italics (board 1); `paid` once paid.
- **The top row**: **Balances · N open · M need you** (red when M > 0 for the owner; for Shavez the count only). Opens the box in place (board 2 / 2b): sections *Needs your OK* (owner only: new balances by Shavez, payments taken by Shavez), *Open balances* (find by ID / name / slip / mobile — `check_screens.find_people` as the desk's boxes do), *Taken today*, *This month* folded, Excel. Buttons as on the boards: `OK` · `Send back…` · `Accept` · `Ask Shavez…` · `Cash` · `UPI` · `Part…` · `Forgive…` (owner) · `Received…` · `Undo`.
- **Phone**: the desk's own phone order; the box stacks (board 2b).
- The *To settle* row gains the balances chip (red when something needs the viewer).

## 4 · Where the other pages learn about a balance (each a guarded read; `_has(con, "slip_balance")` first, else as today)

| file (pin, 30-Dec bundle) | change |
|---|---|
| `not_in_docterz.py` 4ad98ab0 — `rows()` | a slip with a live balance (state pending/open/paid/forgiven; not `back`) is left out of his "Slips not in Docterz" list; its `outside_for_day` / `explained_for_day` figures do NOT add it (no money came that day). |
| `evening_check.py` ed78bfd5 — `missing_slips()`, `panel_html()` | the same slips left out of the red list and of reception's push; the panel shows one grey line "Balances: slip N Name ₹A · …" (his wording, board 4A), no button. |
| `day_check.py` 7296c6e0 — `_parchi()`, the revenue match (S977) | the slip's day: a balance slip is neither "missing" nor "kept outside" — a note line only. **The day received:** a new leg `balances received` = Σ `slip_balance_pay` of that day, state ≠ undone, by mode; the one line reads *register = Docterz + balances received − refunds* (board 4B); a received balance never raises an `nf:` or `less:` card. |
| `clinic_money.py` 06560296 — `match_day()` | the day's expected cash / UPI include that day's balance payments by mode (cash → counted; UPI → matched in the MPR like any ICICI QR txn). |
| `clinic_revenue.py` df8223c9 — the month and day figures | a received balance counts on the day received under its head (X-ray / procedure by the slip_item kind), as a separate line "of which balances received ₹N" and the open total "still owed ₹N (not counted)" linked to the desk's box (board 4C). Open balances are never revenue. |
| `month_read.py` 87d95100 — `revenue()` (the console month view) | the clinic head's figure includes balances received that month (one `COALESCE(SUM…),0)`). |
| `owner_console.py` ac953c02 — *Needs you* | one line per pending balance / payment to accept, from `slip_balance`'s own door, each opening the desk's box (board 3 tile). |
| `portal/callback_clock.py` 5bd6fb04 — `send()` (read only, called) | the rings (board 4D): owner — "Balance marked by Shavez · ₹N — needs your OK", "Payment taken by Shavez · ₹N mode — accept"; Shavez — on OK / send back / query. The owner's own acts ring nobody. Tag `bal-<id>`, url the desk. |

The morning line on the console (board 3) adds "Balances marked: n (₹N) — m wait your OK" and "open over 7 days: n" (from `slip_balance` where `day < today − 7` and state open) — `owner_console`'s existing day line.

## 5 · What is NOT built

Nothing in Docterz, ever (D1756). No reception rights. No part payment on the slip's own day. No Dr Bhawna login. No change to `slip_log.log_slip`, `slip_adjust`'s tables, `nid_mark` (its CHECK stays; a balance is its own table, the readers skip by `slip_id`). No new tile: the console's Needs-you line and the desk carry it.

## 6 · Proof before install (the standing rules)

`py_compile` with `PYTHONPYCACHEPREFIX` outside the repository (F-2535). A walk on a made-up finance.db (box-shaped root: `/root/finance` + `/root/state_backup/code_bundle.py`, F-2466's lesson): Shavez marks → pending, owner OK → open, owner's own → open at once; pay cash/UPI/part → counted on the pay day only; accept / query / undo; forgive → a slip_adjust row approved by the owner; the four readers' answers for the slip's day (no red row, no 'outside' money) and the pay day (register = Docterz + the payment); the revenue month figures; reception refused on every door; a double tap one row. A CONTROL that goes red (the old files). Rehearsal dry / install / again / undo / drift / red4 / red5. check: crawl (the desk and the console from his login after install, read-only by the chat).

## 7 · The data step (in the installer, after the walk)

Slips 1828 and 1829 of 29-Dec marked as balances by the owner (`open`, made_by manoj, note "S822 data step, his 21:09 rulings"), amounts ₹2,400 and ₹500 from their lines; db backup `finance.db.bak_S<kit>_<stamp>` and an undo file beside. The 29-Dec evening list then clears by itself at the next read.

## 8 · Files to read whole first (pins of the 30-Dec 01:35 bundle)

parchi_desk.py 2fb2a49d · slip_log.py 7861bb94 (tables, `log_slip`, `items_from_form`) · slip_adjust.py f65d87ca (`add_discount`, `own_ok`, `owner_logins`) · desk_money.py d57d7866 (the money box's shape and refusals) · slip_correct.py c8cac696 (the S1438 button, so the new button sits beside it) · not_in_docterz.py 4ad98ab0 · evening_check.py ed78bfd5 · day_check.py 7296c6e0 · clinic_money.py 06560296 · clinic_revenue.py df8223c9 · month_read.py 87d95100 · owner_console.py ac953c02 · portal/callback_clock.py 5bd6fb04. Any PLANNED line on these by another chat is read on the board before the take.

*S822_BALANCE_PAYMENTS_PLAN · the parent · 30-Dec-2026 · to canon at the S822 close.*
