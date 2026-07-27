# n8n Workflows
This directory contains n8n workflow JSON exports.

## Importing Workflows
1. Open your n8n instance at http://localhost:5678
2. Go to **Workflows** → **Import from File**
3. Select the JSON file from this directory

## Workflow Overview

| File | Trigger | Purpose |
|------|---------|---------|
| `01_job_discovery.json` | CRON 06:30 | Calls FastAPI to search all job sources |
| `02_job_intelligence.json` | Webhook | Hard filter + AI analysis + scoring |
| `03_daily_shortlist.json` | CRON 08:00 | Compiles shortlist and emails for approval |
| `04_application_router.json` | Approval webhook | Prepares and routes approved applications |
| `05_follow_up.json` | CRON daily | Sends follow-up emails when due |
| `06_inbox_tracker.json` | Gmail trigger | Classifies incoming recruiter emails |
| `07_weekly_analytics.json` | CRON Sunday | Generates and emails weekly report |

## Status
Workflows will be created in Phase 9-10. This directory is a placeholder.
