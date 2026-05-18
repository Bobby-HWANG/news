@echo off
chcp 65001 > nul
cd /d "%~dp0"

echo [EXE 빌드 없이 Python 스크립트 직접 실행]
echo.

:: Python 실행 파일 탐색
set PYTHON=
for %%p in (
    "C:\Users\%USERNAME%\AppData\Local\Python\bin\python.exe"
    "C:\Users\%USERNAME%\AppData\Local\Python\pythoncore-3.14-64\python.exe"
    "C:\Python314\python.exe"
    "C:\Python313\python.exe"
    "C:\Python312\python.exe"
    "C:\Python311\python.exe"
    "C:\Python310\python.exe"
    "C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python314\python.exe"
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
    echo Python을 찾을 수 없습니다.
    echo https://www.python.org/downloads/ 에서 Python 3.10 이상을 설치해주세요.
    pause & exit /b 1
)

echo Python 발견: %PYTHON%
echo.

echo [패키지 설치 중...]
"%PYTHON%" -m pip install -r requirements.txt --quiet
echo 완료
echo.

echo [프로그램 실행 중...]
"%PYTHON%" main.py
