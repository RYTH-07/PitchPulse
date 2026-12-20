# PitchPulse

Where should our cricket team practise today? PitchPulse compares nearby grounds by PM2.5 from the closest air-quality stations, and says so plainly when it does not have enough data to decide.

**Live app:** https://pitchpulse.amplify.app  
**Demo video:** *Add your Clueso / YouTube demo link here*

## The problem

A captain picks a ground by guessing. Air-quality stations are sparse, so one ground may have a station next door while another only has a distant or hours-old reading. PitchPulse turns that into a clear, honest answer for any location in India.

## How it decides

- **Station matching:** Every ground is matched to the nearest monitoring station with a recent PM2.5 reading.
- **Confidence & freshness guardrails:** Confidence comes from distance (high within 3 km, medium within 6 km, otherwise low) and age (readings over 2 hours old are flagged as stale).
- **Honest ranking:** Lowest PM2.5 among readings we can rely on. A cleaner but less reliable ground is shown as *"Cleaner, but less certain"*, never as the winner.
- **Safety threshold:** If the best reliable air is unhealthy, the headline is *"Not a good time to practise"*.
- **Tied sensors:** Grounds that share one sensor are marked as tied, because the air data cannot separate them.
- **Activity profiles & forecast:** Activity profiles (`casual`, `nets`, `match`, `fitness`, `juniors`) apply stricter or looser limits based on exertion level, and a 48-hour forecast suggests the best practice window.

## AWS architecture & services (`ap-south-1`)

| Service | Use |
|---|---|
| AWS Lambda (Python 3.13) | Public API handler and scheduled data refresh |
| Lambda Function URL | Public read-only HTTPS endpoint with CORS |
| Amazon DynamoDB (with TTL) | Cache for grounds, station readings, and place searches |
| Amazon EventBridge | Refreshes recently searched areas every 30 minutes |
| Amazon Location Service | Ground & city search (`geo-places`) and interactive vector map (`geo-maps`) |
| AWS Amplify Hosting | Continuous deployment for the React + Vite frontend |
| AWS SAM / CloudFormation | Infrastructure as code (`template.yaml`) |

External data sources: OpenAQ v3 (real-time air-quality readings), Open-Meteo (48-hour weather/forecast).

## Run locally (PowerShell, from the repo root)

```powershell
$env:OPENAQ_API_KEY="your_openaq_v3_key"
python backend/run_local.py          # API on http://localhost:8000
cd frontend; npm install; npm run dev
