@echo off
REM Enable project git hooks (ASCII only: .cmd must not depend on console codepage).
setlocal
for /f "delims=" %%i in ('git rev-parse --show-toplevel') do cd /d "%%i"
git config core.hooksPath scripts/git
if errorlevel 1 (
  echo failed to set core.hooksPath
  exit /b 1
)
echo installed: core.hooksPath=scripts/git
endlocal