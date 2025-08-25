@echo off
pwsh -NoProfile -ExecutionPolicy Bypass -File "C:\dev\freelings\finish.ps1"
if errorlevel 1 (
  echo.
  echo Freeling finish FAILED
) else (
  echo.
  echo Freeling finish COMPLETE
)
pause
