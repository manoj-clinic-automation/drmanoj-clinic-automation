# S1549_DESK_MONEY -- the day's money on his Slip desk

The parent, S755, 22-Dec-2026. His 16:09: the total of the OPD, X-ray and procedure money in his slips desk only, not of any staff.

| file | what changes |
|---|---|
| `/root/finance/desk_place.py` 304b0db9 -> TO_PINS | a strip at the top of the Slips tab: Consultation, X-ray, Procedure, Total, for the day on the screen; its door `/finance/slips/deskplace/api/money` answers the login manoj alone |

The staff's desk (`parchi_desk.py`) is not changed and carries nothing of it. Nothing is written; no table, no setting.

How it counts: X-ray / procedure = the slip's charges less discounts and part refunds. Consultation = Docterz's own amount for the patient once an export has it, the usual fee until then,
less a discount or cash refund. Cancelled slips and slips with a refund written count nothing.

Proof: walk 21/21, the old file red, 14 mutants red; December's 16 working days against Docterz on a copy.
Undo: `bash /root/deploy/repo/deploy_kits/S1549_DESK_MONEY/install_S1549_DESK_MONEY.sh --undo`
