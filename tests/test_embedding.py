"""
Test suite for PDF embedding service.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from fastapi.testclient import TestClient
from io import BytesIO

from app.main import app
from app.services.pdf_reader import PDFReader
from app.services.embedding_service import EmbeddingService


@pytest.fixture
def client():
    """Create test client for FastAPI app."""
    return TestClient(app)


@pytest.fixture
def sample_pdf_content():
    """Create sample PDF content for testing."""
    # This is a minimal PDF content for testing
    return b"""%PDF-1.4
1 0 obj
<<
/Type /Catalog
/Pages 2 0 R
>>
endobj

2 0 obj
<<
/Type /Pages
/Kids [3 0 R]
/Count 1
>>
endobj

3 0 obj
<<
/Type /Page
/Parent 2 0 R
/MediaBox [0 0 612 792]
/Contents 4 0 R
>>
endobj

4 0 obj
<<
/Length 44
>>
stream
BT
/F1 12 Tf
72 720 Td
(Hello World) Tj
ET
endstream
endobj

xref
0 5
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000206 00000 n 
trailer
<<
/Size 5
/Root 1 0 R
>>
startxref
300
%%EOF"""


@pytest.fixture
def mock_embedding_service():
    """Create mock embedding service."""
    with patch('app.routers.embedding.embedding_service') as mock:
        mock.generate_embeddings = AsyncMock(return_value=[[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]])
        mock.get_model_info.return_value = {
            "model_name": "test-model",
            "model_type": "HuggingFace Transformers",
            "device": "cpu"
        }
        yield mock


@pytest.fixture
def mock_pdf_reader():
    """Create mock PDF reader."""
    with patch('app.routers.embedding.pdf_reader') as mock:
        mock.extract_text = AsyncMock(return_value="Hello World")
        mock.count_tokens.return_value = 2
        yield mock


class TestHealthEndpoint:
    """Test cases for health check endpoint."""
    
    def test_health_check(self, client):
        """Test health check endpoint returns OK status."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestPDFProcessingEndpoint:
    """Test cases for PDF processing endpoint."""
    
    def test_process_pdf_success(self, client, sample_pdf_content, mock_pdf_reader, mock_embedding_service):
        """Test successful PDF processing."""
        files = {"file": ("test.pdf", BytesIO(sample_pdf_content), "application/pdf")}
        
        response = client.post("/api/v1/process-pdf", files=files)
        
        assert response.status_code == 200
        data = response.json()
        assert data["file_name"] == "test.pdf"
        assert data["extracted_text"] == "Hello World"
        assert data["token_count"] == 2
        assert data["model_used"] == "test-model"
        assert len(data["embeddings"]) == 2
        assert data["embeddings"][0] == [0.1, 0.2, 0.3]
    
    def test_process_pdf_invalid_file_type(self, client):
        """Test PDF processing with invalid file type."""
        files = {"file": ("test.txt", BytesIO(b"Hello World"), "text/plain")}
        
        response = client.post("/api/v1/process-pdf", files=files)
        
        assert response.status_code == 400
        assert "File must be a PDF" in response.json()["detail"]
    
    def test_process_pdf_empty_file(self, client):
        """Test PDF processing with empty file."""
        files = {"file": ("test.pdf", BytesIO(b""), "application/pdf")}
        
        response = client.post("/api/v1/process-pdf", files=files)
        
        assert response.status_code == 400
        assert "Empty file uploaded" in response.json()["detail"]
    
    def test_process_pdf_extraction_error(self, client, sample_pdf_content, mock_embedding_service):
        """Test PDF processing when text extraction fails."""
        with patch('app.routers.embedding.pdf_reader') as mock_reader:
            mock_reader.extract_text = AsyncMock(side_effect=Exception("Extraction failed"))
            
            files = {"file": ("test.pdf", BytesIO(sample_pdf_content), "application/pdf")}
            response = client.post("/api/v1/process-pdf", files=files)
            
            assert response.status_code == 500
            assert "Failed to process PDF" in response.json()["detail"]
    
    def test_process_pdf_embedding_error(self, client, sample_pdf_content, mock_pdf_reader):
        """Test PDF processing when embedding generation fails."""
        with patch('app.routers.embedding.embedding_service') as mock_service:
            mock_service.generate_embeddings = AsyncMock(side_effect=Exception("Embedding failed"))
            
            files = {"file": ("test.pdf", BytesIO(sample_pdf_content), "application/pdf")}
            response = client.post("/api/v1/process-pdf", files=files)
            
            assert response.status_code == 500
            assert "Failed to process PDF" in response.json()["detail"]


class TestModelInfoEndpoint:
    """Test cases for model info endpoint."""
    
    def test_get_model_info_success(self, client, mock_embedding_service):
        """Test successful model info retrieval."""
        response = client.get("/api/v1/model-info")
        
        assert response.status_code == 200
        data = response.json()
        assert data["model_name"] == "test-model"
        assert data["model_type"] == "HuggingFace Transformers"
        assert data["device"] == "cpu"
    
    def test_get_model_info_error(self, client):
        """Test model info retrieval when service fails."""
        with patch('app.routers.embedding.embedding_service') as mock_service:
            mock_service.get_model_info.side_effect = Exception("Service error")
            
            response = client.get("/api/v1/model-info")
            
            assert response.status_code == 500
            assert "Failed to get model information" in response.json()["detail"]


class TestPDFReader:
    """Test cases for PDF reader service."""
    
    @pytest.mark.asyncio
    async def test_extract_text_success(self):
        """Test successful text extraction."""
        pdf_reader = PDFReader()
        
        # Mock pdfplumber to avoid actual PDF processing in tests
        with patch('pdfplumber.open') as mock_open:
            mock_page = Mock()
            mock_page.extract_text.return_value = "Hello World"
            mock_pdf = Mock()
            mock_pdf.pages = [mock_page]
            mock_open.return_value.__enter__.return_value = mock_pdf
            
            result = await pdf_reader.extract_text(b"fake pdf content")
            assert result == "Hello World"
    
    @pytest.mark.asyncio
    async def test_extract_text_empty_content(self):
        """Test text extraction with empty content."""
        pdf_reader = PDFReader()
        
        with pytest.raises(ValueError, match="PDF content cannot be empty"):
            await pdf_reader.extract_text(b"")
    
    def test_count_tokens(self):
        """Test token counting."""
        pdf_reader = PDFReader()
        text = "Hello world this is a test"
        token_count = pdf_reader.count_tokens(text)
        assert token_count == 6  # 6 words


class TestEmbeddingService:
    """Test cases for embedding service."""
    
    def test_init_with_default_model(self):
        """Test embedding service initialization with default model."""
        with patch('app.services.embedding_service.AutoTokenizer') as mock_tokenizer, \
             patch('app.services.embedding_service.AutoModel') as mock_model:
            
            mock_tokenizer.from_pretrained.return_value = Mock()
            mock_model.from_pretrained.return_value = Mock()
            
            service = EmbeddingService()
            assert service.model_name == "sentence-transformers/all-MiniLM-L6-v2"
    
    def test_init_with_custom_model(self):
        """Test embedding service initialization with custom model."""
        with patch('app.services.embedding_service.AutoTokenizer') as mock_tokenizer, \
             patch('app.services.embedding_service.AutoModel') as mock_model:
            
            mock_tokenizer.from_pretrained.return_value = Mock()
            mock_model.from_pretrained.return_value = Mock()
            
            service = EmbeddingService("custom-model")
            assert service.model_name == "custom-model"
    
    @pytest.mark.asyncio
    async def test_generate_embeddings_success(self):
        """Test successful embedding generation."""
        with patch('app.services.embedding_service.AutoTokenizer') as mock_tokenizer, \
             patch('app.services.embedding_service.AutoModel') as mock_model:
            
            # Setup mocks
            mock_tokenizer_instance = Mock()
            mock_tokenizer_instance.encode.return_value = [1, 2, 3, 4, 5]
            mock_tokenizer_instance.decode.return_value = "test text"
            mock_tokenizer.from_pretrained.return_value = mock_tokenizer_instance
            
            mock_model_instance = Mock()
            mock_output = Mock()
            mock_output.last_hidden_state.mean.return_value.squeeze.return_value = Mock()
            mock_model_instance.return_value = mock_output
            mock_model.from_pretrained.return_value = mock_model_instance
            
            service = EmbeddingService()
            result = await service.generate_embeddings("test text")
            
            assert isinstance(result, list)
    
    @pytest.mark.asyncio
    async def test_generate_embeddings_empty_text(self):
        """Test embedding generation with empty text."""
        with patch('app.services.embedding_service.AutoTokenizer') as mock_tokenizer, \
             patch('app.services.embedding_service.AutoModel') as mock_model:
            
            mock_tokenizer.from_pretrained.return_value = Mock()
            mock_model.from_pretrained.return_value = Mock()
            
            service = EmbeddingService()
            
            with pytest.raises(ValueError, match="Text cannot be empty"):
                await service.generate_embeddings("")
    
    def test_get_model_info(self):
        """Test model info retrieval."""
        with patch('app.services.embedding_service.AutoTokenizer') as mock_tokenizer, \
             patch('app.services.embedding_service.AutoModel') as mock_model, \
             patch('torch.cuda.is_available', return_value=False):
            
            mock_tokenizer.from_pretrained.return_value = Mock()
            mock_model.from_pretrained.return_value = Mock()
            
            service = EmbeddingService("test-model")
            info = service.get_model_info()
            
            assert info["model_name"] == "test-model"
            assert info["model_type"] == "HuggingFace Transformers"
            assert info["device"] == "cpu"
