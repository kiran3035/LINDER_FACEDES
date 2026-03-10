# Roadmap — Lindner Bid Intelligence Platform

Current status: **v1.0 — Production MVP**

The platform covers the full bid intelligence lifecycle: discover → extract → score → review → alert.
This roadmap describes planned enhancements in priority order.

---

## v1.1 — Analyst Productivity (Next Quarter)

### Bulk Review Actions
Allow analysts to select multiple opportunities and apply a single review action (bulk reject, bulk snooze). Reduces click-through time when clearing low-priority results.

### Saved Filters and Views
Let each analyst save their preferred dashboard filters (e.g., "US Southeast, score ≥ 70, facade work only") as named views accessible from the sidebar.

### Opportunity Notes Thread
Replace single-note reviews with a threaded comment system on each opportunity. Multiple analysts can add notes; the thread is visible in the detail view alongside review history.

### CSV / Excel Export
Add an export endpoint (`GET /api/v1/opportunities/export`) returning filtered results as CSV or XLSX. Useful for weekly pipeline review meetings.

---

## v1.2 — Source Coverage Expansion

### SAM.gov API Integration
Replace HTML scraping of SAM.gov with the official `api.sam.gov` REST API.
- Uses the `NOTICES` endpoint for solicitations
- Eliminates fragility from HTML structure changes
- Supports incremental polling by `modifiedDate`

New package: `packages/connectors/lindner_connectors/sam_api.py`

### MERX API Integration
Direct MERX API connector using their data feed for Canadian federal and provincial contracts.

### State Procurement Portal Templates
Pre-built `HTMLListingConnector` configurations for the 20 highest-priority US state procurement portals. Stored as JSON templates in `packages/connectors/templates/`.

### Automatic robots.txt Re-check
Periodically refresh cached `robots.txt` entries (currently cached per process lifetime). Store last-check timestamp in Firestore; refresh if older than 24h.

---

## v1.3 — Scoring Improvements

### Learning from Analyst Feedback
Use analyst review actions (approve/reject/false_positive) as a feedback signal:
- Track keyword co-occurrence in approved vs. rejected opportunities
- Adjust keyword weights in the interest profile automatically
- Store model version in Firestore; allow admin rollback

Implementation: new `packages/learning/` package with `FeedbackProcessor`.

### Named Entity Recognition for Issuers
Use spaCy NER to extract organization names from opportunity text. Match against a known list of target clients and strategic accounts. Add an `account_match` dimension to soft scoring.

### Project Size Classification
Classify opportunities into Small (< $500K), Medium ($500K–$5M), Large (> $5M) using extracted values. Weight scoring by Lindner's capacity constraints (configurable in interest profile).

### Geographic Radius Scoring
For opportunities with lat/lon data, score based on distance from Lindner's fabrication plants. Closer projects score higher for logistics reasons.

---

## v2.0 — Enterprise Features

### SSO / Google Identity Platform
Replace email+password authentication with Google Identity Platform:

```python
# apps/api/app/core/security.py — swap get_current_user():
async def get_current_user(token: str = Depends(...)) -> TokenData:
    from google.oauth2 import id_token
    claims = id_token.verify_firebase_token(token, ...)
    return TokenData(user_id=claims['uid'], email=claims['email'],
                     role=claims.get('role', 'viewer'))
```

- Supports MFA, enterprise SAML, Google Workspace SSO
- No password storage required
- Role mapping via Firebase custom claims

### Approval Workflow
Multi-step bid pursuit approval:
1. Analyst reviews → marks "Recommend Pursuit"
2. Bid manager reviews → approves or declines
3. Approved bids → enter active pursuit with deadline tracking
4. Outcome recorded after bid submission

New Firestore collection: `pursuits`
New router: `apps/api/app/routers/pursuits.py`

### CRM Integration
Sync approved opportunities to Salesforce or HubSpot:
- Create/update Opportunity records in CRM on analyst approval
- Pull account/contact data from CRM to enrich opportunity context
- Bidirectional sync: outcome updates flow back from CRM

New package: `packages/crm/` with `SalesforceAdapter` and `HubSpotAdapter`.

### Slack Notifications
Alternative/supplement to email alerts:
- Post high-priority matches to a configurable Slack channel
- `@mention` specific analysts based on geography or sector
- Reply to Slack thread to add a note (webhook integration)

New notifier: `packages/alerts/lindner_alerts/slack_notifier.py`

### Identity-Aware Proxy (IAP)
Add Google IAP in front of both Cloud Run services:
- Zero-trust access control at the network layer
- No public `allUsers` invoker bindings
- Works with Google Workspace domains for instant onboarding

Infrastructure change: `infra/terraform/iam.tf` — remove `allUsers` bindings, add IAP config.

---

## v2.1 — Analytics and Reporting

### Win/Loss Analytics
After pursuing and submitting a bid, record whether Lindner won or lost. Dashboard analytics:
- Win rate by source, geography, project type, bid value range
- Average days from detection to submission
- Score distribution of won vs. lost bids

### Source Health Dashboard
Per-source metrics:
- Crawl success rate over time
- Average opportunities detected per run
- False positive rate (based on analyst feedback)
- Last successful crawl timestamp with staleness alert

### Trend Reports
Weekly/monthly automated reports:
- New sources of opportunities by state
- Score distribution shifts over time
- Keyword frequency in high-scoring bids (for profile tuning)

Delivered via email digest alongside daily opportunity alerts.

---

## v2.2 — Infrastructure Hardening

### VPC Service Controls
Perimeter around Firestore, GCS, and Secret Manager to prevent data exfiltration. Required for enterprise security certifications.

### Cloud Armor WAF
Rate limiting and WAF rules at the API edge:
- Block credential stuffing on `/auth/login`
- Geographic restrictions if needed
- Managed rule sets for OWASP Top 10

### Audit Log Export to BigQuery
All Firestore write operations streamed to BigQuery via Cloud Logging sink:
- Long-term audit trail (beyond Firestore history)
- SQL-queryable for compliance and forensics
- Alerting via BigQuery scheduled queries + email

### Automated Secret Rotation
Configure automatic rotation for JWT signing keys:
- 30-day rotation via Secret Manager rotation handler
- Zero-downtime: support current + previous key version during transition

### Disaster Recovery
- Firestore point-in-time recovery enabled (7-day window, currently disabled for cost)
- GCS cross-region replication for raw artifacts
- Terraform state backup to secondary GCS bucket

---

## v3.0 — Intelligence Layer

### Enterprise Search
Full-text search across all opportunity content:
- Index opportunity text in Vertex AI Search (or Elasticsearch on GKE for cost control)
- Natural language query: "curtain wall projects in Florida over $2M due next month"
- Faceted filtering with instant results

### Competitor Intelligence
Track which other companies are responding to the same bids:
- Parse awardee data from SAM.gov and MERX post-award notices
- Build a competitor map by geography and project type
- Alert when Lindner's top competitors are active in a market

### Specification Analysis
Deep analysis of project specifications in attached PDFs:
- Extract facade system requirements (unitized, stick-built, SEFAC, etc.)
- Identify glazing specifications, thermal performance requirements
- Match spec language against Lindner product catalog
- Score `product_fit` as a new scoring dimension

### Predictive Alerts
Use historical patterns to predict when a client will issue an RFP:
- Track re-bid cycles for recurring government contracts
- Alert analysts 60 days before predicted issue date
- Based on seasonality, budget cycles, and award expiry data

---

## Technical Debt Backlog

| Item | Priority | Effort |
|---|---|---|
| Migrate to `pyproject.toml` exact version pinning | Medium | Small |
| Add Renovate bot for automated dependency PRs | Medium | Small |
| Enable Firestore PITR in production | High | Trivial |
| Add OpenTelemetry tracing across all services | Medium | Medium |
| Add rate limiting middleware to API | High | Small |
| Implement refresh tokens (currently single JWT) | Medium | Medium |
| Add E2E tests with Playwright (web UI) | Low | Large |
| Add gRPC between worker jobs for efficiency | Low | Large |

---

## Version History

| Version | Date | Description |
|---|---|---|
| v1.0 | 2026-03 | Initial production release |
