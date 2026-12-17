@echo off
REM ==========================================================================
REM  SETUP_AND_PUBLISH.bat   S1435 -- 17-Dec-2026      RUNS ON MANOJZ, ONCE.
REM  1. registers the small task that lets you publish from your phone
REM  2. publishes what is pending now, with the usual PUBLISH_ALL.bat
REM  Safe to run again. To switch the phone publish off, put a file named
REM  PUBLISH_OFF.txt in D:\Downloads\margsync\_off
REM ==========================================================================
setlocal
echo.
echo  Step 1 of 2 - setting up "publish from the phone" ...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0register_publish_agent.ps1"
if errorlevel 1 goto :not_set
python -B "%~dp0publish_agent.py" --check
echo  SETUP DONE.
goto :pub
:not_set
echo  !! The setup did not finish. Send a photo of this screen to Claude.
echo     The publish still goes on below.
:pub
echo.
echo  Step 2 of 2 - the publish ...
call "D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat"
