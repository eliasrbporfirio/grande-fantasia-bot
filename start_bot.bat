@echo off
cd /d "%~dp0"
title Grande Fantasia bot
where py >/dev/null 2>/dev/null && (py bot.py) || (python bot.py)
pause
