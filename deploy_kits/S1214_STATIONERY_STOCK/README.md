# S1214_STATIONERY_STOCK — K1 of the stationery build (Scan App S673, 11-Dec-2026)

**His OK:** 15:30 IST 11-Dec on the mock-up https://claude.ai/artifact/XA5FWDLgtbYxWQ7YHMdMJK (board **Main**, FINAL — the specification,
line by line) · his word 16:15 IST: *"Stationary items can come without orders also. Adhoc issue of items might be needed, so system shd allow it."*

## What changes on his page — https://followup.dr-manoj.in/scanapp/stationery

- Title **Stationery**, the lead line, **Show: Whole stock / Lab (NK) only**, the line *Monthly count · last … · next: Sukhveer, 1–5 …* and *To order · N items*.
- **1 · Tracked by number** — OPD slip, Receipt book — Clinic, X-ray / procedure slip, Booking slip (Lab), Receipt book — NK (Lab).
  *In use now* is read from the slip book (finance.db, read only): OPD and X-ray/procedure. The lab's two wait for the lab's reader
  (NK's data — asked of the NK chat). *+ A new print came* (from no. suggested = printed up to + 1). No figure is filled until he enters a print.
- **2 · Printed — counted every month** — the staff sheet's six counts (30-06 … 06-12) for the X-ray envelopes, the NK report pad and
  envelope, carry bags ('30 kg' kept as written); the cards *not counted yet*; NK Ayushman pad *received 1000 on 07-12-2026 (no challan yet)*.
  X-ray envelopes: *Expected* from the X-ray records (one envelope per X-ray study, by its film size; finance.db read only), amber when off.
- **3 · Regular stationery — the main stock** — as the stock book had it; *Opening stock* on a date (his only), a box beside each item.
- **4 · The Lab's own shelf** — Register 104 page (CA register) 7/5/4, Expense copy 2/1/1.
- **Received without an order or a challan** (his 16:15 word) — any non-numbered item, dated, with a note; it adds to the stock like a
  paper's line; Void if the challan comes later (kept, struck through). Ad hoc issue stays on *Stationery diya* (unchanged; K2 adds the sets).
- **Below, unchanged:** suppliers · to sort · NK lines · issues · counts · the Variety account and statement · the item list — now with
  **Kind** (numbered / counted monthly / regular) and **Where** (Clinic / X-ray / Lab) on every row. The old stock table is replaced by section 3.

Renamed (audited): OPD slip book → OPD slip · xray slip book → X-ray / procedure slip · X-ray envelope 8.5 x 10.5 → X-ray envelope small (8x10)
· NK AYUSHMAN PAD → NK Ayushman pad. New items: the 11 of the mock-up (above).

## How
One block inserted once into `/root/assetapp/stationery.py` (cfb3d8b5 → 73e4eb25) before its run section; `ensure`, `stock_book`,
`stock_page`, `item_post` and `init` re-bound at load (the S1213 shape). If the new page cannot be drawn, the old page is served.
New tables: `stk_meta`, `stk_print`, `stk_recv`, `stk_shelf`, `stk_shelf_count`, `stk_hist`. Data step once (`stationery.s1214_seed`,
key `stationery.s1214_seed`, one transaction; the stock of every item it does not name is proven unchanged or it rolls back).

## Proof
- `walk_s1214_app.py` on the real app, made-up rows and a made-up slip book: **22 green, 0 red**, twice; control on the live file:
  **20 went red as they must**.
- The earlier stationery kits' walks on the new file, equal to the live file: S623 34/0 · S674 23/3 (V16, V17, V22 red on the live file too, by S746) ·
  S735 10/10 · S741 6/6 · S743 6/6 · S746 15/15.
- `live_s1214.py`: the data step and the page on a copy of the live database (on the box, in the installer).
- `rehearse_s1214.sh` on a made-up root.

## Install (one server line)
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1214kit && \cp -rp /root/deploy/repo/deploy_kits/S1214_STATIONERY_STOCK /tmp/s1214kit && bash /tmp/s1214kit/install_S1214_STATIONERY_STOCK.sh
```

## Undo
```
bash /tmp/s1214kit/undo_s1214.sh
```
The renames put back, the items the kit made retired (kept), then `stationery.py.bak_S1214_cfb3d8b5` back and the scan app restarted.
