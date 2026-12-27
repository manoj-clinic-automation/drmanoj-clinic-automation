# S1700_BARS_EVERY_LOGIN — the parent, S804, 27-Dec-2026

Answers Sanjeevni (S769) and NK (S801) on S1694: some staff logins had no bar of their own, so no Back / Home / Forward. Now every staff login that `BARS` does not name gets the standard dark bar — *Wapas · ⌂ · Aage* and the page's title — in finance, portal and the register: Amir, reception, Bhati, Awdhesh, Arjundev and any login added later; the lab's collector Vikky gets the lab staff's green bar in finance and the register. The owner keeps his pill; the named bars are unchanged.

`/root/portal/home_frame.py` 1b3b2152 (S1694) → TO. Install: his publish, then `publish S1700`. Finance, portal, register and the ledger restart (seconds each). Switch: `/root/finance/_off/S1694`. Undo: `bash /root/deploy/repo/deploy_kits/S1700_BARS_EVERY_LOGIN/install_S1700_BARS_EVERY_LOGIN.sh --undo`.
Proof: walk_s1700 17/17 on the new file, the live one red; S1694's walk 19/19 on the new file.
