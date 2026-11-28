@echo off
REM Установка git-хуков на Windows (без sh).
setlocal
for /f "delims=" %%i in ('git rev-parse --show-toplevel') do set ROOT=%%i
copy /Y "%ROOT%\scripts\git\pre-push" "%ROOT%\.git\hooks\pre-push" >nul
echo installed: .git\hooks\pre-push
endlocal
