# S1024_ORTHO_PAR — braces in the system's order, by a par per size

**Kit S1024 · 30-Nov-2026 · Sanjeevni session 579 · D1186 · F-1867 · built by Opus 5.5**

## What it does

The engine's order list (S994/S997, the system order on his Purchase orders page and Darpan's tab) never carried braces. From this kit, on the
orthotics vendor's own order day, **Monday** (his D-a words 22:08–22:10 IST: ordering clubbed, no Thursdays), the list gains YUVIKA's block:

* one line per size = **par − the higher of the shelf of record and Marg's closing − on order**, in pieces, never rounded to a lot;
* the **par** (his D-c, 22:08): **2** when the size sold 4+ in 60 days, **1** when it sold in 90 days, **0** otherwise — computed at every list
  from the spine's sales, never stored; **his own number wins** (the buying-rules page's per-item *keep*, else S403's owner keep on the exact name);
* a size the record calls short but Marg holds → an **optional** line, "a count settles it" (D-d: the record questioned, not obeyed);
* a par-0 size sold since the last brace day, none on the shelf → **one optional line** (goes only if he or Darpan ticks it);
* a name Marg's closing no longer holds (an old name) never makes a line; a held size (never / on-demand / internal) never makes a line.

Darpan's own brace lines are never refused — this kit only **adds** the system's lines. The medicine lines are untouched (proven equal).
S403's orthotic page, its seed and Darpan's *Orthotic kam hai* card are left exactly as they are (its names lag Marg's renames; K-B settles the card).

## Files

| path | FROM | TO |
|---|---|---|
| /root/finance/order_rules.py | 280c79d9 | see TO_PINS.md5 (one appended block: plan() adds the brace block) |
| /root/finance/ortho_par.py | NEW | see TO_PINS.md5 |
| finance.db | — | YUVIKA's row in order_supplier_rule (weekly MON, fixed, lead 2, Sun/Thu blocked, min order 0) + five `ortho.*` settings, audited |

Switch: `ortho.par_on` (1). At 0 the plan is the engine's, byte for byte.

## Install (one server line)

```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1024kit && \cp -rp /root/deploy/repo/deploy_kits/S1024_ORTHO_PAR /tmp/s1024kit && bash /tmp/s1024kit/install_S1024_ORTHO_PAR.sh
```

[1/6] gates · [2/6] FROM pins + reads + compile · [3/6] the walk on a copy of the live db (the newest Monday), twice, the control red ·
[4/6] place, restart, doors, modules, log · [5/6] the row + the live shape on a copy · [6/6] INSTALLED. Undo: `bash undo_s1024.sh`.

## Proof

* walk 22/22 twice on the 30-Nov copy (Mondays 23-Nov, 09-Nov, 30-Nov); the control (FROM order_rules) red by behaviour (W1, W7, W10, W11).
* replay, 8 Mondays 05-Oct → 23-Nov (as-of record, 25-Nov spine): 22 lines (≈3 a Monday, 22 pieces) + 12 optional "count first";
  control par 0 → an empty block. Darpan's 20 brace lines and YUVIKA's 36 billed sizes in those weeks: 43 of 46 were sizes the record AND
  Marg already held at or above the par — the thin par (D-c) orders fewer braces than his hand; 19 listed sizes were empty on both and sold
  in 90 days, nobody re-ordered them.
* live shape on the 30-Nov copy (Monday): 3 lines · 3 pieces · 3 optional.
* rehearsal on a made-up root 10/10: dry · red@4 · red@5 · install · again · undo · reinstall · undo refused after a later change · wrong FROM ·
  an existing ortho_par.py.
* cold review SAFE (0 MUST; SHOULD 2-5 built in as v1.1: rate basis, the engine's note kept, par-0 needs Marg 0 too, undo takes out the
  unsent brace lists; SHOULD 1 -- the S605 card and the system block both feed YUVIKA's card once order.source = system -- is K-B's to settle
  before any switch). Second look SAFE (0 MUST; its two SHOULDs built in: undo takes out only the system's unsent brace lines --
  a line Darpan added stays, a 'darpan' row is never touched -- and a darpan_ok row of the system's own goes too). Walk W6e proves it.
