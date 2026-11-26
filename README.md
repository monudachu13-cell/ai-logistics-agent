# RouteCast AI — Smart Logistics & Weather Agent

RouteCast AI is a Python-based logistics assistant powered by the Google GenAI SDK, OSRM routing, and Open-Meteo weather APIs. It calculates road distances, estimates shipping costs in INR, translates live weather codes into plain English, and provides transit delay advisories with automatic fallback resilience.

## Features
- **Live Route & Cost Estimation:** Calculates driving distance between cities via OSRM and computes shipping costs in INR based on distance and package weight.
- **Destination Weather & Advisories:** Fetches live destination temperature, wind speed, and WMO weather descriptions from Open-Meteo, flagging potential rain, storm, or fog transit advisories.
- **Fault-Tolerant Fallback:** Automatically switches to a local calculation summary if the Gemini API is temporarily unavailable or times out.
- **Interactive CLI with Validation:** Prompts for origin, destination, and positive package weight with input validation.

## Project Structure
- `main.py` — Gemini AI orchestration, retry/fallback handling, weather advisories, and CLI input validation.
- `tools.py` — Geocoding, OSRM route distance calculation, Open-Meteo weather lookup, and INR cost estimation.
- `requirements.txt` — Python dependencies.

## Setup & Usage

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt