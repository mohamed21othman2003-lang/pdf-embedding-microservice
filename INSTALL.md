# PDF Embedding Service - Installation Guide

## Quick Installation Guide

### Option 1: Using the Quick Start Script (Recommended)

**For Linux/Mac:**
```bash
chmod +x start.sh
./start.sh
```

**For Windows:**
```cmd
start.bat
```

### Option 2: Manual Installation

1. **Install Python 3.10+**
2. **Create virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Install Tesseract OCR:**
   
   **Windows:**
   - Download from: https://github.com/UB-Mannheim/tesseract/wiki
   - Add to PATH or set TESSDATA_PREFIX environment variable
   
   **macOS:**
   ```bash
   brew install tesseract
   ```
   
   **Linux (Ubuntu/Debian):**
   ```bash
   sudo apt-get install tesseract-ocr
   ```
5. **Start the service:**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

### Option 3: Using Docker

```bash
docker-compose up --build
```

## Testing the Service

### Quick Test
```bash
python test_service.py
```

### Manual Testing with curl
```bash
# Health check
curl http://localhost:8000/health

# Process a PDF (synchronous)
curl -X POST "http://localhost:8000/api/v1/process-pdf" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@your_document.pdf"

# Process a PDF (asynchronous with webhook)
curl -X POST "http://localhost:8000/api/v1/process-pdf" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@your_document.pdf" \
     -F "callback_url=https://httpbin.org/post"
```

## Service Endpoints

- **Health Check:** `GET /health`
- **Process PDF:** `POST /api/v1/process-pdf`
- **Model Info:** `GET /api/v1/model-info`
- **API Docs:** `http://localhost:8000/docs`

## Configuration

Copy `env.example` to `.env` and modify as needed:
```bash
cp env.example .env
```

### Environment Variables

```bash
# Embedding model configuration
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

# OCR configuration
OCR_ENABLE=true
OCR_LANGS=eng

# Webhook configuration (optional)
WEBHOOK_SECRET=your-secret-key

# Server configuration
HOST=0.0.0.0
PORT=8000
DEBUG=true

# Logging configuration
LOG_LEVEL=INFO
```

## Troubleshooting

1. **Service won't start:** Check Python version (3.10+ required)
2. **Model download fails:** Ensure internet connection
3. **OCR not working:** Install Tesseract OCR
4. **Memory issues:** Use smaller embedding models
5. **Port conflicts:** Change port in .env file
6. **File size errors:** Check 10MB file size limit

## Support

- Check logs for detailed error messages
- Verify PDF files are valid and readable
- Ensure all dependencies are installed
- Check README.md for detailed documentation