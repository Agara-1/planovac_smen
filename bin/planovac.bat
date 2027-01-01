@echo off
chcp 65001 >nul
rem Najde Python, i kdyz neni v PATH. Pozdejsi nalez ma prednost.
set "PY=python"
where py >nul 2>nul && set "PY=py"
for /d %%d in ("%ProgramFiles%\Python3*" "%LocalAppData%\Programs\Python\Python3*") do if exist "%%d\python.exe" set "PY=%%d\python.exe"
"%PY%" "%~dp0..\src\main.py"
pause
