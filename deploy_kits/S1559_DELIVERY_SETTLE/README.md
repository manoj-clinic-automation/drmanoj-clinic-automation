# S1559_DELIVERY_SETTLE — short and missed supplies settled by the system (plan V2 kit 9)

Sanjeevni session 751 · 23-Dec-2026 · his "Yes, build" 07:01 IST on the mock-up
https://claude.ai/artifact/5mUMZ4vTxdujqrPs6dnTMa (v2, Hinglish words in Devanagari — his rule the same minute for every staff card).
F-2364 (the short-delivery settle, `claude/S749_SHORT_DELIVERY_SETTLE.md`) and S752's finding (six medicines dropped silently).

When a dealer's window is over and a medicine came short or not at all:

- **A plain typing error closes by itself** — the line asked 3× (look.times) its usual order or more, and at least half its usual bill came
  (OLMETIME H 20: 50 asked, usual 10, 6 came). No re-order. Darpan's card: "→ इतना ही चाहिए था · बंद".
- **Not supplied at all → S1179's re-order by the engine** (before: only lines come short were re-ordered; lines with nothing were dropped
  silently). The engine orders again at once on that dealer's card, or closes it "not needed now".
- **Missed twice running by the same dealer → Darpan is asked** on his order tab: "Dealer से बार बार नहीं आ रही" — the medicine, its stock,
  "N order से नहीं आई (since)", two buttons **फिर मंगाओ** (an again row on that dealer's next order, the engine's quantity) / **अभी नहीं**
  (closed). No automatic switch of dealer (his 07-Dec 18:29).
- Darpan's after-OK card (S1505 screen 2) in Devanagari, with a "→" line under each short or missing medicine saying what happened.
- **His page** `/finance/porders/s454/short` — "Short and missed supplies", the last 30 days (from settle.since), in English; one line opening
  "For your information" on his Purchase orders page links to it.
- **Old orders wording** — "goods came · still open in Marg" said of a medicine that never came (the rest of the bill came) now reads
  "not supplied (the rest of the bill came)"; on staff pages "दवा नहीं आई (बाकी बिल आया)".

Files of `/root/finance` (one block appended to each): `order_short.py` · `look_first.py` · `darpan_kal.html` (one script) · `order_sheet.py` ·
`porders_s454.py` · `owner_book.py`. New table `order_short_settle`; settings `settle.on` (1) and `settle.since` (2026-12-01).

**Proof:** walk 18/18 on the 23-Dec copy (the engine stood in; every decision family, the again rows written once, Darpan's two answers
through the look door, the words, his page, the old word, the switch off = as before); the old files red on 17; mutants 10/10, each with a
check only it turns red; S1505's walk 16/16 unchanged; Python 3.9; JavaScript `node --check`; rehearsal dry · red at 4 and 5 · install ·
again · undo · drift.

**On install:** within 5 minutes the first pass decides the lines not supplied since 01-Dec — up to the engine, some may be ordered again on
their dealers' cards today (Darpan can remove any line there, as always); three medicines go to Darpan as questions (DFO 4X GEL, DFO MR,
PANSPED L on the 23-Dec copy).

**Switch:** `settle.on` 0 = everything as S1179 and S1505 left it. **Undo:** `bash /root/deploy/repo/deploy_kits/S1559_DELIVERY_SETTLE/undo_s1559.sh`
