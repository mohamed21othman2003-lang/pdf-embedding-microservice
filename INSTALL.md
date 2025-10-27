# PDF Embedding Service - Package Information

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
4. **Start the service:**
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

# Process a PDF
curl -X POST "http://localhost:8000/api/v1/process-pdf" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@your_document.pdf"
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

## Troubleshooting

1. **Service won't start:** Check Python version (3.10+ required)
2. **Model download fails:** Ensure internet connection
3. **Memory issues:** Use smaller embedding models
4. **Port conflicts:** Change port in .env file

## Support

- Check logs for detailed error messages
- Verify PDF files are valid and readable
- Ensure all dependencies are installed
- Check README.md for detailed documentation
