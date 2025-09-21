Trav with AI — Solution Architecture (Using user-provided CSV data sources)

Purpose
-------
This document is a single, self-contained plain-text solution architecture intended to be consumed by an automation agent to implement the Trav with AI / RoamAI prototype using the CSV files you already have. It focuses on the system design, UI and backend responsibilities, data ingestion from *existing CSV files* (no generated mock data), prompt templates, APIs, folder layout, and operational checks the agent must perform.

Important constraint
-------------------
Use the user's CSV files as the single source of truth for vehicles, hotels, availability and tourism spots. Do not generate or substitute new CSV data. The agent must programmatically inspect and validate these CSVs on startup and report mismatches.

Assumptions
-----------
- The agent will be given a folder path containing CSV files (e.g. /data or /mnt/data). Example expected filenames (case-insensitive): vehicles_details.csv, hotels_booking.csv, hotels_availability.csv, tourism_spot.csv. If filenames differ, the agent should discover CSVs and attempt to map them by column semantics.
- CSV files may contain minor format variations (extra columns, slightly different column names). The architecture includes robust mapping & validation.
- No personal user PII will be stored unless the user opts-in later.

Deliverable
-----------
A plain-text architecture that the agent can save as a `.txt` and feed to builders. This document is that artifact.

Contents
--------
1. High-level overview
2. Data ingestion & validation (detailed) — how to use your CSVs
3. Data model & mapping rules to canonical schema
4. Backend design (modules & APIs)
5. Planner engine (matching & scoring)
6. AI orchestration & prompt contracts
7. Frontend UI requirements
8. Session state / persistence
9. Security, logging & testing
10. File/folder layout and run instructions for the agent
11. Minimal MVP checklist and next steps


1) High-level overview
----------------------
- The system is a web prototype with a React frontend and Python FastAPI backend.
- The backend loads and indexes user CSVs at startup (or admin trigger), exposes REST endpoints for chat and itinerary, and calls an LLM to parse free-text and generate user-friendly narrative. All availability and cost calculations are performed deterministically in backend logic using CSV data.
- Frontend offers a "Try RoamAI" chat interface, an itinerary viewer, and quick-reply actions to modify constraints.


2) Data ingestion & validation (how the agent must handle user CSVs)
------------------------------------------------------------------
Agent responsibilities when given CSV files:

A. Discovery
- List CSV files in configured data folder.
- Attempt to map each CSV by name: exact match first (case-insensitive), then fuzzy match using keywords ("vehicle", "vehicles", "car", "transport" -> vehicles; "hotel" -> hotels; "availability" -> hotels_availability; "tourism", "spot", "places" -> tourism_spot).
- If mapping ambiguous, write a JSON report of discovered files and candidate mapping and save to `/tmp/csv_mapping_report.json` (agent must not ask user interactively). Continue using the best guess mapping.

B. Schema inspection
- For each mapped CSV file, read the first 1000 rows using pandas (use `pd.read_csv(filepath, nrows=1000, dtype=str)` to avoid parsing errors).
- Produce a per-file schema report (CSV -> columns, inferred types, sample values) and save to `/tmp/csv_schema_report.json`.
- Required sample fields the agent attempts to detect per CSV: see canonical schema in section 3.

C. Canonical mapping & normalization
- The agent creates a canonical column map for each file using heuristics:
  - Normalize: strip spaces, lower-case column names, replace `-` and `.` with `_`.
  - Common synonyms mapping rules (examples):
    - vehicle_number <- [vehicle_number, vehicle_no, reg_no, reg_number, registration]
    - vehicle_type <- [vehicle_type, type]
    - number_of_seats <- [seats, number_of_seats, seat_count]
    - budget_per_day <- [budget_per_day, price_per_day, rent_per_day]
    - budget_per_km <- [budget_per_km, fare_per_km]
    - booked_dates <- [booked_dates, unavailable_dates, occupied_dates]
    - place_available / place <- [place, city, location, area]

D. Data type conversion rules
- Dates: attempt to parse common date formats. Use `dateutil.parser.parse` as fallback. Parse `booked_dates` fields into list of date ranges (if string contains ranges, e.g. "2025-10-10:2025-10-13" or "2025/10/10 - 2025/10/13").
- Numbers: strip currency symbols and thousands separators before casting to float.
- Lists: split by commas for multiple-values columns (amenities, activities, booked_dates when stored as comma-separated entries).

E. Validation rules
- Required critical fields (if not present, flag severity):
  - vehicles: at least one of {vehicle_number or id}, vehicle_type, number_of_seats, place_available
  - hotels: hotel_id or hotel_name, place, type_of_hotel
  - hotels_availability: hotel_id (or matching key), rooms_availability, availability_date
  - tourism_spot: spot_id or name, place, entry_ticket (if missing assume 0 but flag)
- If critical fields missing, agent must still proceed but mark the items as "incomplete data" in the schema report.

F. Persist normalized CSVs
- After mapping and normalization, save cleaned CSVs to a local ingestion folder: `/data/normalized/vehicles.csv`, `/data/normalized/hotels.csv`, `/data/normalized/hotels_availability.csv`, `/data/normalized/tourism_spots.csv`.
- Save the mapping file `/data/normalized/mapping.json` for reproducibility.

G. Report
- Save a machine-readable report summarizing mapping, missing fields, and normalization steps to `/tmp/csv_ingest_report.json` and human-readable log to `/tmp/csv_ingest_report.txt`.


3) Canonical data model & mapping rules
--------------------------------------
Provide the canonical field names the planner, orchestration, and UI expect. Agent should map user CSV columns to these canonical names.

A. Vehicles canonical schema (vehicles.csv)
- vehicle_id (string)  // mapped from vehicle_number/reg_no
- vehicle_type (string)  // e.g., SUV, Sedan, Bike, Tempo
- seats (int)
- budget_per_day (float, optional)
- budget_per_km (float, optional)
- booked_ranges ([{start:YYYY-MM-DD, end:YYYY-MM-DD}], optional)
- place (string)
- rating (float, optional)
- notes (string, optional)

B. Hotels canonical schema (hotels.csv)
- hotel_id (string)
- hotel_name (string)
- place (string)
- address (string, optional)
- pincode (string, optional)
- hotel_type (string)  // Dorm, Hotel, Resort, Camp
- amenities ([string])
- rating (float, optional)
- base_price_per_night (float, optional)

C. Hotel availability canonical schema (hotels_availability.csv)
- hotel_id (string)
- available_rooms (int)
- head_count_per_room (int, optional)
- availability_range: {start:YYYY-MM-DD,end:YYYY-MM-DD} or list of ranges
- price_override_per_night (float, optional)

D. Tourism spot canonical schema (tourism_spots.csv)
- spot_id (string)
- name (string)
- place (string)
- entry_fee (float)
- activities ([string])
- rating (float, optional)
- open_hours (string, optional)

E. Matching keys
- hotels_availability.hotel_id must map to hotels.hotel_id. If no hotel_id exists, agent must attempt to match on (hotel_name + place) fuzzy joining and note confidence.


4) Backend design (modules & APIs)
----------------------------------
This repeats and expands the earlier architecture but with explicit CSV usage instructions.

A. Modules
- csv_ingest.py — performs discovery, mapping, normalization, writes normalized CSVs and reports.
- data_service.py — loads normalized CSVs into memory and provides query functions. Also exposes an import_to_db() if persistence is required.
- planner.py — deterministic planner and scorer that uses data_service APIs.
- ai_orchestrator.py — builds prompts, calls LLM for parsing & narration, validates outputs.
- api/chat.py — chat endpoints and session management.
- api/itinerary.py — endpoints for retrieving & modifying itineraries.
- schemas.py — pydantic models for canonical data structures.
- db_models.py — optional SQLAlchemy models to persist normalized data and sessions.

B. Key API endpoints (contract)
- POST /api/admin/load-csv
  - payload: { folder_path: "/path/to/user/csvs", force_reload: boolean }
  - behavior: agent runs csv_ingest against folder_path and returns the `/tmp/csv_ingest_report.json` and normalized file paths.
- POST /api/chat/start
  - returns session_id
- POST /api/chat/message
  - payload: { session_id, message }
  - returns assistant reply and optional structured_fields and status (awaiting_clarification or itinerary_ready)
- GET /api/itinerary/{session_id}
  - returns canonical itinerary JSON and the `alternatives` arrays
- POST /api/itinerary/modify
  - payload: { session_id, modifications } // e.g., { budget_per_person: 3500 }
  - returns updated itinerary

C. CSV-loading behavior
- On startup, backend loads normalized CSVs from `/data/normalized`. If not present, agent can call `/api/admin/load-csv`.
- The data_service must index by `place` (case-insensitive) and precompute quick lookups for seat availability and hotel availability over date ranges.


5) Planner engine (matching & scoring) — specifics for agent
----------------------------------------------------------
Implement planner functions using canonical data.

Core functions (signatures):
- match_vehicles(destination, start_date, end_date, pax_total, budget_per_person) -> [candidate_vehicle_objects]
- match_hotels(destination, start_date, end_date, pax_total, budget_per_person) -> [candidate_hotel_objects]
- match_spots(destination, start_date, end_date, preferences, max_per_day) -> [spot_schedule]
- generate_itinerary(structured_input) -> {chosen: {...}, alternatives: {...}, estimated_total_cost: number, day_plan: [...]}

Scoring heuristics (exact weights are left to agent defaults):
- cost_fit_score = 1 - abs(estimated_cost - user_budget)/user_budget
- availability_score = binary (1 or 0) for full coverage; partial coverage reduces score
- rating_score = normalized rating / 5 * weight
- amenities/activity_match_score = fraction of preferences matched
- final_score = weighted sum: 0.4*cost_fit + 0.25*availability + 0.2*rating + 0.15*activity_match

Important: All availability checks are authoritative: planner must ensure candidate vehicles/hotels are actually available for the full date range (using the parsed booked_ranges and hotel availability ranges from normalized CSVs).


6) AI orchestration & prompt contracts (how to use LLMs safely)
----------------------------------------------------------------
Agent must use LLMs only for:
- parsing free-text into structured fields (destination, dates, pax, budget, preferences)
- generating clarifying follow-ups when fields missing
- producing human-friendly itinerary narration and explanations for choices/alternatives

Agent must NOT trust LLM for availability checks, numeric math, or inventing options not found in CSVs. Always re-check LLM outputs against planner outputs.

Prompt template examples (agent will include them verbatim in code):

Parsing prompt (system + user):
SYSTEM: You are RoamAI Parser. Extract these fields from the user text EXACTLY in JSON only: {destination, start_date, end_date, nights, pax_total, budget_per_person, preferences, must_haves, travel_mode_preference}. Use ISO dates (YYYY-MM-DD) or null. If ambiguous, set field to null.
USER: "{user_text}"

Clarification prompt (when fields missing):
SYSTEM: You are RoamAI. The user message lacks critical fields: {list_missing}. Ask a single, focused clarifying question. Also return a JSON array of quick_replies (3 suggestions) where applicable.

Itinerary narration prompt (final render):
SYSTEM: You are RoamAI. Given the structured itinerary JSON that follows (STRUCTURED_ITINERARY), produce:
1) A short 2-line summary
2) Day-by-day schedule (morning/afternoon/evening)
3) Alternatives for vehicle, hotel, and top 3 spot swaps with single-line reasons
Return a JSON object with keys: {summary, days, alternatives, estimated_total_cost, message_markdown}.

Agent must set the LLM temperature to a low value (<=0.3) for parsing and to moderate (0.3-0.6) for narration. Agent must validate JSON output schema strictly, and if the LLM returns invalid JSON, call it once more with a "Fix the JSON format" instruction. If still invalid, fallback to asking the user a clarifying question.


7) Frontend UI requirements (for the agent to implement)
------------------------------------------------------
- Landing page with "Try RoamAI" CTA
- Chat drawer/modal: message list, input box, quick-reply chips (from LLM quick_replies), show parsed trip summary with edit buttons
- Itinerary viewer: summary card, day-by-day expanders, alternatives panel per choice, swap buttons that call backend modify endpoint
- Admin page (hidden or behind debug toggle): CSV ingestion status, latest `/tmp/csv_ingest_report.txt`, model settings (temp, model selection)

UX specifics:
- Show clear warnings for any itinerary piece derived from incomplete CSV data ("hotel availability unknown — data missing").
- When user accepts an alternative, call `/api/itinerary/modify` to re-run planner and persist snapshot.


8) Session state & persistence
------------------------------
Canonical session JSON structure stored in DB or disk:
{
  session_id: "sess_xxx",
  collected: {destination, start_date, end_date, nights, pax_total, budget_per_person, preferences, raw_user_text},
  decisions: {vehicle_choice, hotel_choice, spots_choice},
  alternatives: {vehicles:[], hotels:[], spots:[]},
  history: [{role,message,timestamp}],
  status: "awaiting_clarification" | "itinerary_ready" | "awaiting_user_action"
}

Persistence options:
- For prototype: save session JSON files to `/data/sessions/{session_id}.json`.
- For production: use Postgres table `sessions` + `conversations`.


9) Security, logging & testing
-----------------------------
Security:
- LLM API keys are server-side env vars, never present in frontend.
- Use HTTPS.

Logging:
- Log LLM prompts/outputs with redaction of any API keys.
- Log CSV mapping & ingest reports to `/tmp` for debugging.

Testing:
- Unit tests for csv_ingest normalization with a variety of real CSV edge-cases.
- Planner unit tests: availability & scoring.
- Integration tests (mock LLM responses) for parse -> planner -> response pipeline.


10) File / folder layout & agent run instructions
------------------------------------------------
Expected repository layout the agent should create:

trav-with-ai/
├─ backend/
│  ├─ app/
│  │  ├─ main.py
│  │  ├─ api/
│  │  │  ├─ chat.py
│  │  │  └─ admin.py
│  │  ├─ services/
│  │  │  ├─ csv_ingest.py
│  │  │  ├─ data_service.py
│  │  │  ├─ planner.py
│  │  │  └─ ai_orchestrator.py
│  │  ├─ models/
│  │  │  ├─ schemas.py
│  │  │  └─ db_models.py
│  │  ├─ utils/
│  │  │  └─ date_utils.py
│  ├─ requirements.txt
├─ frontend/
│  ├─ src/
│  │  ├─ App.jsx
│  │  └─ components/ChatDrawer.jsx
├─ data/
│  ├─ user_csvs/  <-- AGENT: place the user's CSV files here or point to the provided folder_path
│  ├─ normalized/  <-- agent writes normalized CSVs here
│  ├─ sessions/    <-- session JSON files
└─ docker-compose.yml

Agent run steps (initial):
1. Place user CSVs into `data/user_csvs/` or set environment `CSV_FOLDER_PATH` to their folder.
2. Run backend: `python backend/app/main.py` or `docker-compose up --build`.
3. Call POST /api/admin/load-csv with { folder_path: "/path/to/user/csvs", force_reload: true }.
4. Inspect `/tmp/csv_ingest_report.txt` and `/tmp/csv_schema_report.json` for warnings.
5. Start frontend and open the UI.


11) Minimal MVP checklist & agent next steps
-------------------------------------------
(Agent should implement these in order without requiring further clarification)

A. CSV ingestion & normalization
- Implement csv_ingest.py with discovery, mapping, validation and normalized outputs.
- Save ingestion reports.

B. Data service & planner
- Implement data_service to load normalized CSVs and provide queries.
- Implement planner functions to pick vehicles/hotels/spots and produce itinerary JSON.

C. AI orchestrator (parsing & narration)
- Implement LLM call wrappers for parsing and narration with strict JSON schema validation. Use low temperature for parsing.

D. Backend API & session management
- Implement chat start, message and itinerary endpoints.

E. Frontend UI
- Implement Chat Drawer and Itinerary viewer with swap/modify buttons.

F. End-to-end test
- Run a scenario: user text -> parsed fields -> itinerary produced -> modify budget -> re-plan.


12) Edge cases & fallback behaviors (mandatory)
----------------------------------------------
- Missing hotel availability data: planner should mark hotels as "availability_unknown" and include alternatives that have availability data.
- Missing price fields: treat price as unknown and place item into "cost_estimate_required" with conservative defaults (agent should record these decisions in the session and flag to user).
- Fuzzy matches: when join keys are fuzzy, include a confidence score and expose the associated potential matches in the UI.
- Corrupt CSV rows: skip and record row index in the ingest report.


13) Final notes for the agent
-----------------------------
- Use the user's CSVs; do not create mock datasets. If a request requires test data, the agent should operate on subsets of provided CSVs or synthetic tests that are explicitly flagged as synthetic in the logs.
- Keep LLM usage limited to parsing & narration. All business-critical logic (availability, price, seat counts) must be computed from CSVs.
- Produce the normalization and mapping reports at ingest time — the downstream builder will use those to debug issues.


--- END ---

