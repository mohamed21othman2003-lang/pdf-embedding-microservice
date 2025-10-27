"""
Embedding generation service using HuggingFace transformers.
"""

import logging
import os
from typing import List, Optional
import torch
from transformers import AutoTokenizer, AutoModel
import numpy as np

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Service for generating vector embeddings using HuggingFace models.
    """
    
    def __init__(self, model_name: Optional[str] = None):
        """
        Initialize the embedding service.
        
        Args:
            model_name: Name of the HuggingFace model to use. 
                       Defaults to 'sentence-transformers/all-MiniLM-L6-v2'
        """
        self.logger = logger
        self.model_name = model_name or os.getenv(
            "EMBEDDING_MODEL", 
            "sentence-transformers/all-MiniLM-L6-v2"
        )
        self.tokenizer = None
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """
        Load the HuggingFace model and tokenizer.
        
        Raises:
            Exception: If model loading fails
        """
        try:
            self.logger.info(f"Loading embedding model: {self.model_name}")
            
            # Load tokenizer and model
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModel.from_pretrained(self.model_name)
            
            # Set model to evaluation mode
            self.model.eval()
            
            # Use GPU if available
            if torch.cuda.is_available():
                self.model = self.model.cuda()
                self.logger.info("Using GPU for embedding generation")
            else:
                self.logger.info("Using CPU for embedding generation")
                
            self.logger.info("Model loaded successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to load embedding model: {str(e)}")
            raise Exception(f"Model loading failed: {str(e)}")
    
    async def generate_embeddings(self, text: str, chunk_size: int = 512) -> List[List[float]]:
        """
        Generate embeddings for the given text.
        
        Args:
            text: Text content to generate embeddings for
            chunk_size: Maximum number of tokens per chunk
            
        Returns:
            List[List[float]]: List of embedding vectors
            
        Raises:
            Exception: If embedding generation fails
        """
        if not text.strip():
            raise ValueError("Text cannot be empty")
        
        try:
            # Split text into chunks if it's too long
            chunks = self._split_text_into_chunks(text, chunk_size)
            embeddings = []
            
            self.logger.info(f"Generating embeddings for {len(chunks)} text chunks")
            
            for i, chunk in enumerate(chunks):
                # Tokenize the chunk
                inputs = self.tokenizer(
                    chunk,
                    return_tensors="pt",
                    truncation=True,
                    padding=True,
                    max_length=chunk_size
                )
                
                # Move to GPU if available
                if torch.cuda.is_available():
                    inputs = {k: v.cuda() for k, v in inputs.items()}
                
                # Generate embeddings
                with torch.no_grad():
                    outputs = self.model(**inputs)
                    # Use mean pooling of the last hidden state
                    embedding = outputs.last_hidden_state.mean(dim=1).squeeze()
                    
                    # Convert to CPU and numpy array
                    if torch.cuda.is_available():
                        embedding = embedding.cpu()
                    
                    embeddings.append(embedding.numpy().tolist())
                
                self.logger.debug(f"Generated embedding for chunk {i+1}/{len(chunks)}")
            
            self.logger.info(f"Successfully generated {len(embeddings)} embeddings")
            return embeddings
            
        except Exception as e:
            self.logger.error(f"Failed to generate embeddings: {str(e)}")
            raise Exception(f"Embedding generation failed: {str(e)}")
    
    def _split_text_into_chunks(self, text: str, chunk_size: int) -> List[str]:
        """
        Split text into chunks based on token count.
        
        Args:
            text: Text to split
            chunk_size: Maximum tokens per chunk
            
        Returns:
            List[str]: List of text chunks
        """
        # Tokenize the entire text
        tokens = self.tokenizer.encode(text, add_special_tokens=False)
        
        chunks = []
        for i in range(0, len(tokens), chunk_size):
            chunk_tokens = tokens[i:i + chunk_size]
            chunk_text = self.tokenizer.decode(chunk_tokens)
            chunks.append(chunk_text)
        
        return chunks
    
    def get_model_info(self) -> dict:
        """
        Get information about the current model.
        
        Returns:
            dict: Model information
        """
        return {
            "model_name": self.model_name,
            "model_type": "HuggingFace Transformers",
            "device": "cuda" if torch.cuda.is_available() else "cpu"
        }
