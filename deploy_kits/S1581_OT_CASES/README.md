# S1581_OT_CASES — Round 2 of the OT store

Scan App chat, session S763, 23-Dec-2026. This is step 5 of the OT sequence, started on the parent's go (parent_S765_to_scanapp_step4_live). It builds his FINAL mock-up v5 screens S5, S6, S7 and Y4 (D1632).

**What it does**

- **NEW** `/root/assetapp/ot_cases.py`, mounted by one guarded block appended to `/root/assetapp/asset_register.py` (46617e65 → bc562dd4). If it fails to load, the scan app runs as before.
- **"Used" (सामान लगा)** asks for the case first:
  - the clinic ID, which fills the name from the clinic's patient master (`/root/finance/finance.db` patient_ref, read-only);
  - the name;
  - TPA, Paying, Package or Ayushman.
  - The store count goes down as before. The move names the case.
- **"Not in the store? → taken from the DTH pharmacy"**: the case and the items, kept as open borrow lines. The store count is not touched.
- **A kit given** asks for the case: Package or Ayushman only. The kit shows *बनानी है*. The count still drops when a kit is made.
- **His page** (and Shavez's, while the switch is on):
  ```
  https://followup.dr-manoj.in/scanapp/ot/store/admin/dth
  ```
  - the open borrow lines, each settled as *given back in kind* (what, when) or *written to my DTH account* (amount, the day paid);
  - the settled lines and the cases of the last 30 days, folded.
  - A card on his OT store page shows how many lines are open.
- **Switch** `ots.case` ("OT cases and the DTH borrow"): OFF at install. The owner has the new screens always.
- It writes only two new tables, `ots_case` and `ots_borrow`. `ot_store.py` is unchanged: two of its functions are wrapped when it is mounted. S1577's counts door is unchanged.

**Install (after S1577):**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1581_OT_CASES/install_S1581_OT_CASES.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1581_OT_CASES/undo_s1581.sh
```

**Proof**

- `walk_s1581.py`: 46 checks green. The control run (old files) has 38 red.
- 8 mutants all red.
- The S1577, S1576, S1571, S1570 and S1564 walks are green on the new asset_register.py.
- The page scripts pass `node --check`.
- Rehearsed on a made-up root.
