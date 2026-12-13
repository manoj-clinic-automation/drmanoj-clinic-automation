@echo off
setlocal
REM  FIX_DTH_LINK.bat -- S1259 (b), NK Pathology, session 672, 13-Dec-2026. Run ON THE DTH LAPTOP only.
REM  Puts the agent S655.7 beside the running one as lab_agent.py.new; the agent compiles it, keeps the old as
REM  .prev and restarts. S655.7 finds the shared folder NK DTH Link where Drive for desktop keeps a shortcut's target.
title Fix the DTH laptop's Drive link (S1259)
set "ROOT=C:\ClinicLabAgent"
set "KIT=%~dp0"
set "PY=%ROOT%\pyportable\python.exe"
set "NOTE=%KIT%fix_ran_%COMPUTERNAME%.txt"
echo FIX_DTH_LINK S1259b  %DATE% %TIME%
if /i "%COMPUTERNAME%"=="LABPC" set "WHY=this is the LAB PC" & goto :stop
if not exist "%PY%" set "WHY=the agent is not installed in %ROOT%" & goto :stop
"%PY%" -c "import hashlib,sys;h=lambda p:hashlib.md5(open(p,'rb').read()).hexdigest();sys.exit(0 if h(sys.argv[1])=='2de9eb014746fa5d6d3f27c04c1838ad' and h(sys.argv[2])=='62b884b54bc463d5752d85917b8e6a02' else 1)" "%ROOT%\lab_agent.py" "%KIT%lab_agent_S655_7.py"
if errorlevel 1 set "WHY=the running agent is not S655.6, or the new file is not whole" & goto :stop
copy /y "%KIT%lab_agent_S655_7.py" "%ROOT%\lab_agent.py.s1259b.tmp" >nul
move /y "%ROOT%\lab_agent.py.s1259b.tmp" "%ROOT%\lab_agent.py.new" >nul
if not exist "%ROOT%\lab_agent.py.new" set "WHY=could not place the new agent" & goto :stop
> "%NOTE%" echo FIX_DTH_LINK ran %DATE% %TIME% on %COMPUTERNAME%
>>"%NOTE%" echo kit folder: %KIT%
for %%D in (D E F G H I J K L M N O P Q R S T U V W X Y Z) do if exist "%%D:\.shortcut-targets-by-id\" >>"%NOTE%" echo shortcut targets at %%D:\.shortcut-targets-by-id
echo.
echo   DONE. The agent takes the update within a minute. You can close this window.
pause
exit /b 0
:stop
echo.
echo   STOP: %WHY%
echo   Nothing was changed. Send Claude a photo of this window.
pause
exit /b 1
