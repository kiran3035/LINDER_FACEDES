# Cost Analysis - Lindner Bid Intelligence Platform

## Free Tier Summary (demo/low-volume usage)

This platform is designed to run near $0/month on Google Cloud's free tier
when crawling 5-10 sources with conservative schedules.

---

## Always-Free Services (no time limit)

| Service | Always-Free Limit | Expected Usage | Status |
|---|---|---|---|
| Cloud Run | 2M requests/mo, 360K vCPU-sec/mo, 180K GiB-sec/mo | ~10K requests/mo | FREE |
| Cloud Firestore | 1 GiB storage, 50K reads/day, 20K writes/day, 20K deletes/day | <100K reads/day | FREE |
| Cloud Storage | 5 GiB standard storage (us-central1) | ~1-2 GB | FREE |
| Pub/Sub | 10 GiB/month message throughput | <100 MB/mo | FREE |
| Cloud Logging | 50 GiB/month log ingestion | <1 GB/mo | FREE |
| Secret Manager | 6 active secret versions, 10K access ops/mo | 4-6 secrets | FREE |
| Artifact Registry | 0.5 GiB/month | ~300 MB | FREE |
| Cloud Scheduler | 3 free jobs/month | 2 jobs | FREE |

**At demo scale: $0/month**

---

## Services That May Incur Charges

### Cloud Run Jobs (Crawl/Enrich/Score/Digest)
- **Free**: 240,000 vCPU-seconds/month, 450,000 GiB-seconds/month
- **Beyond free tier**: ~$0.00002400 per vCPU-second
- **Estimate for 4 crawls/day × 5 min each**: ~720K vCPU-sec/mo → **~$11.50/mo if over free tier**
- **Mitigation**: Reduce crawl frequency (daily instead of 4x/day) → stay within free tier

### Cloud Scheduler (if > 3 jobs)
- Free: 3 jobs/month
- Additional: $0.10/job/month
- **Current setup**: 2 scheduler jobs (crawl trigger + digest) = **FREE**
- If you add more schedulers: **$0.10/job/month**

### Artifact Registry (if > 0.5 GiB)
- $0.10/GiB/month beyond free tier
- Docker images after cleanup: ~200-300 MB → **FREE**
- If images grow: **$0.10/GiB/month**

### Cloud Storage (if > 5 GiB)
- $0.020/GiB/month (Standard, us-central1)
- Lifecycle rules auto-delete snapshots after 90 days → **likely FREE**
- If storing many PDFs: **$0.02/GiB/month**

---

## Services That WILL Incur Charges If Enabled

### Vertex AI Embeddings (ENABLE_AI_ENRICHMENT=true)
- **Cost**: ~$0.025 per 1,000 characters of text
- **100 opportunities/day × 2,000 chars each** = $5/day = **~$150/month**
- **Default**: DISABLED. Use TF-IDF adapter (free, in-process)

### OCR Processing (ENABLE_OCR=true)
- Uses Tesseract (free, in-container) — no cloud cost by default
- Cloud Vision API OCR: $1.50 per 1,000 pages
- **Default**: DISABLED

---

## Cost Control Settings

```bash
# Conservative settings to stay on free tier
MAX_CRAWL_PAGES_PER_SOURCE=20        # Lower = less compute
MAX_ATTACHMENT_DOWNLOADS_PER_RUN=5   # Fewer downloads = less storage + compute
MAX_ATTACHMENT_SIZE_MB=10            # Block large files
ENABLE_AI_ENRICHMENT=false           # No LLM costs
ENABLE_OCR=false                     # No OCR costs

# Crawl only twice daily (vs 4x)
# Set in Terraform: crawl_schedule = "0 6,18 * * *"
```

---

## Budget Alert

A **$10/month budget alert** is configured in `infra/terraform/budgets.tf`.
You will receive an email alert at 50%, 90%, and 100% of the budget.

---

## Keeping Costs Near Zero - Checklist

- [ ] Use `min_instances=0` on all Cloud Run services (already set)
- [ ] Set `ENABLE_AI_ENRICHMENT=false` (default)
- [ ] Set crawl frequency to every 12 hours for demo (vs every 6)
- [ ] Enable GCS lifecycle rules to auto-delete old snapshots (already set)
- [ ] Keep Docker images small (multi-stage builds already used)
- [ ] Delete old Artifact Registry image tags in CI (cleanup policy set)
- [ ] Monitor free tier usage in Cloud Console → Billing → Free Tier

---

## Estimated Monthly Cost at Different Scales

| Scale | Sources | Ops/day | Est. Cost/mo |
|---|---|---|---|
| Demo | 5 | 50 | $0 |
| Small | 20 | 200 | $0-5 |
| Medium | 50 | 1,000 | $5-20 |
| Enterprise | 200+ | 10,000+ | $50-200 |

*Note: Costs above assume AI enrichment disabled. Enable Vertex AI: add ~$0.10-150/month depending on volume.*

---

## Destroy / Teardown

```bash
# Remove all GCP resources:
make destroy

# Or manually:
cd infra/terraform && terraform destroy

# Delete Terraform state bucket (manual, outside Terraform):
gsutil rm -r gs://YOUR_PROJECT_ID-tfstate
```
