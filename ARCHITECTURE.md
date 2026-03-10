# Architecture - Lindner Bid Intelligence Platform

## System Overview

The platform is a six-stage pipeline:

```
[Scheduler] → [Crawl Job] → [Enrich Job] → [Score Job] → [Dashboard/API] → [Alerts]
               ↓ GCS          ↓ Firestore    ↓ Firestore
           Raw Snapshots   Opportunities   Match Results
```

---

## Component Map

```
┌─────────────────────────────────────────────────────────────────┐
│                        Google Cloud                              │
│                                                                  │
│  ┌──────────────┐    ┌──────────────────────────────────────┐   │
│  │ Cloud        │    │ Pub/Sub Topics                       │   │
│  │ Scheduler    │───▶│  crawl-requests                      │   │
│  │ (2 jobs)     │    │  enrich-requests                     │   │
│  └──────────────┘    │  score-requests                      │   │
│                      │  alert-events                        │   │
│                      └───────────────┬──────────────────────┘   │
│                                      │                           │
│  ┌────────────────────────────────── │ ───────────────────────┐ │
│  │ Cloud Run Jobs                    ▼                         │ │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │ │
│  │  │  Crawl   │  │  Enrich  │  │  Score   │  │  Digest  │   │ │
│  │  │   Job    │  │   Job    │  │   Job    │  │   Job    │   │ │
│  │  └─────┬────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘   │ │
│  └────────│────────────│─────────────│─────────────│──────────┘ │
│           │            │             │             │             │
│           ▼            ▼             ▼             ▼             │
│  ┌──────────────┐  ┌──────────────────────────────────────┐    │
│  │ Cloud        │  │ Firestore (Native Mode)               │    │
│  │ Storage      │  │  sources / crawl_runs / raw_documents │    │
│  │ (snapshots,  │  │  opportunities / opportunity_versions │    │
│  │  attachments)│  │  matches / analyst_reviews / alerts   │    │
│  └──────────────┘  │  users / settings                    │    │
│                    └──────────────────────────────────────┘    │
│                                                                  │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ Cloud Run Services                                          │ │
│  │  ┌──────────────────┐      ┌──────────────────────────┐   │ │
│  │  │   FastAPI (API)  │◀────▶│   Next.js (Web)          │   │ │
│  │  │   /api/v1/*      │      │   dashboard, analyst UI  │   │ │
│  │  └──────────────────┘      └──────────────────────────┘   │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────────────┐   │
│  │ Secret       │  │ Cloud        │  │ Artifact Registry   │   │
│  │ Manager      │  │ Logging      │  │ (Docker images)     │   │
│  └──────────────┘  └──────────────┘  └─────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

---

## Data Flow

### 1. Discovery (Crawl Job)
- Cloud Scheduler triggers every 6 hours → Pub/Sub `crawl-requests`
- Worker pulls message → loads all active Sources from Firestore
- For each Source: connector (RSS/Sitemap/HTML/Detail) discovers URLs
- Each URL: fetch page → store HTML to GCS → create RawDocument in Firestore
- Fingerprint comparison detects new/changed/duplicate pages
- Publishes RawDocument IDs to `enrich-requests` topic

### 2. Enrichment (Enrich Job)
- Pulls RawDocument IDs from Firestore (or Pub/Sub)
- Downloads raw HTML/PDF from GCS
- HTMLParser extracts structured fields (title, date, value, issuer, etc.)
- Normalizer converts to canonical Opportunity schema
- Deduplicator fingerprints and detects changes
- Creates/updates Opportunity in Firestore; saves version snapshot
- Publishes Opportunity IDs to `score-requests`

### 3. Scoring (Score Job)
- Pulls unscored Opportunities from Firestore
- Loads active InterestProfile from Firestore
- Stage A (HardFilters): geography, project type, due date, exclusion keywords
- Stage B (SoftScorer): keyword match, geography weight, sector weight, value range, semantic
- Saves MatchResult to Firestore; updates Opportunity with score + priority
- Publishes alert events for high-scoring opportunities

### 4. Alerting (Digest Job)
- Daily: queries top matches → formats digest email → SMTPNotifier or ConsoleNotifier
- Urgent: checks for near-due-date high-priority matches → urgent email

### 5. Dashboard
- Analyst opens Next.js web app → authenticates via JWT
- Browses matched opportunities, filters by score/geography/status
- Views full opportunity detail: extracted fields, match evidence, attachments
- Submits review actions (approve/reject/snooze/note)
- Admin edits InterestProfile and source configurations

---

## Package Architecture

```
packages/
  schemas/      Pydantic data models (shared contract between all services)
  config/       Settings via pydantic-settings (env vars + Secret Manager)
  logging/      Structured JSON logger (Cloud Logging compatible)
  auth/         JWT + bcrypt (swap interface for Google Identity Platform)
  storage/      Firestore + GCS adapters (swap for PostgreSQL/S3)
  connectors/   RSS / Sitemap / HTML / Playwright connectors (plugin architecture)
  parser/       HTML + PDF + attachment parsers
  normalizer/   Field extraction → canonical Opportunity schema
  dedupe/       SHA256 fingerprinting + change detection
  scoring/      Two-stage matching engine (hard filters + soft scoring)
  ai/           Embedding adapters (TF-IDF default, Vertex AI optional)
  alerts/       Notifier interface (SMTP + console fallback)
```

---

## Enterprise Migration Path

| Current (Free-Tier Demo) | Enterprise Upgrade | Change Location |
|---|---|---|
| JWT in localStorage | Google Identity Platform / SAML SSO | `packages/auth/` |
| Firestore | Cloud SQL (PostgreSQL) | `packages/storage/` adapter |
| Cloud Run | GKE Autopilot | `infra/terraform/cloud_run.tf` |
| TF-IDF scoring | Vertex AI Embeddings / RAG | `packages/ai/` adapter |
| SMTP email | SendGrid / Mailgun / SES | `packages/alerts/` |
| Simple JWT auth | API Gateway + IAP | `apps/api/app/core/security.py` |
| Firestore queries | BigQuery for analytics | Add analytics service |
| Manual seeding | Terraform-managed Firestore rules | `infra/terraform/firestore.tf` |
| Console notifier | Slack / PagerDuty webhooks | `packages/alerts/` |

All swap points are behind well-defined interfaces.
No core business logic changes are required for migration.

---

## Security Architecture

See `SECURITY.md` for full threat model.

Key security controls:
- All secrets in Secret Manager (never in code or env files committed)
- Least-privilege service accounts per service
- JWT tokens for API authentication (HS256, 8hr expiry)
- Input validation via Pydantic models at all API boundaries
- Output encoding via FastAPI automatic JSON serialization
- Signed GCS URLs for file access (no public buckets)
- Admin-only routes enforced via `require_admin` dependency
- Request logging without leaking Authorization headers

---

## Assumptions

1. Single-tenant deployment (one Lindner Facades interest profile)
2. US-focused sources by default; international sources supported but not pre-seeded
3. No real-time updates required; 6-hour crawl cycle is sufficient for demo
4. Email digest is sufficient for alerting; no mobile push notifications in v1
5. Attachments are publicly accessible (no auth-gated PDF downloads)
6. Budget: demo mode targets $0/month; will scale to ~$50-200/month at production volume
