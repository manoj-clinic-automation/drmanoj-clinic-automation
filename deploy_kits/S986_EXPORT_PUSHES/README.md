# S986_EXPORT_PUSHES — the monthly-export pushes (D1114, kit C of S543_BATCH_SWAP_DESIGN)

**29-Nov-2026 · Sanjeevni session 550 · by Opus.**

**The ruling (D1114, 16:50–16:52 28-Nov).** The monthly Batch Stock export stays his; with it he exports the category-wise and the
salt-wise item lists. A push to his phone for each one — received, whole shop / filtered, refused — and one push when the month's set
is in. A box "This month's exports" on the Expiry watch page.

**What it does.** A small watcher (`monthly_exports.py`, every minute 07:00–22:59 IST) reads only the door's own record of each export
(`mi_file`). A Batch Stock is judged by the Expiry watch's own whole-shop test (its archived file, found by its checksum, against the
spine's closing — `expiry.whole_fraction`). Words: "Batch Stock received — whole shop (N items), checked" · "Batch Stock came as a
FILTERED list (N items; the shop holds M) — export the whole list again" · "Category-wise item list received" · "… REFUSED at the
door — <the door's reason> — export it again" · "All 3 monthly exports for <Month> are in". To his login only (setting
`exports.push_to`, default manoj), his Expiry watch page as the link. A push no device takes is tried 3 times, then left. Each export
is told once. At install every export already filed is marked seen — **no push for history** — and the current month too if complete.

The name `export_watch.py` is taken (S240's missed-export check, untouched); this kit's file is `monthly_exports.py`, its tables
`monthly_export_seen` / `monthly_export_month` / `monthly_export_meta`. A refusal counts as one of his three when the door typed it so, or matched its TITLE to that one alone while its columns did not (a title the door also matched to the daily closing stock -- the Batch Stock shares it -- is never his); other reports' refusals (e.g. the PC's daily closing stock) stay S240's. A Batch Stock not checkable at once is looked at again every 30 minutes for a day (then ONE push 'could not be checked -- export it again'), and taken as whole once the nightly Expiry watch judged that very file whole. The log gets a line only when it did something.

| file | FROM → TO | what |
|---|---|---|
| `/root/finance/monthly_exports.py` | NEW → 993a3bda | the watcher, the pushes, the box |
| `/root/finance/expiry_watch.py` | 38805560 → 2f507382 | the box "This month's exports" under the title (fail-soft) |
| crontab | + `# S986_EXPORT_PUSHES` | `* 7-22 * * *` (IST) under flock; `_off/ALL_OFF`, `_off/S986_OFF`, `exports.on` switch it off |

Reads (pinned, unchanged): `order_rules.py` 21e7cbee (the push) · `batch_swap.py` c2ae0531 · `export_watch.py` 33d6d71e.

**Proof.** `walk_s986.py` 35/35 on a copy of the real database, the real archived Batch Stock files and the 25-Nov spine snapshot:
the first tick seeds every filed export with no push; November judged whole and complete without a push; a made-up December (the
real rows moved): two pushes with the right words, refusals in the door's real shapes (a title-matched list with the wrong columns; one typed as the list) told, another report's refusal and an unknown title not, the third
in + ONE month push, nothing told twice; a filtered Batch Stock named filtered; a Batch Stock not checkable at once looked at again after 30 minutes and its result told; the nightly watch's verdict taken; a set completed on the month's last night told on the 1st; a push no device took tried 3 times; switched off is
silent; the page carries the box; the given copy never written. The control red on the live files. S979's walk 74/74 on old and new.
`live_s986.py`: the Expiry watch page identical old vs new once the box is taken out. Rehearsal on a made-up root (with a stand-in
crontab): dry · red@4 · red@5 · install · again · undo · wrong FROM. NO_PHONE_NUMBERS clean.

    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s986kit && \cp -rp /root/deploy/repo/deploy_kits/S986_EXPORT_PUSHES /tmp/s986kit && bash /tmp/s986kit/install_S986_EXPORT_PUSHES.sh

Undo: `bash /root/deploy/repo/deploy_kits/S986_EXPORT_PUSHES/undo_s986.sh`

**Reviews.** Cold review NOT SAFE: 2 MUST (most refusals never pushed -- the door types a title-matched refusal '' ; an unchecked Batch Stock stayed unread for good) + 3 SHOULD (a try counted after the push; reinstall after undo re-seeds; a log line a minute) + notes (the month's last night; a crontab without a final newline) -- all built in.
**Second look** NOT SAFE: 1 MUST (a daily closing stock's refusal -- title and header shared with the Batch Stock -- would have reached him as a Batch Stock refusal) + 2 SHOULD (the undo took the crontab line out after setting the tables aside; a Batch Stock never checkable stayed 'being checked') -- all built in; the installer also sets the tables aside when it puts things back after the first run.
**Re-look** SAFE; its SHOULDs built in (the closing push worded neutrally; the undo checks the crontab line is gone and sets the tables aside under the watcher's own lock; the restore's words). Known and accepted: a Batch Stock the door refuses for its columns is not pushed (its title and header are shared with the daily closing stock, so it cannot be told apart) -- the box then says 'not yet this month'; a refusal with an unknown title ('no signature matches') is not pushed either.
