@echo off
title Tiki Intelligence - Consumer Trend Analytics
cd /d "%~dp0"
echo Dang khoi dong he thong Tiki Intelligence tai http://localhost:8501 ...
echo Vui long cho 5-15 giay de may chu san sang. Nhan Ctrl+C de tat.
echo.
".venv\Scripts\python.exe" -m streamlit run app.py --server.port 8501
pause
