"""
Pydantic schemas for API request/response validation.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict
from datetime import datetime


class CSVLoadRequest(BaseModel):
    folder_path: str = Field(..., description="Path to folder containing CSV files")
    force_reload: bool = Field(default=False, description="Force reload even if data exists")


class ChatStartResponse(BaseModel):
    session_id: str = Field(..., description="Unique session identifier")
    message: str = Field(..., description="Welcome message")


class ChatMessageRequest(BaseModel):
    session_id: str = Field(..., description="Session identifier")
    message: str = Field(..., description="User message")


class ChatMessageResponse(BaseModel):
    session_id: str
    message: str
    structured_fields: Optional[Dict[str, Any]] = None
    quick_replies: Optional[List[str]] = None
    status: str = Field(..., description="awaiting_clarification | itinerary_ready | awaiting_user_action")
    timestamp: datetime = Field(default_factory=datetime.now)


class ItineraryModifyRequest(BaseModel):
    session_id: str = Field(..., description="Session identifier")
    modifications: Dict[str, Any] = Field(..., description="Fields to modify")


class VehicleInfo(BaseModel):
    vehicle_id: str
    vehicle_type: str
    seats: int
    budget_per_day: Optional[float] = None
    budget_per_km: Optional[float] = None
    place: str
    rating: Optional[float] = None
    total_cost: Optional[float] = None
    is_available: bool
    final_score: Optional[float] = None


class HotelInfo(BaseModel):
    hotel_id: str
    hotel_name: str
    place: str
    hotel_type: str
    amenities: List[str]
    rating: Optional[float] = None
    rooms_needed: Optional[int] = None
    nights: Optional[int] = None
    price_per_night: Optional[float] = None
    total_cost: Optional[float] = None
    is_available: bool
    final_score: Optional[float] = None


class TourismSpotInfo(BaseModel):
    spot_id: str
    name: str
    place: str
    entry_fee: float
    activities: List[str]
    rating: Optional[float] = None
    final_score: Optional[float] = None


class DayPlan(BaseModel):
    date: str
    day_number: int
    is_arrival: bool
    is_departure: bool
    accommodation: str
    spots: List[TourismSpotInfo]
    morning: List[TourismSpotInfo]
    afternoon: List[TourismSpotInfo]
    evening: List[TourismSpotInfo]


class CostBreakdown(BaseModel):
    vehicle: float
    hotel: float
    attractions: float
    cost_per_person: float


class ItineraryMetadata(BaseModel):
    destination: str
    dates: str
    pax_total: int
    nights: int
    generated_at: datetime


class ChosenItems(BaseModel):
    vehicle: Optional[VehicleInfo] = None
    hotel: Optional[HotelInfo] = None
    spots_schedule: List[Dict[str, Any]] = []


class Alternatives(BaseModel):
    vehicles: List[VehicleInfo]
    hotels: List[HotelInfo]
    spots: List[TourismSpotInfo]


class ItineraryResponse(BaseModel):
    chosen: ChosenItems
    alternatives: Alternatives
    estimated_total_cost: float
    cost_breakdown: CostBreakdown
    day_plan: List[DayPlan]
    metadata: ItineraryMetadata
    narration: Optional[Dict[str, Any]] = None


class SessionData(BaseModel):
    session_id: str
    collected: Dict[str, Any] = {}
    decisions: Dict[str, Any] = {}
    alternatives: Dict[str, Any] = {}
    history: List[Dict[str, Any]] = []
    status: str = "awaiting_clarification"
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class ParsedFields(BaseModel):
    destination: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    nights: Optional[int] = None
    pax_total: Optional[int] = None
    budget_per_person: Optional[int] = None
    preferences: List[str] = []
    must_haves: List[str] = []
    travel_mode_preference: Optional[str] = None


class ErrorResponse(BaseModel):
    error: str
    details: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)


class SuccessResponse(BaseModel):
    message: str
    data: Optional[Any] = None
    timestamp: datetime = Field(default_factory=datetime.now)


class DataSummary(BaseModel):
    loaded: bool
    load_timestamp: Optional[str] = None
    categories: Dict[str, Any] = {}


class CSVIngestReport(BaseModel):
    timestamp: str
    folder_path: str
    processed_files: Dict[str, Any]
    errors: List[str]
    warnings: List[str]


class AdminStatusResponse(BaseModel):
    csv_data_loaded: bool
    last_csv_load: Optional[str] = None
    data_summary: DataSummary
    recent_sessions: int
    system_status: str
