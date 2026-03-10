# Security - Lindner Bid Intelligence Platform

## Threat Model (Demo / Small Business Scale)

| Threat | Mitigation | Priority |
|---|---|---|
| Credential exposure | All secrets in Secret Manager | Critical |
| Unauthorized API access | JWT Bearer auth + role checks | Critical |
| SQL injection | No SQL — Firestore NoSQL | N/A |
| Command injection | No shell exec; all Python code | Low |
| Broken access control | require_admin / require_analyst deps | High |
| Sensitive data in logs | Authorization headers stripped in middleware | High |
| Insecure file access | Signed GCS URLs (60min TTL) | Medium |
| CSRF | JWT tokens (not cookies); add SameSite if using cookies | Medium |
| Input validation failures | Pydantic models at all API boundaries | High |
| Dependency vulnerabilities | pip-audit + bandit in CI | Medium |
| Misconfigured IAM | Least-privilege service accounts | High |
| Public bucket exposure | Uniform bucket-level access + IAM only | High |

---

## Secrets Management

**Rule: No secret ever touches source code or .env files committed to git.**

All secrets are stored in Google Cloud Secret Manager:
- `{prefix}-jwt-secret-key` — JWT signing key
- `{prefix}-smtp-password` — Email SMTP password
- `{prefix}-admin-password` — Initial admin password hash
- `{prefix}-api-key-internal` — Worker-to-API internal key

Secrets are injected as environment variables into Cloud Run at runtime.
The `.env` file is git-ignored. `.env.example` contains only placeholder values.

---

## Authentication

**Demo mode (current):** Email + bcrypt password stored in Firestore.
JWT tokens are signed with HS256 and expire after 8 hours.

**Enterprise upgrade path:**
```python
# In apps/api/app/core/security.py, replace get_current_user() with:
async def get_current_user(token: str = Depends(...)) -> TokenData:
    # Verify Google Identity Platform ID token
    from google.oauth2 import id_token
    claims = id_token.verify_firebase_token(token, google.auth.transport.requests.Request())
    return TokenData(user_id=claims['uid'], email=claims['email'], role=claims.get('role', 'viewer'))
```

No other code changes needed — the rest of the platform uses `TokenData` throughout.

---

## Service Account Permissions (IAM)

Each service runs with its own minimal service account:

| Service Account | Permissions |
|---|---|
| `lindner-bid-prod-api` | Firestore user, Secret reader, GCS reader, Pub/Sub publisher |
| `lindner-bid-prod-worker` | Firestore user, Secret reader, GCS creator+viewer, Pub/Sub publisher+subscriber |
| `lindner-bid-prod-web` | Log writer only (all data via API) |
| `lindner-bid-prod-scheduler` | Cloud Run invoker, Pub/Sub publisher |

No service accounts have `roles/editor` or `roles/owner`.

---

## Input Validation

All API inputs are validated by Pydantic models before processing:
- String length limits on all text fields
- Enum validation on type fields
- URL pattern validation on source URLs
- Score range enforcement (0.0-100.0)
- Date range validation

Firestore queries use parameterized filters (no injection risk).

---

## Output Encoding

FastAPI automatically JSON-encodes all responses.
HTML content from crawled pages is stored as bytes in GCS — never rendered server-side.
The frontend (Next.js) renders all dynamic content using React's built-in XSS protection.

---

## Crawl Security

The crawl worker:
- Checks `robots.txt` for each domain before fetching (configurable per source)
- Identifies itself with a descriptive user agent
- Respects rate limits and crawl delays
- Never follows redirects to off-domain URLs

**Responsible crawling policy:** Configured in `CrawlPolicy` per source.
Sites that disallow crawling will be excluded automatically.

---

## Enterprise Security Upgrades

When moving to production:

1. **Replace JWT with Google Identity Platform**
   - Supports MFA, SSO, enterprise SAML
   - No password storage required

2. **Add IAP (Identity-Aware Proxy)**
   - Protect Cloud Run services at the network level
   - Zero-trust access control

3. **Enable VPC Service Controls**
   - Prevent data exfiltration from GCP services
   - Perimeter around Firestore, GCS, Secret Manager

4. **Enable Cloud Armor**
   - WAF rules for API protection
   - Rate limiting at the edge

5. **Enable Cloud Security Scanner**
   - Automated web app vulnerability scanning

6. **Audit Log Export to BigQuery**
   - Long-term audit trail with alerting

7. **Dependency Updates**
   - Pin exact versions in `pyproject.toml`
   - Automated Dependabot/Renovate PRs

8. **Secret Rotation**
   - Configure automatic rotation for JWT keys
   - Zero-downtime rotation via Secret Manager versioning
