# S1535_RECORDING_TEST -- can the reception phone send its call recordings? (the parent, S754, 22-Dec-2026)

Before step 2 of the reception phone. Chrome on Android lets a page read a folder the user has chosen, and keeps the leave: the clinic app itself could then bring in the
Samsung call recorder's files, with no new app on the phone and MacroDroid's Sanjeevni macro untouched. This kit only finds out.

| file | was | what |
|---|---|---|
| `/root/portal/phone_desk.py` | 8aa74102 | `/portal/phone/test` (that phone alone), its api, `/portal/phone/test/read` (manoj) |
| `/root/portal/portal.py` | d2e62964 | his tile 'Reception phone' by the doctor's role: S1533's did not show, as the grants file wins over USER_TILE_EXTRA |

- One recording is sent; the server counts its bytes, looks at the first twelve and keeps nothing. A file's name never leaves the phone, only its shape (letters a, digits 9).
- Proof: walk_s1535.py green, its control red; the page driven in a browser with made-up files: first choice, second open, a tap asked again, an empty folder, no folder; the installer rehearsed.
