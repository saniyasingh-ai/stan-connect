# Stan Connect

AI-powered platform helping emerging content creators discover, connect, and collaborate with nearby creators.

## Tech Stack (Hackathon MVP)

- **Frontend:** React + Vite + Tailwind CSS + Leaflet (OpenStreetMap)
- **Backend:** FastAPI (Python) + SQLite
- **AI (Milestone 2):** Google Gemini API (`google-genai`)

## Project Structure

- `backend/` — FastAPI server, SQLite models, location helpers, and API routes
- `frontend/` — React + Vite web application and map/discovery UI
- `.env.example` — Safe template for environment variables (copy to `backend/.env` locally)

## Safety & Privacy Notes

- Creator locations are stored and displayed at the **city / locality level** only (never exact home addresses or live GPS).
- Never commit `.env` files or real API keys.
