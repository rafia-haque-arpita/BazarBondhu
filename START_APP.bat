@echo off
title Bazar Bondhu - Starting...
color 0A
echo.
echo  ========================================
echo    BAZAR BONDHU  ^|  Starting App...
echo  ========================================
echo.
echo  Opening your browser at http://localhost:8501
echo  (Close this window to stop the app)
echo.
cd /d "%~dp0"
start "" "http://localhost:8501"
venv\Scripts\python.exe -m streamlit run app.py --server.port 8501 --server.headless false --browser.gatherUsageStats false
pause
