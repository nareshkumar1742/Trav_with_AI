"""
Chat API endpoints for user conversation and itinerary planning.
"""

import json
import logging
import numpy as np
import pandas as pd
from datetime import datetime
from typing import Dict, Any, List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import logging

from ..models.schemas import (
    ChatStartResponse, ChatMessageRequest, ChatMessageResponse, 
    ItineraryResponse, ItineraryModifyRequest, ErrorResponse
)
from ..services.session_manager import session_manager
from ..services.ai_orchestrator import ai_orchestrator
from ..services.planner import travel_planner
from ..services.data_service import data_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["chat"])


def convert_numpy_types(obj):
    """Convert numpy/pandas types to Python native types for JSON serialization."""
    if isinstance(obj, dict):
        return {key: convert_numpy_types(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    elif isinstance(obj, (np.integer, pd.Int64Dtype)):
        return int(obj)
    elif isinstance(obj, (np.floating, pd.Float64Dtype)):
        return float(obj)
    elif isinstance(obj, (np.ndarray)):
        return obj.tolist()
    elif pd.isna(obj):
        return None
    else:
        return obj


@router.post("/start", response_model=ChatStartResponse)
async def start_chat():
    """Start a new chat session."""
    try:
        # Check if data is loaded
        if not data_service.loaded:
            raise HTTPException(
                status_code=503, 
                detail="System not ready. Please load CSV data first via admin endpoint."
            )
        
        session_id = session_manager.create_session()
        
        # Add welcome message to history
        welcome_message = (
            "Hello! I'm RoamAI, your travel planning assistant. "
            "I'll help you create a personalized itinerary for your trip. "
            "Tell me where you'd like to go, when, and with how many people!"
        )
        
        session_manager.add_message_to_history(
            session_id, "assistant", welcome_message
        )
        
        return ChatStartResponse(
            session_id=session_id,
            message=welcome_message
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting chat: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to start chat: {str(e)}")


@router.post("/message", response_model=ChatMessageResponse)
async def send_message(request: ChatMessageRequest):
    """Send a message and get response."""
    try:
        # Validate session exists
        session = session_manager.get_session(request.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Add user message to history
        session_manager.add_message_to_history(
            request.session_id, "user", request.message
        )
        
        # DIRECT FIX: Check if user is just answering with a number for people count
        session = session_manager.get_session(request.session_id)
        current_missing = session_manager.get_missing_fields(request.session_id)
        
        if 'pax_total' in current_missing and request.message.strip().isdigit():
            pax_count = int(request.message.strip())
            if 1 <= pax_count <= 50:  # Reasonable range for travel group
                logger.info(f"Direct fix: User provided number {pax_count}, saving as pax_total")
                session_manager.update_collected_fields(request.session_id, {'pax_total': pax_count})
        
        # Parse user message using AI
        logger.info(f"Parsing message: '{request.message}'")
        parsing_result = ai_orchestrator.parse_user_message(request.message)
        logger.info(f"Parsing result: {parsing_result}")
        
        if parsing_result['status'] in ['success', 'fallback']:
            parsed_fields = parsing_result['fields']
            logger.info(f"Raw parsed fields: {parsed_fields}")
            
            # Update collected fields with valid values
            updates = {}
            for k, v in parsed_fields.items():
                # Include valid non-null values
                if v is not None and v != [] and v != '' and v != 'null':
                    # For numbers, include if greater than 0
                    if isinstance(v, (int, float)) and v > 0:
                        updates[k] = v
                        logger.info(f"Adding numeric field {k}: {v}")
                    # For strings, include if not empty
                    elif isinstance(v, str) and v.strip():
                        updates[k] = v.strip()
                        logger.info(f"Adding string field {k}: {v.strip()}")
                    # For lists, include if not empty
                    elif isinstance(v, list) and len(v) > 0:
                        updates[k] = v
                        logger.info(f"Adding list field {k}: {v}")
                else:
                    logger.info(f"Skipping field {k}: {v} (invalid)")
            
            if updates:
                logger.info(f"Final updates to apply: {updates}")
                session_manager.update_collected_fields(request.session_id, updates)
                
                # Get session after update to verify
                updated_session = session_manager.get_session(request.session_id)
                logger.info(f"Session after update: {updated_session.collected}")
            else:
                logger.warning("No valid updates found in parsed fields")
        
        # Check if we have all required information
        missing_fields = session_manager.get_missing_fields(request.session_id)
        logger.info(f"Missing fields check result: {missing_fields}")
        
        # Get current session state for logging
        current_session = session_manager.get_session(request.session_id)
        logger.info(f"Current session collected: {current_session.collected if current_session else 'No session'}")
        
        if missing_fields:
            # Generate clarification question
            session = session_manager.get_session(request.session_id)
            clarification_result = ai_orchestrator.generate_clarification(
                missing_fields, session.collected
            )
            
            if clarification_result['status'] in ['success', 'fallback']:
                clarification = clarification_result['clarification']
                response_message = clarification.get('message', 'Could you provide more details?')
                quick_replies = clarification.get('quick_replies', [])
                
                # DIRECT FIX: If AI answered with a number and we're missing pax_total, save it
                if 'pax_total' in missing_fields and response_message.strip().isdigit():
                    pax_count = int(response_message.strip())
                    logger.info(f"Direct fix: Saving pax_total {pax_count} from AI response")
                    session_manager.update_collected_fields(request.session_id, {'pax_total': pax_count})
                    
                    # Recheck missing fields after the update
                    missing_fields = session_manager.get_missing_fields(request.session_id)
                    logger.info(f"Missing fields after direct fix: {missing_fields}")
                    
            else:
                response_message = f"I need more information. Please provide: {', '.join(missing_fields)}"
                quick_replies = []
            
            # Add assistant response to history
            session_manager.add_message_to_history(
                request.session_id, "assistant", response_message
            )
            
            return ChatMessageResponse(
                session_id=request.session_id,
                message=response_message,
                structured_fields=convert_numpy_types(parsed_fields) if parsing_result['status'] == 'success' else None,
                quick_replies=quick_replies,
                status="awaiting_clarification"
            )
        
        else:
            # We have all required info, generate itinerary
            logger.info(f"Generating itinerary for session {request.session_id}")
            
            session = session_manager.get_session(request.session_id)
            itinerary_raw = travel_planner.generate_itinerary(session.collected)
            
            # Convert numpy types in itinerary before processing
            itinerary = convert_numpy_types(itinerary_raw)
            
            if 'error' in itinerary:
                raise HTTPException(status_code=400, detail=itinerary['error'])
            
            # Store itinerary in session (convert numpy types)
            session_manager.store_itinerary(request.session_id, convert_numpy_types(itinerary))
            
            # Generate narration
            narration_result = ai_orchestrator.generate_itinerary_narration(itinerary)
            
            if narration_result['status'] in ['success', 'fallback']:
                narration = narration_result['narration']
                response_message = narration.get('message_markdown', 'Your itinerary is ready!')
            else:
                response_message = "Your itinerary has been generated! Check the itinerary endpoint for details."
            
            # Add assistant response to history
            session_manager.add_message_to_history(
                request.session_id, "assistant", response_message, 
                structured_data={'itinerary_generated': True}
            )
            
            return ChatMessageResponse(
                session_id=request.session_id,
                message=response_message,
                structured_fields=convert_numpy_types(session.collected),
                quick_replies=["Modify budget", "Change dates", "See alternatives"],
                status="itinerary_ready"
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing message: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to process message: {str(e)}")


@router.get("/history/{session_id}")
async def get_chat_history(session_id: str):
    """Get chat history for a session."""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return {
            "session_id": session_id,
            "history": session.history,
            "collected_fields": session.collected,
            "status": session.status
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting chat history: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get chat history: {str(e)}")


@router.post("/reset/{session_id}")
async def reset_chat(session_id: str):
    """Reset a chat session."""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Reset session data
        session_manager.update_session(session_id, {
            'collected': {},
            'decisions': {},
            'alternatives': {},
            'status': 'awaiting_clarification'
        })
        
        # Add reset message
        reset_message = "Chat reset! Let's start planning your trip from the beginning."
        session_manager.add_message_to_history(
            session_id, "assistant", reset_message
        )
        
        return {
            "message": "Chat session reset successfully",
            "session_id": session_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resetting chat: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to reset chat: {str(e)}")


@router.get("/session/{session_id}/status")
async def get_session_status(session_id: str):
    """Get current session status and collected information."""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        missing_fields = session_manager.get_missing_fields(session_id)
        is_ready = session_manager.is_ready_for_planning(session_id)
        
        return {
            "session_id": session_id,
            "status": session.status,
            "collected_fields": session.collected,
            "missing_fields": missing_fields,
            "ready_for_planning": is_ready,
            "created_at": session.created_at,
            "updated_at": session.updated_at
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session status: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get session status: {str(e)}")


@router.post("/debug/parse")
async def debug_parse_message(request: dict):
    """Debug endpoint to test message parsing."""
    try:
        message = request.get("message", "")
        if not message:
            raise HTTPException(status_code=400, detail="Message is required")
        
        # Parse using AI orchestrator
        parsing_result = ai_orchestrator.parse_user_message(message)
        
        return {
            "input_message": message,
            "parsing_result": parsing_result,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in debug parse: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to parse message: {str(e)}")


@router.post("/debug/force-update/{session_id}")
async def force_update_session(session_id: str, request: dict):
    """Force update session with specific values for testing."""
    try:
        updates = request.get("updates", {})
        
        # Force update the session
        success = session_manager.update_collected_fields(session_id, updates)
        
        if not success:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Get updated session
        session = session_manager.get_session(session_id)
        
        return {
            "message": "Session updated successfully",
            "session_id": session_id,
            "updates": updates,
            "final_collected": session.collected if session else None
        }
        
    except Exception as e:
        logger.error(f"Error in force update: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update session: {str(e)}")


# Itinerary-related endpoints
@router.get("/itinerary/{session_id}", response_model=ItineraryResponse)
async def get_itinerary(session_id: str):
    """Get the generated itinerary for a session."""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        if not session.decisions:
            raise HTTPException(status_code=404, detail="No itinerary found for this session")
        
        # Generate fresh narration
        narration_result = ai_orchestrator.generate_itinerary_narration(session.decisions)
        
        itinerary_response = session.decisions.copy()
        if narration_result['status'] in ['success', 'fallback']:
            itinerary_response['narration'] = narration_result['narration']
        
        return itinerary_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting itinerary: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get itinerary: {str(e)}")


@router.post("/itinerary/modify")
async def modify_itinerary(request: ItineraryModifyRequest):
    """Modify the itinerary with new constraints."""
    try:
        session = session_manager.get_session(request.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        if not session.decisions:
            raise HTTPException(status_code=404, detail="No itinerary to modify")
        
        # Update collected fields with modifications
        session_manager.update_collected_fields(request.session_id, request.modifications)
        
        # Regenerate itinerary with new constraints
        session = session_manager.get_session(request.session_id)
        new_itinerary = travel_planner.generate_itinerary(session.collected)
        
        if 'error' in new_itinerary:
            raise HTTPException(status_code=400, detail=new_itinerary['error'])
        
        # Store updated itinerary
        session_manager.store_itinerary(request.session_id, new_itinerary)
        
        # Add modification message to history
        modification_message = f"Updated itinerary with new preferences: {', '.join(request.modifications.keys())}"
        session_manager.add_message_to_history(
            request.session_id, "assistant", modification_message,
            structured_data={'modifications': request.modifications}
        )
        
        return new_itinerary
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error modifying itinerary: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to modify itinerary: {str(e)}")
