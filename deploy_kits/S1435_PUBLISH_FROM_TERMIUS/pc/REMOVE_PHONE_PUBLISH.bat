@echo off
REM REMOVE_PHONE_PUBLISH.bat  S1435 -- takes the task ClinicPublishFromPhone off this PC. PUBLISH_ALL.bat is not touched.
schtasks /delete /tn "ClinicPublishFromPhone" /f
echo.
pause
