# Lindner Bid Intelligence Platform

Automated bid opportunity detection, scoring, and review for **Lindner Facades Inc.**

Monitors government portals, construction procurement sites, and RFP aggregators. Extracts bid details, scores them against Lindner's interest profile, and surfaces high-priority opportunities to analysts through a web dashboard and email digests.

---

## Architecture Overview

```
Procurement Websites
        │
        ▼
  Cloud Scheduler ──► Pub/Sub (crawl-requests)
                              │
                              ▼
                      Cloud Run Job: crawl
                       ├── Connector (RSS/Sitemap/HTML/Playwright)
                       ├── Robots.txt check
                       ├── Fingerprint dedup
                       └── GCS (raw HTML) + Firestore (raw_documents)
                              │
                              ▼ Pub/Sub (enrich-requests)
                      Cloud Run Job: enrich
                       ├── HTML/PDF parser (trafilatura + pdfminer)
                       ├── Field extraction (bid#, value, due date)
                       ├── Normalizer → Opportunity record
                       └── Firestore (opportunities + versions)
                              │
                              ▼ Pub/Sub (score-requests)
                      Cloud Run Job: score
                       ├── Hard filters (geography, exclusions, dates)
                       ├── Soft scorer (keywords, location, value, sector)
                       └── Firestore (matches)
                              │
                              ▼ (score ≥ 60)
                      Cloud Run Job: digest
                       └── SMTP email → Analysts
                              │
                      Cloud Run Service: API  ◄──── Cloud Run Service: Web
                       └── FastAPI + JWT auth        └── Next.js 14 dashboard
```

**Key choices:**
- Scale-to-zero everywhere — no always-on VMs, no GKE
- Firestore (NoSQL, free tier) instead of Cloud SQL
- All secrets in Secret Manager — never in source code or `.env`
- Python 3.12 monorepo with 12 installable packages
- Free TF-IDF semantic scoring; optional Vertex AI

---

## Repository Structure

```
lindner-bid-intelligence/
├── apps/
│   ├── api/                  # FastAPI backend
│   ├── worker/               # Cloud Run Jobs (crawl/enrich/score/digest)
│   └── web/                  # Next.js 14 dashboard
├── packages/
│   ├── schemas/              # Pydantic data models
│   ├── config/               # Settings (pydantic-settings)
│   ├── logging/              # Cloud Logging-compatible logger
│   ├── auth/                 # JWT + bcrypt
│   ├── storage/              # Firestore + GCS + local adapters
│   ├── connectors/           # RSS, Sitemap, HTML, Playwright crawlers
│   ├── parser/               # HTML + PDF extraction
│   ├── normalizer/           # ParsedResult → Opportunity
│   ├── dedupe/               # SHA-256 fingerprinting + change detection
│   ├── scoring/              # Hard filters + soft scorer + engine
│   ├── ai/                   # TF-IDF (default) + Vertex AI (optional)
│   └── alerts/               # SMTP + Console notifiers
├── infra/
│   └── terraform/            # All GCP infrastructure as code
├── scripts/                  # Bootstrap, deploy, seed scripts
├── tests/                    # Unit + integration tests
├── .github/workflows/        # CI (test/lint/scan) + CD (deploy)
├── docker-compose.yml        # Local dev environment
├── Makefile                  # Developer shortcuts
├── COSTS.md                  # Free tier limits and cost estimates
├── ARCHITECTURE.md           # Detailed architecture documentation
├── SECURITY.md               # Threat model and security controls
└── ROADMAP.md                # Future development plans
```

---

## Local Development Setup

### Prerequisites

- Python 3.12+ with `pip`
- Node.js 20+ with `npm`
- Docker Desktop
- `gcloud` CLI (for deployment only)
- `terraform` 1.6+ (for deployment only)

### 1. Clone and configure

```bash
git clone https://github.com/your-org/lindner-bid-intelligence.git
cd lindner-bid-intelligence
cp .env.example .env
# Edit .env — set at minimum:
#   JWT_SECRET_KEY=any-random-string-for-local-dev
#   ENVIRONMENT=development
```

### 2. Install Python packages

```bash
make install-packages
# Or manually:
pip install -e packages/schemas
pip install -e packages/config
pip install -e packages/logging
pip install -e packages/auth
pip install -e packages/storage
pip install -e packages/connectors
pip install -e packages/parser
pip install -e packages/normalizer
pip install -e packages/dedupe
pip install -e packages/scoring
pip install -e packages/ai
pip install -e packages/alerts
pip install -e apps/api
pip install -e apps/worker
```

### 3. Install frontend dependencies

```bash
cd apps/web && npm install && cd ../..
```

### 4. Start local services

```bash
make dev
# This runs docker-compose up with:
#   - Firestore emulator on :8080
#   - API server on :8000 (hot reload)
#   - Web dashboard on :3000 (hot reload)
```

### 5. Seed demo data

```bash
make seed
# Creates: admin user, interest profile, 4 demo sources
# Admin credentials: admin@lindner-facades.com / change-me-now
```

### 6. Open the dashboard

- Dashboard: http://localhost:3000
- API docs: http://localhost:8000/docs
- Firestore emulator UI: http://localhost:4000

---

## Running Tests

```bash
# All tests
make test

# Unit tests only
make test-unit

# Integration tests (requires Firestore emulator running)
make test-integration

# Security scan
make security-scan
# Runs: pip-audit (dependency CVEs) + bandit (code issues)
```

---

## Environment Variables

All variables are documented in [.env.example](.env.example). Key variables:

| Variable | Required | Default | Description |
|---|---|---|---|
| `GCP_PROJECT_ID` | Prod only | — | GCP project ID |
| `GCP_REGION` | Prod only | `us-central1` | Deployment region |
| `JWT_SECRET_KEY` | Yes | — | JWT signing secret (≥32 chars) |
| `ENVIRONMENT` | No | `development` | `development` or `production` |
| `FIRESTORE_EMULATOR_HOST` | Dev only | — | Set to `localhost:8080` for local dev |
| `GCS_BUCKET_NAME` | Prod only | — | GCS bucket for raw artifacts |
| `SMTP_HOST` | No | — | SMTP server host |
| `SMTP_PORT` | No | `587` | SMTP port |
| `SMTP_USERNAME` | No | — | SMTP login |
| `SMTP_PASSWORD` | No | — | SMTP password (from Secret Manager in prod) |
| `ALERT_EMAIL_FROM` | No | — | Sender address for email alerts |
| `ALERT_EMAIL_TO` | No | — | Recipient list (comma-separated) |
| `ENABLE_AI_ENRICHMENT` | No | `false` | Enable Vertex AI semantic scoring |
| `ENABLE_OCR` | No | `false` | Enable pytesseract OCR for PDFs |
| `ENABLE_PLAYWRIGHT` | No | `false` | Enable JS-rendered page crawling |
| `MAX_PAGES_PER_SOURCE` | No | `100` | Crawl page limit per source |
| `MAX_ATTACHMENT_MB` | No | `10` | Max attachment download size |
| `LOG_LEVEL` | No | `INFO` | Logging level |

---

## Deployment to GCP

### First-time setup

```bash
# 1. Set your project
export GCP_PROJECT_ID=your-project-id
export GCP_REGION=us-central1

# 2. Bootstrap GCP (enable APIs, create state bucket, Artifact Registry)
./scripts/bootstrap_gcp.sh

# 3. Create secrets in Secret Manager
./scripts/create_secret.sh
# Follow prompts to set JWT key, admin password, SMTP password

# 4. Initialize Terraform
cd infra/terraform
# Uncomment the backend block in versions.tf and set bucket name
terraform init
terraform plan -var="project_id=$GCP_PROJECT_ID"
terraform apply -var="project_id=$GCP_PROJECT_ID"

# 5. Build and push Docker images, then deploy
./scripts/deploy_all.sh
```

### Subsequent deployments

```bash
./scripts/deploy_all.sh
# Builds all 3 images, pushes to Artifact Registry, runs terraform apply
```

### CI/CD (GitHub Actions)

Automatic deployments are configured in [.github/workflows/deploy.yml](.github/workflows/deploy.yml):
- **On push to `main`**: deploys to production
- **On push to `staging`**: deploys to staging environment
- Uses Workload Identity Federation (no service account key files)

Required GitHub secrets:
```
GCP_WORKLOAD_IDENTITY_PROVIDER
GCP_SERVICE_ACCOUNT
GCP_PROJECT_ID
GCP_REGION
```

---

## Usage Flow

### As an Admin

1. Log in at `/login` with admin credentials
2. Navigate to **Sources** → **Add Source**
3. Configure a source (URL, type, crawl frequency, rate limits)
4. Navigate to **Settings** → **Interest Profile** to tune scoring weights and keywords
5. Trigger a manual crawl from **Sources** → **Run Now**
6. Monitor **Crawl History** for run status and errors

### As an Analyst

1. Log in and view the **Dashboard** — summary cards show new/reviewed/high-priority counts
2. **Recent Matches** panel shows top opportunities by score
3. Click any opportunity to view the full detail page:
   - Extracted fields (bid number, value, due date, issuer, location)
   - Match score breakdown by dimension (keywords, geography, project type, etc.)
   - Evidence snippets showing why it scored the way it did
   - Signed links to original HTML snapshots and downloaded attachments
   - Full version history showing what changed between crawls
4. Use the **Review Panel** to mark an opportunity:
   - **Approve** — add to active pipeline
   - **Reject** — exclude from future alerts
   - **Snooze** — hide until a date
   - **False Positive** — flag for scoring model improvement
   - **Note** — add internal comment without changing status

### Email Alerts

Daily digest emails are sent automatically at 7 AM UTC. Urgent alerts (due within 3 days, score ≥ 70) are sent immediately when detected.

---

## Data Model Summary

| Collection | Purpose |
|---|---|
| `sources` | Procurement portal registry |
| `crawl_runs` | Crawl execution history |
| `raw_documents` | Fingerprinted crawl results |
| `opportunities` | Canonical bid records (current state) |
| `opportunity_versions` | Immutable change history per opportunity |
| `matches` | Scoring results linked to opportunities |
| `analyst_reviews` | Review actions with notes and timestamps |
| `alerts` | Sent alert log |
| `users` | Platform users with bcrypt passwords |
| `settings` | Interest profile and platform config |

---

## Cost Controls

This platform is designed to run within GCP's free tier for small-scale use.

Key limits:
- **Firestore**: 50K reads/day, 20K writes/day, 1GB storage — free
- **Cloud Run**: 2M requests/month, 400K GB-seconds/month — free
- **Cloud Storage**: 5GB storage, 1GB egress/month — free
- **Pub/Sub**: 10GB messages/month — free
- **Secret Manager**: 6 active versions, 10K access operations/month — free

Default budget alert is set at **$10/month**. See [COSTS.md](COSTS.md) for full breakdown.

To disable optional paid features:
```bash
ENABLE_AI_ENRICHMENT=false   # No Vertex AI calls
ENABLE_OCR=false              # No Vision API calls
ENABLE_PLAYWRIGHT=false       # No extra compute for JS rendering
```

---

## Security

- All secrets in Google Secret Manager — never in source code
- JWT Bearer authentication (HS256, 8h expiry)
- Role-based access: admin, analyst, viewer
- Non-root Docker containers (uid 1001)
- No public GCS buckets — signed URLs with 60-minute TTL
- Robots.txt compliance per source
- Input validation via Pydantic at all API boundaries
- Authorization headers stripped from logs
- `pip-audit` + `bandit` in CI

See [SECURITY.md](SECURITY.md) for full threat model and enterprise upgrade path.

---

## Contributing

```bash
# Install dev dependencies
pip install pytest pytest-asyncio httpx coverage bandit pip-audit

# Run full test suite
make test

# Check code
make lint
make security-scan
```

Branch strategy:
- `main` — production deployments
- `staging` — staging deployments
- Feature branches → PR → merge to `staging` → promote to `main`

---

## Support

For issues and questions, open a GitHub issue or contact the Lindner IT team.
