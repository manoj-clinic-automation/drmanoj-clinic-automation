# S1056_KC_SHADOW — kit S1056 · 01-Dec-2026 · Sanjeevni session 591 · K-C in shadow (D1189, D1190; his "start kc build" 21:51 IST)

**What it does:** every morning at 09:12 (Mon–Sat, IST) the system works out its medicine order with **K-C's rules** beside the live
list, and keeps it — nothing reception, Darpan or the dealers see changes; `order.source` and the live engine are untouched; no service
restarts.
- **The rhythm (D1189 D-a):** KEDAR / SHIVAAZ / GUNINA on Monday + Friday; YUVIKA and the mid dealers weekly on Monday; every other
  dealer every second Monday from 07-Dec-2026. Thursdays never. One row per dealer in `order_kc_rhythm` (data, audited) — the mid
  dealers are the four the plan named (JANTA, MANNAT, L.K., A.A.) plus every main dealer of 6+ of our medicines (RAVI, YOGENDRA).
- **The quantity (D1189 D-b):** cover = days to that dealer's next K-C day + lead + **7** (+ the single-source days where its row has
  them); never below the largest day's sale (the engine's floor); **no usual lot, no box of 10, no 14/21-day cap** (45 is the one sanity
  cap); the owner's own staff rounding stays (strips: 10, then tens). Every other judgment is the live engine's own (holds, optional
  lines, braces, arrivals, the return box).
- **How:** `order_kc.py` runs in its own process on an in-memory copy of finance.db and swaps five names of `order_rules` for the run
  (rules, rule_for, cover_days, the S644 shape, model_qty) and `purchase_app.plan_line`'s box; the web server never imports it.
- **Kept:** `order_kc_line` (day · dealer · kind fixed/interim/optional · medicine · qty · units · value · cover · due · next K-C day ·
  why), `order_kc_run` (one per day), `order_kc_audit`. `compare(con, day)` = K-C against the day's real order (Darpan's Marg sheet
  lines + a list Darpan OK'd). Settings: `kc.on` 1 · `kc.safety_days` 7 · `kc.anchor` 2026-12-07 · `kc.cap_days` 45.

**Files:** NEW `/root/finance/order_kc.py` (TO_PINS.md5) · crontab `# S1056_KC_SHADOW` · the data step `order_kc.py seed`.
Read only: `/root/finance/order_rules.py` 7201cf1a.

**Proof:** `walk_s1056.py` (17 checks on a copy -- v2 after the first server walk, F at the close: Thursday blocked for EVERY dealer, the engine checks on a second copy: the seed; Mon 07-Dec every dealer, Fri 11-Dec the big three, Tue nothing, Thu nothing
and no urgent line, Mon 14-Dec no fortnightly; the cover to the next K-C day + lead + 7 on Monday and Friday; no lot / box / cap; the
live engine byte-equal before and after in the same process, every swapped name back, also after a fault; nothing else written; a
re-run replaces the day; kc.on 0; compare adds up). Control on the live folder: every check red. Five mutants killed (safety 3, a name
not put back, the lot kept, Mon+Thu, a re-run not replacing). Past data: the replay on Darpan's 16 sheet days (S556/S578's method)
and the rhythm simulation — `03_WORKING_PAPERS\S591\S1056\proof\`. `rehearse_s1056.sh` on a made-up root.

**One line** (after his publish):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1056kit && \cp -rp /root/deploy/repo/deploy_kits/S1056_KC_SHADOW /tmp/s1056kit && bash /tmp/s1056kit/install_S1056_KC_SHADOW.sh
```
**Undo:** `bash /tmp/s1056kit/undo_s1056.sh` — the crontab line out, order_kc.py kept aside; the tables stay, unread.
