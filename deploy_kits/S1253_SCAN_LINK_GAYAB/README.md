# S1253_SCAN_LINK_GAYAB — a bill missing from Marg's report keeps its scan (Sanjeevni session 681, 13-Dec-2026)

His point 09:57 (Amir): a bill already in Marg was called "not in Marg" when its scan came. His "ok build" 10:05 on mock-up
https://claude.ai/artifact/YUW2TsQBPwgG71c3sLrhNV (artboard "2 · Bill entry").

**The 10-Dec case.** Marg's November bill-wise report of 09-Dec 20:08 and 10-Dec 09:35 came without four bills of 10-Nov (Daanshi 243,
Gunina 94531 and 94390, Bass 8037) that had been in Marg, and joined to their scans, since 11-Nov. The S439 pass unlinked the scans ("the bill
left the live exports"); they fell back on Amir's enter list and into the S849 question, which put first two Marg bills that already had
their own scans (644, 676 — same amount, another number). Amir tapped "same" on them. The 11-Dec 18:28 report brought the four bills back;
they re-joined by themselves.

**Now.**
- `purchase_app.py` — S439 step 1 asks `_s1253_keep` before unlinking: a bill gone from the live report keeps its scan; `scan_gayab.py`
  keeps one open "gayab" row. After every pass `scan_gayab.sweep` closes a row whose bill is back ("back") and settles Amir's
  "pehle se hai" taps. One counted edit + one block at the end.
- `scan_ask.py` — the candidates of "is it this Marg bill?": a bill with its own scan is never the suggested one and comes after the free
  ones (still choosable: a true second scan). One block before `__main__`.
- `scan_gayab.py` (new) — the two tables `s1253_gayab`, `s1253_said`; `keep` · `sweep` · `gayab_rows` · `answer` (in_marg · reentered ·
  removed) · `said` · `said_state`. Amir's screens use them in kit S1254.
- Data step: the three wrong "second scan" marks of 10-Dec (scans 306–308 on bills 644/676) cleared.

Walk: 10 cases on a copy of finance.db with a made-up asset app (never the live one): keep · not on the enter list · one row · back closes ·
'hata di' unlinks · off = old · 'pehle se hai' waits then flags · candidates free first · keep refuses after 'hata di' · sweep closes.
Old files: 10/10 red (control). Mutants each red on a case only it turns red: m1 C8 · m2 C9 · m3 C7 · m4 C1.

Switch: `/root/finance/_off/S1253_OFF` (or ALL_OFF) — the old unlink, nothing listed, no tap taken.
Undo: `bash /root/deploy/repo/deploy_kits/S1253_SCAN_LINK_GAYAB/undo_s1253.sh`
