# PDF Embedding Service

A standalone microservice for extracting text from PDF files and generating vector embeddings using HuggingFace models. Supports OCR fallback for scanned PDFs and optional webhook callbacks for async processing.

## Features

- 📄 PDF text extraction using pdfplumber with OCR fallback (PyMuPDF + Tesseract)
- 🤖 Vector embedding generation with HuggingFace transformers
- 🚀 FastAPI-based REST API with async support
- 🔧 Configurable embedding models via environment variables
- 📊 Comprehensive structured logging and error handling
- ✅ Health check endpoint
- 🔗 Optional webhook callback mode for async processing
- 🔐 Optional HMAC-SHA256 request signing for webhooks
- 🧪 Complete test suite with pytest
- 📏 File size limits (10MB max)

## Project Structure

```
.
├── app
│   ├── main.py                 # FastAPI application entry point
│   ├── routers/
│   │   └── embedding.py        # API routes for PDF processing
│   ├── services/
│   │   ├── pdf_reader.py       # PDF text extraction service with OCR
│   │   ├── embedding_service.py # Embedding generation service
│   │   └── webhook_service.py  # Webhook callback service
│   └── models/
│       └── response_schema.py   # Pydantic models for API responses
├── tests/
│   ├── test_health.py          # Health check tests
│   ├── test_text_extraction.py # Text extraction and OCR tests
│   ├── test_embeddings.py      # Embedding generation tests
│   ├── test_callback.py        # Webhook callback tests
│   └── fixtures/               # Sample PDF files for testing
├── requirements.txt            # Python dependencies
├── Dockerfile                  # Docker configuration
├── docker-compose.yml          # Docker Compose setup
├── start.sh                    # Linux/Mac startup script
├── start.bat                   # Windows startup script
└── README.md                   # This file
```

## Installation

### Prerequisites

- Python 3.10 or higher
- pip or conda package manager
- Tesseract OCR (for OCR functionality)

### Setup

1. **Clone or download the project files**

2. **Create a virtual environment (recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install Tesseract OCR (required for OCR functionality):**
   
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

## Environment Variables

Configure the following environment variables (optional):

```bash
# Embedding model to use (default: sentence-transformers/all-MiniLM-L6-v2)
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

# OCR configuration
OCR_ENABLE=true                    # Enable/disable OCR fallback (default: true)
OCR_LANGS=eng                     # OCR languages (default: eng, use eng+ara for Arabic)

# Webhook configuration
WEBHOOK_SECRET=your-secret-key    # Optional: HMAC-SHA256 signing secret

# Server configuration
HOST=0.0.0.0
PORT=8000
DEBUG=true

# Logging configuration
LOG_LEVEL=INFO
```

### Alternative Models

You can use different embedding models:

```bash
# Smaller, faster models
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
EMBEDDING_MODEL=sentence-transformers/distilbert-base-nli-mean-tokens

# Larger, more accurate models
EMBEDDING_MODEL=sentence-transformers/all-mpnet-base-v2
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L12-v2

# Multilingual models
EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
```

## Running the Service

### Development Mode

Start the FastAPI server with auto-reload:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The service will be available at: `http://localhost:8000`

### Production Mode

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Using Docker

```bash
docker-compose up --build
```

## API Endpoints

### 1. Process PDF (Synchronous Mode)

**POST** `/api/v1/process-pdf`

Upload a PDF file to extract text and generate embeddings.

**Request:**
- Content-Type: `multipart/form-data`
- Body: PDF file upload

**Response (200):**
```json
{
  "file_name": "document.pdf",
  "extracted_text": "Extracted text content...",
  "embeddings": [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]],
  "token_count": 150,
  "model_info": {
    "model_name": "sentence-transformers/all-MiniLM-L6-v2",
    "model_type": "HuggingFace Transformers",
    "device": "cpu"
  }
}
```

### 2. Process PDF (Asynchronous Mode with Webhook)

**POST** `/api/v1/process-pdf`

Upload a PDF file with webhook callback URL for async processing.

**Request:**
- Content-Type: `multipart/form-data`
- Body: PDF file upload + `callback_url` form field

**Response (202):**
```json
{
  "job_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "queued"
}
```

The processing results will be sent to the `callback_url` via POST request.

### 3. Health Check

**GET** `/health`

Check service status.

**Response:**
```json
{
  "status": "ok"
}
```

### 4. Model Information

**GET** `/api/v1/model-info`

Get information about the current embedding model.

**Response:**
```json
{
  "model_name": "sentence-transformers/all-MiniLM-L6-v2",
  "model_type": "HuggingFace Transformers",
  "device": "cpu"
}
```

## API Usage Examples

### Using curl (Synchronous Mode)

```bash
# Process a PDF file
curl -X POST "http://localhost:8000/api/v1/process-pdf" \
     -H "accept: application/json" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@/path/to/your/document.pdf"
```

### Using curl (Asynchronous Mode with Webhook)

```bash
# Process a PDF file with webhook callback
curl -X POST "http://localhost:8000/api/v1/process-pdf" \
     -H "accept: application/json" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@/path/to/your/document.pdf" \
     -F "callback_url=https://httpbin.org/post"
```

### Using Python requests

```python
import requests

# Synchronous processing
with open('document.pdf', 'rb') as f:
    files = {'file': f}
    response = requests.post('http://localhost:8000/api/v1/process-pdf', files=files)
    result = response.json()
    print(f"Extracted text: {result['extracted_text']}")
    print(f"Embeddings: {result['embeddings']}")

# Asynchronous processing with webhook
with open('document.pdf', 'rb') as f:
    files = {'file': f}
    data = {'callback_url': 'https://httpbin.org/post'}
    response = requests.post('http://localhost:8000/api/v1/process-pdf', files=files, data=data)
    result = response.json()
    print(f"Job ID: {result['job_id']}")
    print(f"Status: {result['status']}")
```

### Using Postman

1. **Synchronous Processing:**
   - Method: POST
   - URL: `http://localhost:8000/api/v1/process-pdf`
   - Body: form-data
   - Key: `file` (type: File)
   - Value: Select your PDF file

2. **Asynchronous Processing:**
   - Method: POST
   - URL: `http://localhost:8000/api/v1/process-pdf`
   - Body: form-data
   - Key: `file` (type: File)
   - Key: `callback_url` (type: Text)
   - Values: Select PDF file and enter callback URL

## Webhook Callback Details

When using webhook callback mode, the service will POST the processing results to your specified URL:

**Callback Request:**
- Method: POST
- Content-Type: application/json
- Body: Same JSON structure as synchronous response
- Optional Header: `X-Signature: sha256=<hex>` (if WEBHOOK_SECRET is configured)

**Callback Response:**
Your endpoint should return HTTP 200-299 for successful processing.

## Request Signing (Optional)

If `WEBHOOK_SECRET` is configured, the service will include an HMAC-SHA256 signature in the `X-Signature` header:

```
X-Signature: sha256=<hex_signature>
```

The signature is calculated as:
```
signature = HMAC-SHA256(payload_json, WEBHOOK_SECRET)
```

## Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test files
pytest tests/test_health.py
pytest tests/test_text_extraction.py
pytest tests/test_embeddings.py
pytest tests/test_callback.py

# Run with coverage (if pytest-cov is installed)
pytest --cov=app
```

## API Documentation

Once the service is running, you can access:

- **Interactive API docs (Swagger UI):** `http://localhost:8000/docs`
- **ReDoc documentation:** `http://localhost:8000/redoc`
- **OpenAPI schema:** `http://localhost:8000/openapi.json`

## Error Handling

The service includes comprehensive error handling:

- **400 Bad Request:** Invalid file type, empty files, validation errors
- **413 Request Entity Too Large:** File size exceeds 10MB limit
- **500 Internal Server Error:** PDF processing failures, embedding generation errors

Error responses follow this format:
```json
{
  "code": 400,
  "message": "Error description"
}
```

## Logging

The service uses structured JSON logging with the following fields:

```json
{
  "level": "INFO",
  "ts": 1640995200000,
  "message": "Processing PDF file: document.pdf",
  "path": "/api/v1/process-pdf",
  "method": "POST",
  "job_id": "123e4567-e89b-12d3-a456-426614174000",
  "file_name": "document.pdf",
  "token_count": 150,
  "duration_ms": 1250
}
```

## Performance Notes

- **GPU Support:** The service automatically uses GPU if available for faster embedding generation
- **Text Chunking:** Large PDFs are automatically split into chunks for processing
- **Memory Management:** Models are loaded once and reused for multiple requests
- **OCR Performance:** OCR processing is slower than native text extraction but provides fallback for scanned PDFs
- **File Size Limits:** Maximum file size is 10MB to prevent memory issues

## Troubleshooting

### Common Issues

1. **Model Download Issues:**
   - Ensure internet connection for first-time model download
   - Check available disk space (models can be several GB)

2. **OCR Issues:**
   - Ensure Tesseract is installed and accessible
   - Check OCR language support (`tesseract --list-langs`)
   - Verify `OCR_LANGS` environment variable

3. **Memory Issues:**
   - Large PDFs may require more RAM
   - Consider using smaller embedding models for resource-constrained environments
   - Check file size limits (10MB max)

4. **PDF Processing Errors:**
   - Ensure PDF files are not corrupted
   - Some PDFs with complex layouts may not extract text perfectly
   - OCR fallback helps with scanned/image-based PDFs

5. **Webhook Callback Issues:**
   - Ensure callback URL is accessible from the service
   - Check network connectivity and firewall settings
   - Verify callback endpoint returns HTTP 200-299

### Getting Help

If you encounter issues:
1. Check the service logs for detailed error messages
2. Verify your PDF file is valid and readable
3. Ensure all dependencies are properly installed
4. Check that the embedding model can be downloaded
5. Verify Tesseract installation for OCR functionality

## License

This project is provided as-is for educational and development purposes.