@echo off
chcp 65001 >nul
schtasks /Create /F /SC DAILY /ST 06:40 /TN "SeoulJournalMorning" /TR "cmd /c cd /d \"%~dp0.\" && python app.py collect"
pause
