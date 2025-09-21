"""
Planner Engine - Matching and Scoring for Travel Itinerary Planning
Implements deterministic algorithms for vehicle, hotel, and tourism spot selection.
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import logging
from .data_service import data_service

logger = logging.getLogger(__name__)


class TravelPlanner:
    def __init__(self):
        self.scoring_weights = {
            'cost_fit': 0.4,
            'availability': 0.25,
            'rating': 0.2,
            'activity_match': 0.15
        }
    
    def match_vehicles(self, destination: str, start_date: str, end_date: str, 
                      pax_total: int, budget_per_person: int) -> List[Dict[str, Any]]:
        """Find and score vehicles matching the criteria."""
        logger.info(f"Matching vehicles for {destination}, {pax_total} passengers, budget: {budget_per_person}")
        
        # Get vehicles by place
        vehicles = data_service.get_vehicles_by_place(destination, seats_required=pax_total)
        
        if not vehicles:
            logger.warning(f"No vehicles found for destination: {destination}")
            return []
        
        scored_vehicles = []
        total_days = (datetime.strptime(end_date, '%Y-%m-%d') - datetime.strptime(start_date, '%Y-%m-%d')).days + 1
        total_budget = budget_per_person * pax_total
        
        for vehicle in vehicles:
            # Check availability
            is_available = data_service.check_vehicle_availability(
                vehicle['vehicle_id'], start_date, end_date
            )
            
            if not is_available:
                continue
            
            # Calculate cost
            daily_cost = vehicle.get('budget_per_day', 0)
            if daily_cost == 0:
                continue  # Skip vehicles without pricing
            
            total_cost = daily_cost * total_days
            
            # Calculate scores
            scores = self._calculate_vehicle_scores(vehicle, total_cost, total_budget, is_available)
            
            vehicle_with_score = vehicle.copy()
            vehicle_with_score.update({
                'total_cost': total_cost,
                'cost_per_person': total_cost / pax_total,
                'is_available': is_available,
                'scores': scores,
                'final_score': scores['final_score']
            })
            
            scored_vehicles.append(vehicle_with_score)
        
        # Sort by final score (descending)
        scored_vehicles.sort(key=lambda x: x['final_score'], reverse=True)
        
        return scored_vehicles
    
    def match_hotels(self, destination: str, start_date: str, end_date: str, 
                    pax_total: int, budget_per_person: int) -> List[Dict[str, Any]]:
        """Find and score hotels matching the criteria."""
        logger.info(f"Matching hotels for {destination}, {pax_total} guests, budget: {budget_per_person}")
        
        hotels = data_service.get_hotels_by_place(destination)
        
        if not hotels:
            logger.warning(f"No hotels found for destination: {destination}")
            return []
        
        scored_hotels = []
        nights = (datetime.strptime(end_date, '%Y-%m-%d') - datetime.strptime(start_date, '%Y-%m-%d')).days
        total_budget = budget_per_person * pax_total
        
        for hotel in hotels:
            # Get availability
            rooms_needed = max(1, (pax_total + 1) // 2)  # Assume 2 people per room
            availability = data_service.get_hotel_availability(
                hotel['hotel_id'], start_date, end_date, rooms_needed
            )
            
            is_available = len(availability) > 0
            
            # Calculate cost
            if availability:
                # Use price override if available, otherwise base price
                price_per_night = availability[0].get('price_override_per_night') or hotel.get('base_price_per_night', 0)
            else:
                price_per_night = hotel.get('base_price_per_night', 0)
            
            if price_per_night == 0:
                # Estimate based on hotel type
                type_multipliers = {'Dorm': 500, 'Hotel': 2000, 'Resort': 4000, 'Camp': 1000}
                price_per_night = type_multipliers.get(hotel.get('hotel_type', ''), 2000)
            
            total_cost = price_per_night * rooms_needed * nights
            
            # Calculate scores
            scores = self._calculate_hotel_scores(hotel, total_cost, total_budget, is_available, availability)
            
            hotel_with_score = hotel.copy()
            hotel_with_score.update({
                'rooms_needed': rooms_needed,
                'nights': nights,
                'price_per_night': price_per_night,
                'total_cost': total_cost,
                'cost_per_person': total_cost / pax_total,
                'is_available': is_available,
                'availability_details': availability,
                'scores': scores,
                'final_score': scores['final_score']
            })
            
            scored_hotels.append(hotel_with_score)
        
        # Sort by final score (descending)
        scored_hotels.sort(key=lambda x: x['final_score'], reverse=True)
        
        return scored_hotels
    
    def match_spots(self, destination: str, start_date: str, end_date: str, 
                   preferences: List[str] = None, max_per_day: int = 3) -> List[Dict[str, Any]]:
        """Find and score tourism spots with daily scheduling."""
        logger.info(f"Matching tourism spots for {destination}, preferences: {preferences}")
        
        spots = data_service.get_tourism_spots_by_place(destination)
        
        if not spots:
            logger.warning(f"No tourism spots found for destination: {destination}")
            return []
        
        # Score spots based on preferences and rating
        scored_spots = []
        for spot in spots:
            scores = self._calculate_spot_scores(spot, preferences or [])
            
            spot_with_score = spot.copy()
            spot_with_score.update({
                'scores': scores,
                'final_score': scores['final_score']
            })
            
            scored_spots.append(spot_with_score)
        
        # Sort by final score (descending)
        scored_spots.sort(key=lambda x: x['final_score'], reverse=True)
        
        # Create day-wise schedule
        days = (datetime.strptime(end_date, '%Y-%m-%d') - datetime.strptime(start_date, '%Y-%m-%d')).days + 1
        spot_schedule = self._create_spot_schedule(scored_spots, days, max_per_day)
        
        return spot_schedule
    
    def generate_itinerary(self, structured_input: Dict[str, Any]) -> Dict[str, Any]:
        """Generate complete itinerary with alternatives."""
        logger.info("Generating complete itinerary")
        
        # Extract input parameters
        destination = structured_input.get('destination', '')
        start_date = structured_input.get('start_date', '')
        end_date = structured_input.get('end_date', '')
        pax_total = structured_input.get('pax_total', 1)
        budget_per_person = structured_input.get('budget_per_person', 5000)
        preferences = structured_input.get('preferences', [])
        
        if not all([destination, start_date, end_date]):
            return {'error': 'Missing required fields: destination, start_date, end_date'}
        
        try:
            # Get matches for all categories
            vehicles = self.match_vehicles(destination, start_date, end_date, pax_total, budget_per_person)
            hotels = self.match_hotels(destination, start_date, end_date, pax_total, budget_per_person)
            spots_schedule = self.match_spots(destination, start_date, end_date, preferences)
            
            # Select top choices
            chosen_vehicle = vehicles[0] if vehicles else None
            chosen_hotel = hotels[0] if hotels else None
            
            # Calculate total estimated cost
            vehicle_cost = chosen_vehicle['total_cost'] if chosen_vehicle else 0
            hotel_cost = chosen_hotel['total_cost'] if chosen_hotel else 0
            spot_costs = sum(spot.get('entry_fee', 0) for day_spots in spots_schedule for spot in day_spots['spots'])
            
            estimated_total_cost = vehicle_cost + hotel_cost + spot_costs
            
            # Create day-by-day plan
            day_plan = self._create_day_plan(start_date, end_date, spots_schedule, chosen_hotel)
            
            # Prepare alternatives (top 3 for each category)
            alternatives = {
                'vehicles': vehicles[:3],
                'hotels': hotels[:3],
                'spots': [spot for day_spots in spots_schedule for spot in day_spots['spots'][:5]]  # Top 5 overall
            }
            
            itinerary = {
                'chosen': {
                    'vehicle': chosen_vehicle,
                    'hotel': chosen_hotel,
                    'spots_schedule': spots_schedule
                },
                'alternatives': alternatives,
                'estimated_total_cost': estimated_total_cost,
                'cost_breakdown': {
                    'vehicle': vehicle_cost,
                    'hotel': hotel_cost,
                    'attractions': spot_costs,
                    'cost_per_person': estimated_total_cost / pax_total
                },
                'day_plan': day_plan,
                'metadata': {
                    'destination': destination,
                    'dates': f"{start_date} to {end_date}",
                    'pax_total': pax_total,
                    'nights': len(day_plan) - 1,
                    'generated_at': datetime.now().isoformat()
                }
            }
            
            return itinerary
            
        except Exception as e:
            logger.error(f"Error generating itinerary: {str(e)}")
            return {'error': f'Failed to generate itinerary: {str(e)}'}
    
    def _calculate_vehicle_scores(self, vehicle: Dict[str, Any], total_cost: float, 
                                total_budget: float, is_available: bool) -> Dict[str, float]:
        """Calculate scoring metrics for a vehicle."""
        scores = {}
        
        # Cost fit score (how well does it fit the budget)
        if total_budget > 0:
            cost_ratio = total_cost / total_budget
            scores['cost_fit'] = max(0, 1 - abs(cost_ratio - 0.3))  # Assume 30% of budget for transport
        else:
            scores['cost_fit'] = 0.5
        
        # Availability score
        scores['availability'] = 1.0 if is_available else 0.0
        
        # Rating score
        rating = vehicle.get('rating', 0)
        scores['rating'] = rating / 5.0 if rating > 0 else 0.3  # Default moderate score
        
        # Activity match (not applicable for vehicles)
        scores['activity_match'] = 0.5
        
        # Calculate weighted final score
        final_score = (
            scores['cost_fit'] * self.scoring_weights['cost_fit'] +
            scores['availability'] * self.scoring_weights['availability'] +
            scores['rating'] * self.scoring_weights['rating'] +
            scores['activity_match'] * self.scoring_weights['activity_match']
        )
        
        scores['final_score'] = final_score
        return scores
    
    def _calculate_hotel_scores(self, hotel: Dict[str, Any], total_cost: float, 
                              total_budget: float, is_available: bool, 
                              availability: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculate scoring metrics for a hotel."""
        scores = {}
        
        # Cost fit score (assume 40% of budget for accommodation)
        if total_budget > 0:
            cost_ratio = total_cost / total_budget
            scores['cost_fit'] = max(0, 1 - abs(cost_ratio - 0.4))
        else:
            scores['cost_fit'] = 0.5
        
        # Availability score
        if is_available and availability:
            # Full coverage gets 1.0, partial coverage gets proportional score
            scores['availability'] = 1.0  # For now, assume full coverage if available
        else:
            scores['availability'] = 0.0
        
        # Rating score
        rating = hotel.get('rating', 0)
        scores['rating'] = rating / 5.0 if rating > 0 else 0.3
        
        # Amenity match (simplified)
        amenities = hotel.get('amenities', [])
        scores['activity_match'] = min(1.0, len(amenities) / 5.0)  # More amenities = better score
        
        # Calculate weighted final score
        final_score = (
            scores['cost_fit'] * self.scoring_weights['cost_fit'] +
            scores['availability'] * self.scoring_weights['availability'] +
            scores['rating'] * self.scoring_weights['rating'] +
            scores['activity_match'] * self.scoring_weights['activity_match']
        )
        
        scores['final_score'] = final_score
        return scores
    
    def _calculate_spot_scores(self, spot: Dict[str, Any], preferences: List[str]) -> Dict[str, float]:
        """Calculate scoring metrics for a tourism spot."""
        scores = {}
        
        # Cost fit (entry fee consideration)
        entry_fee = spot.get('entry_fee', 0)
        if entry_fee <= 100:
            scores['cost_fit'] = 1.0
        elif entry_fee <= 300:
            scores['cost_fit'] = 0.7
        else:
            scores['cost_fit'] = 0.4
        
        # Availability (always available for spots)
        scores['availability'] = 1.0
        
        # Rating score
        rating = spot.get('rating', 0)
        scores['rating'] = rating / 5.0 if rating > 0 else 0.3
        
        # Activity match
        activities = spot.get('activities', [])
        if preferences:
            matches = sum(1 for pref in preferences 
                         for activity in activities 
                         if pref.lower() in activity.lower())
            scores['activity_match'] = min(1.0, matches / len(preferences))
        else:
            scores['activity_match'] = 0.5
        
        # Calculate weighted final score
        final_score = (
            scores['cost_fit'] * self.scoring_weights['cost_fit'] +
            scores['availability'] * self.scoring_weights['availability'] +
            scores['rating'] * self.scoring_weights['rating'] +
            scores['activity_match'] * self.scoring_weights['activity_match']
        )
        
        scores['final_score'] = final_score
        return scores
    
    def _create_spot_schedule(self, scored_spots: List[Dict[str, Any]], 
                            days: int, max_per_day: int) -> List[Dict[str, Any]]:
        """Create day-wise schedule for tourism spots."""
        schedule = []
        spot_index = 0
        
        for day in range(days):
            day_spots = []
            spots_for_day = min(max_per_day, len(scored_spots) - spot_index)
            
            for _ in range(spots_for_day):
                if spot_index < len(scored_spots):
                    day_spots.append(scored_spots[spot_index])
                    spot_index += 1
            
            schedule.append({
                'day': day + 1,
                'spots': day_spots,
                'total_entry_fees': sum(spot.get('entry_fee', 0) for spot in day_spots)
            })
        
        return schedule
    
    def _create_day_plan(self, start_date: str, end_date: str, 
                        spots_schedule: List[Dict[str, Any]], 
                        hotel: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Create detailed day-by-day plan."""
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        end_dt = datetime.strptime(end_date, '%Y-%m-%d')
        
        day_plan = []
        current_date = start_dt
        
        while current_date <= end_dt:
            day_num = (current_date - start_dt).days + 1
            
            # Find spots for this day
            day_spots = []
            if day_num <= len(spots_schedule):
                day_spots = spots_schedule[day_num - 1]['spots']
            
            plan_day = {
                'date': current_date.strftime('%Y-%m-%d'),
                'day_number': day_num,
                'is_arrival': current_date == start_dt,
                'is_departure': current_date == end_dt,
                'accommodation': hotel['hotel_name'] if hotel else 'TBD',
                'spots': day_spots,
                'morning': day_spots[:1] if day_spots else [],
                'afternoon': day_spots[1:2] if len(day_spots) > 1 else [],
                'evening': day_spots[2:] if len(day_spots) > 2 else []
            }
            
            day_plan.append(plan_day)
            current_date += timedelta(days=1)
        
        return day_plan


# Global planner instance
travel_planner = TravelPlanner()
