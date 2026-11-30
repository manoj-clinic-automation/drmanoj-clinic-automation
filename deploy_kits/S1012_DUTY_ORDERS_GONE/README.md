# S1012_DUTY_ORDERS_GONE — the parent, S568, 30-Nov-2026 (F-1686)

**What changes for the staff:** reception's *"Order ka maal nahi aaya — call kariye"* line and Shavez's *order follow-up* line on
Aaj ka kaam stop counting orders the order page no longer calls late: an order whose open lines are all **not needed** (S958's one
rule — his stop, *came*, *Ab nahi milta* asked, Darpan's *Abhi nahi chahiye*; his *keep* brings it back), and a line that **came on
another dealer's bill** (S628). Measured on the 30-Nov copy at 19:30: reception 7 → 3, Shavez 10 → 6 — now equal to the order page.

| file | owner | FROM | TO |
|---|---|---|---|
| claude_code_briefs/DUTY_MAP.json | shared (the parent + Sanjeevni) | v25 (DUTY_MAP_v25.json) | v26 (DUTY_MAP_v26.json) |
| claude_code_briefs/DUTY_MAP.md | shared | — | one dated entry |

- Only the two `due_sql` strings, the map's `version` and `kit` change (`make_s1012.py` remakes v26 from v25 byte for byte).
- `aaj_seed.REWRITE` (the floor's own piece) is untouched and still fits both duties: the new CTE `LN` comes after `S` and reads
  `main.purchase_order_line` itself; the floor stays on the orders.
- **No server line, no installer, no restart:** the server takes the repository at its own half-hourly pull (S822, 7 and 37 past).
  `check_s1012.sh` is a read-only checker; it need not be run.
- Proof (the 30-Nov copy): walk 6/6 — W1 reception = the order page's late orders at 98 clock times 13-Oct → 30-Nov (count and
  since); W2 Shavez = late orders + open carries; W3 marking every line of a late order *Abhi nahi chahiye* takes it off at once;
  W4 the floor's piece fits and the floored SQL runs; W5 a missing not-needed table makes the line UNREAD, never a count.
  The control (v25) red on W1, W2. aaj_kaam.build_all on the copy: v25 7 / 10, v26 3 / 6, no error, nothing held back.
- Undo: put `DUTY_MAP_v25.json` back as `claude_code_briefs/DUTY_MAP.json` and publish.
