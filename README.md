# PDF Embedding Service

A standalone microservice for extracting text from PDF files and generating vector embeddings using HuggingFace models.

## Features

- 📄 PDF text extraction using pdfplumber
- 🤖 Vector embedding generation with HuggingFace transformers
- 🚀 FastAPI-based REST API
- 🔧 Configurable embedding models via environment variables
- 📊 Comprehensive logging and error handling
- ✅ Health check endpoint
- 🧪 Complete test suite with pytest

## Project Structure

```
.
├── app
│   ├── main.py                 # FastAPI application entry point
│   ├── routers/
│   │   └── embedding.py        # API routes for PDF processing
│   ├── services/
│   │   ├── pdf_reader.py       # PDF text extraction service
│   │   └── embedding_service.py # Embedding generation service
│   └── models/
│       └── response_schema.py   # Pydantic models for API responses
├── tests/
│   └── test_embedding.py       # Test suite
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## Installation

### Prerequisites

- Python 3.10 or higher
- pip or conda package manager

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

## Environment Variables

Configure the following environment variables (optional):

```bash
# Embedding model to use (default: sentence-transformers/all-MiniLM-L6-v2)
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

# Alternative models you can use:
# EMBEDDING_MODEL=sentence-transformers/all-mpnet-base-v2
# EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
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

## API Endpoints

### 1. Process PDF

**POST** `/api/v1/process-pdf`

Upload a PDF file to extract text and generate embeddings.

**Request:**
- Content-Type: `multipart/form-data`
- Body: PDF file upload

**Response:**
```json
{
  "file_name": "document.pdf",
  "extracted_text": "Extracted text content...",
  "embeddings": [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]],
  "token_count": 150,
  "model_used": "sentence-transformers/all-MiniLM-L6-v2"
}
```

### 2. Health Check

**GET** `/health`

Check service status.

**Response:**
```json
{
  "status": "ok"
}
```

### 3. Model Information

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

### Using curl

```bash
# Process a PDF file
curl -X POST "http://localhost:8000/api/v1/process-pdf" \
     -H "accept: application/json" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@/path/to/your/document.pdf"

# Health check
curl -X GET "http://localhost:8000/health"

# Get model info
curl -X GET "http://localhost:8000/api/v1/model-info"
```

### Using Python requests

```python
import requests

# Process PDF
with open('document.pdf', 'rb') as f:
    files = {'file': f}
    response = requests.post('http://localhost:8000/api/v1/process-pdf', files=files)
    result = response.json()
    print(f"Extracted text: {result['extracted_text']}")
    print(f"Embeddings: {result['embeddings']}")

# Health check
response = requests.get('http://localhost:8000/health')
print(response.json())
```

### Using Postman

1. **Process PDF:**
   - Method: POST
   - URL: `http://localhost:8000/api/v1/process-pdf`
   - Body: form-data
   - Key: `file` (type: File)
   - Value: Select your PDF file

2. **Health Check:**
   - Method: GET
   - URL: `http://localhost:8000/health`

## Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_embedding.py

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
- **500 Internal Server Error:** PDF processing failures, embedding generation errors

Error responses follow this format:
```json
{
  "error": "Error message",
  "detail": "Additional error details"
}
```

## Logging

The service logs important events and errors. Logs include:
- PDF processing status
- Text extraction results
- Embedding generation progress
- Error details for debugging

## Performance Notes

- **GPU Support:** The service automatically uses GPU if available for faster embedding generation
- **Text Chunking:** Large PDFs are automatically split into chunks for processing
- **Memory Management:** Models are loaded once and reused for multiple requests

## Troubleshooting

### Common Issues

1. **Model Download Issues:**
   - Ensure internet connection for first-time model download
   - Check available disk space (models can be several GB)

2. **Memory Issues:**
   - Large PDFs may require more RAM
   - Consider using smaller embedding models for resource-constrained environments

3. **PDF Processing Errors:**
   - Ensure PDF files are not corrupted
   - Some PDFs with complex layouts may not extract text perfectly

### Getting Help

If you encounter issues:
1. Check the service logs for detailed error messages
2. Verify your PDF file is valid and readable
3. Ensure all dependencies are properly installed
4. Check that the embedding model can be downloaded

## License

This project is provided as-is for educational and development purposes.
