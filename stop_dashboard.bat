@echo off
echo ========================================
echo   Stopping MDF Live Dashboard Service
echo ========================================
echo.

echo Stopping all Python processes running the dashboard...
taskkill /F /FI "WINDOWTITLE eq MDF Dashboard*" >nul 2>&1
taskkill /F /IM python.exe /FI "WINDOWTITLE eq MDF Dashboard" >nul 2>&1

REM Alternative method - kill by port
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":100 "') do (
    taskkill /F /PID %%a >nul 2>&1
)

echo.
echo Dashboard service stopped!
echo.
echo Press any key to close this window...
pause >nul