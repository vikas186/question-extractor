# PDF Question Paper Extractor

A full-stack application that extracts questions, diagrams, equations, and tables from PDF question papers using AI-powered OCR (Gemini Vision) and computer vision techniques.

## 🎯 Overview

This project provides both a **command-line interface (CLI)** and a **web application** for extracting structured data from PDF question papers. It uses Google's Gemini Vision API for OCR, LangChain for pipeline orchestration, and OpenCV for diagram detection and extraction.

## ✨ Features

- **Question Extraction**: Automatically identifies and extracts all questions from PDF papers
- **Diagram Detection**: Detects and extracts diagrams/images with bounding box coordinates
- **Equation Recognition**: Converts mathematical equations to LaTeX format
- **Table Extraction**: Identifies and extracts tabular data
- **Parallel Processing**: Multi-threaded processing for faster extraction
- **Web Interface**: Modern Next.js frontend with drag-and-drop file upload
- **REST API**: FastAPI backend with comprehensive error handling
- **Validation**: Built-in validation system to ensure extraction completeness

## 🏗️ Architecture

The project consists of three main components:

### 1. Core Extraction Engine (`paper_extractor/`)
- **PDF to Image Conversion**: Converts PDF pages to high-DPI images
- **Gemini OCR Service**: Uses Google Gemini Vision API for text and structure recognition
- **Diagram Cropper**: Extracts diagrams using OpenCV with bounding box detection
- **Validation Service**: Validates extraction completeness and sequence
- **Pipeline Orchestrator**: Coordinates all services using LangChain LCEL

### 2. Backend API (`backend_api/`)
- **FastAPI Server**: RESTful API for PDF upload and extraction
- **File Management**: Handles file uploads, temporary storage, and cleanup
- **Static File Serving**: Serves extracted diagrams and page images
- **CORS Support**: Configured for frontend integration

### 3. Frontend (`frontend/`)
- **Next.js Application**: Modern React-based web interface
- **File Upload**: Drag-and-drop PDF upload with progress tracking
- **Results Viewer**: Displays extracted questions, diagrams, and equations
- **Math Rendering**: Uses MathJax for equation display

## 📋 Prerequisites

- **Python 3.8+**
- **Node.js 16+** and npm
- **Poppler** (for PDF processing)
  - Windows: Download from [poppler-windows](https://github.com/oschwartz10612/poppler-windows/releases)
  - Linux: `sudo apt-get install poppler-utils`
  - macOS: `brew install poppler`
- **Google API Key** for Gemini Vision API
  - Get your key from: https://makersuite.google.com/app/apikey

## 🚀 Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd new-ai
```

### 2. Install Python Dependencies

```bash
# Install core dependencies
pip install -r requirements.txt

# Install backend API dependencies
pip install -r backend_api/requirements.txt
```

### 3. Install Frontend Dependencies

```bash
cd frontend
npm install
cd ..
```

### 4. Configure Environment

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_api_key_here
GEMINI_MODEL=models/gemini-2.5-flash
DPI=200
MAX_WORKERS=4
```

**Note**: You can also set the API key in `backend_api/config.py` as a fallback.

### 5. Configure Poppler Path (Windows)

If using Windows, update the Poppler path in `backend_api/config.py`:

```python
POPPLER_PATH = r"C:\path\to\poppler\bin"
```

## 💻 Usage

### Command-Line Interface (CLI)

#### Basic Usage

```bash
python main.py --pdf path/to/paper.pdf
```

#### Advanced Options

```bash
# High quality extraction
python main.py --pdf paper.pdf --dpi 600 --model gemini-1.5-pro

# Fast processing
python main.py --pdf paper.pdf --dpi 200 --model gemini-1.5-flash

# Custom output directory
python main.py --pdf paper.pdf --output-dir my_results

# Skip validation
python main.py --pdf paper.pdf --no-validate

# Debug mode
python main.py --pdf paper.pdf --log-level DEBUG --log-file extraction.log
```

#### CLI Arguments

| Argument | Description | Default |
|----------|-------------|---------|
| `--pdf` | Path to PDF file (required) | - |
| `--dpi` | DPI for image conversion | 600 |
| `--model` | Gemini model to use | gemini-1.5-pro |
| `--api-key` | Google API key | From env |
| `--output-dir` | Output directory | `paper_extractor/output` |
| `--page-images-dir` | Page images directory | `paper_extractor/page_images` |
| `--diagrams-dir` | Diagrams directory | `paper_extractor/diagrams` |
| `--no-validate` | Skip validation | False |
| `--log-level` | Logging level | INFO |
| `--log-file` | Log file path | None |

### Web Application

#### Start the Application

**Windows:**
```bash
start.bat
```

**Linux/macOS:**
```bash
chmod +x start.sh
./start.sh
```

**Manual Start:**

1. Start the backend:
```bash
python -m backend_api.main
```

2. Start the frontend (in a new terminal):
```bash
cd frontend
npm run dev
```

3. Open your browser:
```
http://localhost:3000
```

#### Using the Web Interface

1. **Upload PDF**: Drag and drop or click to select a PDF file
2. **Extract**: Click "Extract Question Paper" button
3. **View Results**: Results page displays:
   - All extracted questions
   - Diagrams with images
   - Equations rendered with MathJax
   - Tables in structured format

### API Endpoints

#### POST `/api/extract`
Upload and extract PDF file.

**Request:**
- Content-Type: `multipart/form-data`
- Body: PDF file

**Response:**
```json
{
  "success": true,
  "extraction_id": "uuid",
  "source_pdf": "filename.pdf",
  "total_pages": 15,
  "questions": [...],
  "extraction_metadata": {
    "dpi": 200,
    "model": "models/gemini-2.5-flash",
    "timestamp": "2024-12-01T12:00:00",
    "total_questions": 25,
    "total_diagrams": 10
  },
  "validation": {
    "valid": true,
    "total_errors": 0,
    "total_warnings": 0
  }
}
```

#### GET `/health`
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "service": "pdf-extractor-api"
}
```

#### DELETE `/api/cleanup`
Cleanup old extraction files (admin endpoint).

## 📁 Project Structure

```
new-ai/
├── backend_api/              # FastAPI backend
│   ├── __init__.py
│   ├── main.py               # FastAPI application
│   ├── models.py             # Pydantic models
│   ├── config.py             # Configuration
│   ├── requirements.txt      # Backend dependencies
│   └── uploads/              # Temporary uploads
│
├── frontend/                 # Next.js frontend
│   ├── app/                  # Next.js app directory
│   │   ├── page.jsx          # Home page
│   │   ├── results/          # Results page
│   │   └── globals.css       # Global styles
│   ├── components/           # React components
│   │   ├── FileUploader.jsx
│   │   ├── QuestionViewer.jsx
│   │   ├── DownloadButton.jsx
│   │   └── Loader.jsx
│   ├── lib/
│   │   └── api.js            # API client
│   └── package.json
│
├── paper_extractor/          # Core extraction engine
│   ├── services/             # Core services
│   │   ├── pdf_to_image.py   # PDF conversion
│   │   ├── gemini_ocr.py     # Gemini OCR
│   │   ├── diagram_cropper.py # Diagram extraction
│   │   └── validation.py     # Validation service
│   ├── pipeline/
│   │   └── extractor_pipeline.py # Main pipeline
│   ├── utils/                # Utilities
│   │   ├── file_utils.py
│   │   └── bbox_utils.py
│   ├── prompts/              # OCR prompts
│   ├── diagrams/             # Extracted diagrams
│   ├── page_images/          # Page images
│   └── output/               # Output JSON
│
├── main.py                   # CLI entry point
├── requirements.txt          # Core dependencies
├── start.bat                # Windows launcher
├── start.sh                 # Linux/macOS launcher
└── README.md                # This file
```

## ⚙️ Configuration

### Backend Configuration (`backend_api/config.py`)

```python
# API Settings
DEFAULT_GOOGLE_API_KEY = "your_key_here"
DEFAULT_GEMINI_MODEL = "models/gemini-2.5-flash"
DEFAULT_DPI = 200
DEFAULT_MAX_WORKERS = 4

# Server Settings
API_HOST = "0.0.0.0"
API_PORT = 8000
DEBUG = True

# File Settings
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
CORS_ORIGINS = ["http://localhost:3000"]
```

### Frontend Configuration

The frontend uses environment variables (optional):

```env
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000
```

## 🔧 Technologies Used

### Backend
- **Python 3.8+**
- **FastAPI**: Modern web framework
- **LangChain**: Pipeline orchestration
- **Gemini Vision API**: AI-powered OCR
- **OpenCV**: Image processing and diagram detection
- **pdf2image**: PDF to image conversion
- **Pydantic**: Data validation

### Frontend
- **Next.js 14**: React framework
- **React 18**: UI library
- **Tailwind CSS**: Styling
- **Axios**: HTTP client
- **MathJax**: Equation rendering
- **React Dropzone**: File upload

## 📊 Output Format

The extraction produces a structured JSON file:

```json
{
  "source_pdf": "paper.pdf",
  "total_pages": 15,
  "extraction_metadata": {
    "dpi": 200,
    "model": "models/gemini-2.5-flash",
    "timestamp": "2024-12-01T12:00:00",
    "total_questions": 25,
    "total_diagrams": 10
  },
  "questions": [
    {
      "id": "uuid",
      "page": 1,
      "question_no": "1",
      "text": "Question text...",
      "position": [x, y, width, height],
      "equations": [
        {
          "latex": "\\frac{a}{b}",
          "position": [x, y, width, height]
        }
      ],
      "diagrams": [
        {
          "image_path": "/diagrams/page_1_diagram_1.png",
          "bbox": [x, y, width, height],
          "description": "Diagram description"
        }
      ],
      "tables": [
        {
          "content": "Table content...",
          "bbox": [x, y, width, height]
        }
      ]
    }
  ],
  "validation": {
    "valid": true,
    "total_errors": 0,
    "total_warnings": 0,
    "errors": [],
    "warnings": []
  }
}
```

## 🐛 Troubleshooting

### Common Issues

1. **"GOOGLE_API_KEY not found"**
   - Ensure `.env` file exists with `GOOGLE_API_KEY` set
   - Or set it in `backend_api/config.py`

2. **"Poppler not found"**
   - Install Poppler and update path in `backend_api/config.py`
   - Windows: Download from GitHub releases
   - Linux: `sudo apt-get install poppler-utils`

3. **"Cannot connect to server"**
   - Ensure backend is running on port 8000
   - Check CORS settings in `backend_api/config.py`

4. **"File too large"**
   - Increase `MAX_FILE_SIZE` in `backend_api/config.py`
   - Default is 10MB

5. **Slow extraction**
   - Reduce DPI (e.g., `--dpi 200`)
   - Use `gemini-1.5-flash` model
   - Increase `MAX_WORKERS` for parallel processing

## 📝 License

This project is provided as-is for educational and research purposes.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## 📧 Support

For issues and questions, please open an issue on the repository.

---

**Built with ❤️ using Gemini Vision, LangChain, and OpenCV**

