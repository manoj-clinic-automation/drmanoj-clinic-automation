# S1565_SYSORDER_PREVIEW — the system's own order of the day, for his eyes only

Sanjeevni session 751 · 23-Dec-2026 · his ask 11:41 IST: "I need the system to generate an order today so that I can see what it generates."

The system still makes its medicine order every day (order_rules' tick → `order_proposal`, in the morning and again at 12:50) — the hold of
03-Dec (D1240, `sysorder.on` 0) only stops it being shown and sent. This kit adds one page for the owner:

`https://followup.dr-manoj.in/finance/porders/system-preview` — today's system order as his English order sheet (every dealer, every
medicine, shelf, days left, the quantity), under a banner that says it is a preview, nothing is sent, and Darpan and reception do not see it.

It is drawn from a **throw-away copy** of `finance.db` (SQLite's own backup, deleted at once) in which `sysorder.on` is 1 — the live
database is only read; the hold, Darpan's tab, reception's cards and the pushes are untouched.

Files of `/root/finance`: **`sys_preview.py` (new)** · `owner_book.py` (one block — its `init` mounts the route).

**Proof:** walk 5/5 on the 23-Dec copy (the 22-Dec list: 10 dealers, 19 medicines; the database given unchanged byte for byte; the copy
gone; mounted once; the owner 200, reception 403); the old files red on 2; mutants 5/5; Python 3.9; rehearsal dry · red at 4 and 5 ·
install · again · undo · drift.

**Undo:** `bash /root/deploy/repo/deploy_kits/S1565_SYSORDER_PREVIEW/undo_s1565.sh`
