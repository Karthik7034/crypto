@echo off
title NexusAI - Trading Signals Server
color 0A

echo ================================================
echo   NexusAI Crypto Trading Platform
echo ================================================
echo.

:: Kill any existing processes
taskkill /f /im python.exe 2>nul
timeout /t 2 >nul

:: Set paths
set PROJECT=c:\Users\Karthik\OneDrive\Desktop\crypto
set AI_DIR=%PROJECT%\ai
set PYTHON=%AI_DIR%\venv\Scripts\python.exe

echo [1/2] Starting AI Signals Server...
start "AI Signals Server" /min cmd /c "cd /d %AI_DIR% && :retry && echo Starting AI server... && %PYTHON% server.py && echo Server crashed, restarting in 5s... && timeout /t 5 && goto retry"

echo Waiting for AI server to load (approx 2 min)...
timeout /t 10 >nul

echo [2/2] Starting Web App...
start "NexusAI Web App" /min cmd /c "cd /d %PROJECT% && npm run dev"

echo.
echo ================================================
echo   Both servers started!
echo   Open: http://localhost:3000/signals
echo   AI server auto-restarts if it crashes
echo ================================================
echo.
echo Press any key to open the browser...
pause >nul
start http://localhost:3000/signals
