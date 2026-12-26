# S781 BUILD BRIEF — for Dr Manoj (26-Dec-2026)

**What changed for you (all live, installed by you)**

- **The two job errors on the Doctor card are fixed.** The health page's nightly copy to Google Drive could not find its upload tool when run by the timer — now it can. The Google Sheets backup had been quietly holding your call-tracker sheet since 28 November because one small tab lost two rows; small changes no longer hold a backup, and the card now says the reason whenever a job fails.
- **The slip books are keyed properly.** Every slip now belongs to its book, so a new book that restarts an old number range can never clash with the old book, and the missing-slip list counts each book on its own. Your database was copied whole before the change.
- **A readable copy of the money files** goes to your Google Drive each night beside the code backup.
- **The Doctor card now watches three more things:** the slip books (a slip with no book, a number used twice, a book nearly full), that nightly money-file copy, and the lab's "urine sample later" list for NK Pathology. 21 checks in all.
- The lab PC being off at night is normal — the card will stop flagging it in the next build session.

**Publish (records only):** double-click on your PC
`D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`

Nothing follows it on the server.

**Next Clinic session (785):** a new chat on FABLE, type start. It writes three plans — a safe way for a refused staff save to go through once and never twice, a check of the pages each staff login sees, and the NK Pathology deep review. The session after that (Opus) builds them.
