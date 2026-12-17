# S1435_PUBLISH_FROM_TERMIUS · Sanjeevni S718 · 17-Dec-2026

His 09:41 to 09:44: publish from the phone, in Termius, with no remote desktop. The publish tool is the parent's ground (PLANNED line `take_S718_kit3`).

**What he types on the server**

| word | what it does |
|---|---|
| `publish` | his PC runs `PUBLISH_ALL.bat`, unchanged; the server then checks GitHub itself |
| `publish S1434` | the same, then the install of that kit (number or whole name); nothing installed unless the publish is checked |
| `publish last` | what the last one said (also after a lost line) |

**The parts**
- `vps/publish` -> `/usr/local/bin/publish`. Writes the ask, waits, checks `origin` by a pull, installs from a `/tmp` copy. Runs detached: a lost phone line stops nothing. No answer from the PC in 2 minutes: the ask is taken back, nothing happens later by itself.
- `to/marg_door.py`: one block, `/finance/api/marg-file` with the header `X-Publish-Agent`. The PC asks, claims (one rename, once), reports. **No web request can start a publish**; the ask is a file only the server's own command writes. The door's key can only see, claim and report, and the report is not believed without GitHub.
- `pc/` -> `D:\Downloads\margsync\PublishAgent\` on manojz. Task `ClinicPublishFromPhone`, every minute, no window, only while he is logged on; looks every 20 seconds. `SETUP_AND_PUBLISH.bat` once; `REMOVE_PHONE_PUBLISH.bat` takes it off. OFF: `PUBLISH_OFF.txt` or `ALL_OFF.txt` in `D:\Downloads\margsync\_off\`.

The double-click of `PUBLISH_ALL.bat` stays as it was.

**For every project's chat:** a kit with ONE `install_*.sh` at its top can be handed as one line, `publish S####`. Kits sharing a number (F-2255) need the whole name.

**Proof.** `walk_s1435.py` 24/24 (the real door, command and PC job together on made-up repositories); the old door 7 of 8 red; 20 mutants each red. NOT proven before he runs it: the Windows half (the task, the hidden run, git's saved sign-in) -- his first `publish` proves it.

Undo: `undo_s1435.sh` on the server, `REMOVE_PHONE_PUBLISH.bat` on the PC.
