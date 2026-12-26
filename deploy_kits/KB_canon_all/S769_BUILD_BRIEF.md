# S769 BUILD BRIEF — the Sanjeevni chat, 25–26 Dec 2026 (for Dr Manoj)

**What changed for you**
- **Every pharmacy payment button now saves once** (live 26-Dec): day entries, Darpan's cash handovers and claim answers, stock vouchers, purchase orders, dealer return slips. A second press, or the page retrying after the network drops, no longer saves twice. Your approvals page got the same from the main project's kit at 14:51.
- **The old Marg comparison job is switched off** (live 14:19). It ran twice a day against a September baseline and nobody read it. Its program and last results are kept.
- **The pull watchdog on your PC** no longer says "unknown" every half hour while a pull is running; it judges the last finished pull.
- **The Scan App's five "no supplier" papers** were two L.K. statements (all bills matched, October paid) and our own three return slips. Nothing was disturbed.

**Ready, not yet in**
- **The ordering engine written once (kit C).** One medicine under two Marg packs becomes one order line on the pack bought now (ONKET DT 15T in place of ONKET DT, LINVIZ 600 in place of the 6T). It installs only after three clean night checks; the third is tomorrow morning.

**Decided by me (your rule of 03-Sep)**
- The old "on the way" day-settings retire with kit C; the order book alone says what is on the way. The red box's display rule stays.

**What waits on you**
- Tomorrow after 07:10: one line in Termius if the night is clean — `publish S1603`.
- Publish the records when convenient (`PUBLISH_ALL.bat` on your PC).
- Next session on Fable: the mock-up of your order section, for your look.
