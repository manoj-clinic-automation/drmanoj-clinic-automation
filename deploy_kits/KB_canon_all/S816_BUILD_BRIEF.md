# S816 — BUILD BRIEF (for Dr Manoj) — 29-Dec-2026

**What changed today**
- **The slow Call Console:** measured on the server with your two pastes. Its "Waiting for a call back" box was building the whole staff page just to show a few missed calls. The fix (kit **S1725**) makes it build only those rows. The screen shows exactly the same thing, a little sooner (about a third of a second per load). Ready, **not installed yet**. Its installer proves on the real data, without writing anything, that every row and the whole page come out the same, and stops if not.
- **Balance payments:** your rule is recorded. A balance is marked only on the slip desk, every balance is shown to you, the later payment is taken on the slip desk, and Docterz is never entered later. Today's two (slips 1828 and 1829) will be marked once it is built.

**Next:** a new Clinic chat (session 822) on **FABLE**, type *start* — it makes the mock-up of the balance screens for your look. After your OK it is built on Opus.

**Yours:** one double-click — `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat` — then in Termius `publish S1725` (about two minutes).
