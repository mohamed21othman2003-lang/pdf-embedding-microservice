"""
FastAPI application for PDF processing and embedding generation.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from app.routers import embedding

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="PDF Embedding Service",
    description="A microservice for extracting text from PDFs and generating embeddings",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(embedding.router, prefix="/api/v1", tags=["pdf-processing"])


@app.get("/health")
async def health_check():
    """
    Health check endpoint to verify service status.
    
    Returns:
        dict: Service status information
    """
    return {"status": "ok"}


@app.on_event("startup")
async def startup_event():
    """Application startup event handler."""
    logger.info("PDF Embedding Service starting up...")


@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown event handler."""
    logger.info("PDF Embedding Service shutting down...")
