#!/bin/bash

echo "========================================"
echo " PDF Extractor - Full Stack Launcher"
echo "========================================"
echo ""
echo "Starting Backend API on port 8000..."
echo "Starting Frontend on port 3000..."
echo ""
echo "Press Ctrl+C to stop both services"
echo "========================================"
echo ""

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "Stopping services..."
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
    echo "Services stopped."
    exit 0
}

# Set trap to catch Ctrl+C
trap cleanup INT TERM

# Start backend
python -m backend_api.main &
BACKEND_PID=$!
echo "Backend started (PID: $BACKEND_PID)"

# Wait for backend to start
sleep 3

# Start frontend
cd frontend
npm run dev &
FRONTEND_PID=$!
echo "Frontend started (PID: $FRONTEND_PID)"
cd ..

echo ""
echo "✓ Backend running: http://localhost:8000"
echo "✓ Frontend running: http://localhost:3000"
echo ""
echo "Open http://localhost:3000 in your browser"
echo ""
echo "Press Ctrl+C to stop..."

# Wait for processes
wait

