# S666 — NK Pathology: the lab flow rules the journey build follows (owner's inputs, 09-Dec-2026)

*Owner: the NK Pathology chat. Status: RULES OF RECORD for the A-D265 journey build (mock-up v5 → v6). Supersedes mock-up v5 where they differ. No patient name or number in this paper.*

## 1 · Who uses which screen (his word 12:41)

| Part | Users |
|---|---|
| Reception — sample received, slip no. + Lab No., urgent, report handover | **Shivani, Alisha, Shavez** (clinic reception logins) |
| Lab — report ready, check OK / Not OK, to reception | Ranjit, Sukhveer |
| Pathologist desk, alerts, PS log | Dr Bhawna |
| Entry from outside | DTH lab staff, collection-centre staff |
| Snapshot, late reports first | the owner |

## 2 · What identifies each patient entry (his words 13:21, 13:24)

| Kind (Labmate company) | Key | Booking slip | Money at the counter |
|---|---|---|---|
| **DTH OPD** | booking slip (DTH OPD book 7700–7799) in Labmate **Req. No** | yes | as Labmate |
| **DTH IPD cash · DTH Ayushman · DTH TPA / Cashless** | **IPD number** in Labmate's Ref. No + the panel company | **none per sample** | none expected (billed to DTH / the scheme) — never flagged |
| **Lab counter (walk-in, 1 NKP)** | booking slip (lab book 8200–8299) in Req. No | yes | as Labmate |
| **Collection centres** (Dr Bhatia 7500–7599 · Dr Mehta 7900–7999 · Dr Anju 8000–8099 · Dr Renuka 8300–8399) | booking slip of the centre's book | yes | as Labmate |

- A missing slip is flagged ONLY where a slip is expected. A DTH IPD / Ayushman / TPA entry is checked for its **IPD number** instead (the lab staff's morning list already asks for a missing IPD number the next morning).
- **Ayushman entries carry their own Lab No. series from 7001** (seen 09-Dec: 7001–7005), separate from the daily 1, 2, 3 … — the screens treat a Lab No. as unique within its series and day.
- Example of 09-Dec: 5 DTH Ayushman random blood sugars referred by Dr Sagar Agarwal (₹0, no slip — correct) and 1 DTH IPD entry (₹100 due, no slip — correct).

## 3 · The two admission books — TPA 6601–6700 and Ayushman 7800–7899 (his word 13:24)

These are **admission slips, not sample slips**: one slip per Ayushman / TPA hospitalisation; the staff add each day's tests to it across the stay; it is finalised at discharge; its top copy reaches NK from the DTH lab; the DTH discharge and the Ayushman / TPA discharge Excel entries are made from it. The build:

1. Daily samples of these patients are keyed by the IPD number only (no slip per sample).
2. **At discharge**, the lab staff's discharge step (live, with its stamp number) also takes the **slip number from the top copy**, and shows beside it every test Labmate holds for that IPD across all days — the paper slip is compared with Labmate before it is finalised.
3. The discharge register line is made from Labmate's own data — nothing typed into Excel again. The register stays the record; the slip number is stored in it as the link to the paper.
4. Flags: a discharge with no slip number · one slip number on two admissions · gaps in each book.

## 4 · The clinic ID (his word 12:22)

The number staff write in brackets after a Labmate name is the patient's **clinic ID**; Docterz files the blood report into patient history by it. Staff keep writing it so. The server keeps it as its own field (S1210, live 12:54: 446 patients). **Later:** blood results into patient history by the clinic ID.

## 5 · Already in place (foundation, 09-Dec)

Lab PC copy every 15 min by content (S1209) · Req. No kept, a late entry caught (S1207) · clinic ID kept (S1210) · today's counts in the reader's health file (S1210) · the interim reception page /finance/lab/aaya (S1208) — unused; the reception build replaces it, and its owner check stops listing IPD cases as "no slip".

## 6 · Build order (his word 12:39 — my sequence; live when I decide, one install)

Reception → Lab → Dr Bhawna → DTH / centre entry → his snapshot → results into patient history. Mock-up v6 carries these rules for his look before reception is built. Paper registers stay until a month matches.

*Written at S666, 09-Dec-2026 ~13:3x IST, from the owner's words 12:22, 12:39–12:41, 13:21, 13:24 and the lab PC read j_today_S666 (13:01, no names).*

## 7 · Added at the S666 close (16:3x)

- **His word 14:15:** the clinic ID is with the name; brackets may be missing — S1211 reads any bracket, an unclosed one, or a bare number at the end (463 patients).
- **His words 15:13 + 16:13:** study the minuteness of Labmate's data before building the screens — session 668 on Fable; then mock-up v6.
- **His word 16:10:** he hands over the DTH laptop on Sunday 13-Dec for setting up.
