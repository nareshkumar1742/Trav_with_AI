"""
Session Management for storing and retrieving user conversation state.
"""

import json
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

from ..models.schemas import SessionData

logger = logging.getLogger(__name__)


class SessionManager:
    def __init__(self):
        self.sessions_dir = Path("data/sessions")
        self.sessions_dir.mkdir(exist_ok=True)
        self.sessions_cache = {}  # In-memory cache for active sessions
    
    def create_session(self) -> str:
        """Create a new session and return session ID."""
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        
        session_data = SessionData(
            session_id=session_id,
            status="awaiting_clarification"
        )
        
        # Save to file
        self._save_session(session_data)
        
        # Cache in memory
        self.sessions_cache[session_id] = session_data
        
        logger.info(f"Created new session: {session_id}")
        return session_id
    
    def get_session(self, session_id: str) -> Optional[SessionData]:
        """Retrieve session data by ID."""
        # Check cache first
        if session_id in self.sessions_cache:
            return self.sessions_cache[session_id]
        
        # Load from file
        session_file = self.sessions_dir / f"{session_id}.json"
        if session_file.exists():
            try:
                with open(session_file, 'r') as f:
                    session_dict = json.load(f)
                
                session_data = SessionData(**session_dict)
                
                # Cache for future access
                self.sessions_cache[session_id] = session_data
                
                return session_data
            except Exception as e:
                logger.error(f"Error loading session {session_id}: {str(e)}")
                return None
        
        return None
    
    def update_session(self, session_id: str, updates: Dict[str, Any]) -> bool:
        """Update session data with new information."""
        session = self.get_session(session_id)
        if not session:
            return False
        
        # Update fields
        for key, value in updates.items():
            if hasattr(session, key):
                setattr(session, key, value)
        
        # Update timestamp
        session.updated_at = datetime.now()
        
        # Save updated session
        self._save_session(session)
        
        # Update cache
        self.sessions_cache[session_id] = session
        
        logger.info(f"Updated session {session_id}")
        return True
    
    def add_message_to_history(self, session_id: str, role: str, message: str, 
                              structured_data: Optional[Dict[str, Any]] = None) -> bool:
        """Add a message to session history."""
        session = self.get_session(session_id)
        if not session:
            return False
        
        history_entry = {
            'role': role,
            'message': message,
            'timestamp': datetime.now().isoformat(),
            'structured_data': structured_data
        }
        
        session.history.append(history_entry)
        session.updated_at = datetime.now()
        
        self._save_session(session)
        self.sessions_cache[session_id] = session
        
        return True
    
    def update_collected_fields(self, session_id: str, fields: Dict[str, Any]) -> bool:
        """Update collected user information, only overwriting if new value is valid."""
        session = self.get_session(session_id)
        if not session:
            logger.error(f"Session not found: {session_id}")
            return False
        
        logger.info(f"Updating session {session_id} with fields: {fields}")
        logger.info(f"Current collected data: {session.collected}")
        
        # Smart merge: only update fields that have valid new values
        updated_fields = []
        for key, new_value in fields.items():
            # Check if new value is valid
            is_valid_new_value = False
            
            if new_value is not None and new_value not in ['null', 'None', '']:
                if isinstance(new_value, str) and new_value.strip():
                    is_valid_new_value = True
                elif isinstance(new_value, (int, float)) and new_value > 0:
                    is_valid_new_value = True
                elif isinstance(new_value, list) and len(new_value) > 0:
                    is_valid_new_value = True
            
            # Check existing value
            existing_value = session.collected.get(key)
            is_existing_valid = False
            
            if existing_value is not None and existing_value not in ['null', 'None', '']:
                if isinstance(existing_value, str) and existing_value.strip():
                    is_existing_valid = True
                elif isinstance(existing_value, (int, float)) and existing_value > 0:
                    is_existing_valid = True
                elif isinstance(existing_value, list) and len(existing_value) > 0:
                    is_existing_valid = True
            
            # Update if new value is valid (always overwrite for now to fix the issue)
            if is_valid_new_value:
                session.collected[key] = new_value
                updated_fields.append(key)
                logger.info(f"Updated field {key}: {existing_value} -> {new_value}")
            else:
                logger.info(f"Skipping invalid update for {key}: {new_value}")
        
        session.updated_at = datetime.now()
        
        self._save_session(session)
        self.sessions_cache[session_id] = session
        
        logger.info(f"Final collected data after update: {session.collected}")
        
        if updated_fields:
            logger.info(f"Successfully updated fields for session {session_id}: {updated_fields}")
        else:
            logger.info(f"No fields updated for session {session_id}")
            
        return True
    
    def set_session_status(self, session_id: str, status: str) -> bool:
        """Update session status."""
        return self.update_session(session_id, {'status': status})
    
    def get_missing_fields(self, session_id: str) -> List[str]:
        """Get list of required fields that are still missing."""
        session = self.get_session(session_id)
        if not session:
            return []
        
        required_fields = ['destination', 'start_date', 'end_date', 'pax_total', 'budget_per_person']
        missing_fields = []
        
        logger.info(f"Checking missing fields for session {session_id}")
        logger.info(f"Current collected: {session.collected}")
        
        for field in required_fields:
            value = session.collected.get(field)
            
            # Check if value is truly missing (None, empty string, zero for numbers)
            is_missing = False
            
            if value is None:
                is_missing = True
            elif isinstance(value, str) and not value.strip():
                is_missing = True
            elif isinstance(value, (int, float)) and value <= 0:
                is_missing = True
            elif value in ['null', 'None', '']:
                is_missing = True
            
            if is_missing:
                missing_fields.append(field)
                logger.info(f"Field {field} is missing (value: {value})")
            else:
                logger.info(f"Field {field} is present (value: {value})")
        
        logger.info(f"Missing fields: {missing_fields}")
        return missing_fields
    
    def is_ready_for_planning(self, session_id: str) -> bool:
        """Check if session has all required information for planning."""
        missing_fields = self.get_missing_fields(session_id)
        return len(missing_fields) == 0
    
    def store_itinerary(self, session_id: str, itinerary: Dict[str, Any]) -> bool:
        """Store generated itinerary in session."""
        return self.update_session(session_id, {
            'decisions': itinerary,
            'status': 'itinerary_ready'
        })
    
    def get_recent_sessions(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recently created sessions."""
        session_files = list(self.sessions_dir.glob("sess_*.json"))
        
        # Sort by modification time (most recent first)
        session_files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
        
        recent_sessions = []
        for session_file in session_files[:limit]:
            try:
                with open(session_file, 'r') as f:
                    session_dict = json.load(f)
                
                recent_sessions.append({
                    'session_id': session_dict.get('session_id'),
                    'status': session_dict.get('status'),
                    'destination': session_dict.get('collected', {}).get('destination'),
                    'created_at': session_dict.get('created_at'),
                    'updated_at': session_dict.get('updated_at')
                })
            except Exception as e:
                logger.error(f"Error reading session file {session_file}: {str(e)}")
                continue
        
        return recent_sessions
    
    def _save_session(self, session_data: SessionData):
        """Save session data to file."""
        session_file = self.sessions_dir / f"{session_data.session_id}.json"
        
        try:
            # Convert to dict for JSON serialization
            session_dict = session_data.model_dump()
            
            # Ensure datetime fields are serialized as ISO strings
            if isinstance(session_dict.get('created_at'), datetime):
                session_dict['created_at'] = session_dict['created_at'].isoformat()
            if isinstance(session_dict.get('updated_at'), datetime):
                session_dict['updated_at'] = session_dict['updated_at'].isoformat()
            
            with open(session_file, 'w') as f:
                json.dump(session_dict, f, indent=2, default=str)
            
        except Exception as e:
            logger.error(f"Error saving session {session_data.session_id}: {str(e)}")
            raise
    
    def cleanup_old_sessions(self, days_old: int = 7) -> int:
        """Clean up sessions older than specified days."""
        cutoff_time = datetime.now().timestamp() - (days_old * 24 * 60 * 60)
        cleaned_count = 0
        
        for session_file in self.sessions_dir.glob("sess_*.json"):
            if session_file.stat().st_mtime < cutoff_time:
                try:
                    session_file.unlink()
                    cleaned_count += 1
                    
                    # Remove from cache if present
                    session_id = session_file.stem
                    if session_id in self.sessions_cache:
                        del self.sessions_cache[session_id]
                    
                except Exception as e:
                    logger.error(f"Error deleting old session {session_file}: {str(e)}")
        
        logger.info(f"Cleaned up {cleaned_count} old sessions")
        return cleaned_count


# Global session manager instance
session_manager = SessionManager()
