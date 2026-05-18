@echo off
chcp 65001 > nul
echo.
echo ╔══════════════════════════════════════════╗
echo ║   뉴스 대시보드 EXE 빌드 스크립트        ║
echo ╚══════════════════════════════════════════╝
echo.

cd /d "%~dp0"

:: Python 실행 파일 탐색
set PYTHON=
for %%p in (
    "C:\Python313\python.exe"
    "C:\Python312\python.exe"
    "C:\Python311\python.exe"
    "C:\Python310\python.exe"
    "C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python313\python.exe"
    "C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python312\python.exe"
    "C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python311\python.exe"
    "C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python310\python.exe"
    "C:\ProgramData\Anaconda3\python.exe"
    "C:\Users\%USERNAME%\Anaconda3\python.exe"
    "C:\Users\%USERNAME%\miniconda3\python.exe"
) do (
    if exist %%p set PYTHON=%%~p
)

if "%PYTHON%"=="" (
    echo 오류: Python을 찾을 수 없습니다.
    echo https://www.python.org/downloads/ 에서 Python 3.10 이상을 설치해주세요.
    pause & exit /b 1
)
echo Python: %PYTHON%
echo.

echo [1/3] 패키지 설치 중...
"%PYTHON%" -m pip install -r requirements.txt --quiet
if %errorlevel% neq 0 (
    echo 오류: pip install 실패
    pause & exit /b 1
)
echo      완료

echo.
echo [2/3] EXE 빌드 중... (1~3분 소요)
"%PYTHON%" -m pyinstaller ^
    --onefile ^
    --windowed ^
    --name "뉴스대시보드" ^
    --hidden-import "google.generativeai" ^
    --hidden-import "charset_normalizer" ^
    --hidden-import "dotenv" ^
    main.py

if %errorlevel% neq 0 (
    echo 오류: PyInstaller 빌드 실패
    pause & exit /b 1
)

echo.
echo [3/3] 배포 폴더 구성 중...
if not exist "배포" mkdir "배포"
copy /y "dist\뉴스대시보드.exe" "배포\뉴스대시보드.exe" > nul
copy /y ".env" "배포\.env" > nul

echo.
echo ══════════════════════════════════════════
echo  빌드 완료!
echo.
echo  배포 폴더: %~dp0배포\
echo   - 뉴스대시보드.exe
echo   - .env  (API 키 파일 — 절대 외부 유출 금지)
echo.
echo  배포 시 두 파일을 같은 폴더에 함께 넣어주세요.
echo ══════════════════════════════════════════
echo.
pause
