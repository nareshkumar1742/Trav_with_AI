"""
AI Orchestrator for LLM Integration
Handles parsing, clarification, and narration using LLMs with strict validation.
"""

import os
import re
import json
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import google.generativeai as genai

logger = logging.getLogger(__name__)


class AIOrchestrator:
    def __init__(self, model: str = "gemini-2.0-flash-exp", parsing_temperature: float = 0.1):
        """Initialize the AI Orchestrator with Google Gemini."""
        self.model = model
        self.parsing_temperature = parsing_temperature
        self.narration_temperature = 0.5
        
        # Initialize Gemini client
        api_key = os.getenv('GEMINI_API_KEY')
        
        # Fallback: try to load from .env file directly
        if not api_key:
            try:
                from dotenv import load_dotenv
                load_dotenv()
                api_key = os.getenv('GEMINI_API_KEY')
            except:
                pass
        
        if api_key and api_key != "YOUR_GEMINI_API_KEY_HERE":
            genai.configure(api_key=api_key)
            self.client = genai.GenerativeModel(self.model)
            logger.info(f"Gemini client initialized successfully with model: {self.model}")
        else:
            logger.warning("GEMINI_API_KEY not found in environment variables")
            self.client = None
    
    def parse_user_message(self, user_text: str) -> Dict[str, Any]:
        """Parse free-text user input into structured fields."""
        if not self.client:
            logger.error("Gemini client not initialized")
            return self._fallback_parsing(user_text)
        
        prompt = f"""You are RoamAI Parser. Extract these fields from the user text EXACTLY in JSON only: {{destination, start_date, end_date, nights, pax_total, budget_per_person, preferences, must_haves, travel_mode_preference}}. 

Rules:
- Use ISO dates (YYYY-MM-DD) or null if not specified. Convert dates like "2nd october" to "2025-10-02"
- For pax_total: Count ALL people including the user. "me + 5 friends" = 6 people total
- If user says "with X friends/people", add 1 for the user: "with 5 friends" = 6 total people
- Budget should be per person amount as a number (no currency symbols)
- Parse date ranges: "2nd october to 5th october" should give start_date and end_date
- Calculate nights automatically: 2nd to 5th = 3 nights
- preferences should include activities like ["trekking", "photography", "adventure"]
- Return ONLY valid JSON, no other text

Examples:
- "me and 5 friends" = pax_total: 6
- "2nd october to 5th october" = start_date: "2025-10-02", end_date: "2025-10-05", nights: 3

User text to parse: "{user_text}"

Return only the JSON response:"""
        
        try:
            response = self.client.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=self.parsing_temperature,
                    max_output_tokens=500,
                )
            )
            
            response_text = response.text.strip()
            
            # Try to parse JSON
            try:
                parsed_fields = json.loads(response_text)
                
                # Validate and clean the parsed fields
                validated_fields = self._validate_parsed_fields(parsed_fields)
                
                logger.info(f"Successfully parsed user message: {validated_fields}")
                return {
                    'status': 'success',
                    'fields': validated_fields,
                    'raw_response': response_text
                }
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON response: {response_text}")
                
                # Try to fix JSON and retry once
                fixed_response = self._attempt_json_fix(response_text)
                if fixed_response:
                    try:
                        parsed_fields = json.loads(fixed_response)
                        validated_fields = self._validate_parsed_fields(parsed_fields)
                        return {
                            'status': 'success',
                            'fields': validated_fields,
                            'raw_response': fixed_response
                        }
                    except:
                        pass
                
                return self._fallback_parsing(user_text)
        
        except Exception as e:
            logger.error(f"Gemini parsing failed: {str(e)}")
            logger.info("Falling back to regex parsing")
            return self._fallback_parsing(user_text)
    
    def generate_clarification(self, missing_fields: List[str], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate clarifying questions when fields are missing."""
        if not self.client:
            logger.error("Gemini client not initialized")
            return self._fallback_clarification(missing_fields)
        
        context_str = json.dumps(context) if context else "{}"
        
        prompt = f"""You are RoamAI. The user message lacks critical fields: {', '.join(missing_fields)}. 

Based on the current context: {context_str}

Ask a single, focused clarifying question to get the missing information. Also return a JSON array of quick_replies (3 suggestions) where applicable.

Return in this exact JSON format:
{{"message": "Your clarifying question here", "quick_replies": ["option1", "option2", "option3"]}}

Be conversational and friendly.

Generate clarification for missing: {', '.join(missing_fields)}"""
        
        try:
            response = self.client.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=self.narration_temperature,
                    max_output_tokens=300,
                )
            )
            
            response_text = response.text.strip()
            
            try:
                clarification = json.loads(response_text)
                return {
                    'status': 'success',
                    'clarification': clarification
                }
            except json.JSONDecodeError:
                return self._fallback_clarification(missing_fields)
        
        except Exception as e:
            logger.error(f"Gemini clarification generation failed: {str(e)}")
            return self._fallback_clarification(missing_fields)
    
    def generate_itinerary_narration(self, structured_itinerary: Dict[str, Any]) -> Dict[str, Any]:
        """Generate human-friendly narration for the itinerary."""
        if not self.client:
            return self._fallback_narration(structured_itinerary)
        
        system_prompt = """You are RoamAI. Given the structured itinerary JSON that follows, produce:
1) A short 2-line summary
2) Day-by-day schedule (morning/afternoon/evening)
3) Alternatives for vehicle, hotel, and top 3 spot swaps with single-line reasons

Return a JSON object with keys: {summary, days, alternatives, estimated_total_cost, message_markdown}.

The message_markdown should be a user-friendly markdown formatted message explaining the itinerary."""
        
        itinerary_json = json.dumps(structured_itinerary, indent=2)
        
        prompt = f"""{system_prompt}

STRUCTURED_ITINERARY:
{itinerary_json}"""

        try:
            response = self.client.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=self.narration_temperature,
                    max_output_tokens=1500,
                )
            )
            
            response_text = response.text.strip()
            
            try:
                narration = json.loads(response_text)
                return {
                    'status': 'success',
                    'narration': narration
                }
            except json.JSONDecodeError:
                return self._fallback_narration(structured_itinerary)
        
        except Exception as e:
            logger.error(f"Error generating narration: {str(e)}")
            return self._fallback_narration(structured_itinerary)
    
    def _validate_parsed_fields(self, fields: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and clean parsed fields."""
        validated = {}
        
        # String fields
        string_fields = ['destination', 'start_date', 'end_date', 'travel_mode_preference']
        for field in string_fields:
            value = fields.get(field)
            validated[field] = str(value).strip() if value and value != 'null' else None
        
        # Integer fields
        int_fields = ['nights', 'pax_total', 'budget_per_person']
        for field in int_fields:
            value = fields.get(field)
            if value and value != 'null':
                try:
                    validated[field] = int(value)
                except (ValueError, TypeError):
                    validated[field] = None
            else:
                validated[field] = None
        
        # Array fields
        array_fields = ['preferences', 'must_haves']
        for field in array_fields:
            value = fields.get(field)
            if isinstance(value, list):
                validated[field] = [str(item).strip() for item in value if item]
            elif isinstance(value, str) and value != 'null':
                validated[field] = [item.strip() for item in value.split(',') if item.strip()]
            else:
                validated[field] = []
        
        # Calculate nights if not provided but dates are available
        if not validated.get('nights') and validated.get('start_date') and validated.get('end_date'):
            try:
                start_dt = datetime.strptime(validated['start_date'], '%Y-%m-%d')
                end_dt = datetime.strptime(validated['end_date'], '%Y-%m-%d')
                validated['nights'] = (end_dt - start_dt).days
            except ValueError:
                pass
        
        return validated
    
    def _attempt_json_fix(self, response_text: str) -> Optional[str]:
        """Attempt to fix common JSON formatting issues."""
        try:
            # Remove any text before the first {
            start_idx = response_text.find('{')
            if start_idx > 0:
                response_text = response_text[start_idx:]
            
            # Remove any text after the last }
            end_idx = response_text.rfind('}')
            if end_idx > 0:
                response_text = response_text[:end_idx + 1]
            
            # Try parsing again
            json.loads(response_text)
            return response_text
        except:
            return None
    
    def _fallback_parsing(self, user_text: str) -> Dict[str, Any]:
        """Fallback parsing when LLM is unavailable."""
        logger.info("Using fallback parsing")
        
        # Simple heuristic-based parsing
        text_lower = user_text.lower()
        
        # Extract destination (look for place names)
        destination = None
        place_keywords = ['wayanad', 'kerala', 'goa', 'delhi', 'mumbai', 'bangalore', 'manali', 'shimla', 'ooty', 'kodaikanal']
        for place in place_keywords:
            if place in text_lower:
                destination = place.title()
                break
        
        # Extract dates using multiple patterns
        import re
        from datetime import datetime, timedelta
        
        start_date = None
        end_date = None
        nights = None
        
        # Date patterns to look for
        date_patterns = [
            r'(\d{4}-\d{2}-\d{2})',  # YYYY-MM-DD
            r'(\d{2}[-/]\d{2}[-/]\d{4})',  # DD-MM-YYYY or DD/MM/YYYY
            r'(\d{1,2}[-/]\d{1,2}[-/]\d{4})',  # D-M-YYYY or D/M/YYYY
        ]
        
        all_dates = []
        for pattern in date_patterns:
            matches = re.findall(pattern, user_text)
            all_dates.extend(matches)
        
        # Also look for written dates like "2nd october", "5th october"
        written_date_patterns = [
            r'(\d{1,2})(?:st|nd|rd|th)?\s+(january|february|march|april|may|june|july|august|september|october|november|december)',
            r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2})(?:st|nd|rd|th)?'
        ]
        
        month_map = {
            'january': '01', 'february': '02', 'march': '03', 'april': '04',
            'may': '05', 'june': '06', 'july': '07', 'august': '08',
            'september': '09', 'october': '10', 'november': '11', 'december': '12'
        }
        
        for pattern in written_date_patterns:
            matches = re.findall(pattern, text_lower)
            for match in matches:
                if len(match) == 2:
                    if match[0].isdigit():  # Day first
                        day, month_name = match[0], match[1]
                    else:  # Month first
                        month_name, day = match[0], match[1]
                    
                    if month_name in month_map:
                        day_str = str(int(day)).zfill(2)
                        month_str = month_map[month_name]
                        # Assume current year + 1 for future dates, or 2025 as default
                        year = '2025'
                        formatted_date = f"{year}-{month_str}-{day_str}"
                        all_dates.append(formatted_date)
        
        # Try to parse found dates
        parsed_dates = []
        for date_str in all_dates:
            try:
                # Try different date formats
                for fmt in ['%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y', '%d-%m-%Y']:
                    try:
                        parsed_date = datetime.strptime(date_str, fmt)
                        parsed_dates.append(parsed_date.strftime('%Y-%m-%d'))
                        break
                    except ValueError:
                        continue
            except:
                pass
        
        # Sort dates and assign start/end
        if parsed_dates:
            parsed_dates.sort()
            start_date = parsed_dates[0]
            if len(parsed_dates) > 1:
                end_date = parsed_dates[-1]
            
        # Look for duration keywords
        duration_patterns = [
            (r'(\d+)\s*days?', 'days'),
            (r'(\d+)\s*nights?', 'nights'),
            (r'(\d+)\s*weeks?', 'weeks')
        ]
        
        for pattern, unit in duration_patterns:
            matches = re.findall(pattern, text_lower)
            if matches:
                duration_val = int(matches[0])
                if unit == 'nights':
                    nights = duration_val
                elif unit == 'days' and duration_val > 1:
                    nights = duration_val - 1
                elif unit == 'weeks':
                    nights = duration_val * 7
                break
        
        # Calculate missing date if we have start_date and nights
        if start_date and nights and not end_date:
            try:
                start_dt = datetime.strptime(start_date, '%Y-%m-%d')
                end_dt = start_dt + timedelta(days=nights)
                end_date = end_dt.strftime('%Y-%m-%d')
            except:
                pass
        
        # Extract people count with smart parsing
        pax_total = None
        budget_per_person = None
        
        # Look for friend/people patterns
        friend_patterns = [
            r'with\s+(\d+)\s+(?:other\s+)?(?:of\s+my\s+)?friends?',  # "with 3 other of my friends"
            r'(\d+)\s+other\s+(?:of\s+my\s+)?friends?',              # "3 other friends"  
            r'(\d+)\s*(?:other\s+)?friends?',                       # "3 friends"
            r'(\d+)\s*(?:other\s+)?people',                         # "3 people"
            r'with\s+(\d+)\s+friends?',                             # "with 3 friends"
            r'with\s+(\d+)\s+people',                               # "with 3 people"
            r'me\s+and\s+(\d+)',                                    # "me and 3"
            r'us\s+(\d+)',                                          # "us 3"
        ]
        
        for pattern in friend_patterns:
            matches = re.findall(pattern, text_lower)
            if matches:
                friend_count = int(matches[0])
                # Add 1 for the user themselves unless it says "other"
                if 'other' in pattern or 'with' in pattern:
                    pax_total = friend_count + 1
                else:
                    pax_total = friend_count + 1  # Always add 1 for safety
                logger.info(f"Found people pattern '{pattern}' -> {friend_count} friends + 1 user = {pax_total} total")
                break
        
        # If no friend pattern found, look for total people count
        if not pax_total:
            total_patterns = [
                r'(\d+)\s+total\s+people',
                r'total\s+of\s+(\d+)',
                r'group\s+of\s+(\d+)',
            ]
            
            for pattern in total_patterns:
                matches = re.findall(pattern, text_lower)
                if matches:
                    pax_total = int(matches[0])
                    break
        
        # Extract budget
        numbers = re.findall(r'\d+', user_text)
        for num in numbers:
            num_val = int(num)
            if num_val >= 1000 and not budget_per_person:
                # Skip if this number was used for dates or people count
                if not any(num in date for date in all_dates) and (not pax_total or num_val != pax_total):
                    budget_per_person = num_val
        
        # Extract preferences
        preferences = []
        pref_keywords = ['trekking', 'photography', 'adventure', 'nature', 'wildlife', 'beach', 'mountains', 'culture', 'food', 'relaxation']
        for pref in pref_keywords:
            if pref in text_lower:
                preferences.append(pref.title())
        
        fallback_fields = {
            'destination': destination,
            'start_date': start_date,
            'end_date': end_date,
            'nights': nights,
            'pax_total': pax_total,
            'budget_per_person': budget_per_person,
            'preferences': preferences,
            'must_haves': [],
            'travel_mode_preference': None
        }
        
        return {
            'status': 'fallback',
            'fields': fallback_fields,
            'raw_response': 'Fallback parsing used'
        }
    
    def _fallback_clarification(self, missing_fields: List[str]) -> Dict[str, Any]:
        """Fallback clarification when LLM is unavailable."""
        field_questions = {
            'destination': "Where would you like to travel?",
            'start_date': "What's your travel start date?",
            'end_date': "What's your travel end date?",
            'pax_total': "How many people will be traveling?",
            'budget_per_person': "What's your budget per person?"
        }
        
        question = field_questions.get(missing_fields[0], f"Please provide: {', '.join(missing_fields)}")
        
        return {
            'status': 'fallback',
            'clarification': {
                'message': question,
                'quick_replies': []
            }
        }
    
    def _fallback_narration(self, itinerary: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback narration when LLM is unavailable."""
        chosen = itinerary.get('chosen', {})
        vehicle = chosen.get('vehicle', {})
        hotel = chosen.get('hotel', {})
        cost = itinerary.get('estimated_total_cost', 0)
        
        summary = f"Your {itinerary.get('metadata', {}).get('destination', 'destination')} trip is ready! "
        summary += f"Total estimated cost: ₹{cost:,.0f}"
        
        message_markdown = f"""## Your Travel Itinerary

**Destination:** {itinerary.get('metadata', {}).get('destination', 'TBD')}
**Dates:** {itinerary.get('metadata', {}).get('dates', 'TBD')}
**Total Cost:** ₹{cost:,.0f}

### Transportation
- **Vehicle:** {vehicle.get('vehicle_type', 'TBD')} ({vehicle.get('vehicle_id', 'TBD')})
- **Cost:** ₹{vehicle.get('total_cost', 0):,.0f}

### Accommodation
- **Hotel:** {hotel.get('hotel_name', 'TBD')}
- **Type:** {hotel.get('hotel_type', 'TBD')}
- **Cost:** ₹{hotel.get('total_cost', 0):,.0f}

### Day Plan
"""
        
        for day in itinerary.get('day_plan', []):
            message_markdown += f"**Day {day['day_number']} ({day['date']}):**\n"
            for spot in day.get('spots', []):
                message_markdown += f"- {spot.get('name', 'Activity')}\n"
            message_markdown += "\n"
        
        return {
            'status': 'fallback',
            'narration': {
                'summary': summary,
                'message_markdown': message_markdown,
                'estimated_total_cost': cost
            }
        }


# Global AI orchestrator instance
ai_orchestrator = AIOrchestrator()
