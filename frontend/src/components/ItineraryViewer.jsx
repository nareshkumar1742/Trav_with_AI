import React, { useState, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import { 
  Calendar, 
  MapPin, 
  Users, 
  DollarSign, 
  Car, 
  Home, 
  Camera,
  ChevronDown,
  ChevronUp,
  RefreshCw,
  ArrowLeft
} from 'lucide-react';

const ItineraryViewer = ({ sessionId, onBackToChat }) => {
  const [itinerary, setItinerary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [expandedDays, setExpandedDays] = useState({});
  const [selectedAlternative, setSelectedAlternative] = useState(null);
  const [modifying, setModifying] = useState(false);

  useEffect(() => {
    if (sessionId) {
      loadItinerary();
    }
  }, [sessionId]);

  const loadItinerary = async () => {
    setLoading(true);
    setError(null);
    
    try {
      const response = await fetch(`/api/chat/itinerary/${sessionId}`);
      if (response.ok) {
        const data = await response.json();
        setItinerary(data);
        
        // Expand first day by default
        if (data.day_plan && data.day_plan.length > 0) {
          setExpandedDays({ 0: true });
        }
      } else {
        throw new Error('Failed to load itinerary');
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const toggleDayExpansion = (dayIndex) => {
    setExpandedDays(prev => ({
      ...prev,
      [dayIndex]: !prev[dayIndex]
    }));
  };

  const modifyItinerary = async (modifications) => {
    setModifying(true);
    
    try {
      const response = await fetch('/api/chat/itinerary/modify', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          session_id: sessionId,
          modifications: modifications
        }),
      });

      if (response.ok) {
        const updatedItinerary = await response.json();
        setItinerary(updatedItinerary);
        setSelectedAlternative(null);
      } else {
        throw new Error('Failed to modify itinerary');
      }
    } catch (err) {
      console.error('Error modifying itinerary:', err);
      alert('Failed to modify itinerary. Please try again.');
    } finally {
      setModifying(false);
    }
  };

  const handleBudgetChange = () => {
    const newBudget = prompt('Enter new budget per person:', itinerary?.metadata?.budget_per_person || '');
    if (newBudget && !isNaN(newBudget)) {
      modifyItinerary({ budget_per_person: parseInt(newBudget) });
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="text-center">
          <RefreshCw className="h-8 w-8 animate-spin mx-auto mb-4 text-indigo-600" />
          <p className="text-gray-600">Loading your itinerary...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-6 text-center">
        <p className="text-red-600 mb-4">Error loading itinerary: {error}</p>
        <button
          onClick={loadItinerary}
          className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors"
        >
          Try Again
        </button>
      </div>
    );
  }

  if (!itinerary) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-600">No itinerary found. Please complete the chat first.</p>
        <button
          onClick={onBackToChat}
          className="mt-4 px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition-colors"
        >
          Back to Chat
        </button>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div className="bg-white rounded-lg shadow-lg p-6">
        <div className="flex justify-between items-start mb-4">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 mb-2">Your Travel Itinerary</h1>
            <div className="flex items-center space-x-4 text-sm text-gray-600">
              <div className="flex items-center">
                <MapPin size={16} className="mr-1" />
                {itinerary.metadata?.destination}
              </div>
              <div className="flex items-center">
                <Calendar size={16} className="mr-1" />
                {itinerary.metadata?.dates}
              </div>
              <div className="flex items-center">
                <Users size={16} className="mr-1" />
                {itinerary.metadata?.pax_total} people
              </div>
            </div>
          </div>
          <button
            onClick={onBackToChat}
            className="flex items-center px-4 py-2 text-gray-600 hover:text-gray-800 transition-colors"
          >
            <ArrowLeft size={16} className="mr-2" />
            Back to Chat
          </button>
        </div>

        {/* Cost Summary */}
        <div className="bg-indigo-50 rounded-lg p-4">
          <div className="flex justify-between items-center mb-2">
            <h3 className="text-lg font-semibold text-indigo-900">Total Cost</h3>
            <span className="text-2xl font-bold text-indigo-600">
              ₹{itinerary.estimated_total_cost?.toLocaleString()}
            </span>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            <div>
              <span className="text-gray-600">Vehicle:</span>
              <span className="ml-2 font-medium">₹{itinerary.cost_breakdown?.vehicle?.toLocaleString()}</span>
            </div>
            <div>
              <span className="text-gray-600">Hotel:</span>
              <span className="ml-2 font-medium">₹{itinerary.cost_breakdown?.hotel?.toLocaleString()}</span>
            </div>
            <div>
              <span className="text-gray-600">Attractions:</span>
              <span className="ml-2 font-medium">₹{itinerary.cost_breakdown?.attractions?.toLocaleString()}</span>
            </div>
            <div>
              <span className="text-gray-600">Per Person:</span>
              <span className="ml-2 font-medium">₹{itinerary.cost_breakdown?.cost_per_person?.toLocaleString()}</span>
            </div>
          </div>
          <button
            onClick={handleBudgetChange}
            className="mt-2 text-sm text-indigo-600 hover:text-indigo-800 transition-colors"
            disabled={modifying}
          >
            Modify Budget
          </button>
        </div>
      </div>

      {/* Chosen Options */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Vehicle */}
        {itinerary.chosen?.vehicle && (
          <div className="bg-white rounded-lg shadow-lg p-6">
            <div className="flex items-center mb-4">
              <Car className="h-6 w-6 text-indigo-600 mr-3" />
              <h3 className="text-xl font-semibold">Transportation</h3>
            </div>
            <div className="space-y-2">
              <p className="font-medium">{itinerary.chosen.vehicle.vehicle_type}</p>
              <p className="text-sm text-gray-600">ID: {itinerary.chosen.vehicle.vehicle_id}</p>
              <p className="text-sm text-gray-600">Seats: {itinerary.chosen.vehicle.seats}</p>
              <p className="text-sm text-gray-600">Rating: {itinerary.chosen.vehicle.rating}/5</p>
              <p className="text-lg font-semibold text-indigo-600">
                ₹{itinerary.chosen.vehicle.total_cost?.toLocaleString()}
              </p>
            </div>
          </div>
        )}

        {/* Hotel */}
        {itinerary.chosen?.hotel && (
          <div className="bg-white rounded-lg shadow-lg p-6">
            <div className="flex items-center mb-4">
              <Home className="h-6 w-6 text-indigo-600 mr-3" />
              <h3 className="text-xl font-semibold">Accommodation</h3>
            </div>
            <div className="space-y-2">
              <p className="font-medium">{itinerary.chosen.hotel.hotel_name}</p>
              <p className="text-sm text-gray-600">Type: {itinerary.chosen.hotel.hotel_type}</p>
              <p className="text-sm text-gray-600">Rating: {itinerary.chosen.hotel.rating}/5</p>
              <p className="text-sm text-gray-600">
                Amenities: {itinerary.chosen.hotel.amenities?.join(', ')}
              </p>
              <p className="text-lg font-semibold text-indigo-600">
                ₹{itinerary.chosen.hotel.total_cost?.toLocaleString()}
              </p>
            </div>
          </div>
        )}
      </div>

      {/* Day-by-Day Plan */}
      <div className="bg-white rounded-lg shadow-lg">
        <div className="p-6 border-b">
          <h3 className="text-xl font-semibold flex items-center">
            <Calendar className="h-6 w-6 text-indigo-600 mr-3" />
            Day-by-Day Plan
          </h3>
        </div>
        
        {itinerary.day_plan?.map((day, index) => (
          <div key={index} className="border-b last:border-b-0">
            <button
              onClick={() => toggleDayExpansion(index)}
              className="w-full p-6 text-left hover:bg-gray-50 transition-colors"
            >
              <div className="flex justify-between items-center">
                <div>
                  <h4 className="text-lg font-medium">
                    Day {day.day_number} - {new Date(day.date).toLocaleDateString()}
                  </h4>
                  <p className="text-sm text-gray-600 mt-1">
                    {day.spots?.length || 0} attractions planned
                  </p>
                </div>
                {expandedDays[index] ? (
                  <ChevronUp className="h-5 w-5 text-gray-400" />
                ) : (
                  <ChevronDown className="h-5 w-5 text-gray-400" />
                )}
              </div>
            </button>
            
            {expandedDays[index] && (
              <div className="px-6 pb-6">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  {/* Morning */}
                  <div>
                    <h5 className="font-medium text-gray-700 mb-2">Morning</h5>
                    {day.morning?.map((spot, spotIndex) => (
                      <div key={spotIndex} className="bg-yellow-50 p-3 rounded-lg mb-2">
                        <div className="flex items-start">
                          <Camera size={16} className="mt-1 mr-2 text-yellow-600" />
                          <div>
                            <p className="font-medium text-sm">{spot.name}</p>
                            <p className="text-xs text-gray-600">
                              Entry: ₹{spot.entry_fee} | Rating: {spot.rating}/5
                            </p>
                            <p className="text-xs text-gray-500 mt-1">
                              {spot.activities?.join(', ')}
                            </p>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>

                  {/* Afternoon */}
                  <div>
                    <h5 className="font-medium text-gray-700 mb-2">Afternoon</h5>
                    {day.afternoon?.map((spot, spotIndex) => (
                      <div key={spotIndex} className="bg-orange-50 p-3 rounded-lg mb-2">
                        <div className="flex items-start">
                          <Camera size={16} className="mt-1 mr-2 text-orange-600" />
                          <div>
                            <p className="font-medium text-sm">{spot.name}</p>
                            <p className="text-xs text-gray-600">
                              Entry: ₹{spot.entry_fee} | Rating: {spot.rating}/5
                            </p>
                            <p className="text-xs text-gray-500 mt-1">
                              {spot.activities?.join(', ')}
                            </p>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>

                  {/* Evening */}
                  <div>
                    <h5 className="font-medium text-gray-700 mb-2">Evening</h5>
                    {day.evening?.map((spot, spotIndex) => (
                      <div key={spotIndex} className="bg-purple-50 p-3 rounded-lg mb-2">
                        <div className="flex items-start">
                          <Camera size={16} className="mt-1 mr-2 text-purple-600" />
                          <div>
                            <p className="font-medium text-sm">{spot.name}</p>
                            <p className="text-xs text-gray-600">
                              Entry: ₹{spot.entry_fee} | Rating: {spot.rating}/5
                            </p>
                            <p className="text-xs text-gray-500 mt-1">
                              {spot.activities?.join(', ')}
                            </p>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
                
                <div className="mt-4 p-3 bg-gray-50 rounded-lg">
                  <p className="text-sm text-gray-600">
                    <strong>Accommodation:</strong> {day.accommodation}
                  </p>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Alternatives */}
      {itinerary.alternatives && (
        <div className="bg-white rounded-lg shadow-lg p-6">
          <h3 className="text-xl font-semibold mb-4">Alternative Options</h3>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {/* Alternative Vehicles */}
            {itinerary.alternatives.vehicles?.length > 0 && (
              <div>
                <h4 className="font-medium mb-3 flex items-center">
                  <Car size={16} className="mr-2 text-indigo-600" />
                  Vehicles
                </h4>
                <div className="space-y-2">
                  {itinerary.alternatives.vehicles.slice(0, 3).map((vehicle, index) => (
                    <div key={index} className="border rounded-lg p-3 text-sm">
                      <p className="font-medium">{vehicle.vehicle_type}</p>
                      <p className="text-gray-600">₹{vehicle.total_cost?.toLocaleString()}</p>
                      <p className="text-gray-500">Rating: {vehicle.rating}/5</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Alternative Hotels */}
            {itinerary.alternatives.hotels?.length > 0 && (
              <div>
                <h4 className="font-medium mb-3 flex items-center">
                  <Home size={16} className="mr-2 text-indigo-600" />
                  Hotels
                </h4>
                <div className="space-y-2">
                  {itinerary.alternatives.hotels.slice(0, 3).map((hotel, index) => (
                    <div key={index} className="border rounded-lg p-3 text-sm">
                      <p className="font-medium">{hotel.hotel_name}</p>
                      <p className="text-gray-600">₹{hotel.total_cost?.toLocaleString()}</p>
                      <p className="text-gray-500">Rating: {hotel.rating}/5</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Alternative Spots */}
            {itinerary.alternatives.spots?.length > 0 && (
              <div>
                <h4 className="font-medium mb-3 flex items-center">
                  <Camera size={16} className="mr-2 text-indigo-600" />
                  Attractions
                </h4>
                <div className="space-y-2">
                  {itinerary.alternatives.spots.slice(0, 3).map((spot, index) => (
                    <div key={index} className="border rounded-lg p-3 text-sm">
                      <p className="font-medium">{spot.name}</p>
                      <p className="text-gray-600">₹{spot.entry_fee}</p>
                      <p className="text-gray-500">Rating: {spot.rating}/5</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* AI Narration */}
      {itinerary.narration?.message_markdown && (
        <div className="bg-white rounded-lg shadow-lg p-6">
          <h3 className="text-xl font-semibold mb-4">Trip Summary</h3>
          <div className="prose prose-indigo max-w-none">
            <ReactMarkdown>{itinerary.narration.message_markdown}</ReactMarkdown>
          </div>
        </div>
      )}
    </div>
  );
};

export default ItineraryViewer;
