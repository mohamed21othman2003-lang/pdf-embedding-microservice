"""
PDF text extraction service using pdfplumber.
"""

import logging
from typing import Optional
import pdfplumber
from io import BytesIO

logger = logging.getLogger(__name__)


class PDFReader:
    """
    Service for extracting text from PDF files.
    """
    
    def __init__(self):
        """Initialize the PDF reader service."""
        self.logger = logger
    
    async def extract_text(self, pdf_content: bytes) -> str:
        """
        Extract text content from PDF bytes.
        
        Args:
            pdf_content: PDF file content as bytes
            
        Returns:
            str: Extracted text content
            
        Raises:
            ValueError: If PDF content is invalid or empty
            Exception: If PDF processing fails
        """
        if not pdf_content:
            raise ValueError("PDF content cannot be empty")
        
        try:
            # Create BytesIO object from PDF content
            pdf_buffer = BytesIO(pdf_content)
            
            # Extract text using pdfplumber
            with pdfplumber.open(pdf_buffer) as pdf:
                text_content = ""
                
                # Extract text from all pages
                for page_num, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        text_content += page_text + "\n"
                        self.logger.info(f"Extracted text from page {page_num}")
                    else:
                        self.logger.warning(f"No text found on page {page_num}")
                
                if not text_content.strip():
                    raise ValueError("No text content found in PDF")
                
                self.logger.info(f"Successfully extracted {len(text_content)} characters from PDF")
                return text_content.strip()
                
        except Exception as e:
            self.logger.error(f"Failed to extract text from PDF: {str(e)}")
            raise Exception(f"PDF text extraction failed: {str(e)}")
    
    def count_tokens(self, text: str) -> int:
        """
        Count approximate number of tokens in text.
        
        Args:
            text: Text content to count tokens for
            
        Returns:
            int: Approximate token count
        """
        # Simple token counting: split by whitespace and punctuation
        # This is an approximation - for production, consider using tiktoken or similar
        words = text.split()
        return len(words)
