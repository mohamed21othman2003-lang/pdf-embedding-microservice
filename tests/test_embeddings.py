"""
Test suite for embedding generation functionality.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
import torch
import numpy as np

from app.services.embedding_service import EmbeddingService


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
            mock_embedding = Mock()
            mock_embedding.numpy.return_value = np.array([0.1, 0.2, 0.3])
            mock_output.last_hidden_state.mean.return_value.squeeze.return_value = mock_embedding
            mock_model_instance.return_value = mock_output
            mock_model.from_pretrained.return_value = mock_model_instance
            
            service = EmbeddingService()
            result = await service.generate_embeddings("test text")
            
            assert isinstance(result, list)
            assert len(result) > 0
            assert isinstance(result[0], list)
            assert all(isinstance(x, float) for x in result[0])
    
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
    
    @pytest.mark.asyncio
    async def test_generate_embeddings_long_text_chunking(self):
        """Test embedding generation with long text that gets chunked."""
        with patch('app.services.embedding_service.AutoTokenizer') as mock_tokenizer, \
             patch('app.services.embedding_service.AutoModel') as mock_model:
            
            # Setup mocks
            mock_tokenizer_instance = Mock()
            # Simulate long text that gets chunked
            mock_tokenizer_instance.encode.return_value = list(range(1000))  # Long token sequence
            mock_tokenizer_instance.decode.return_value = "chunk text"
            mock_tokenizer.from_pretrained.return_value = mock_tokenizer_instance
            
            mock_model_instance = Mock()
            mock_output = Mock()
            mock_embedding = Mock()
            mock_embedding.numpy.return_value = np.array([0.1, 0.2, 0.3])
            mock_output.last_hidden_state.mean.return_value.squeeze.return_value = mock_embedding
            mock_model_instance.return_value = mock_output
            mock_model.from_pretrained.return_value = mock_model_instance
            
            service = EmbeddingService()
            long_text = "word " * 1000  # Long text
            result = await service.generate_embeddings(long_text)
            
            assert isinstance(result, list)
            assert len(result) > 1  # Should be chunked into multiple embeddings
    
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
    
    def test_get_model_info_with_gpu(self):
        """Test model info retrieval with GPU available."""
        with patch('app.services.embedding_service.AutoTokenizer') as mock_tokenizer, \
             patch('app.services.embedding_service.AutoModel') as mock_model, \
             patch('torch.cuda.is_available', return_value=True):
            
            mock_tokenizer.from_pretrained.return_value = Mock()
            mock_model_instance = Mock()
            mock_model_instance.cuda.return_value = mock_model_instance
            mock_model.from_pretrained.return_value = mock_model_instance
            
            service = EmbeddingService("test-model")
            info = service.get_model_info()
            
            assert info["device"] == "cuda"
    
    @pytest.mark.asyncio
    async def test_generate_embeddings_with_gpu(self):
        """Test embedding generation with GPU."""
        with patch('app.services.embedding_service.AutoTokenizer') as mock_tokenizer, \
             patch('app.services.embedding_service.AutoModel') as mock_model, \
             patch('torch.cuda.is_available', return_value=True):
            
            # Setup mocks
            mock_tokenizer_instance = Mock()
            mock_tokenizer_instance.encode.return_value = [1, 2, 3]
            mock_tokenizer_instance.decode.return_value = "test text"
            mock_tokenizer.from_pretrained.return_value = mock_tokenizer_instance
            
            mock_model_instance = Mock()
            mock_model_instance.cuda.return_value = mock_model_instance
            mock_output = Mock()
            mock_embedding = Mock()
            mock_embedding.cpu.return_value = mock_embedding
            mock_embedding.numpy.return_value = np.array([0.1, 0.2, 0.3])
            mock_output.last_hidden_state.mean.return_value.squeeze.return_value = mock_embedding
            mock_model_instance.return_value = mock_output
            mock_model.from_pretrained.return_value = mock_model_instance
            
            service = EmbeddingService()
            result = await service.generate_embeddings("test text")
            
            assert isinstance(result, list)
            assert len(result) > 0
            assert isinstance(result[0], list)
            assert all(isinstance(x, float) for x in result[0])
    
    def test_split_text_into_chunks(self):
        """Test text chunking functionality."""
        with patch('app.services.embedding_service.AutoTokenizer') as mock_tokenizer, \
             patch('app.services.embedding_service.AutoModel') as mock_model:
            
            mock_tokenizer_instance = Mock()
            # Simulate tokens for long text
            mock_tokenizer_instance.encode.return_value = list(range(1000))
            mock_tokenizer_instance.decode.return_value = "chunk"
            mock_tokenizer.from_pretrained.return_value = mock_tokenizer_instance
            
            mock_model.from_pretrained.return_value = Mock()
            
            service = EmbeddingService()
            chunks = service._split_text_into_chunks("test text", chunk_size=100)
            
            assert isinstance(chunks, list)
            assert len(chunks) > 1  # Should be split into multiple chunks
            assert all(isinstance(chunk, str) for chunk in chunks)
