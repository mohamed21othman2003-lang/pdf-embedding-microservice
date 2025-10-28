"""
Test suite for text extraction functionality.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from io import BytesIO

from app.services.pdf_reader import PDFReader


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
    
    @pytest.mark.asyncio
    async def test_extract_text_file_size_exceeded(self):
        """Test text extraction with file size exceeded."""
        pdf_reader = PDFReader()
        
        # Create content larger than 10MB
        large_content = b"x" * (11 * 1024 * 1024)  # 11MB
        
        with pytest.raises(ValueError, match="exceeds maximum allowed size"):
            await pdf_reader.extract_text(large_content)
    
    @pytest.mark.asyncio
    async def test_extract_text_with_ocr_fallback(self):
        """Test text extraction with OCR fallback when native extraction fails."""
        pdf_reader = PDFReader()
        
        with patch('pdfplumber.open') as mock_open, \
             patch.object(pdf_reader, '_extract_text_with_ocr', new_callable=AsyncMock) as mock_ocr:
            
            # Mock page with no native text
            mock_page = Mock()
            mock_page.extract_text.return_value = ""
            mock_pdf = Mock()
            mock_pdf.pages = [mock_page]
            mock_open.return_value.__enter__.return_value = mock_pdf
            
            # Mock OCR to return text
            mock_ocr.return_value = "OCR extracted text"
            
            result = await pdf_reader.extract_text(b"fake pdf content")
            assert result == "OCR extracted text"
            mock_ocr.assert_called_once_with(b"fake pdf content", 0)
    
    @pytest.mark.asyncio
    async def test_extract_text_with_ocr_disabled(self):
        """Test text extraction when OCR is disabled."""
        with patch.dict('os.environ', {'OCR_ENABLE': 'false'}):
            pdf_reader = PDFReader()
            
            with patch('pdfplumber.open') as mock_open:
                # Mock page with no native text
                mock_page = Mock()
                mock_page.extract_text.return_value = ""
                mock_pdf = Mock()
                mock_pdf.pages = [mock_page]
                mock_open.return_value.__enter__.return_value = mock_pdf
                
                with pytest.raises(ValueError, match="No text content found in PDF"):
                    await pdf_reader.extract_text(b"fake pdf content")
    
    @pytest.mark.asyncio
    async def test_extract_text_multiple_pages(self):
        """Test text extraction from multiple pages."""
        pdf_reader = PDFReader()
        
        with patch('pdfplumber.open') as mock_open:
            # Mock multiple pages
            mock_page1 = Mock()
            mock_page1.extract_text.return_value = "Page 1 text"
            mock_page2 = Mock()
            mock_page2.extract_text.return_value = "Page 2 text"
            
            mock_pdf = Mock()
            mock_pdf.pages = [mock_page1, mock_page2]
            mock_open.return_value.__enter__.return_value = mock_pdf
            
            result = await pdf_reader.extract_text(b"fake pdf content")
            assert result == "Page 1 text\n\nPage 2 text"
    
    def test_count_tokens(self):
        """Test token counting."""
        pdf_reader = PDFReader()
        text = "Hello world this is a test"
        token_count = pdf_reader.count_tokens(text)
        assert token_count == 6  # 6 words
    
    @pytest.mark.asyncio
    async def test_ocr_extraction_with_pymupdf(self):
        """Test OCR extraction using PyMuPDF."""
        pdf_reader = PDFReader()
        
        with patch('fitz.open') as mock_fitz_open, \
             patch('pytesseract.image_to_string') as mock_tesseract:
            
            # Mock PyMuPDF document and page
            mock_doc = Mock()
            mock_page = Mock()
            mock_pixmap = Mock()
            mock_pixmap.tobytes.return_value = b"fake image data"
            mock_page.get_pixmap.return_value = mock_pixmap
            mock_doc.__len__.return_value = 1
            mock_doc.__getitem__.return_value = mock_page
            mock_fitz_open.return_value = mock_doc
            
            # Mock PIL Image
            with patch('PIL.Image.open') as mock_pil_open:
                mock_image = Mock()
                mock_pil_open.return_value = mock_image
                
                # Mock tesseract
                mock_tesseract.return_value = "OCR text"
                
                result = await pdf_reader._extract_text_with_ocr(b"fake pdf", 0)
                
                assert result == "OCR text"
                mock_doc.close.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_ocr_extraction_page_out_of_bounds(self):
        """Test OCR extraction with page number out of bounds."""
        pdf_reader = PDFReader()
        
        with patch('fitz.open') as mock_fitz_open:
            mock_doc = Mock()
            mock_doc.__len__.return_value = 1  # Only 1 page (index 0)
            mock_fitz_open.return_value = mock_doc
            
            result = await pdf_reader._extract_text_with_ocr(b"fake pdf", 1)  # Page 1 doesn't exist
            assert result == ""
    
    @pytest.mark.asyncio
    async def test_ocr_extraction_error_handling(self):
        """Test OCR extraction error handling."""
        pdf_reader = PDFReader()
        
        with patch('fitz.open', side_effect=Exception("OCR failed")):
            result = await pdf_reader._extract_text_with_ocr(b"fake pdf", 0)
            assert result == ""
