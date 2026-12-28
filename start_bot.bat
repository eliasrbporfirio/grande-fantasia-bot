@echo off
cd /d "%~dp0"
title Grande Fantasia bot
where py >nul 2>nul && (py bot.py) || (python bot.py)
pause
