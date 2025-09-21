"""
Data Service for loading and querying normalized CSV data.
Provides in-memory data access with efficient querying capabilities.
"""

import json
import pandas as pd
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, date
import logging

logger = logging.getLogger(__name__)


class DataService:
    def __init__(self):
        self.normalized_dir = Path("data/normalized")
        self.data = {}
        self.loaded = False
        self.load_timestamp = None
        
    def load_normalized_data(self) -> Dict[str, Any]:
        """Load normalized CSV files into memory."""
        logger.info("Loading normalized CSV data...")
        
        load_report = {
            'timestamp': datetime.now().isoformat(),
            'loaded_files': {},
            'errors': [],
            'summary': {}
        }
        
        # Expected normalized files
        expected_files = {
            'vehicles': 'vehicles.csv',
            'hotels': 'hotels.csv',
            'hotels_availability': 'hotels_availability.csv',
            'tourism_spots': 'tourism_spots.csv'
        }
        
        for category, filename in expected_files.items():
            filepath = self.normalized_dir / filename
            
            if filepath.exists():
                try:
                    df = pd.read_csv(filepath)
                    
                    # Parse JSON fields back to objects
                    if category == 'vehicles' and 'booked_ranges' in df.columns:
                        df['booked_ranges'] = df['booked_ranges'].apply(
                            lambda x: json.loads(x) if pd.notna(x) else []
                        )
                    
                    if category == 'hotels_availability' and 'availability_range' in df.columns:
                        df['availability_range'] = df['availability_range'].apply(
                            lambda x: json.loads(x) if pd.notna(x) else []
                        )
                    
                    if category == 'hotels' and 'amenities' in df.columns:
                        df['amenities'] = df['amenities'].apply(
                            lambda x: eval(x) if pd.notna(x) and x.startswith('[') else [str(x)] if pd.notna(x) else []
                        )
                    
                    if category == 'tourism_spots' and 'activities' in df.columns:
                        df['activities'] = df['activities'].apply(
                            lambda x: eval(x) if pd.notna(x) and x.startswith('[') else [str(x)] if pd.notna(x) else []
                        )
                    
                    self.data[category] = df
                    load_report['loaded_files'][category] = {
                        'file': str(filepath),
                        'rows': len(df),
                        'columns': list(df.columns)
                    }
                    
                    logger.info(f"Loaded {category}: {len(df)} rows")
                    
                except Exception as e:
                    error_msg = f"Error loading {category} from {filepath}: {str(e)}"
                    logger.error(error_msg)
                    load_report['errors'].append(error_msg)
            else:
                error_msg = f"Normalized file not found: {filepath}"
                logger.warning(error_msg)
                load_report['errors'].append(error_msg)
        
        # Create indexes for efficient querying
        self._create_indexes()
        
        self.loaded = True
        self.load_timestamp = datetime.now()
        
        load_report['summary'] = {
            'total_categories_loaded': len(self.data),
            'total_vehicles': len(self.data.get('vehicles', [])),
            'total_hotels': len(self.data.get('hotels', [])),
            'total_availability_records': len(self.data.get('hotels_availability', [])),
            'total_tourism_spots': len(self.data.get('tourism_spots', []))
        }
        
        return load_report
    
    def _create_indexes(self):
        """Create indexes for efficient querying."""
        # Create place-based indexes
        self.place_indexes = {}
        
        for category, df in self.data.items():
            if 'place' in df.columns:
                place_index = {}
                for idx, row in df.iterrows():
                    place = str(row['place']).lower().strip() if pd.notna(row['place']) else 'unknown'
                    if place not in place_index:
                        place_index[place] = []
                    place_index[place].append(idx)
                self.place_indexes[category] = place_index
        
        # Create hotel availability index by hotel_id
        if 'hotels_availability' in self.data:
            self.hotel_availability_index = {}
            df = self.data['hotels_availability']
            for idx, row in df.iterrows():
                hotel_id = row.get('hotel_id', '')
                if hotel_id not in self.hotel_availability_index:
                    self.hotel_availability_index[hotel_id] = []
                self.hotel_availability_index[hotel_id].append(idx)
    
    def get_vehicles_by_place(self, place: str, seats_required: int = None) -> List[Dict[str, Any]]:
        """Get vehicles available in a specific place."""
        if 'vehicles' not in self.data:
            return []
        
        place_key = place.lower().strip()
        if 'vehicles' not in self.place_indexes or place_key not in self.place_indexes['vehicles']:
            return []
        
        df = self.data['vehicles']
        vehicle_indices = self.place_indexes['vehicles'][place_key]
        
        results = []
        for idx in vehicle_indices:
            row = df.iloc[idx]
            
            # Filter by seat requirement if specified
            if seats_required and pd.notna(row.get('seats')):
                if row['seats'] < seats_required:
                    continue
            
            vehicle = {
                'vehicle_id': row.get('vehicle_id', ''),
                'vehicle_type': row.get('vehicle_type', ''),
                'seats': row.get('seats', 0),
                'budget_per_day': row.get('budget_per_day', 0),
                'budget_per_km': row.get('budget_per_km', 0),
                'booked_ranges': row.get('booked_ranges', []),
                'place': row.get('place', ''),
                'rating': row.get('rating', 0),
                'notes': row.get('notes', '')
            }
            results.append(vehicle)
        
        return results
    
    def get_hotels_by_place(self, place: str) -> List[Dict[str, Any]]:
        """Get hotels in a specific place."""
        if 'hotels' not in self.data:
            return []
        
        place_key = place.lower().strip()
        if 'hotels' not in self.place_indexes or place_key not in self.place_indexes['hotels']:
            return []
        
        df = self.data['hotels']
        hotel_indices = self.place_indexes['hotels'][place_key]
        
        results = []
        for idx in hotel_indices:
            row = df.iloc[idx]
            
            hotel = {
                'hotel_id': row.get('hotel_id', ''),
                'hotel_name': row.get('hotel_name', ''),
                'place': row.get('place', ''),
                'address': row.get('address', ''),
                'pincode': row.get('pincode', ''),
                'hotel_type': row.get('hotel_type', ''),
                'amenities': row.get('amenities', []),
                'rating': row.get('rating', 0),
                'base_price_per_night': row.get('base_price_per_night', 0)
            }
            results.append(hotel)
        
        return results
    
    def get_hotel_availability(self, hotel_id: str, start_date: str, end_date: str, rooms_needed: int = 1) -> List[Dict[str, Any]]:
        """Get availability for a specific hotel within date range."""
        if 'hotels_availability' not in self.data:
            return []
        
        if not hasattr(self, 'hotel_availability_index') or hotel_id not in self.hotel_availability_index:
            return []
        
        df = self.data['hotels_availability']
        availability_indices = self.hotel_availability_index[hotel_id]
        
        start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        results = []
        for idx in availability_indices:
            row = df.iloc[idx]
            
            # Parse availability ranges
            availability_ranges = row.get('availability_range', [])
            if not availability_ranges:
                continue
            
            for date_range in availability_ranges:
                if not isinstance(date_range, dict):
                    continue
                
                try:
                    avail_start = datetime.strptime(date_range['start'], '%Y-%m-%d').date()
                    avail_end = datetime.strptime(date_range['end'], '%Y-%m-%d').date()
                    
                    # Check if requested dates overlap with available dates
                    if start_dt <= avail_end and end_dt >= avail_start:
                        available_rooms = row.get('available_rooms', 0)
                        if available_rooms >= rooms_needed:
                            availability = {
                                'hotel_id': hotel_id,
                                'available_rooms': available_rooms,
                                'head_count_per_room': row.get('head_count_per_room', 1),
                                'availability_start': date_range['start'],
                                'availability_end': date_range['end'],
                                'price_override_per_night': row.get('price_override_per_night', 0)
                            }
                            results.append(availability)
                except (ValueError, KeyError) as e:
                    logger.warning(f"Error parsing availability date range: {e}")
                    continue
        
        return results
    
    def get_tourism_spots_by_place(self, place: str) -> List[Dict[str, Any]]:
        """Get tourism spots in a specific place."""
        if 'tourism_spots' not in self.data:
            return []
        
        place_key = place.lower().strip()
        if 'tourism_spots' not in self.place_indexes or place_key not in self.place_indexes['tourism_spots']:
            return []
        
        df = self.data['tourism_spots']
        spot_indices = self.place_indexes['tourism_spots'][place_key]
        
        results = []
        for idx in spot_indices:
            row = df.iloc[idx]
            
            spot = {
                'spot_id': row.get('spot_id', row.get('name', '')),
                'name': row.get('name', ''),
                'place': row.get('place', ''),
                'entry_fee': row.get('entry_fee', 0),
                'activities': row.get('activities', []),
                'rating': row.get('rating', 0),
                'open_hours': row.get('open_hours', '')
            }
            results.append(spot)
        
        return results
    
    def check_vehicle_availability(self, vehicle_id: str, start_date: str, end_date: str) -> bool:
        """Check if a vehicle is available for the given date range."""
        if 'vehicles' not in self.data:
            return False
        
        df = self.data['vehicles']
        vehicle_rows = df[df['vehicle_id'] == vehicle_id]
        
        if vehicle_rows.empty:
            return False
        
        vehicle = vehicle_rows.iloc[0]
        booked_ranges = vehicle.get('booked_ranges', [])
        
        if not booked_ranges:
            return True  # No bookings, so available
        
        start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        for booked_range in booked_ranges:
            if not isinstance(booked_range, dict):
                continue
            
            try:
                booked_start = datetime.strptime(booked_range['start'], '%Y-%m-%d').date()
                booked_end = datetime.strptime(booked_range['end'], '%Y-%m-%d').date()
                
                # Check for overlap
                if start_dt <= booked_end and end_dt >= booked_start:
                    return False  # Conflict found
            except (ValueError, KeyError):
                continue
        
        return True  # No conflicts found
    
    def get_data_summary(self) -> Dict[str, Any]:
        """Get summary of loaded data."""
        summary = {
            'loaded': self.loaded,
            'load_timestamp': self.load_timestamp.isoformat() if self.load_timestamp else None,
            'categories': {}
        }
        
        for category, df in self.data.items():
            summary['categories'][category] = {
                'rows': len(df),
                'columns': list(df.columns),
                'sample_data': df.head(2).to_dict('records') if len(df) > 0 else []
            }
        
        return summary
    
    def search_by_preferences(self, category: str, place: str, preferences: List[str]) -> List[Dict[str, Any]]:
        """Search for items matching user preferences."""
        if category == 'tourism_spots':
            spots = self.get_tourism_spots_by_place(place)
            
            # Filter by activity preferences
            if preferences:
                filtered_spots = []
                for spot in spots:
                    activities = spot.get('activities', [])
                    if any(pref.lower() in [act.lower() for act in activities] for pref in preferences):
                        filtered_spots.append(spot)
                return filtered_spots
            
            return spots
        
        elif category == 'hotels':
            hotels = self.get_hotels_by_place(place)
            
            # Filter by amenity preferences
            if preferences:
                filtered_hotels = []
                for hotel in hotels:
                    amenities = hotel.get('amenities', [])
                    if any(pref.lower() in [amenity.lower() for amenity in amenities] for pref in preferences):
                        filtered_hotels.append(hotel)
                return filtered_hotels
            
            return hotels
        
        return []


# Global data service instance
data_service = DataService()
