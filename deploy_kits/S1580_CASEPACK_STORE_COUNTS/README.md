# S1580_CASEPACK_STORE_COUNTS -- the case pack shows what our OT store holds (the parent, S765, 23-Dec-2026; step 4 of the order agreed with the Scan App)

The Scan App's counts door went live 23:09 (S1576, S1577; board installed_S763_S1576_S1577). One file: `/root/wa/casepack/casepack_page.html` 8dfb1ede (S1579's) -> TO, one more script block before `</body>`. No restart.

- Under the library line on the OT list tab: 'Our OT store now: n of the lines covered . m short (from the DTH pharmacy) . k not yet linked by the store'.
- Each line the store has linked to the library: 'in our OT store (have)', or 'store has x . y from DTH pharmacy', with the nearest expiry when the store gives one. The OT kit's items are not asked of the store twice. A line the store has not linked shows nothing (never a guess).
- Package and Ayushman: the WhatsApp text and the print end with 'From the DTH pharmacy (not enough in our OT store)' and the shortfall.
- Reads `GET /scanapp/ot/store/api/counts` only (owner / manager logins). If it cannot be read, a line says so and the list is S1579's.

Proof: walk_s1580_browser.py 14/14 beside the real ot_library and a made-up counts door (390 and 1366 px), its control (S1579's page) red; counts door down: says so. walk_s1580.py on the box 8/8, control red. Read live before the build from his login: the door answers ok, S1577, 13 linked ids. The installer rehearsed.
