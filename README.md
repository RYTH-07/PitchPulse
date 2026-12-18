# Clear Air Window

## Run locally (PowerShell, from this folder)
    $env:OPENAQ_API_KEY="your key"
    python backend/run_local.py      # terminal 1: API on port 8000
    cd frontend; npm install; npm run dev   # terminal 2 (remove VITE_API_URL from frontend/.env)

## Test the rules
    cd backend; python -m unittest discover -s tests -t .

## Deploy (needs a working AWS account)
    sam build --use-container
    sam deploy --guided
Enter the OpenAQ key when asked and accept that the API Function URL has no auth (public, read-only).
Put the ApiUrl output in frontend/.env as VITE_API_URL=...
Data is fetched on demand for any location. EventBridge refreshes areas searched in the last 3 hours.
Grounds and place names: © OpenStreetMap contributors (Overpass, Nominatim). Readings: OpenAQ.

## AI tools used
List every one your team used (required by the hackathon).
