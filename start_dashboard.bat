@echo off
title Tiki Intelligence - Consumer Trend Analytics
cd /d "%~dp0"

if not exist "%~dp0.venv\Scripts\python.exe" (
    echo [LOI] Khong tim thay moi truong ao .venv\Scripts\python.exe!
    echo Vui long tao moi truong ao va cai thu vien truoc khi chay.
    pause
    exit /b 1
)

REM Tu dong giai phong cong 8501 neu dang co phien cu chay ngam de tranh loi "Port 8501 is already in use"
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8501 " ^| findstr "LISTENING"') do (
    if not "%%a"=="0" (
        echo Dang dong phien may chu cu tren cong 8501 ^(PID %%a^)...
        taskkill /F /PID %%a >nul 2>&1
    )
)
ping 127.0.0.1 -n 2 >nul 2>&1

echo ================================================================
echo  TIKI INTELLIGENCE - HE THONG PHAN TICH XU HUONG TIEU DUNG
echo  Dia chi truy cap: http://127.0.0.1:8501  hoac  http://localhost:8501
echo  Vui long doi 10-20 giay de trinh duyet tu dong mo trang...
echo  ^(Khong dong cua so den nay trong khi dang xem bao cao^)
echo ================================================================
echo.

"%~dp0.venv\Scripts\python.exe" -m streamlit run "%~dp0app.py" --server.address 127.0.0.1 --server.port 8501 --server.headless false
if errorlevel 1 (
    echo.
    echo [LOI] May chu dung dot ngot. Vui long xem thong bao loi phia tren.
    pause
)
