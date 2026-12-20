# PitchPulse

Where should our cricket team practise today? PitchPulse compares nearby grounds by PM2.5 from the closest
air-quality stations, and says so plainly when it does not have enough data to decide.

**Live app:** add the Amplify link here.

## The problem

A captain picks a ground by guessing. Air-quality stations are sparse, so one ground may have a station next door
while another only has a distant or hours-old reading. PitchPulse turns that into a clear answer for any location in India.

## How it decides

- Every ground is matched to the nearest station with a recent PM2.5 reading.
- Confidence comes from distance (high within 3 km, medium within 6 km, otherwise low) and age (readings over 2 hours old are flagged as stale).
- Ranking: lowest PM2.5 among readings we can rely on. A cleaner but less reliable ground is shown as "Cleaner, but less certain", never as the winner.
- If the best reliable air is unhealthy, the headline is "Not a good time to practise".
- Grounds that share one sensor are marked as tied, because the air data cannot separate them.
- Activity profiles (casual, nets, match, fitness, juniors) apply stricter or looser limits, and a 48-hour forecast suggests a best time.

## AWS services

| Service | Use |
|---|---|
| Lambda (Python 3.13) | API and scheduled refresh |
| Lambda Function URL | Public read-only API |
| DynamoDB (with TTL) | Cache for grounds, readings and place searches |
| EventBridge | Refreshes recently searched areas every 30 minutes |
| Amazon Location Service | Ground search (Places) and the map (Maps) |
| Amplify Hosting | The React frontend |
| SAM / CloudFormation | Infrastructure as code (`template.yaml`) |

Other data: OpenAQ (air-quality readings), Open-Meteo (forecast).

## Run locally (PowerShell, from the repo root)

    $env:OPENAQ_API_KEY="your key"
    python backend/run_local.py          # API on http://localhost:8000
    cd frontend; npm install; npm run dev

Copy `frontend/.env.example` to `frontend/.env.local`. Set `VITE_API_URL` to your API URL, and `VITE_LOCATION_API_KEY` to an
Amazon Location API key restricted to your site's domain. Without the map key the app works and hides the map.

## Test

    cd backend; python -m unittest discover -s tests -t .

## Deploy

    sam build --use-container
    sam deploy --guided

Enter the OpenAQ key when asked. Put the `ApiUrl` output in the Amplify environment variable `VITE_API_URL`.

## Limits we know about

- Station coverage varies by city, and a reading describes the station, not the pitch itself.
- Category bands follow the US EPA PM2.5 scale.
- The ground list depends on Amazon Location's place data, so some local grounds may be missing.

## AI tools used

Claude (Anthropic) and Perplexity. Add any other tool your team used.

Data: OpenAQ, Open-Meteo, Amazon Location Service. Fallback place data: © OpenStreetMap contributors.
