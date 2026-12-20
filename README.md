# PitchPulse

Where should our cricket team practise today? PitchPulse compares nearby grounds by PM2.5 from the closest air-quality stations across India, and says so plainly when it does not have enough reliable data to decide.

**Live app:** https://pitchpulse.amplify.app
**Demo video:** *https://youtu.be/8jkZkKo8rpY?si=_lMj-8F_JCzcNqJH*

---

## The Problem

A captain picks a ground by guessing. Air-quality monitoring stations are sparse and unevenly maintained, so one ground may have an active station next door while another only has a distant or hours-old reading. PitchPulse turns raw sensor feeds into an honest, mobile-first decision for any location in India.

## How It Decides

- **Station matching:** Every discovered ground is matched to the nearest monitoring station with an available PM2.5 reading, using exact ground-to-station distance rather than city-center approximations.
- **Confidence and freshness guardrails:** Confidence is calculated from station distance (high within 3 km, medium within 6 km, low beyond 6 km) and reading age (readings older than 2 hours are flagged as stale).
- **Honest ranking:** Ranks by lowest PM2.5 among reliable readings. A cleaner ground backed by stale or distant data is shown as *"Cleaner, but less certain"*, never promoted as the top pick.
- **Unhealthy air warning:** If the best reliable reading exceeds safe thresholds, the headline clearly warns *"Not a good time to practise"*.
- **Tied sensors:** Grounds sharing the same nearest monitoring station are explicitly marked as tied, because the sensor data cannot distinguish between them.
- **Activity profiles and 48-hour forecast:** Supports five activity intensity profiles (`casual`, `nets`, `match`, `fitness`, `juniors`) with tailored exposure limits, alongside a 48-hour forecast recommending the cleanest practice window.

## Project Structure

```text
PitchPulse/
├── backend/
│   ├── api_lambda.py           # Public Lambda Function URL handler (?q=, ?lat=&lon=, ?forecast=1)
│   ├── ingest_lambda.py        # Scheduled EventBridge refresh for cached areas
│   ├── run_local.py            # Local development server (http://localhost:8000)
│   ├── data_logic/
│   │   ├── places.py           # Amazon Location Service (geo-places) + OSM fallback
│   │   ├── openaq.py           # OpenAQ v3 station & PM2.5 ingestion
│   │   ├── scoring.py          # Distance, freshness, confidence, and tie ranking rules
│   │   ├── profiles.py         # Activity profile thresholds (casual, nets, match, fitness, juniors)
│   │   ├── forecast.py         # 48-hour best-window forecast logic
│   │   ├── conditions.py       # Current weather & environmental context
│   │   ├── explain.py          # Plain-English verdict explanations
│   │   ├── comparison.py       # Ground-to-ground comparison engine
│   │   ├── cache.py            # DynamoDB TTL cache helpers
│   │   └── rules.py            # Geospatial distance and US EPA PM2.5 band rules
│   └── tests/                  # Unit tests for scoring, profiles, forecast, places, and OpenAQ
├── frontend/
│   ├── src/
│   │   ├── components/         # Mobile-first UI (Landing, ProfilePicker, Verdict, Forecast, StationMap, AirRing, Freshness, Explain, Conditions)
│   │   ├── hooks/              # Custom hooks (useGrounds, useReadings, usePlaceSearch, useProfile, useForecast)
│   │   └── lib/                # API client, air-quality scales, and profile definitions
│   └── .env.example            # Frontend environment variable template
└── template.yaml               # AWS SAM / CloudFormation infrastructure template
```

## AWS Architecture and Services (ap-south-1)

| Service | Use |
|---|---|
| AWS Lambda (Python 3.13) | Public read-only API handler (`Api`) and scheduled refresh worker (`Ingest`) |
| Lambda Function URL | Public HTTPS endpoint with CORS configured for the frontend |
| Amazon DynamoDB (with TTL) | Low-latency cache for discovered grounds, station readings, and place searches |
| Amazon EventBridge | Scheduled rule refreshing recently searched areas every 30 minutes |
| Amazon Location Service | Place and ground discovery (geo-places with India `BiasPosition`) and interactive vector maps (geo-maps) |
| AWS Amplify Hosting | Continuous CI/CD hosting for the React + Vite frontend (`main` branch) |
| AWS SAM / CloudFormation | Infrastructure as code (`template.yaml`) with scoped IAM execution policies |

**External data sources:** OpenAQ v3 (real-time PM2.5 sensor readings), Open-Meteo (48-hour forecast and conditions).

## Run Locally

All commands are PowerShell, run from the repo root.

### 1. Backend API

```powershell
$env:OPENAQ_API_KEY="your_openaq_v3_key"
python backend/run_local.py          # Starts local API on http://localhost:8000
```

### 2. Frontend App

Copy `frontend/.env.example` to `frontend/.env.local` and configure:

- `VITE_API_URL`: your local (`http://localhost:8000`) or deployed Lambda Function URL
- `VITE_LOCATION_API_KEY`: an Amazon Location Service API key (geo-maps) restricted to your domain (`https://pitchpulse.amplify.app` and `http://localhost:5173`)

> Without `VITE_LOCATION_API_KEY`, the app continues working cleanly and hides the interactive map tab.

```powershell
cd frontend
npm install
npm run dev
```

### Test

```powershell
cd backend
python -m unittest discover -s tests -t .
```

## Deploy to AWS

```powershell
sam build --use-container
sam deploy --guided
```

1. Enter your OpenAQ v3 API key when prompted (`OpenAqApiKey`).
2. Copy the `ApiUrl` CloudFormation output into AWS Amplify (Hosting → Environment variables) as `VITE_API_URL`.
3. Add `VITE_LOCATION_API_KEY` in Amplify environment variables and redeploy `main`.

## Known Limitations

- **Station coverage:** Monitoring station density varies across Indian cities; a reading reflects the nearest station rather than pitch-level micro-air.
- **Air-quality scale:** Category bands follow the US EPA PM2.5 standard.
- **Ground discovery:** Ground listings rely on Amazon Location Service place data (with OpenStreetMap fallback), so some unmapped local nets or campus pitches may not appear.

## Built With and AI Tools Used

- **Frontend:** React, Vite, Tailwind CSS, shadcn/ui, Magic UI, MapLibre GL
- **Claude (Anthropic):** Backend scoring/forecast architecture, code review, and documentation
- **Perplexity:** OpenAQ v3 API research and PM2.5 threshold references
- **Clueso AI:** Demo video voiceover, auto-zooms, and synced captions

**Data:** OpenAQ, Open-Meteo, Amazon Location Service. Fallback place data: © OpenStreetMap contributors.
