# S605 — your brief (the Scan App, 04 → 05-Dec-2026)

**Statements are never mistaken for bills any more (live since 12:23 on 04-Dec).**

- The two November statements that were set aside (**B-0391** Daanshi, **B-0392** Singhal) are back on the pharmacy lane.
- All 12 wrong "second scan of …?" flags are gone, including B-0303.
- **B-0397's dealer is L.K. Drug House**, set on your word.
- **Why it happened:** the scan app *asked* reception "same paper?" about a statement and that month's only bill (same dealer, same total), and the answer was "same". It now never asks that about a statement and a bill, and old look-alike flags clear themselves once the paper is read.
  ```
  https://followup.dr-manoj.in/scanapp/bills?month=2026-12
  ```

**The fault list (9 items) is written,** with the Sanjeevni chat's findings added: B-0403 (a summary given the wrong lane), B-0402 (an estimate read as a bill), the "second scan" calls on Yuvika 803 and Saisun, old misreads, and the scan app's database missing from the nightly copy.
```
D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S605\S605_SCANAPP_FAULT_LIST.md
```

**Your rule is now standing:** the scan app is the hub for every lane. Every change to it is checked against every page that reads scanned papers (pharmacy, clinic, X-ray, money, the accountants' pack) before it is installed.

**Next session — Fable:** the full analysis and the final correction plan. Nothing is built. Where your screens change, you'll see a mock-up first.

**One correction from me:** on 4-Dec I said the main scan-app file had been changed seven times since anyone read it whole. The record shows it was read whole on 2-Dec, with one change since. The real issue stands: the duplicate checks sit in five layers, and that is the first thing the plan puts into one.

**The publish (nothing follows it):**
```
D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat
```
