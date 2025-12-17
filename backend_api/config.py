"""
Configuration for FastAPI backend.
"""

import os
from pathlib import Path

# API Key (fallback if environment variable not set)
DEFAULT_GOOGLE_API_KEY = "AIzaSyAPSn1TSw1BRCifdw5H9MnKHGVb2JNMz1A"

# Gemini Model (using correct model name with models/ prefix)
DEFAULT_GEMINI_MODEL = "models/gemini-2.5-flash"  # Latest stable multimodal model

# Processing Settings (Balanced for Quality + Speed)
DEFAULT_DPI = 200  # Increased DPI for better diagram quality
DEFAULT_MAX_RETRIES = 5  # Increased retries for network issues
DEFAULT_RETRY_DELAY = 2  # Longer delay between retries
DEFAULT_MAX_WORKERS = 4  # Parallel workers for OCR (4 pages simultaneously)

# Poppler Path (for pdf2image)
POPPLER_PATH = r"C:\Users\Asus\poppler\poppler-24.08.0\Library\bin"

# CORS Configuration
CORS_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

# File Upload Settings
UPLOAD_DIR = Path("backend_api/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {".pdf"}

# Extraction Settings
EXTRACTION_OUTPUT_DIR = "paper_extractor/output"
DIAGRAMS_DIR = "paper_extractor/diagrams"
PAGE_IMAGES_DIR = "paper_extractor/page_images"

# API Settings
API_HOST = "0.0.0.0"
API_PORT = 8000
DEBUG = True
