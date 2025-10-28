"""
Test suite for webhook callback functionality.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
import httpx
from fastapi.testclient import TestClient
from io import BytesIO

from app.main import app
from app.services.webhook_service import WebhookService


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


class TestWebhookService:
    """Test cases for webhook service."""
    
    def test_init_without_secret(self):
        """Test webhook service initialization without secret."""
        with patch.dict('os.environ', {}, clear=True):
            service = WebhookService()
            assert service.webhook_secret is None
    
    def test_init_with_secret(self):
        """Test webhook service initialization with secret."""
        with patch.dict('os.environ', {'WEBHOOK_SECRET': 'test-secret'}):
            service = WebhookService()
            assert service.webhook_secret == 'test-secret'
    
    def test_sign_payload_without_secret(self):
        """Test payload signing without secret."""
        service = WebhookService()
        service.webhook_secret = None
        
        signature = service._sign_payload('{"test": "data"}')
        assert signature == ""
    
    def test_sign_payload_with_secret(self):
        """Test payload signing with secret."""
        service = WebhookService()
        service.webhook_secret = 'test-secret'
        
        signature = service._sign_payload('{"test": "data"}')
        assert signature.startswith("sha256=")
        assert len(signature) > 10  # Should be a valid hex signature
    
    @pytest.mark.asyncio
    async def test_send_callback_success(self):
        """Test successful webhook callback."""
        service = WebhookService()
        payload = {"test": "data"}
        callback_url = "https://httpbin.org/post"
        job_id = "test-job-123"
        
        # Mock successful HTTP response
        mock_response = Mock()
        mock_response.status_code = 200
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client.post.return_value = mock_response
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            result = await service.send_callback(callback_url, payload, job_id)
            
            assert result is True
            mock_client.post.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_send_callback_failure(self):
        """Test webhook callback failure."""
        service = WebhookService()
        payload = {"test": "data"}
        callback_url = "https://httpbin.org/post"
        job_id = "test-job-123"
        
        # Mock failed HTTP response
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client.post.return_value = mock_response
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            result = await service.send_callback(callback_url, payload, job_id)
            
            assert result is False
    
    @pytest.mark.asyncio
    async def test_send_callback_exception(self):
        """Test webhook callback with exception."""
        service = WebhookService()
        payload = {"test": "data"}
        callback_url = "https://httpbin.org/post"
        job_id = "test-job-123"
        
        with patch('httpx.AsyncClient', side_effect=Exception("Network error")):
            result = await service.send_callback(callback_url, payload, job_id)
            
            assert result is False
    
    @pytest.mark.asyncio
    async def test_send_callback_with_signature(self):
        """Test webhook callback with signature."""
        with patch.dict('os.environ', {'WEBHOOK_SECRET': 'test-secret'}):
            service = WebhookService()
            payload = {"test": "data"}
            callback_url = "https://httpbin.org/post"
            job_id = "test-job-123"
            
            # Mock successful HTTP response
            mock_response = Mock()
            mock_response.status_code = 200
            
            with patch('httpx.AsyncClient') as mock_client_class:
                mock_client = AsyncMock()
                mock_client.post.return_value = mock_response
                mock_client_class.return_value.__aenter__.return_value = mock_client
                
                result = await service.send_callback(callback_url, payload, job_id)
                
                assert result is True
                
                # Check that signature header was added
                call_args = mock_client.post.call_args
                headers = call_args[1]['headers']
                assert 'X-Signature' in headers
                assert headers['X-Signature'].startswith('sha256=')


class TestWebhookCallbackIntegration:
    """Integration tests for webhook callback functionality."""
    
    @pytest.mark.asyncio
    async def test_process_pdf_with_callback(self, client, sample_pdf_content):
        """Test PDF processing with webhook callback."""
        # Mock the services to avoid actual processing
        with patch('app.routers.embedding.pdf_reader') as mock_pdf_reader, \
             patch('app.routers.embedding.embedding_service') as mock_embedding_service, \
             patch('app.routers.embedding.webhook_service') as mock_webhook_service:
            
            # Setup mocks
            mock_pdf_reader.extract_text = AsyncMock(return_value="Hello World")
            mock_pdf_reader.count_tokens.return_value = 2
            mock_embedding_service.generate_embeddings = AsyncMock(return_value=[[0.1, 0.2, 0.3]])
            mock_embedding_service.get_model_info.return_value = {"model_name": "test-model"}
            mock_webhook_service.send_callback = AsyncMock(return_value=True)
            
            files = {"file": ("test.pdf", BytesIO(sample_pdf_content), "application/pdf")}
            data = {"callback_url": "https://httpbin.org/post"}
            
            response = client.post("/api/v1/process-pdf", files=files, data=data)
            
            assert response.status_code == 202
            data = response.json()
            assert data["status"] == "queued"
            assert "job_id" in data
            
            # Verify webhook was called
            mock_webhook_service.send_callback.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_process_pdf_without_callback(self, client, sample_pdf_content):
        """Test PDF processing without webhook callback (sync mode)."""
        # Mock the services to avoid actual processing
        with patch('app.routers.embedding.pdf_reader') as mock_pdf_reader, \
             patch('app.routers.embedding.embedding_service') as mock_embedding_service:
            
            # Setup mocks
            mock_pdf_reader.extract_text = AsyncMock(return_value="Hello World")
            mock_pdf_reader.count_tokens.return_value = 2
            mock_embedding_service.generate_embeddings = AsyncMock(return_value=[[0.1, 0.2, 0.3]])
            mock_embedding_service.get_model_info.return_value = {"model_name": "test-model"}
            
            files = {"file": ("test.pdf", BytesIO(sample_pdf_content), "application/pdf")}
            
            response = client.post("/api/v1/process-pdf", files=files)
            
            assert response.status_code == 200
            data = response.json()
            assert data["file_name"] == "test.pdf"
            assert data["extracted_text"] == "Hello World"
            assert data["embeddings"] == [[0.1, 0.2, 0.3]]
            assert data["token_count"] == 2
            assert data["model_info"]["model_name"] == "test-model"
    
    @pytest.mark.asyncio
    async def test_process_pdf_callback_with_mock_transport(self, client, sample_pdf_content):
        """Test PDF processing with webhook callback using mock transport."""
        # Mock the services to avoid actual processing
        with patch('app.routers.embedding.pdf_reader') as mock_pdf_reader, \
             patch('app.routers.embedding.embedding_service') as mock_embedding_service:
            
            # Setup mocks
            mock_pdf_reader.extract_text = AsyncMock(return_value="Hello World")
            mock_pdf_reader.count_tokens.return_value = 2
            mock_embedding_service.generate_embeddings = AsyncMock(return_value=[[0.1, 0.2, 0.3]])
            mock_embedding_service.get_model_info.return_value = {"model_name": "test-model"}
            
            # Mock httpx transport for webhook
            mock_transport = Mock()
            mock_response = Mock()
            mock_response.status_code = 200
            mock_transport.handle_request.return_value = mock_response
            
            with patch('httpx.AsyncClient') as mock_client_class:
                mock_client = AsyncMock()
                mock_client.post.return_value = mock_response
                mock_client_class.return_value.__aenter__.return_value = mock_client
                
                files = {"file": ("test.pdf", BytesIO(sample_pdf_content), "application/pdf")}
                data = {"callback_url": "https://httpbin.org/post"}
                
                response = client.post("/api/v1/process-pdf", files=files, data=data)
                
                assert response.status_code == 202
                data = response.json()
                assert data["status"] == "queued"
                assert "job_id" in data
