@echo off
chcp 65001 >nul
schtasks /delete /tn "LondonAIShortsFactory" /f
echo 자동 생산을 껐습니다.
pause
