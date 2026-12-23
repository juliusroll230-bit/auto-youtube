@echo off
rem Taeglicher Lauf: auffrischen, Skripte schreiben lassen (Claude), Videos rendern und abgeben.
cd /d "%~dp0"
for /d %%B in ("C:\Program Files\Blender Foundation\Blender *") do for /d %%V in ("%%B\5.*") do set "PYDIR=%%V\python\bin"
if not defined PYDIR (echo Blender 5 nicht gefunden & pause & exit /b 1)
set "PATH=%PYDIR%;%PATH%"
rem Alles in einer Klammer: Windows liest den Block ganz ein, darum darf einrichten.py diese Datei selbst auffrischen.
(
  python pc\einrichten.py "%CD%"
  python pc\bauen.py --stand
  where claude >nul 2>nul && call claude -p "Mach die taegliche Arbeit aus CLAUDE.md." --model sonnet
  python pc\bauen.py
  exit /b
)
