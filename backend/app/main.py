"""
Main FastAPI application for Travel AI.
"""

import os
import logging
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import uvicorn
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Import routers
from .api import admin, chat
from .services.data_service import data_service

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    logger.info("Starting Travel AI application...")
    
    # Create necessary directories
    directories = [
        "data/normalized",
        "data/sessions", 
        "data/user_csvs",
        "tmp"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    
    # Auto-load CSV data from user_csvs directory
    user_csv_dir = Path("data/user_csvs")
    csv_files = list(user_csv_dir.glob("*.csv"))
    
    if csv_files:
        logger.info(f"Found {len(csv_files)} CSV files in user_csvs directory. Auto-loading...")
        try:
            from .services.csv_ingest import ingest_user_csvs
            
            # Run CSV ingestion automatically
            ingest_report = ingest_user_csvs(str(user_csv_dir), force_reload=False)
            logger.info(f"CSV ingestion completed: {ingest_report.get('summary', 'Success')}")
            
            # Load the processed data into data service
            load_report = data_service.load_normalized_data()
            logger.info(f"Data service load report: {load_report.get('summary', 'Success')}")
            
            # Force check if data is actually loaded
            if data_service.loaded:
                logger.info(f" Data service successfully loaded with {len(data_service.data)} categories")
                for category, df in data_service.data.items():
                    logger.info(f"  - {category}: {len(df)} rows")
            else:
                logger.error(" Data service failed to load - investigating...")
                # Try to load directly
                try:
                    normalized_dir = Path("data/normalized")
                    if normalized_dir.exists():
                        logger.info(f"Normalized directory exists with files: {list(normalized_dir.glob('*.csv'))}")
                        # Force load again
                        load_report = data_service.load_normalized_data()
                        logger.info(f"Force load result: loaded={data_service.loaded}")
                except Exception as e:
                    logger.error(f"Error in force load: {e}")
            
        except Exception as e:
            logger.error(f"Failed to auto-load CSV data: {str(e)}")
            # Try to load existing normalized data as fallback
            normalized_dir = Path("data/normalized")
            if any(normalized_dir.glob("*.csv")):
                try:
                    logger.info("Falling back to existing normalized data...")
                    load_report = data_service.load_normalized_data()
                    logger.info(f"Fallback data loaded: {load_report['summary']}")
                except Exception as e2:
                    logger.warning(f"Fallback also failed: {str(e2)}")
    else:
        # Try to load existing normalized data
        normalized_dir = Path("data/normalized")
        if any(normalized_dir.glob("*.csv")):
            try:
                logger.info("Loading existing normalized data...")
                load_report = data_service.load_normalized_data()
                logger.info(f"Data loaded: {load_report['summary']}")
            except Exception as e:
                logger.warning(f"Failed to load existing data: {str(e)}")
        else:
            logger.warning("No CSV files found in data/user_csvs/ directory. Please add your CSV files there.")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Travel AI application...")


# Create FastAPI app
app = FastAPI(
    title="Travel AI - RoamAI",
    description="AI-powered travel itinerary planning system using user CSV data",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(admin.router)
app.include_router(chat.router)


# Health check endpoint
@app.get("/")
async def root():
    """Root endpoint with system information."""
    return {
        "message": "Travel AI - RoamAI API",
        "version": "1.0.0",
        "status": "running",
        "data_loaded": data_service.loaded,
        "endpoints": {
            "admin": "/api/admin/",
            "chat": "/api/chat/",
            "docs": "/docs",
            "health": "/health"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        # Check data service
        data_status = "loaded" if data_service.loaded else "not_loaded"
        
        # Check required directories
        required_dirs = ["data/normalized", "data/sessions", "tmp"]
        dirs_status = {}
        
        for dir_path in required_dirs:
            dirs_status[dir_path] = Path(dir_path).exists()
        
        # Check environment variables
        env_vars = {
            "OPENAI_API_KEY": bool(os.getenv("OPENAI_API_KEY"))
        }
        
        health_status = {
            "status": "healthy",
            "timestamp": str(Path("tmp").stat().st_mtime) if Path("tmp").exists() else None,
            "data_service": data_status,
            "directories": dirs_status,
            "environment": env_vars,
            "data_summary": data_service.get_data_summary() if data_service.loaded else None
        }
        
        return health_status
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")


# Serve static files for frontend (if built)
static_dir = Path("frontend/build")
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
    logger.info("Serving frontend static files from /static")


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return {
        "error": "Not Found",
        "detail": f"The requested resource was not found: {request.url.path}",
        "available_endpoints": [
            "/",
            "/health", 
            "/api/admin/",
            "/api/chat/",
            "/docs"
        ]
    }


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    logger.error(f"Internal server error: {str(exc)}")
    return {
        "error": "Internal Server Error",
        "detail": "An unexpected error occurred. Please check the logs."
    }


if __name__ == "__main__":
    # Run the server
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    
    logger.info(f"Starting server on {host}:{port}")
    
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )
