# S1763_NK_DTH_MATCH (NK Pathology, session 829, 31-Dec-2026)

**His words, 31-Dec-2026 10:52:** "For each statement is very cumbersome ... So keep minimal manual work in this. Revise your flow. IPD numbers are not mentioned in the statement. Neither
UHID numbers are mentioned." Step 2 of 2; step 1 is S1762.

**What it does**
- Each PDF added on `/finance/lab/dthpay` is read behind the page by this server alone: `pdftoppm` and the RapidOCR of `/root/xray_ocr/venv`. The lines' rupees must add up to the total
  printed on the statement; if not, the page says by how much and lets the wrong line or the total be corrected.
- A line is matched to a case by the name (as it sounds), the day of admission or the first lab bill, and the rupees (our bill, or our share of it). Only what is certain stands matched;
  two cases alike, a case paid already, the other kind, or none are asked, with the likely cases to tap, or "None of these".
- One tap confirms: the statement (closed, paid in the month after the work), its lines and its PDF are written into lab_dthpay's own tables in one go. Before it nothing is marked paid.
  He alone can take it back. A second statement of the same kind and month is refused.
- A case the discharge Excel already has as paid is matched too, and shown with what the Excel says; it is counted once.
- His own monthly figures of what DTH paid (S1760) go before the statements for May to December 2026, as before.

| file | from | to |
|---|---|---|
| finance/lab_dthread.py | new | see TO_PINS.md5 |
| finance/lab_dthpdf.py | 3e0d8cea | see TO_PINS.md5 |

Shavez and he confirm; Dr Bhawna sees. No staff duty is added or moved. Undo: `undo_s1763.sh`.
