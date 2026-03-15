@echo off
echo ============================================
echo   NexusAI - Starting All Services
echo ============================================

:: Start AI Server in background
echo [1/2] Starting AI Server...
start /min "NexusAI-AI-Server" cmd /c "cd /d %~dp0ai && venv\Scripts\python.exe server.py"

:: Wait 2 seconds for AI server to begin starting
timeout /t 2 /nobreak >nul

:: Start Next.js dev server
echo [2/2] Starting Web Server...
start /min "NexusAI-Web-Server" cmd /c "cd /d %~dp0 && npm run dev"

:: Wait 3 seconds
timeout /t 3 /nobreak >nul

echo.
echo ============================================
echo   All services started!
echo   Open: http://localhost:3000
echo ============================================
echo.

:: Open browser
start http://localhost:3000

echo Press any key to exit (servers keep running)...
pause >nul
