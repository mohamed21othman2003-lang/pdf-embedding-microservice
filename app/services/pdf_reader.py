"""
PDF text extraction service using pdfplumber with OCR fallback.
"""

import logging
import os
from typing import Optional, List, Tuple
import pdfplumber
import fitz  # PyMuPDF
import pytesseract
from PIL import Image
from io import BytesIO

logger = logging.getLogger(__name__)


class PDFReader:
    """
    Service for extracting text from PDF files with OCR fallback.
    """
    
    def __init__(self):
        """Initialize the PDF reader service."""
        self.logger = logger
        self.ocr_enabled = os.getenv("OCR_ENABLE", "true").lower() == "true"
        self.ocr_langs = os.getenv("OCR_LANGS", "eng")
        self.max_file_size = 10 * 1024 * 1024  # 10MB
        
        if self.ocr_enabled:
            self.logger.info(f"OCR enabled with languages: {self.ocr_langs}")
        else:
            self.logger.info("OCR disabled")
    
    def _check_file_size(self, pdf_content: bytes) -> None:
        """
        Check if PDF file size exceeds maximum allowed size.
        
        Args:
            pdf_content: PDF file content as bytes
            
        Raises:
            ValueError: If file size exceeds maximum allowed size
        """
        if len(pdf_content) > self.max_file_size:
            size_mb = len(pdf_content) / (1024 * 1024)
            max_mb = self.max_file_size / (1024 * 1024)
            raise ValueError(f"File size ({size_mb:.1f}MB) exceeds maximum allowed size ({max_mb}MB)")
    
    async def extract_text(self, pdf_content: bytes) -> str:
        """
        Extract text content from PDF bytes with OCR fallback.
        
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
        
        # Check file size
        self._check_file_size(pdf_content)
        
        try:
            # Extract text using pdfplumber
            pdf_buffer = BytesIO(pdf_content)
            text_content = ""
            
            with pdfplumber.open(pdf_buffer) as pdf:
                pages_text = []
                
                # Extract text from all pages
                for page_num, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text()
                    if page_text and page_text.strip():
                        pages_text.append(page_text.strip())
                        self.logger.info(f"Extracted text from page {page_num} using native extraction")
                    else:
                        # Try OCR fallback if enabled
                        if self.ocr_enabled:
                            ocr_text = await self._extract_text_with_ocr(pdf_content, page_num - 1)
                            if ocr_text and ocr_text.strip():
                                pages_text.append(ocr_text.strip())
                                self.logger.info(f"Extracted text from page {page_num} using OCR")
                            else:
                                pages_text.append("")
                                self.logger.warning(f"No text found on page {page_num} (native or OCR)")
                        else:
                            pages_text.append("")
                            self.logger.warning(f"No text found on page {page_num} (OCR disabled)")
                
                # Merge all pages preserving order
                text_content = "\n\n".join(pages_text)
                
                if not text_content.strip():
                    raise ValueError("No text content found in PDF")
                
                self.logger.info(f"Successfully extracted {len(text_content)} characters from PDF")
                return text_content.strip()
                
        except Exception as e:
            self.logger.error(f"Failed to extract text from PDF: {str(e)}")
            raise Exception(f"PDF text extraction failed: {str(e)}")
    
    async def _extract_text_with_ocr(self, pdf_content: bytes, page_num: int) -> str:
        """
        Extract text from a specific PDF page using OCR.
        
        Args:
            pdf_content: PDF file content as bytes
            page_num: Page number (0-indexed)
            
        Returns:
            str: OCR extracted text
        """
        try:
            # Open PDF with PyMuPDF
            pdf_document = fitz.open(stream=pdf_content, filetype="pdf")
            
            if page_num >= len(pdf_document):
                return ""
            
            # Get the page
            page = pdf_document[page_num]
            
            # Render page to image
            mat = fitz.Matrix(2.0, 2.0)  # 2x zoom for better OCR
            pix = page.get_pixmap(matrix=mat)
            img_data = pix.tobytes("png")
            
            # Convert to PIL Image
            image = Image.open(BytesIO(img_data))
            
            # Perform OCR
            ocr_text = pytesseract.image_to_string(image, lang=self.ocr_langs)
            
            pdf_document.close()
            return ocr_text
            
        except Exception as e:
            self.logger.error(f"OCR failed for page {page_num + 1}: {str(e)}")
            return ""
    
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
