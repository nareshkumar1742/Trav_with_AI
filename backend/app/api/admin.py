"""
Admin API endpoints for CSV loading and system management.
"""

from fastapi import APIRouter, HTTPException
from pathlib import Path
import logging

from ..models.schemas import CSVLoadRequest, SuccessResponse, ErrorResponse, AdminStatusResponse, DataSummary
from ..services.csv_ingest import ingest_user_csvs
from ..services.data_service import data_service
from ..services.session_manager import session_manager

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.post("/load-csv", response_model=SuccessResponse)
async def load_csv_data(request: CSVLoadRequest):
    """Load and process CSV files from the specified folder."""
    try:
        logger.info(f"Loading CSV data from: {request.folder_path}")
        
        # Validate folder path
        folder_path = Path(request.folder_path)
        if not folder_path.exists():
            raise HTTPException(
                status_code=400, 
                detail=f"Folder path does not exist: {request.folder_path}"
            )
        
        if not folder_path.is_dir():
            raise HTTPException(
                status_code=400, 
                detail=f"Path is not a directory: {request.folder_path}"
            )
        
        # Run CSV ingestion
        ingest_report = ingest_user_csvs(str(folder_path), request.force_reload)
        
        if ingest_report.get('errors'):
            logger.warning(f"CSV ingestion completed with errors: {ingest_report['errors']}")
        
        # Load the processed data into data service
        load_report = data_service.load_normalized_data()
        
        return SuccessResponse(
            message="CSV data loaded successfully",
            data={
                "ingest_report": ingest_report,
                "load_report": load_report,
                "processed_files": ingest_report.get('processed_files', {}),
                "normalized_files_location": "data/normalized/",
                "reports_location": "tmp/"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error loading CSV data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to load CSV data: {str(e)}")


@router.get("/status", response_model=AdminStatusResponse)
async def get_system_status():
    """Get current system status and data summary."""
    try:
        # Get data service summary
        data_summary = data_service.get_data_summary()
        
        # Get recent sessions count
        recent_sessions = session_manager.get_recent_sessions(limit=50)
        
        # Check if CSV data is loaded
        csv_loaded = data_service.loaded
        logger.info(f"Data service loaded status: {csv_loaded}")
        logger.info(f"Data service categories: {list(data_summary.get('categories', {}).keys())}")
        logger.info(f"Data summary: {data_summary}")
        
        # Determine system status
        if csv_loaded and data_summary['categories']:
            system_status = "ready"
        elif csv_loaded:
            system_status = "data_loaded_no_categories"
        else:
            system_status = "no_data"
        
        logger.info(f"Returning system status: {system_status}")
        
        return AdminStatusResponse(
            csv_data_loaded=csv_loaded,
            last_csv_load=data_summary['load_timestamp'],
            data_summary=DataSummary(**data_summary),
            recent_sessions=len(recent_sessions),
            system_status=system_status
        )
        
    except Exception as e:
        logger.error(f"Error getting system status: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get system status: {str(e)}")


@router.get("/reports/ingest")
async def get_ingest_report():
    """Get the latest CSV ingestion report."""
    try:
        report_file = Path("tmp/csv_ingest_report.json")
        if not report_file.exists():
            raise HTTPException(status_code=404, detail="Ingestion report not found")
        
        import json
        with open(report_file, 'r') as f:
            report = json.load(f)
        
        return report
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reading ingestion report: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to read ingestion report: {str(e)}")


@router.get("/reports/schema")
async def get_schema_report():
    """Get the latest CSV schema report."""
    try:
        report_file = Path("tmp/csv_schema_report.json")
        if not report_file.exists():
            raise HTTPException(status_code=404, detail="Schema report not found")
        
        import json
        with open(report_file, 'r') as f:
            report = json.load(f)
        
        return report
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reading schema report: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to read schema report: {str(e)}")


@router.get("/reports/ingest-text")
async def get_ingest_text_report():
    """Get the human-readable CSV ingestion report."""
    try:
        report_file = Path("tmp/csv_ingest_report.txt")
        if not report_file.exists():
            raise HTTPException(status_code=404, detail="Text report not found")
        
        with open(report_file, 'r') as f:
            report_text = f.read()
        
        return {"report": report_text}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reading text report: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to read text report: {str(e)}")


@router.post("/cleanup-sessions")
async def cleanup_old_sessions(days_old: int = 7):
    """Clean up old session files."""
    try:
        cleaned_count = session_manager.cleanup_old_sessions(days_old)
        
        return SuccessResponse(
            message=f"Cleaned up {cleaned_count} old sessions",
            data={"cleaned_sessions": cleaned_count, "days_old": days_old}
        )
        
    except Exception as e:
        logger.error(f"Error cleaning up sessions: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to cleanup sessions: {str(e)}")


@router.get("/sessions/recent")
async def get_recent_sessions(limit: int = 10):
    """Get recent sessions for debugging."""
    try:
        recent_sessions = session_manager.get_recent_sessions(limit)
        
        return {
            "sessions": recent_sessions,
            "total_count": len(recent_sessions)
        }
        
    except Exception as e:
        logger.error(f"Error getting recent sessions: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get recent sessions: {str(e)}")


@router.post("/reload-data")
async def reload_normalized_data():
    """Reload normalized data from files."""
    try:
        load_report = data_service.load_normalized_data()
        
        return SuccessResponse(
            message="Data reloaded successfully",
            data=load_report
        )
        
    except Exception as e:
        logger.error(f"Error reloading data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to reload data: {str(e)}")
