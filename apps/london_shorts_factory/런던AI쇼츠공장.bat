@echo off
chcp 65001 >nul
cd /d "%~dp0"
setlocal EnableDelayedExpansion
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
echo  7. 상품 1개로 쇼츠 만들기
echo  8. 9가지 쇼츠 모드 선택 (URL 없이)
echo  9. 레퍼런스 URL 분석
echo  10. PC 화면 열기 (9개 모드·링크·미리보기)
echo  0. 끝내기
echo.
set "c="
set /p c=번호를 누르고 Enter:
if not defined c exit /b
if "!c!"=="1" goto daily
if "!c!"=="2" goto one
if "!c!"=="3" goto ready
if "!c!"=="4" goto store
if "!c!"=="5" goto check
if "!c!"=="6" goto guide
if "!c!"=="7" goto product
if "!c!"=="8" goto modes
if "!c!"=="9" goto reference
if "!c!"=="10" goto ui
if "!c!"=="0" exit /b
goto menu
:daily
python make.py daily
goto done
:ready
start "" "%~dp0업로드대기"
goto menu
:store
python make.py store
goto done
:check
python make.py check
goto done
:guide
type "%~dp0자동생산_안내.txt"
goto done
:product
python make.py product
goto done
:one
echo  celeb = 연예인 쇼핑 / health = 건강 / travel = 여행 / hotel = 호텔·트립
set /p cat=카테고리 영어 이름:
python make.py auto --category "!cat!"
goto done
:modes
python make.py modes
set /p cat=모드 영어 이름:
set /p topic=주제 (선택):
set /p scriptfile=검토한 대본 JSON 경로 (없으면 Enter):
if defined scriptfile (
  python make.py mode --category "!cat!" --script "!scriptfile!"
) else (
  python make.py mode --category "!cat!" --topic "!topic!"
)
goto done
:reference
set /p refurl=레퍼런스 HTTPS URL:
set /p reffile=사용 허락된 로컬 영상 경로 (없으면 Enter):
if defined reffile (
  python make.py reference "!refurl!" --file "!reffile!"
) else (
  python make.py reference "!refurl!"
)
goto done
:ui
python make.py ui
goto done
:done
pause
goto menu
