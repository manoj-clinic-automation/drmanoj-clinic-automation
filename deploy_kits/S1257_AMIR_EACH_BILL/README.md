# S1257_AMIR_EACH_BILL — Amir told of each new purchase bill, three ways (Sanjeevni session 681, 13-Dec-2026)

His words 10:52 / 10:55: Amir is to be told of each new purchase (not after 5), by WhatsApp, a phone notification and in his app "at all
the places", so he can enter it remotely (AnyDesk, S1256).

- `amir_visit.py`: for each newly scanned purchase bill waiting for Marg entry (his Bill entry list; a scan he said is already in Marg left
  out), once, 08:00–21:00 IST: one WhatsApp (the reception-phone queue) and one Web Push to his login (opens Bill entry). Never a scan from
  before the install. His daily "5 bills" WhatsApp stops; the owner's daily summary stays. Record: `s1257_told`.
- `amir_day.py`: every step except Bill entry opens with "Naya purchase bill: N — Marg entry kijiye".
- The phone notification reaches only a phone where Amir has allowed notifications in the app once.
Walk 8 cases; old files 6 red; mutants m1 G2 · m2 G3 · m3 G4 · m4 G5 · m5 G7 · m6 G8. Switch `/root/finance/_off/S1257_OFF`.
Undo: `bash /root/deploy/repo/deploy_kits/S1257_AMIR_EACH_BILL/undo_s1257.sh`
