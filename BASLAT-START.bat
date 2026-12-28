@echo off
rem PtP Link Tester - ortami denetler, eksikse hazirlar ve programi acar
rem Checks the environment, sets up what is missing and opens the program
title PtP Link Tester
if not exist "%~dp0setup.ps1" (
  echo.
  echo  ZIP dosyasinin tamamini bir klasore cikarip oradan baslatin.
  echo  Extract the whole ZIP file to a folder and start from there.
  echo.
  pause
  exit /b 1
)
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1" %*
set "RC=%ERRORLEVEL%"
if "%~1"=="" if not "%RC%"=="0" pause
exit /b %RC%
