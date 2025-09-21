"""
Date utility functions for the Travel AI application.
"""

from datetime import datetime, date, timedelta
from typing import List, Dict, Optional, Tuple
import re
from dateutil import parser as date_parser


def parse_date_string(date_str: str) -> Optional[date]:
    """Parse various date string formats to date object."""
    if not date_str or date_str.lower() in ['', 'null', 'none', 'available']:
        return None
    
    try:
        parsed_date = date_parser.parse(date_str)
        return parsed_date.date()
    except (ValueError, TypeError):
        return None


def parse_date_range_string(range_str: str) -> List[Dict[str, str]]:
    """Parse date range strings into list of date range dictionaries."""
    if not range_str or range_str.lower() in ['available', 'null', 'none', '']:
        return []
    
    ranges = []
    
    # Common separators for date ranges
    separators = [' to ', ' - ', ':', ' till ', ' until ']
    
    for separator in separators:
        if separator in range_str:
            parts = range_str.split(separator)
            if len(parts) == 2:
                start_date = parse_date_string(parts[0].strip())
                end_date = parse_date_string(parts[1].strip())
                
                if start_date and end_date:
                    ranges.append({
                        'start': start_date.strftime('%Y-%m-%d'),
                        'end': end_date.strftime('%Y-%m-%d')
                    })
                    break
    
    return ranges


def date_ranges_overlap(range1: Dict[str, str], range2: Dict[str, str]) -> bool:
    """Check if two date ranges overlap."""
    try:
        start1 = datetime.strptime(range1['start'], '%Y-%m-%d').date()
        end1 = datetime.strptime(range1['end'], '%Y-%m-%d').date()
        start2 = datetime.strptime(range2['start'], '%Y-%m-%d').date()
        end2 = datetime.strptime(range2['end'], '%Y-%m-%d').date()
        
        return start1 <= end2 and start2 <= end1
    except (ValueError, KeyError):
        return False


def is_date_in_range(check_date: str, date_range: Dict[str, str]) -> bool:
    """Check if a date falls within a date range."""
    try:
        check_dt = datetime.strptime(check_date, '%Y-%m-%d').date()
        start_dt = datetime.strptime(date_range['start'], '%Y-%m-%d').date()
        end_dt = datetime.strptime(date_range['end'], '%Y-%m-%d').date()
        
        return start_dt <= check_dt <= end_dt
    except (ValueError, KeyError):
        return False


def get_date_range_overlap(range1: Dict[str, str], range2: Dict[str, str]) -> Optional[Dict[str, str]]:
    """Get the overlapping period between two date ranges."""
    if not date_ranges_overlap(range1, range2):
        return None
    
    try:
        start1 = datetime.strptime(range1['start'], '%Y-%m-%d').date()
        end1 = datetime.strptime(range1['end'], '%Y-%m-%d').date()
        start2 = datetime.strptime(range2['start'], '%Y-%m-%d').date()
        end2 = datetime.strptime(range2['end'], '%Y-%m-%d').date()
        
        overlap_start = max(start1, start2)
        overlap_end = min(end1, end2)
        
        return {
            'start': overlap_start.strftime('%Y-%m-%d'),
            'end': overlap_end.strftime('%Y-%m-%d')
        }
    except (ValueError, KeyError):
        return None


def calculate_nights(start_date: str, end_date: str) -> int:
    """Calculate number of nights between start and end dates."""
    try:
        start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        return (end_dt - start_dt).days
    except ValueError:
        return 0


def generate_date_range(start_date: str, end_date: str) -> List[str]:
    """Generate list of dates between start and end date (inclusive)."""
    try:
        start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        dates = []
        current_date = start_dt
        
        while current_date <= end_dt:
            dates.append(current_date.strftime('%Y-%m-%d'))
            current_date += timedelta(days=1)
        
        return dates
    except ValueError:
        return []


def format_date_for_display(date_str: str, format_type: str = 'long') -> str:
    """Format date string for display purposes."""
    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d')
        
        if format_type == 'short':
            return dt.strftime('%d/%m/%Y')
        elif format_type == 'medium':
            return dt.strftime('%d %b %Y')
        else:  # long
            return dt.strftime('%d %B %Y')
    except ValueError:
        return date_str


def is_valid_date_range(start_date: str, end_date: str) -> Tuple[bool, str]:
    """Validate if date range is valid."""
    try:
        start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        if start_dt > end_dt:
            return False, "End date cannot be before start date"
        
        if start_dt < date.today():
            return False, "Start date cannot be in the past"
        
        # Check if the range is too long (more than 1 year)
        if (end_dt - start_dt).days > 365:
            return False, "Date range cannot exceed 365 days"
        
        return True, "Valid date range"
        
    except ValueError:
        return False, "Invalid date format. Use YYYY-MM-DD"


def get_weekday_name(date_str: str) -> str:
    """Get weekday name for a date."""
    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d')
        return dt.strftime('%A')
    except ValueError:
        return 'Unknown'


def add_days_to_date(date_str: str, days: int) -> str:
    """Add specified number of days to a date."""
    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d').date()
        new_date = dt + timedelta(days=days)
        return new_date.strftime('%Y-%m-%d')
    except ValueError:
        return date_str


def get_season(date_str: str) -> str:
    """Get season for a given date (for India)."""
    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d').date()
        month = dt.month
        
        if month in [12, 1, 2]:
            return 'Winter'
        elif month in [3, 4, 5]:
            return 'Summer'
        elif month in [6, 7, 8, 9]:
            return 'Monsoon'
        else:  # October, November
            return 'Post-Monsoon'
    except ValueError:
        return 'Unknown'


def is_weekend(date_str: str) -> bool:
    """Check if a date falls on weekend."""
    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d').date()
        return dt.weekday() >= 5  # Saturday = 5, Sunday = 6
    except ValueError:
        return False


def get_relative_date_description(date_str: str) -> str:
    """Get relative description for a date (e.g., 'Today', 'Tomorrow', '3 days from now')."""
    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d').date()
        today = date.today()
        
        diff = (dt - today).days
        
        if diff == 0:
            return 'Today'
        elif diff == 1:
            return 'Tomorrow'
        elif diff == -1:
            return 'Yesterday'
        elif diff > 1:
            return f'{diff} days from now'
        else:
            return f'{abs(diff)} days ago'
    except ValueError:
        return date_str
