@echo off
setlocal
cd /d "%~dp0"
if /i "%~1"=="--check" goto check
py -3.13 -I -B "%~dp0launch.py" --lang fr
if errorlevel 1 (
  echo CTXVYR: Python 3.13 x64 with Tk is required, or a component failed verification.
  pause
  exit /b 2
)
exit /b 0
:check
py -3.13 -I -B "%~dp0launch.py" --lang fr --check
exit /b %errorlevel%
