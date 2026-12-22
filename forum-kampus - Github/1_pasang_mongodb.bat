@echo off
cd /d "%~dp0"
set "MS=mongosh"
where mongosh >nul 2>nul || set "MS=%ProgramFiles%\mongosh\mongosh.exe"
"%MS%" --file database/init_nosql.js
pause
