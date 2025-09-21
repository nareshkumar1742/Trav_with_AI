"""
CSV Ingestion and Validation System
Handles discovery, mapping, normalization, and validation of user CSV files.
"""

import os
import json
import pandas as pd
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dateutil import parser as date_parser
import re
from datetime import datetime


class CSVIngest:
    def __init__(self):
        self.normalized_dir = Path("data/normalized")
        self.tmp_dir = Path("tmp")
        self.normalized_dir.mkdir(exist_ok=True)
        self.tmp_dir.mkdir(exist_ok=True)
        
        # Filename mapping patterns
        self.filename_patterns = {
            'vehicles': ['vehicle', 'vehicles', 'car', 'transport'],
            'hotels': ['hotel', 'hotels_booking'],
            'hotels_availability': ['availability', 'hotel_availability', 'hotels_availability'],
            'tourism_spots': ['tourism', 'spot', 'places', 'tourist', 'attractions']
        }
        
        # Column mapping rules
        self.column_mappings = {
            'vehicles': {
                'vehicle_id': ['vehicle_number', 'vehicle_no', 'reg_no', 'reg_number', 'registration', 'id'],
                'vehicle_type': ['vehicle_type', 'type'],
                'seats': ['seats', 'number_of_seats', 'seat_count'],
                'budget_per_day': ['budget_per_day', 'price_per_day', 'rent_per_day'],
                'budget_per_km': ['budget_per_km', 'fare_per_km'],
                'booked_ranges': ['booked_dates', 'unavailable_dates', 'occupied_dates'],
                'place': ['place', 'city', 'location', 'area', 'place_available'],
                'rating': ['rating', 'rating_score']
            },
            'hotels': {
                'hotel_id': ['hotel_id', 'id'],
                'hotel_name': ['hotel_name', 'name'],
                'place': ['place', 'city', 'location', 'area'],
                'address': ['address', 'location_address'],
                'pincode': ['pincode', 'pin_code', 'postal_code'],
                'hotel_type': ['hotel_type', 'type_of_hotel', 'type'],
                'amenities': ['amenities', 'facilities', 'services'],
                'rating': ['rating', 'rating_score'],
                'base_price_per_night': ['base_price_per_night', 'price_per_night', 'base_price']
            },
            'hotels_availability': {
                'hotel_id': ['hotel_id', 'id'],
                'available_rooms': ['rooms_available', 'available_rooms', 'rooms'],
                'head_count_per_room': ['head_count', 'head_count_per_room', 'occupancy'],
                'availability_range': ['availability_date', 'available_dates', 'date_range'],
                'price_override_per_night': ['price_per_room_per_night', 'price_per_night', 'room_price']
            },
            'tourism_spots': {
                'spot_id': ['spot_id', 'id', 'place_id'],
                'name': ['name', 'spot_name', 'attraction_name'],
                'place': ['place', 'city', 'location', 'area'],
                'entry_fee': ['entry_ticket', 'entry_fee', 'ticket_price'],
                'activities': ['activities_available', 'activities', 'things_to_do'],
                'rating': ['rating', 'rating_score'],
                'open_hours': ['open_hours', 'opening_hours', 'timings']
            }
        }

    def discover_csvs(self, folder_path: str) -> Dict[str, Any]:
        """Discover and map CSV files in the given folder."""
        folder_path = Path(folder_path)
        csv_files = list(folder_path.glob("*.csv"))
        
        mapping_results = {}
        discovered_files = []
        
        for csv_file in csv_files:
            filename = csv_file.name.lower()
            mapped_category = None
            confidence = 0
            
            # Try exact match first
            for category, patterns in self.filename_patterns.items():
                for pattern in patterns:
                    if pattern in filename:
                        if mapped_category is None or len(pattern) > confidence:
                            mapped_category = category
                            confidence = len(pattern)
            
            discovered_files.append({
                'filepath': str(csv_file),
                'filename': csv_file.name,
                'mapped_to': mapped_category,
                'confidence': confidence
            })
            
            if mapped_category:
                mapping_results[mapped_category] = str(csv_file)
        
        # Save mapping report
        report = {
            'timestamp': datetime.now().isoformat(),
            'discovered_files': discovered_files,
            'final_mapping': mapping_results
        }
        
        with open(self.tmp_dir / 'csv_mapping_report.json', 'w') as f:
            json.dump(report, f, indent=2)
        
        return report

    def normalize_column_name(self, col_name: str) -> str:
        """Normalize column names for mapping."""
        return col_name.strip().lower().replace('-', '_').replace('.', '_').replace(' ', '_')

    def map_columns(self, df: pd.DataFrame, category: str) -> Tuple[pd.DataFrame, Dict[str, str]]:
        """Map DataFrame columns to canonical schema."""
        if category not in self.column_mappings:
            return df, {}
        
        column_map = {}
        reverse_map = {}
        
        normalized_columns = {self.normalize_column_name(col): col for col in df.columns}
        category_mappings = self.column_mappings[category]
        
        for canonical_name, possible_names in category_mappings.items():
            for possible_name in possible_names:
                normalized_possible = self.normalize_column_name(possible_name)
                if normalized_possible in normalized_columns:
                    original_col = normalized_columns[normalized_possible]
                    column_map[canonical_name] = original_col
                    reverse_map[original_col] = canonical_name
                    break
        
        # Rename columns
        df_mapped = df.rename(columns=reverse_map)
        
        return df_mapped, column_map

    def parse_date_ranges(self, date_str: str) -> List[Dict[str, str]]:
        """Parse date ranges from string."""
        if not date_str or pd.isna(date_str) or date_str.lower() == 'available':
            return []
        
        ranges = []
        
        # Handle various date range formats
        if ' to ' in date_str:
            parts = date_str.split(' to ')
            if len(parts) == 2:
                try:
                    start_date = date_parser.parse(parts[0].strip()).strftime('%Y-%m-%d')
                    end_date = date_parser.parse(parts[1].strip()).strftime('%Y-%m-%d')
                    ranges.append({'start': start_date, 'end': end_date})
                except:
                    pass
        elif ':' in date_str:
            parts = date_str.split(':')
            if len(parts) == 2:
                try:
                    start_date = date_parser.parse(parts[0].strip()).strftime('%Y-%m-%d')
                    end_date = date_parser.parse(parts[1].strip()).strftime('%Y-%m-%d')
                    ranges.append({'start': start_date, 'end': end_date})
                except:
                    pass
        
        return ranges

    def convert_data_types(self, df: pd.DataFrame, category: str) -> pd.DataFrame:
        """Convert data types according to canonical schema."""
        df = df.copy()
        
        # Date range conversions
        if category == 'vehicles' and 'booked_ranges' in df.columns:
            df['booked_ranges'] = df['booked_ranges'].apply(
                lambda x: json.dumps(self.parse_date_ranges(str(x))) if pd.notna(x) else '[]'
            )
        
        if category == 'hotels_availability' and 'availability_range' in df.columns:
            df['availability_range'] = df['availability_range'].apply(
                lambda x: json.dumps(self.parse_date_ranges(str(x))) if pd.notna(x) else '[]'
            )
        
        # Numeric conversions
        numeric_fields = {
            'vehicles': ['seats', 'budget_per_day', 'budget_per_km', 'rating'],
            'hotels': ['rating', 'base_price_per_night'],
            'hotels_availability': ['available_rooms', 'head_count_per_room', 'price_override_per_night'],
            'tourism_spots': ['entry_fee', 'rating']
        }
        
        if category in numeric_fields:
            for field in numeric_fields[category]:
                if field in df.columns:
                    df[field] = pd.to_numeric(df[field], errors='coerce')
        
        # List conversions
        list_fields = {
            'hotels': ['amenities'],
            'tourism_spots': ['activities']
        }
        
        if category in list_fields:
            for field in list_fields[category]:
                if field in df.columns:
                    df[field] = df[field].apply(
                        lambda x: [item.strip() for item in str(x).split(',')] if pd.notna(x) else []
                    )
        
        return df

    def validate_data(self, df: pd.DataFrame, category: str) -> Dict[str, Any]:
        """Validate data according to business rules."""
        validation_report = {
            'category': category,
            'total_rows': len(df),
            'missing_critical_fields': [],
            'incomplete_rows': [],
            'warnings': []
        }
        
        # Critical field requirements
        critical_fields = {
            'vehicles': ['vehicle_id', 'vehicle_type', 'seats', 'place'],
            'hotels': ['hotel_id', 'hotel_name', 'place', 'hotel_type'],
            'hotels_availability': ['hotel_id', 'available_rooms', 'availability_range'],
            'tourism_spots': ['name', 'place']
        }
        
        if category in critical_fields:
            required_fields = critical_fields[category]
            for field in required_fields:
                if field not in df.columns:
                    validation_report['missing_critical_fields'].append(field)
                else:
                    # Check for missing values in critical fields
                    missing_count = df[field].isna().sum()
                    if missing_count > 0:
                        validation_report['warnings'].append(
                            f"Field '{field}' has {missing_count} missing values"
                        )
        
        # Check for entry_fee in tourism spots
        if category == 'tourism_spots' and 'entry_fee' not in df.columns:
            validation_report['warnings'].append("Entry fee field missing - assuming 0 for all spots")
        
        return validation_report

    def process_csv_file(self, filepath: str, category: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Process a single CSV file."""
        try:
            # Read CSV with string dtype to avoid parsing errors
            df = pd.read_csv(filepath, dtype=str, nrows=1000)
            
            # Map columns to canonical schema
            df_mapped, column_map = self.map_columns(df, category)
            
            # Convert data types
            df_converted = self.convert_data_types(df_mapped, category)
            
            # Validate data
            validation_report = self.validate_data(df_converted, category)
            
            # Generate schema report
            schema_report = {
                'filepath': filepath,
                'category': category,
                'original_columns': list(df.columns),
                'mapped_columns': column_map,
                'final_columns': list(df_converted.columns),
                'sample_values': {col: df_converted[col].head(3).tolist() for col in df_converted.columns},
                'validation': validation_report
            }
            
            return df_converted, schema_report
            
        except Exception as e:
            error_report = {
                'filepath': filepath,
                'category': category,
                'error': str(e),
                'status': 'failed'
            }
            return pd.DataFrame(), error_report

    def ingest_csvs(self, folder_path: str, force_reload: bool = False) -> Dict[str, Any]:
        """Main ingestion function."""
        print(f"Starting CSV ingestion from: {folder_path}")
        
        # Discover CSV files
        mapping_report = self.discover_csvs(folder_path)
        
        # Process each mapped CSV
        schema_reports = []
        normalized_files = {}
        ingest_summary = {
            'timestamp': datetime.now().isoformat(),
            'folder_path': folder_path,
            'force_reload': force_reload,
            'processed_files': {},
            'errors': [],
            'warnings': []
        }
        
        for category, filepath in mapping_report['final_mapping'].items():
            print(f"Processing {category}: {filepath}")
            
            df_normalized, schema_report = self.process_csv_file(filepath, category)
            schema_reports.append(schema_report)
            
            if not df_normalized.empty:
                # Save normalized CSV
                output_file = self.normalized_dir / f"{category}.csv"
                df_normalized.to_csv(output_file, index=False)
                normalized_files[category] = str(output_file)
                
                ingest_summary['processed_files'][category] = {
                    'input_file': filepath,
                    'output_file': str(output_file),
                    'rows': len(df_normalized),
                    'status': 'success'
                }
            else:
                ingest_summary['errors'].append(f"Failed to process {category}: {filepath}")
        
        # Save schema report
        with open(self.tmp_dir / 'csv_schema_report.json', 'w') as f:
            json.dump(schema_reports, f, indent=2)
        
        # Save mapping file
        with open(self.normalized_dir / 'mapping.json', 'w') as f:
            json.dump(mapping_report, f, indent=2)
        
        # Generate human-readable report
        ingest_summary['schema_reports'] = schema_reports
        
        with open(self.tmp_dir / 'csv_ingest_report.json', 'w') as f:
            json.dump(ingest_summary, f, indent=2)
        
        # Generate text report
        self.generate_text_report(ingest_summary)
        
        return ingest_summary

    def generate_text_report(self, ingest_summary: Dict[str, Any]):
        """Generate human-readable text report."""
        report_lines = [
            "CSV INGESTION REPORT",
            "=" * 50,
            f"Timestamp: {ingest_summary['timestamp']}",
            f"Source Folder: {ingest_summary['folder_path']}",
            "",
            "PROCESSED FILES:",
            "-" * 20
        ]
        
        for category, info in ingest_summary['processed_files'].items():
            report_lines.extend([
                f"Category: {category}",
                f"  Input: {info['input_file']}",
                f"  Output: {info['output_file']}",
                f"  Rows: {info['rows']}",
                f"  Status: {info['status']}",
                ""
            ])
        
        if ingest_summary['errors']:
            report_lines.extend([
                "ERRORS:",
                "-" * 10
            ])
            report_lines.extend(ingest_summary['errors'])
            report_lines.append("")
        
        if ingest_summary['warnings']:
            report_lines.extend([
                "WARNINGS:",
                "-" * 10
            ])
            report_lines.extend(ingest_summary['warnings'])
        
        with open(self.tmp_dir / 'csv_ingest_report.txt', 'w') as f:
            f.write('\n'.join(report_lines))


# Utility function for external use
def ingest_user_csvs(folder_path: str, force_reload: bool = False) -> Dict[str, Any]:
    """Convenience function to ingest user CSV files."""
    ingester = CSVIngest()
    return ingester.ingest_csvs(folder_path, force_reload)
