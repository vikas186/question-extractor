"""
Convenience script to start the FastAPI server.
"""

import uvicorn

if __name__ == "__main__":
    print("=" * 60)
    print("Starting PDF Question Paper Extractor API")
    print("=" * 60)
    print("\nServer will start on: http://localhost:8000")
    print("API Documentation: http://localhost:8000/docs")
    print("Health Check: http://localhost:8000/health")
    print("\nPress CTRL+C to stop the server\n")
    print("=" * 60)
    
    uvicorn.run(
        "backend_api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

