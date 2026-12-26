# S1688_ZERODHA_FORTNIGHT — the broker's fortnightly papers file themselves (the parent, S800, 26-Dec-2026)

D1719's deferred part / D12 D. Zerodha sends, every fortnight and for each holder, a *Statement of Accounts of Funds* and a *Statement
of Accounts of Securities/Commodities* (HF5397 his, DM7535 Dr Bhawna's). The shelf read them as the broker's but knew no kind for
them, and the securities layout prints the holder beside "Company Phone", not beside the broker's name — so they sat as
"unplaced" for his eye, 8 by 26-Dec and 4 more each fortnight (the doctor's `statements` S3).

Now, in `packs.py` (four anchored edits; read whole at S693, S1289's bytes since):
* `zerodha_ident` reads the holder beside "Company Phone" too, and names the fortnightly papers by their own title and a period of
  20 days or less: funds → the statement-of-account slot, securities → the retention slot (`fortnight` flag).
* The shelf's pass files such a paper as **"filed — the broker's fortnightly statement (no bank lines are read from it)"**; nothing
  is read from it. The quarterly statement of account, the retention statement and the statement of transactions go exactly as before.
* The quarter cells on the packs page leave fortnightly papers out, so a quarter still waits for its own statement.
* The shelf's next hourly pass re-identifies the eight waiting files by itself (`_process_once` re-tries every unplaced file).

| file | from | to |
|---|---|---|
| /root/finance/packs.py | 04102dc2 (S1289) | see TO_PINS.md5 |

Proof: walk_s1688 8/8 (both layouts identified with made-up names; place(); the shelf's pass with its reader stubbed — three placed,
no bank line read from the two fortnightly papers; the quarter cell not satisfied by a fortnightly paper and satisfied by the
quarterly; unplaced() empty), control on the live file 3/8; S1289's walk 19/19 and S728's 27/27 on the new file; the installer
rehearsed (12 cases + a real DRY). Restarts clinic-finance. **check: statements** (its `unplaced` row should fall to 0 after the next
shelf pass and stay there).

Install: `publish S1688`, or after PUBLISH_ALL.bat:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1688_ZERODHA_FORTNIGHT/install_S1688_ZERODHA_FORTNIGHT.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1688_ZERODHA_FORTNIGHT/install_S1688_ZERODHA_FORTNIGHT.sh --undo`
