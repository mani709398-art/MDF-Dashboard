@echo off
echo ========================================
echo   Starting MDF Live Dashboard Service
echo ========================================
echo.

cd /d "%~dp0"

echo Starting dashboard on port 100...
start "MDF Dashboard" cmd /k "python live_dashboard.py"

echo.
echo Dashboard started successfully!
echo Access at: http://localhost:100
echo.
echo Press any key to close this window...
pause >nul