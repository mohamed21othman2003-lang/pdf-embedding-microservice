"""
API router for PDF processing endpoints with webhook callback support.
"""

import json
import logging
import time
import uuid
from typing import Dict, Any, Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, status, Form
from fastapi.responses import JSONResponse
from pydantic import AnyUrl

from app.models.response_schema import PDFProcessResponse, Accepted202, ErrorResponse
from app.services.pdf_reader import PDFReader
from app.services.embedding_service import EmbeddingService
from app.services.webhook_service import WebhookService

logger = logging.getLogger(__name__)

# Create router
router = APIRouter()

# Initialize services
pdf_reader = PDFReader()
embedding_service = EmbeddingService()
webhook_service = WebhookService()


def _log_request(
    level: str,
    message: str,
    path: str = "",
    method: str = "",
    job_id: str = "",
    file_name: str = "",
    token_count: int = 0,
    duration_ms: int = 0
) -> None:
    """
    Log structured JSON message.
    
    Args:
        level: Log level
        message: Log message
        path: Request path
        method: HTTP method
        job_id: Job identifier
        file_name: Name of the processed file
        token_count: Number of tokens processed
        duration_ms: Request duration in milliseconds
    """
    log_data = {
        "level": level,
        "ts": int(time.time() * 1000),
        "message": message,
        "path": path,
        "method": method,
        "job_id": job_id,
        "file_name": file_name,
        "token_count": token_count,
        "duration_ms": duration_ms
    }
    
    # Log as JSON string
    logger.info(json.dumps(log_data))


@router.post(
    "/process-pdf",
    response_model=PDFProcessResponse,
    responses={
        202: {"model": Accepted202, "description": "Request accepted for async processing"},
        400: {"model": ErrorResponse, "description": "Bad Request"},
        413: {"model": ErrorResponse, "description": "File too large"},
        500: {"model": ErrorResponse, "description": "Internal Server Error"}
    },
    summary="Process PDF and generate embeddings",
    description="Upload a PDF file to extract text and generate vector embeddings. Supports both sync and async (webhook) modes."
)
async def process_pdf(
    file: UploadFile = File(...),
    callback_url: Optional[AnyUrl] = Form(None)
) -> PDFProcessResponse | JSONResponse:
    """
    Process a PDF file to extract text and generate embeddings.
    
    Args:
        file: PDF file uploaded via multipart/form-data
        callback_url: Optional webhook URL for async processing
        
    Returns:
        PDFProcessResponse: Contains extracted text, embeddings, and metadata (sync mode)
        JSONResponse: Job ID and status (async mode)
        
    Raises:
        HTTPException: If file processing fails
    """
    start_time = time.time()
    job_id = str(uuid.uuid4())
    
    try:
        # Validate file type
        if not file.filename.lower().endswith('.pdf'):
            _log_request("ERROR", "Invalid file type", "/api/v1/process-pdf", "POST", job_id, file.filename or "")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File must be a PDF"
            )
        
        _log_request("INFO", f"Processing PDF file: {file.filename}", "/api/v1/process-pdf", "POST", job_id, file.filename or "")
        
        # Read file content
        file_content = await file.read()
        
        if not file_content:
            _log_request("ERROR", "Empty file uploaded", "/api/v1/process-pdf", "POST", job_id, file.filename or "")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Empty file uploaded"
            )
        
        _log_request("INFO", f"File size: {len(file_content)} bytes", "/api/v1/process-pdf", "POST", job_id, file.filename or "")
        
        # Extract text from PDF
        extracted_text = await pdf_reader.extract_text(file_content)
        
        # Count tokens
        token_count = pdf_reader.count_tokens(extracted_text)
        
        _log_request("INFO", f"Extracted text length: {len(extracted_text)} characters", "/api/v1/process-pdf", "POST", job_id, file.filename or "", token_count)
        
        # Generate embeddings
        embeddings = await embedding_service.generate_embeddings(extracted_text)
        
        # Get model info
        model_info = embedding_service.get_model_info()
        
        _log_request("INFO", f"Generated {len(embeddings)} embeddings", "/api/v1/process-pdf", "POST", job_id, file.filename or "", token_count)
        
        # Create response payload
        response_payload = {
            "file_name": file.filename,
            "extracted_text": extracted_text,
            "embeddings": embeddings,
            "token_count": token_count,
            "model_info": model_info
        }
        
        # Handle webhook callback mode
        if callback_url:
            _log_request("INFO", f"Webhook callback mode enabled for job {job_id}", "/api/v1/process-pdf", "POST", job_id, file.filename or "", token_count)
            
            # Send callback asynchronously (fire and forget)
            import asyncio
            asyncio.create_task(webhook_service.send_callback(callback_url, response_payload, job_id))
            
            # Return 202 with job ID
            duration_ms = int((time.time() - start_time) * 1000)
            _log_request("INFO", f"Request completed in {duration_ms}ms", "/api/v1/process-pdf", "POST", job_id, file.filename or "", token_count, duration_ms)
            
            return JSONResponse(
                status_code=status.HTTP_202_ACCEPTED,
                content=Accepted202(job_id=job_id, status="queued").model_dump()
            )
        else:
            # Return synchronous response
            duration_ms = int((time.time() - start_time) * 1000)
            _log_request("INFO", f"Request completed in {duration_ms}ms", "/api/v1/process-pdf", "POST", job_id, file.filename or "", token_count, duration_ms)
            
            return PDFProcessResponse(**response_payload)
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except ValueError as e:
        error_msg = str(e)
        if "exceeds maximum allowed size" in error_msg:
            _log_request("ERROR", f"File size exceeded: {error_msg}", "/api/v1/process-pdf", "POST", job_id, file.filename or "")
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=error_msg
            )
        else:
            _log_request("ERROR", f"Validation error: {error_msg}", "/api/v1/process-pdf", "POST", job_id, file.filename or "")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
    except Exception as e:
        _log_request("ERROR", f"Unexpected error processing PDF: {str(e)}", "/api/v1/process-pdf", "POST", job_id, file.filename or "")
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
        _log_request("INFO", "Retrieved model information", "/api/v1/model-info", "GET")
        return model_info
    except Exception as e:
        _log_request("ERROR", f"Failed to get model info: {str(e)}", "/api/v1/model-info", "GET")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get model information: {str(e)}"
        )
