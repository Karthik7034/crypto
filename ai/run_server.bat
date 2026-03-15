@echo off
:: Auto-restart loop for NexusAI server
:restart
echo [%time%] Starting NexusAI AI Server...
cd /d "c:\Users\Karthik\OneDrive\Desktop\crypto\ai"
"c:\Users\Karthik\OneDrive\Desktop\crypto\ai\venv\Scripts\python.exe" server.py
echo [%time%] Server stopped. Restarting in 3 seconds...
timeout /t 3 >nul
goto restart
