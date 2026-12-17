# Clear Air Window

## Run locally (PowerShell, from this folder)
    $env:OPENAQ_API_KEY="your key"
    python backend/run_local.py
    cd frontend; npm install; npm run dev

## Test the rules
    cd backend; python -m unittest discover -s tests -t .

## Deploy (needs a working AWS account)
    sam build --use-container
    sam deploy --guided
Enter the OpenAQ key when asked and accept that the API Function URL has no auth (public, read-only).
Put the ApiUrl output in frontend/.env as VITE_API_URL=...
The table fills on the first scheduled run, up to 30 minutes after deploy.

## AI tools used
List every one your team used (required by the hackathon).
