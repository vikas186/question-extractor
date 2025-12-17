@echo off
echo ========================================
echo  PDF Extractor - Full Stack Launcher
echo ========================================
echo.
echo Starting Backend API on port 8000...
echo Starting Frontend on port 3000...
echo.
echo Press Ctrl+C to stop both services
echo ========================================
echo.

REM Start backend in new window
start "Backend API" cmd /k "python -m backend_api.main"

REM Wait a moment for backend to start
timeout /t 3 /nobreak > nul

REM Start frontend in new window
start "Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo Both services are starting...
echo Backend: http://localhost:8000
echo Frontend: http://localhost:3000
echo.
echo Check the opened terminal windows for logs
echo.
pause

