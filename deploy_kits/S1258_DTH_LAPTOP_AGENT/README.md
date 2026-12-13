# S1258_DTH_LAPTOP_AGENT — the DTH laptop joins, kept apart from the lab PC (NK Pathology, session 672, 13-Dec-2026)

**Why.** His hand-over of the DTH laptop (13-Dec 11:48). The lab agent assumed one machine: Drive ToLab/FromLab and
copies named labpc_. Unchanged on a second machine it would run every lab job twice and its Labmate copies would land
as the lab PC's. So the agent gets a **site** setting.

**File (NK's own).** `lab_agent.py` S655.4 c536ee02 → **S655.5** b7b62418: config `site` = "lab" (the default — LABPC
behaves exactly as before: FromLab / ToLab, labpc_) or "dth" (FromDTH / ToDTH, copies named dthpc_). LABPC is NOT
updated by this kit. **On the laptop (`config_dth.json.kit`): Labmate copies, the server upload and server jobs are
OFF** — heartbeat and read-only jobs through Drive only, until a server door keeps dthpc_ copies apart from the lab's.

**Installer.** `INSTALL_DTH_AGENT.bat` = S655's INSTALL_LAB_AGENT.bat with DTH names only; it refuses on a computer
named LABPC and stops if the clinic Drive is not signed in; its public key goes to `FromDTH\dth_public_key.txt`.
pyportable.zip, agent_guard.py and authorized_keys.txt are S655's (the job key a5d3b0df).

**Proof.** `walk_dth_s1258.py` 7/7 twice (made-up Drive + Labmate) · mutants samein / samename red · control
(S655.4) red · the S1250 walk 21/22 and the S1209 walk 7/8 (their version line only, by design) · the S1205 walk 10/10.

**Install.** On the DTH laptop: double-click `My Drive\Clinic Data Archive\ToDTH\_kit\INSTALL_DTH_AGENT.bat`.
Proof: `FromDTH\heartbeat.json` with agent S655.5 and computer = the laptop. **Undo:** delete the Startup file
`ClinicLabAgent.cmd` on the laptop and the folder `C:\ClinicLabAgent`.
