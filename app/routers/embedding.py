"""
API router for PDF processing endpoints.
"""

import logging
from typing import Dict, Any
from fastapi import APIRouter, UploadFile, File, HTTPException, status
from fastapi.responses import JSONResponse

from app.models.response_schema import PDFProcessResponse, ErrorResponse
from app.services.pdf_reader import PDFReader
from app.services.embedding_service import EmbeddingService

logger = logging.getLogger(__name__)

# Create router
router = APIRouter()

# Initialize services
pdf_reader = PDFReader()
embedding_service = EmbeddingService()


@router.post(
    "/process-pdf",
    response_model=PDFProcessResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Bad Request"},
        500: {"model": ErrorResponse, "description": "Internal Server Error"}
    },
    summary="Process PDF and generate embeddings",
    description="Upload a PDF file to extract text and generate vector embeddings"
)
async def process_pdf(file: UploadFile = File(...)) -> PDFProcessResponse:
    """
    Process a PDF file to extract text and generate embeddings.
    
    Args:
        file: PDF file uploaded via multipart/form-data
        
    Returns:
        PDFProcessResponse: Contains extracted text, embeddings, and metadata
        
    Raises:
        HTTPException: If file processing fails
    """
    try:
        # Validate file type
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File must be a PDF"
            )
        
        logger.info(f"Processing PDF file: {file.filename}")
        
        # Read file content
        file_content = await file.read()
        
        if not file_content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Empty file uploaded"
            )
        
        logger.info(f"File size: {len(file_content)} bytes")
        
        # Extract text from PDF
        extracted_text = await pdf_reader.extract_text(file_content)
        
        # Count tokens
        token_count = pdf_reader.count_tokens(extracted_text)
        
        logger.info(f"Extracted text length: {len(extracted_text)} characters")
        logger.info(f"Token count: {token_count}")
        
        # Generate embeddings
        embeddings = await embedding_service.generate_embeddings(extracted_text)
        
        # Get model info
        model_info = embedding_service.get_model_info()
        
        logger.info(f"Generated {len(embeddings)} embeddings")
        
        # Create response
        response = PDFProcessResponse(
            file_name=file.filename,
            extracted_text=extracted_text,
            embeddings=embeddings,
            token_count=token_count,
            model_used=model_info["model_name"]
        )
        
        logger.info(f"Successfully processed PDF: {file.filename}")
        return response
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error processing PDF: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process PDF: {str(e)}"
        )


@router.get(
    "/model-info",
    summary="Get embedding model information",
    description="Returns information about the current embedding model"
)
async def get_model_info() -> Dict[str, Any]:
    """
    Get information about the current embedding model.
    
    Returns:
        dict: Model information including name, type, and device
    """
    try:
        model_info = embedding_service.get_model_info()
        logger.info("Retrieved model information")
        return model_info
    except Exception as e:
        logger.error(f"Failed to get model info: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get model information: {str(e)}"
        )
