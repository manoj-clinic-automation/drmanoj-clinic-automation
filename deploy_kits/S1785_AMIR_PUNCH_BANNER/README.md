# S1785_AMIR_PUNCH_BANNER — not punched: a red banner on every step of Amir's page (Sanjeevni S830, 01-Jan-2027; D1792, his word 06:05, his Ok 06:09)

* **When:** the biometric machine is working, has no punch of Amir's today, and the day is not an AnyDesk day, whatever he tapped on his page.
* **What:** "Punch नहीं हुआ। AnyDesk से काम कर रहे हैं?" running across the top; "हाँ, AnyDesk से" makes it an AnyDesk day; "नहीं, punch करता हूँ" leads to step 1, which stays yellow. He can go on working.
* **It goes by itself** within twenty seconds of the punch reaching the server (the page asks; what he is typing stays).
* **Never a false one:** a machine not heard for fifteen minutes (`/root/att_silence_watch.state.json`, the parent's, read only) says nothing about him, and no banner comes. The owner's look says which it is.
* The visit report names "No punch on the biometric machine" while it stands.
* A put-off step's circle no longer sits lower than the others (S1783's style).
`/root/finance/amir_page.py`, new `/root/finance/amir_punch.py`. Publish after S1783_AMIR_ANYDESK_BILLS. `walk_s1785.py` 62/62, the control (S1783's page) red.
Off: `/root/finance/_off/AMIR_PUNCH_OFF`. Undo: `undo_s1785.sh`.

check: https://followup.dr-manoj.in/finance/amir
