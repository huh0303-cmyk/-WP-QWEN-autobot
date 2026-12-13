@echo off
chcp 65001 >nul
rem 매일 지정 시각에 'python make.py daily' 를 실행하는 Windows 작업 스케줄러 등록 (업로드는 하지 않음)
rem 시각은 아래 /st 값을 바꾸면 됩니다. 끄기: 자동생산_끄기.bat
cd /d "%~dp0"
schtasks /create /tn "LondonAIShortsFactory" /tr "cmd /c cd /d \"%~dp0\" && python make.py daily >> logs\schedule.log 2>&1" /sc daily /st 02:37 /f
echo 등록했습니다. 매일 새벽 2시 37분에 생산합니다 (PC가 켜져 있어야 합니다).
pause
