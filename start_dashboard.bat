@echo off
setlocal EnableExtensions
title Tiki Intelligence - Consumer Trend Analytics
cd /d "%~dp0"

set "PY_EXE=%~dp0.venv\Scripts\python.exe"

REM 1. Kiem tra moi truong ao .venv (tu dong khoi tao neu chua co)
if not exist "%PY_EXE%" (
    echo [THONG BAO] Chua tim thay moi truong ao .venv. Dang kiem tra Python he thong...
    where python >nul 2>&1
    if errorlevel 1 (
        echo [LOI] Khong tim thay Python tren may. Vui long cai dat Python 3.11+ roi chay lai.
        pause
        exit /b 1
    )
    echo Dang tao moi truong ao .venv va cai dat thu vien tu requirements.txt ...
    python -m venv "%~dp0.venv"
    if errorlevel 1 (
        echo [LOI] Tao moi truong ao .venv that bai.
        pause
        exit /b 1
    )
    "%PY_EXE%" -m pip install --upgrade pip
    "%PY_EXE%" -m pip install -r "%~dp0requirements.txt"
    if errorlevel 1 (
        echo [LOI] Cai dat thu vien that bai. Vui long kiem tra ket noi mang.
        pause
        exit /b 1
    )
)

REM 2. Kiem tra thu vien Streamlit trong .venv
"%PY_EXE%" -c "import streamlit, duckdb, plotly" >nul 2>&1
if errorlevel 1 (
    echo [THONG BAO] Thieu thu vien can thiet trong .venv. Dang cai dat bo sung...
    "%PY_EXE%" -m pip install -r "%~dp0requirements.txt"
    if errorlevel 1 (
        echo [LOI] Khong the cai dat thu vien tu requirements.txt.
        pause
        exit /b 1
    )
)

REM 3. Kiem tra kho du lieu DuckDB (tu dong nap du lieu neu chua co)
if not exist "%~dp0data\analytics\tiki_analytics.duckdb" (
    echo [THONG BAO] Chua co kho du lieu DuckDB. Dang chay dong bo du lieu ban dau...
    "%PY_EXE%" "%~dp0scripts\initial_sync.py"
    if errorlevel 1 (
        echo [LOI] Dong bo du lieu ban dau that bai.
        pause
        exit /b 1
    )
)

REM 4. Giai phong cong 8501 neu dang co phien cu chay ngam
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8501 " ^| findstr "LISTENING"') do (
    if not "%%a"=="0" (
        echo Dang dong phien may chu cu tren cong 8501 ^(PID %%a^)...
        taskkill /F /PID %%a >nul 2>&1
    )
)
ping 127.0.0.1 -n 2 >nul 2>&1

echo.
echo ========================================================================
echo   TIKI INTELLIGENCE - HE THONG PHAN TICH XU HUONG TIEU DUNG
echo   Dia chi truy cap : http://127.0.0.1:8501
echo   Trinh duyet se tu dong mo sau vai giay...
echo   (Giu cua so nay mo khi dang su dung; nhan Ctrl+C de dung may chu)
echo ========================================================================
echo.

"%PY_EXE%" -m streamlit run "%~dp0app.py" --server.address 127.0.0.1 --server.port 8501 --server.headless false
if errorlevel 1 (
    echo.
    echo [LOI] May chu dung dot ngot. Vui long kiem tra thong bao loi phia tren.
    pause
    exit /b 1
)

echo.
echo May chu da dung.
pause
