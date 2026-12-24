# S1592_OT_LINK_AUTO — the OT store and the OT master list kept in step by themselves

Scan App chat, session S763, 24-Dec-2026. His words at 07:10 IST: many store lines are left without a master-list entry to pick, and there is no automatic coordination between the two projects.

**What it does**

- `/root/assetapp/ot_count.py` changes from 915d9972 to f4ada19e. Every time his library page or the counts door (which the case pack reads) is opened, the store first does three things:
  1. follows the master list's merges (S1584);
  2. takes **the parent's own word**: the table `otl_store_link` (`ots:<id>` → item id) in `/root/finance/finance.db`, read-only, once the parent keeps one;
  3. links **by name** any line the master list now holds (S1577's rule).

  So a line the parent adds to the master list is linked here without anyone's tap. His own links are never moved.
- **One-time data step:** "Epidural mini pack" is folded into "Epidural catheter (mini pack)" (his word: the mini pack is the epidural catheter). A backup is kept.
- **The parent's part** (the board message scanapp_S763_to_parent_master_gaps): the missing master entries, and the `otl_store_link` table filled from its own page.

**Install:**
```
cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1592_OT_LINK_AUTO/install_S1592_OT_LINK_AUTO.sh
```

**Undo:**
```
bash /root/deploy/repo/deploy_kits/S1592_OT_LINK_AUTO/undo_s1592.sh
```

**Proof**

- `walk_s1592.py`: 8 checks green. The live file (the control) has 4 red.
- 4 mutants all red.
- Rehearsed on a made-up root.
