# Travel AI - Intelligent Travel Itinerary Planner 🌍

An AI-powered travel planning application that generates personalized travel itineraries based on your CSV data using Google Gemini AI.

## ✨ Features

- 🤖 **AI-Powered Chat Interface** - Natural language conversation for trip planning
- 📊 **CSV Data Processing** - Smart ingestion of vehicles, hotels, and tourism data  
- 🗓️ **Intelligent Itinerary Generation** - Budget-aware trip planning with alternatives
- 🏨 **Real-time Availability** - Check hotel availability from your data
- 🚗 **Vehicle Matching** - Find suitable transportation options
- 🎯 **Location-based Recommendations** - Tourism spots based on your preferences
- 👨‍💼 **Admin Panel** - Data management and system monitoring
- **Intelligent Matching**: Advanced scoring algorithms for vehicles, hotels, and attractions
- **Budget Optimization**: Cost-aware planning within your specified budget
- **Interactive Chat Interface**: Natural conversation flow for trip planning
- **Real-time Availability**: Checks actual availability from your data
- **Alternative Options**: Provides multiple choices for every component

## Architecture

The system follows a microservices architecture with:

- **Backend**: FastAPI with Python services
- **Frontend**: React with Tailwind CSS
- **Data Processing**: Pandas-based CSV ingestion and normalization
- **AI Integration**: OpenAI API for natural language understanding
- **Session Management**: File-based session persistence

## Quick Start

### Prerequisites

- Python 3.8+
- Node.js 16+
- OpenAI API Key

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create environment file:
```bash
cp .env.template .env
```

4. Edit `.env` and add your OpenAI API key:
```
OPENAI_API_KEY=your_openai_api_key_here
```

5. Start the backend server:
```bash
python -m app.main
```

The backend will be available at `http://localhost:8000`

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm start
```

The frontend will be available at `http://localhost:3000`

## Data Setup

### CSV File Requirements

Place your CSV files in the root directory with the following expected formats:

#### 1. Vehicles (`vehicles_details.csv`)
```csv
vehicle_number,vehicle_type,number_of_seats,budget_per_day,booked_dates,place_available,rating
WAY001,SUV,7,2551,Available,Wayanad,3.9
WAY002,Rental Bike,2,1177,2025-11-26 to 2025-11-27,Wayanad,4.4
```

#### 2. Hotels (`hotels_booking.csv`)
```csv
hotel_id,hotel_name,place,address,pincode,type_of_hotel,amenities,rating
H001,Golden Resort,Wayanad,"342, Kalpetta, Wayanad",673575,Boutique Hotel,"Camp Fire, Gym, Room Service",3.2
```

#### 3. Hotel Availability (`hotels_availability.csv`)
```csv
hotel_id,rooms_available,head_count,availability_date,price_per_room_per_night
H001,18,1,2025-10-22 to 2025-11-11,2890
```

#### 4. Tourism Spots (`tourism_spot.csv`)
```csv
name,place,entry_ticket,activities_available,rating
Chembra Peak,Wayanad,200,"Trekking, Photography, Nature Walk",4.7
```

### Loading Data

1. Open the application at `http://localhost:3000`
2. Go to the Admin panel
3. Enter the path to your CSV files (e.g., `D:\personal works\Travel_AI`)
4. Click "Load Data"
5. Wait for processing to complete

## Usage

### 1. Start a Conversation
- Click "Try RoamAI" on the landing page
- The system will start a new chat session

### 2. Provide Trip Details
Tell RoamAI about your trip using natural language:
```
"I want to visit Wayanad for 3 days with 4 people. My budget is 5000 per person. I love trekking and photography."
```

### 3. Review Your Itinerary
- The system will generate a complete itinerary
- View day-by-day plans, costs, and alternatives
- Modify budget or preferences as needed

## API Endpoints

### Admin Endpoints
- `POST /api/admin/load-csv` - Load CSV data
- `GET /api/admin/status` - System status
- `GET /api/admin/reports/ingest` - Data processing report

### Chat Endpoints
- `POST /api/chat/start` - Start new session
- `POST /api/chat/message` - Send message
- `GET /api/chat/itinerary/{session_id}` - Get itinerary
- `POST /api/chat/itinerary/modify` - Modify itinerary

## System Requirements

### Minimum Requirements
- 4GB RAM
- 2GB free disk space
- Internet connection (for AI features)

### Recommended Requirements
- 8GB RAM
- 5GB free disk space
- SSD storage for better performance

## Troubleshooting

### Common Issues

1. **"System not ready" error**
   - Ensure CSV data is loaded via Admin panel
   - Check that all required CSV files are present

2. **"Failed to start chat" error**
   - Verify OpenAI API key is set correctly
   - Check backend server is running

3. **No itinerary generated**
   - Ensure all required fields are provided (destination, dates, people, budget)
   - Check data availability for the requested destination

### Log Files

- Backend logs: Console output from the Python server
- Ingestion reports: `tmp/csv_ingest_report.txt`
- Schema reports: `tmp/csv_schema_report.json`

## Data Privacy

- All data processing happens locally
- No CSV data is sent to external services
- Only natural language text is sent to OpenAI for processing
- Session data is stored locally in the `data/sessions/` directory

## Development

### Project Structure
```
Travel_AI/
├── backend/
│   ├── app/
│   │   ├── api/          # API endpoints
│   │   ├── services/     # Business logic
│   │   ├── models/       # Data models
│   │   └── main.py       # FastAPI app
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/   # React components
│   │   └── App.jsx       # Main app
│   └── package.json
├── data/
│   ├── user_csvs/        # Original CSV files
│   ├── normalized/       # Processed CSV files
│   └── sessions/         # User sessions
└── tmp/                  # Reports and logs
```

### Adding New Features

1. **Backend**: Add new endpoints in `backend/app/api/`
2. **Frontend**: Add new components in `frontend/src/components/`
3. **Data Processing**: Extend `csv_ingest.py` for new data types
4. **AI Integration**: Modify `ai_orchestrator.py` for new prompts

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For support and questions:
- Check the troubleshooting section above
- Review log files for error details
- Ensure all dependencies are properly installed

---

**Note**: This system is designed to work with your own data sources. Do not use generated or mock data for production use.
