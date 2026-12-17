# S1439_FREE_GOODS_READ (Sanjeevni, S718, 17-Dec-2026) -- the scan reads the free goods; a misread line is called one; the paper full size on the PC
The owner, 15:39, on the Purchase bills page: Ess Kay 1339's paper carries 5 free strips and the scan said 25; the paper opens too small on his PC; Gunina's CHEXID D line,
read as 0, was described as if Marg were wrong. "If the system can do something about it, tell me; otherwise it should be flagged as such for us to resolve."
**Read by eye first (five papers):** Ess Kay prints FREE in its own column; Gunina prints Sch%/Qty, on the same line (BRUTAFLAM 10 + 5, 20 + 10) or as a zero line (CHEXID D 0, 1 free).
**/root/assetapp/claude_reader.py** (the Scan App's; one block at the end): PHARMACY_PROMPT says where free goods are printed; when a line's free goods or quantity stay unread, the
paper is looked at once more for those two columns only; a blank is filled; two answers -> the printed total quantity decides, else the line is marked free_doubt / qty_doubt. No change
to the reading's shape, the statements, credit notes, vouchers or the desk's reader. At most one more call a bill, inside the day's limit.
**claude_free_pass.py** (new): the same look, once, over the medicine bills already read since 1-Nov; the installer runs it (five known bills first, then the rest behind).
**bill_lines.py, provisional_s781.py:** "25 + 5 free" on the bill's side; the free goods said beside another fault; where the bill's total agrees (and Marg's own lines make that total)
a line whose money differs is "Scan unclear: look at the paper", in amber, never Marg's fault; free goods entered in Marg as bought differ in nothing; from 1000 px the card is as wide
as the window (to 1400) and the paper opens under the lines, full width, full height. The phone is unchanged.
**Proof:** walk_s1439.py 24/24, the old files 18 red; 25 mutants all red; S1436's walk as before but W5, whose made-up bill did not add up (the real case, Deepam 772, is D13).
The accuracy of the second look is proven only on the box: the installer reads the five papers again and says how many came right.

    publish S1439
