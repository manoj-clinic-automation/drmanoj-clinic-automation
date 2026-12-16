# S1415_AMC_FROM_PAPER — kit S1415 · Scan App session 713 · 16-Dec-2026

**What it is.** The owner, 14:40 IST: scan 448 (B-0448) is the AMC of a lab machine, how to file it properly; his **"Fix both, build what you need to do"** 15:00.

**Cause.** A machine's AMC is filed on the machine's own page (Cover history) by typing the paper's number there; nothing on the paper's page led to it. And the console's 'next renewal' (S1372) read the Renewals list only, never a machine's cover.

**The change.** Two files of `/root/assetapp/`, ONE appended block each, rebuilt on the box (`make_s1415.py`). No data step.

1. `asset_machine.py` 542e2649 → TO: on a bill's page 'File as a machine's AMC ›' (a button when the paper's words say AMC / CMC / maintenance contract, a small link otherwise; none on pharmacy, rejected, copy, page or patient papers). It opens a short form: machine picked only when the paper names exactly one, company, amount, and dates when the paper has one clear pair. Save = the machine page's own 'Add cover', with this paper on it, and one reminder in Renewals. The bill's lane, amount and status are untouched. Owner, and the manager while `machine.on` is on.
2. `rm.py` 8b38092a (S1372) → TO: 'next renewal' names the nearer of the Renewals list and the machines' AMC / CMC / insurance (the longest of each machine; not a warranty; not one ended over 60 days ago).

**Proof.** `walk_s1415.py` on the real app with made-up machines and papers: kit 25/25, control (the live files) red, ten mutants red; the console's line read as the console reads it (by path, read-only). Rehearsal: dry · red at [4/5] · red at [5/5] · install · again · undo · reinstall · drift of either file.

**Install (one line on the server):**
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1415kit && \cp -rp /root/deploy/repo/deploy_kits/S1415_AMC_FROM_PAPER /tmp/s1415kit && : > /root/deploy/S1415_install.log && (setsid nohup bash /tmp/s1415kit/install_S1415_AMC_FROM_PAPER.sh > /root/deploy/S1415_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1415_install.log)
```
**Undo:** `bash /tmp/s1415kit/undo_s1415.sh`
