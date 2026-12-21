@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 런던 AI 쇼츠 공장
:menu
cls
echo ================================================
echo           런던 AI 쇼츠 공장  (업로드 없음)
echo ================================================
echo  1. 오늘 생산 계획대로 만들기 (settings.json daily)
echo  2. 카테고리 하나 골라 1편 만들기
echo  3. 업로드대기 폴더 열기 (완성본 + 업로드 문구)
echo  4. 서울샵 상품 목록 새로 읽기
echo  5. 설치 점검 (음성 엔진, 키, ffmpeg)
echo  6. 자동 생산 켜기/끄기 안내
echo  0. 끝내기
echo.
set /p c=번호를 누르고 Enter: 
if "%c%"=="1" python make.py daily & pause & goto menu
if "%c%"=="2" goto one
if "%c%"=="3" start "" "%~dp0업로드대기" & goto menu
if "%c%"=="4" python make.py store & pause & goto menu
if "%c%"=="5" python make.py check & pause & goto menu
if "%c%"=="6" type "%~dp0자동생산_안내.txt" & pause & goto menu
if "%c%"=="0" exit /b
goto menu
:one
echo  celeb = 연예인 쇼핑 / health = 건강 / travel = 여행 / hotel = 호텔·트립
set /p cat=카테고리 영어 이름: 
python make.py auto --category %cat%
pause
goto menu
