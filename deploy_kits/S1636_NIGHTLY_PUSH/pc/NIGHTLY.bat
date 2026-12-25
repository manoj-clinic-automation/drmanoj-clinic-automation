@echo off
REM NIGHTLY.bat  (S272, + S275, + S278, + S415, + S459, + S477, + S658, + S1015, + S1018, + S1636)  -- what the 03:10 task runs, and the morning task (argument: morning).
REM   0. unattended_pull.py   (S278, new)        -- the 02:05 cloud run's reports, from Drive into ClaudeCowork
REM   1. REBUILD_MANIFEST.bat   (S268, unchanged)  -- the manifest and the paper shelf
REM   2. MAINTENANCE.bat        (S272, unchanged)  -- VPS code in reach, SSD mirror, counts
REM   2b. pc_state_backup.py   (S459, new)        -- THIS PC's own state (tracker, Marg pull settings, tasks) to the SSD
REM   3. CANON_SUMS.bat         (S275, new)        -- the canon gate covers every canon file
REM   3b. pc_kits_current.py   (S723, new)        -- the PC kits kept current (repacks a kit behind its PC)
REM   4. rehearse_pc_kits.py   (S477)             -- LAST: the scratch rehearsal of the two PC setup kits; runs once
REM The manifest is rebuilt FIRST so that the mirror taken in step 2 contains it.
REM Step 3 is last because it may rewrite MD5SUMS_ALL.txt, and that change should
REM ride the next PUBLISH_ALL rather than a mirror taken the same minute.
setlocal
set TOOLS=%~dp0
set WORST=0

REM  --- S1015 (D1166, F-1838): FIRST, on every call (03:10, 07:30, log-on) -- the device VM's scratch disk clears itself.
REM  vm_disk_check.py measures %LOCALAPPDATA%\Claude-Data\...\claudevm.bundle\sessiondata.vhdx against its own ceiling
REM  and removes it at 80 % or more ONLY with the Claude app closed (his S568 recipe); the app makes a fresh one.
REM  Report: VM_DISK_LATEST.txt + reports\VM_DISK_LOG.txt (day_open.py section 7). It never changes the exit code of this run.
if exist "%TOOLS%vm_disk_check.py" python "%TOOLS%vm_disk_check.py" --tools "%TOOLS:~0,-1%"

REM  --- S415 (F-630): started by the MORNING task (07:30 or at log-on)?  Then run only if the
REM  03:10 run did not happen today.  nightly_guard.py answers: exit 3 = already ran, stop here.
REM  --- S390 (F-1124): when the 03:10 run already happened, the morning task still fetches the server's code and
REM  database copy from Google Drive if that run could not reach Drive (step A alone; VPS_CATCHUP_LATEST.txt).
if /I "%~1"=="morning" (
  python "%TOOLS%nightly_guard.py"
  if errorlevel 3 (
    python "%TOOLS%maintenance_nightly.py" --step-a-only --tools "%TOOLS:~0,-1%"
    exit /b 0
  )
)

REM  --- S278: step 0 -- copy the unattended run's reports from Drive, so that
REM  step 1 gives them MANIFEST.md5 rows and step 2 mirrors them to the SSD.
REM  Copies only; never deletes or overwrites.  A WARN here never stops the rest.
python "%TOOLS%unattended_pull.py" --tools "%TOOLS:~0,-1%"
set RC0=%ERRORLEVEL%
if %RC0% GTR %WORST% set WORST=%RC0%

call "%TOOLS%REBUILD_MANIFEST.bat"
set RC1=%ERRORLEVEL%
if %RC1% GTR %WORST% set WORST=%RC1%

call "%TOOLS%MAINTENANCE.bat"
set RC2=%ERRORLEVEL%
if %RC2% GTR %WORST% set WORST=%RC2%

REM  --- S459: step 2b -- this PC's own state in one place: the follow-up tracker (code, ledgers, settings), the Marg
REM  pull's settings and this PC's signing key, the Docterz archive, the scheduled tasks' definitions. Most of it
REM  (all but the tracker's ledger files) was in no backup before.
REM  One dated zip to F:\ClinicBackup\DrManojClinic_Automation\05_PC_STATE\manojz, reopened and CRC-tested;
REM  the newest 7 kept, older ones moved aside.  Copies only.  A WARN or FAIL here never stops the rest.
python "%TOOLS%pc_state_backup.py" --tools "%TOOLS:~0,-1%"
set RC2B=%ERRORLEVEL%
if %RC2B% GTR %WORST% set WORST=%RC2B%

call "%TOOLS%CANON_SUMS.bat"
set RC3=%ERRORLEVEL%
if %RC3% GTR %WORST% set WORST=%RC3%

REM  --- S1018 (D1172): step 3c -- estate housekeeping, the repository half. Once a month (the first run is the
REM  one-time clean-up): kit folders deploy_kits\S* older than 30 days, and _to_delete_* folders, zipped to
REM  F:\ClinicBackup\DrManojClinic_Automation\kit_archive and H:\My Drive\Clinic_Kit_Archive, both copies proven
REM  member by member, THEN taken out of the working tree (the next PUBLISH_ALL carries it; git history keeps all).
REM  Never a pending kit, a folder the server or _kbtools reads, an agent kit. Report: KIT_ARCHIVE_LATEST.txt
REM  (day_open.py section 8). It never changes the exit code of this run.
if exist "%TOOLS%kit_archive.py" python "%TOOLS%kit_archive.py" --tools "%TOOLS:~0,-1%"

REM  --- S658 (S357, F-1024): step 3b -- each person's UNREAD "Aaj ka kaam" lines, counted on last night's
REM  database copy with the server's own files, so a hidden line is seen by the system before a person sees
REM  the banner.  READ-ONLY.  Its scratch D:\Downloads\_r658 holds a database copy and is removed every run.
REM  Report: UNREAD_LISTS_LATEST.txt.  It never changes the exit code of this run.
if exist "%TOOLS%unread_lists.py" python "%TOOLS%unread_lists.py" --tools "%TOOLS:~0,-1%"
set RC3B=%ERRORLEVEL%

REM  --- S415 (F-630): the task self-heal.  Keeps the catch-up flags (S258), adds wake-to-run, keeps the
REM  07:30 / log-on morning task in place, and writes reports\TASK_HISTORY_LATEST.txt (the tasks' own
REM  history and the PC's sleep / wake / boot events) so a missed night can be explained, not guessed.
REM  Failure here never fails the nightly.
powershell -NoProfile -ExecutionPolicy Bypass -File "%TOOLS%task_selfheal.ps1" 2>&1

REM  --- S477: LAST -- the scratch-folder rehearsal of the two PC setup kits (S458 the Medical PC, S459 this PC) on a
REM  real Windows.  rehearse_pc_kits.py does the work ONCE: while its report PC_KITS_REHEARSAL_LATEST.txt is not there.
REM  On every later night it only removes a scratch folder a cut run may have left, and returns at once.
REM  It works in D:\Downloads\_r477 only and removes it when done; it starts no agent, makes no task and installs
REM  nothing.  It is last so that nothing above waits on it, and it never changes the exit code of this run.
REM  S723 (06-Nov-2026): each PC setup kit against what that PC runs; a kit behind is repacked in the repository and the
REM  rehearsal report moved aside, so the line below re-proves it tonight. Report: PC_KITS_CURRENT_LATEST.txt.
if exist "%TOOLS%pc_kits_current.py" python "%TOOLS%pc_kits_current.py" --tools "%TOOLS:~0,-1%"
if exist "%TOOLS%rehearse_pc_kits.py" python "%TOOLS%rehearse_pc_kits.py" --tools "%TOOLS:~0,-1%"

REM  --- S1636 (the doctor plan D8 h): the five reports' times and verdicts to the server (/finance/api/pipeline-status,
REM  source manojz-nightly), so the clinic doctor sees a night gone wrong the same morning. Read-only on the reports; the
REM  token from the local file only. Report: NIGHTLY_PUSH_LATEST.txt. It never changes the exit code of this run.
if exist "%TOOLS%nightly_push.py" python "%TOOLS%nightly_push.py" --tools "%TOOLS:~0,-1%" --rc %WORST% --phase "%~1"

echo.
echo ============================================================
echo  NIGHTLY done.  unattended rc=%RC0%   manifest rc=%RC1%   maintenance rc=%RC2%   pc state rc=%RC2B%   canon rc=%RC3%   unread rc=%RC3B%
echo  %TOOLS%UNATTENDED_PULL_LATEST.txt
echo  %TOOLS%REBUILD_REPORT_LATEST.txt
echo  %TOOLS%MAINTENANCE_REPORT_LATEST.txt
echo  %TOOLS%PC_STATE_BACKUP_LATEST.txt
echo  %TOOLS%CANON_SUMS_LATEST.txt
echo  %TOOLS%UNREAD_LISTS_LATEST.txt
echo  %TOOLS%VM_DISK_LATEST.txt
echo ============================================================
exit /b %WORST%
