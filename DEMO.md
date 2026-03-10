# Lindner Demo Playbook

This repository now includes a deterministic demo mode that does not depend on external procurement websites or customer data.

## What the demo shows

- Self-hosted listing pages under `/demo/*` that the crawler can safely fetch
- End-to-end crawl -> parse -> score -> dashboard flow
- High-fit and low-fit opportunities so the scoring engine is easy to explain
- An optional Google ADK briefing layer for grounded executive summaries

## Recommended local demo

1. Start the stack:

```powershell
docker compose up --build
```

2. Seed and run the full demo pipeline:

```powershell
python scripts/run_demo_pipeline.py --local --reset-demo
```

3. Open the apps:

- Dashboard: `http://localhost:3000/login`
- API docs: `http://localhost:8000/docs`
- Demo source pages: `http://localhost:8000/demo`

4. Sign in with:

- Email: `admin@lindnerfacades.com`
- Password: `LindnerDemo#2026`

## Recommended demo flow during the meeting

1. Open `http://localhost:8000/demo` and show that the source pages are hosted by the platform for a stable demo.
2. Open the dashboard and show the top matched opportunities on the main screen.
3. Open `Sources` and point out that the system crawled two controlled sources.
4. Open a high-scoring opportunity and review:
   - score
   - fit reasons
   - grounded executive brief
5. Open the low-fit furniture opportunity to show that the system separates noise from true facade work.
6. Submit a review action to show analyst workflow.

## Google Cloud demo

Use the deployed API URL as the demo content source:

```powershell
python scripts/run_demo_pipeline.py --demo-base-url https://YOUR-API-URL --reset-demo
```

That seeds the self-hosted demo sources using:

- `https://YOUR-API-URL/demo/listings/public-sector.html`
- `https://YOUR-API-URL/demo/listings/private-development.html`

## Optional Google ADK brief generation

Set these environment variables on the API service if you want the `Generate Brief` button to use Google ADK with Vertex AI instead of the deterministic fallback:

```text
ENABLE_DEMO_BRIEF_AGENT=true
DEMO_AGENT_MODEL=gemini-2.5-flash
GOOGLE_GENAI_USE_VERTEXAI=1
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1
```

The fallback brief still works if ADK or Vertex AI is not enabled.

## Credentials and safety

Do not share raw Google account credentials in the repo or chat.

Use standard Google authentication instead:

```powershell
gcloud auth login
gcloud auth application-default login
```

Then deploy or run scripts with your own authenticated session.
