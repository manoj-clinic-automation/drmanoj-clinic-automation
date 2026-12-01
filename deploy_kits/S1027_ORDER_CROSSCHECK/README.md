# S1027_ORDER_CROSSCHECK — Darpan works on the system's order; his OK sends it

**Kit S1027 · 01-Dec-2026 · Sanjeevni session 583 · D1193 · D1194 (K-B1 of S581_KB_BUILD_PLAN) · built by Opus 5.5**
Approved screen: mock-up v7 `https://claude.ai/artifact/UN4zBVsWb9SajUHLL2isHm` (his "ok" 06:16 IST, 01-Dec).

## What it does

On an **order day with the system's list and no Marg sheet of that day**:

* **Darpan's tab** (phone and PC — a table on a wide screen): the red line *⏳ Abhi OK nahi hua — order kisi dealer ko nahi gaya*;
  **Pehle ye faisle** on top (old medicine not come · reception's *dealer ke paas nahi* · a wrong bill — the same doors as D1053);
  the system's list with − / + / ✕ / *+ Dawa jodo* (S1005/S1010's doors, unchanged); **✓ OK karo — order aage bhejo** (two taps; shut
  until every decision is answered); **🖨 Print karo (sirf dekhne ke liye)**; the two folds (*Dealer se aana baaki*, *Out of stock /
  substitute*). After the OK: one green line *✓ Aaj ka order OK — N dawa*.
* **The OK**: one transaction — the list's snapshot (`order_sysfinal`, source darpan) · the day's open proposals → `darpan_ok` (S485's
  pakka) · `order_day_road` = darpan · the decisions' key moves to `day:<today>` with their *later* answers · D1053's final for the day.
  From then `order_sheet.source()` answers **darpan** for today only: reception's cards are exactly the list Darpan OK'd (S454's darpan
  branch, unchanged) plus any Marg-sheet line still to be ordered (an older sheet's, or an old line Darpan put back before his OK — it
  rides on its dealer's card, shown once), and the WhatsApp lock opens.
* **Before the OK** reception's *WhatsApp all* waits (Call stays open) and its banner says *Darpan ke OK ka intezaar*.
* **His page** (Purchase orders, the system order section): *Not OK yet — nothing has gone to any dealer*; his button reads *OK — send to
  reception* (the same door, the same gate); after the OK *OK — sent to reception* and **Take the OK back** (two taps; only while nothing
  is ordered from it; checked and changed under one write lock). A Marg sheet that comes after the OK is not ordered (the extra order is K-B2) — his page says so.
* **Pushes** (cron `S1005_ORDER_PUSH`, each person to their own page, each person retried until their phone takes it): 09:30 the list is ready — him and Darpan; 13:00 no OK and no Marg
  sheet — both; Darpan's OK — him; the list reached reception — reception (`order.notice_to` less Darpan and him).
* **Darpan's "Orthotic kam hai" card** leaves Kal ka hisaab on such a day (`sysorder.ortho_card` = 0; braces come in the system's order,
  F-1875). A Marg-sheet day keeps the card: until K-B2 it is that day's only road for braces.

**Found in the read (S1024's fault):** `order_rules.py` is run by the cron as a script, and S1024's `plan()` block sat below its
`if __name__ == "__main__"` line — the 09:00 list and the re-make never added braces. The guard now stands last.

A day **with** a Marg sheet of that day: every screen, door and push exactly as before (proven byte for byte), except that the 11:00
"not final" push to him is gone (it was about the shadow list).

## Files

| path | FROM | TO |
|---|---|---|
| /root/finance/order_road.py | NEW | see TO_PINS.md5 |
| /root/finance/order_sheet.py | c2d599d3 | one appended block (`source`) |
| /root/finance/order_d1053.py | 9d65cf0a | one appended block (`live`, `sheet_now`, `locked`, `banner_html`) |
| /root/finance/order_today.py | 34a09f4e | one block before `main()` (`_rows`, `payload`, `act`, `tick`, `push_final`, `sheet_html`, his page) |
| /root/finance/darpan_kal.py | 9c0941a9 | one appended block (`road` on the tab; the Orthotic card) |
| /root/finance/darpan_kal.html | fa6743d3 | one script block (screen A) |
| /root/finance/order_rules.py | f7ed7113 | the main guard moved last (S1024's brace block sat below it: the cron's 09:00 list never called it); the Hub's *Order not sent* lines kept out on a road day |
| finance.db | — | `sysorder.push_to` + darpan · `ready_at` 09:30 · `remind_at` 13:00 · `road_on` 1 · `ortho_card` 0 (found values kept for undo) |

Switch: `sysorder.road_on` (1). At 0 every screen and door is as before this kit.

## Install (one server line)

```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1027kit && \cp -rp /root/deploy/repo/deploy_kits/S1027_ORDER_CROSSCHECK /tmp/s1027kit && bash /tmp/s1027kit/install_S1027_ORDER_CROSSCHECK.sh
```

[1/6] gates · [2/6] FROM pins + reads + compile · [3/6] the walk on a copy of the live db, twice, the control red · [4/6] place,
restart, doors, modules on both pythons, log · [5/6] the settings + the live shape on a copy · [6/6] INSTALLED. Undo: `bash undo_s1027.sh`
(refused while today's OK is in).
