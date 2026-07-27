# AI-Powered Job Search, Ranking & Application Management Agent
## Project Architecture Analysis & Implementation Plan

> **Greenfield Project** — Workspace at `c:\My projects\Job automation` is currently empty.
> This document covers the full architecture, technology decisions, data models, and phased roadmap.

---

## 1. Understanding of the Product

This is a **personal AI career agent** — not an auto-apply bot. The system performs continuous intelligence gathering about the job market, evaluates every opportunity against a rich candidate profile, and surfaces a prioritised shortlist for human review. Only after explicit human approval does it take any external action.

The core value loop is:

```
Market Intelligence → AI Evaluation → Human Curation → Precision Application → Outcome Learning
```

The system must be:
- **Configuration-driven** — candidate preferences, scoring weights, roles, and locations live in JSON/TOML, not in source code.
- **Modular** — each stage (discovery, enrichment, filtering, scoring, application) is independently testable and replaceable.
- **Fault-tolerant** — one source failing must not abort the entire pipeline.
- **Cost-conscious** — targeting ~₹0/month operating cost using free tiers and self-hosted infrastructure.
- **Privacy-respecting** — candidate PII never leaks to logs or external services unnecessarily.

---

## 2. Proposed Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         CANDIDATE CONFIGURATION                         │
│   candidate.json · roles.json · companies.json · locations.json         │
│   salary.json · scoring.json · blacklist.json · sources.json            │
└────────────────────────────┬────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      JOB DISCOVERY ENGINE (Python)                      │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌───────────────┐  │
│  │JobSpyAdapter │ │JoobleAdapter │ │AdzunaAdapter │ │CareerSiteAd.. │  │
│  └──────────────┘ └──────────────┘ └──────────────┘ └───────────────┘  │
│                 Concurrent · Throttled · Retried                        │
└────────────────────────────┬────────────────────────────────────────────┘
                             │ raw jobs (heterogeneous)
                             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        NORMALIZATION LAYER                              │
│          All sources → Canonical Job model (Pydantic)                   │
└────────────────────────────┬────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                       DEDUPLICATION ENGINE                              │
│   SHA-256 fingerprint · fuzzy match · merge source metadata             │
└────────────────────────────┬────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         HARD FILTER ENGINE                              │
│  Wrong location · Expired · Below min salary · Over-experienced         │
│  Blacklisted company · Blacklisted role · Unsupported employment type   │
└────────────────────────────┬────────────────────────────────────────────┘
                             │ filtered candidates (~180 from 400 raw)
                             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                       JD ENRICHMENT ENGINE                              │
│  Fetch full JD from canonical URL · Extract structured fields           │
└────────────────────────────┬────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                     AI INTELLIGENCE ENGINE (Gemini)                     │
│  Resume match · Career relevance · Strength/gap analysis                │
│  Structured JSON output · Validated · Retry on failure                  │
└────────────────────────────┬────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    DETERMINISTIC SCORING ENGINE                         │
│  Weighted formula · Configurable weights · Final score 0-100            │
└────────────────────────────┬────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    DATA LAYER (Google Sheets V1)                        │
│                Repository abstraction → PostgreSQL V2                   │
└────────────────────────────┬────────────────────────────────────────────┘
                             │
                ┌────────────┴────────────┐
                ▼                         ▼
┌──────────────────────┐   ┌──────────────────────────────────────────────┐
│  DAILY SHORTLIST +   │   │            n8n ORCHESTRATION LAYER           │
│  HUMAN APPROVAL      │   │  7 modular workflows · Scheduling · Comms    │
│  (n8n form/Gmail)    │   │  Google Sheets · Gmail · Drive               │
└──────────┬───────────┘   └──────────────────────────────────────────────┘
           │ APPROVED
           ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      APPLICATION ROUTER                                 │
│  Email → Gmail API  |  Portal → Manual prep + link  |  API → submit    │
└────────────────────────────┬────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│         APPLICATION TRACKER · FOLLOW-UP ENGINE · INBOX MONITOR          │
└────────────────────────────┬────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│              WEEKLY ANALYTICS · FEEDBACK LEARNING LOOP                  │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Repository Assessment

The workspace is **empty**. No components can be reused; everything must be built.

**What we will study and adapt (not copy blindly):**

| Source | What to Adapt | What to Ignore |
|--------|---------------|----------------|
| `python-jobspy` | Use as-is via pip — it is the best free multi-board aggregator for India | Its internal scraping internals |
| `ApplyPilot` (Pickle-Pixel) | Pydantic model patterns, pipeline stage concept, SQLite tracker idea | Browser automation (Selenium) auto-apply — this is our hard constraint |
| n8n job-search community workflows | Scheduling patterns, Sheets node patterns | Single-workflow monolith designs |

---

## 4. Technology Decisions

| Technology | Role | Justification |
|------------|------|---------------|
| **Python 3.11+** | Core engine | Async support, rich ecosystem, jobspy/pydantic native |
| **FastAPI** | Internal API | Auto-docs, Pydantic-native, async, clean REST design |
| **python-jobspy** | Primary discovery | Free, multi-board (LinkedIn, Indeed, Glassdoor, Google Jobs), India-capable, ThreadPoolExecutor concurrent |
| **Jooble API** | Secondary discovery | Free tier, POST API, India/Ahmedabad-specific, good for biomedical niche |
| **Adzuna API** | Tertiary discovery | Free tier (250 req/day), REST, India country code, salary data |
| **Gemini API (Flash)** | AI analysis | Free tier, large context window (for full JD + resume), JSON mode |
| **Google Sheets** | V1 data layer | Zero infra cost, visual for user, n8n native, no DB setup required |
| **n8n Community** | Orchestration | Self-hosted Docker, native Gmail/Sheets nodes, approval forms, scheduling |
| **Docker Compose** | Deployment | Reproducible, isolates n8n + backend, persistent volumes |
| **Pydantic v2** | Data validation | Schema enforcement, serialization, prevents bad data entering pipeline |
| **PostgreSQL** | V2 data layer | For when Sheets row limits or query performance become constraints |
| **pytest + httpx** | Testing | Async test support, FastAPI test client, mock injection |

**Why NOT:**
- **Playwright/Selenium for applications** — ToS violations, fragile, CAPTCHAs, account bans
- **Apify** — Paid, not needed while jobspy + free APIs cover India
- **LangChain** — Adds complexity without benefit for this use case; raw Gemini SDK is simpler and more controllable

---

## 5. Core Data Models

### 5.1 Candidate Profile
```python
class CandidateProfile(BaseModel):
    name: str
    education: list[Education]
    skills: list[str]
    experience_years: float
    preferred_roles: list[str]          # Tier 1
    secondary_roles: list[str]          # Tier 2
    fallback_roles: list[str]           # Tier 3
    salary_min_monthly: int             # INR
    salary_preferred_monthly: int       # INR
    locations: list[str]
    preferred_work_mode: list[WorkMode] # ONSITE | HYBRID | REMOTE
    preferred_employment_types: list[EmploymentType]
    blacklisted_companies: list[str]
    blacklisted_roles: list[str]
    resume_files: dict[str, Path]       # {"biomedical": Path, "operations": Path}
```

### 5.2 Canonical Job Model
```python
class Job(BaseModel):
    job_id: str                  # UUID generated by us
    job_hash: str                # SHA-256 fingerprint for dedup
    
    # Source metadata
    sources: list[JobSource]     # merged if duplicate
    primary_source: str
    source_url: HttpUrl
    apply_url: Optional[HttpUrl]
    company_career_url: Optional[HttpUrl]
    
    # Company
    company_name: str
    company_normalized: str      # lowercase, stripped for dedup
    industry: Optional[str]
    
    # Role
    original_title: str
    normalized_role: Optional[str]
    category: Optional[JobCategory]   # BIOMEDICAL | MEDICAL_DEVICE | QUALITY | etc.
    
    # Location
    location_raw: str
    city: Optional[str]
    state: Optional[str]
    country: str = "India"
    work_mode: Optional[WorkMode]
    
    # Description
    description: str
    responsibilities: Optional[list[str]]
    requirements: Optional[list[str]]
    skills_required: Optional[list[str]]
    
    # Salary
    salary_min: Optional[float]
    salary_max: Optional[float]
    salary_period: Optional[SalaryPeriod]   # MONTHLY | ANNUAL
    salary_currency: str = "INR"
    salary_disclosed: bool
    estimated_market_salary: Optional[float]  # ESTIMATED — AI inferred only
    
    # Experience
    experience_min: Optional[float]   # years
    experience_max: Optional[float]
    
    # Employment
    employment_type: Optional[EmploymentType]
    shift: Optional[str]
    working_days: Optional[str]
    work_timing: Optional[str]
    
    # Recruiter (never hallucinated)
    recruiter_name: Optional[str]
    recruiter_email: Optional[EmailStr]
    recruiter_phone: Optional[str]
    
    # Dates
    posted_date: Optional[date]
    discovered_date: date
    expiry_date: Optional[date]
    
    # AI Analysis
    ai_analysis: Optional[AIAnalysis]
    ai_analysis_status: AIAnalysisStatus = AIAnalysisStatus.PENDING
    
    # Scores
    scores: Optional[JobScores]
    final_score: Optional[float]
    priority: Optional[PriorityLevel]
    
    # Application
    recommended_resume: Optional[str]
    approval_status: ApprovalStatus = ApprovalStatus.PENDING
    application_status: Optional[ApplicationStatus]
    date_applied: Optional[date]
    followup_date: Optional[date]
    followup_count: int = 0
    notes: Optional[str]
```

### 5.3 AI Analysis Output
```python
class AIAnalysis(BaseModel):
    normalized_role: str
    category: str
    
    resume_match: int            # 0-100
    career_relevance: int        # 0-100
    experience_match: int        # 0-100
    qualification_match: int     # 0-100
    
    strengths: list[str]
    missing_skills: list[str]
    
    recommended_resume: str      # "biomedical" | "operations"
    recommendation: str          # HIGH_PRIORITY | RECOMMENDED | OPTIONAL | REJECT
    reason: str
    
    raw_response: str            # stored for debugging
    model_used: str
    analysis_timestamp: datetime
```

### 5.4 Scoring Breakdown
```python
class JobScores(BaseModel):
    resume_match: float          # 0-100, from AI
    career_relevance: float      # 0-100, from AI
    role_preference: float       # 0-100, from config lookup
    company_preference: float    # 0-100, from company DB
    salary: float                # 0-100, normalized against candidate config
    experience_match: float      # 0-100, rule-based
    location: float              # 0-100, rule-based
    freshness: float             # 0-100, age of posting
    work_conditions: float       # 0-100, rule-based
    
    final_score: float           # weighted sum per scoring.json
    priority: PriorityLevel
```

### 5.5 Application Model
```python
class Application(BaseModel):
    application_id: str
    job_id: str
    
    resume_used: str
    application_method: ApplicationMethod   # EMAIL | PORTAL | API
    
    email_subject: Optional[str]
    email_body: Optional[str]
    email_to: Optional[EmailStr]
    
    status: ApplicationStatus
    status_history: list[StatusEvent]
    
    date_applied: datetime
    followup_dates: list[date]
    interview_date: Optional[datetime]
    
    email_thread_ids: list[str]   # Gmail thread IDs for tracking
    notes: str = ""
```

---

## 6. Module Responsibilities

```
backend/
├── app/
│   ├── main.py                    FastAPI app factory, router registration
│   │
│   ├── api/                       HTTP endpoint handlers (thin layer only)
│   │   ├── jobs.py                /jobs/* endpoints
│   │   ├── applications.py        /applications/* endpoints
│   │   ├── analytics.py           /analytics endpoints
│   │   └── config.py              /config endpoints
│   │
│   ├── models/                    Pydantic models (pure data, no logic)
│   │   ├── job.py
│   │   ├── candidate.py
│   │   ├── application.py
│   │   ├── company.py
│   │   └── score.py
│   │
│   ├── services/
│   │   ├── discovery/             Job source adapters
│   │   │   ├── base.py            Abstract JobSourceAdapter
│   │   │   ├── jobspy_adapter.py  python-jobspy integration
│   │   │   ├── jooble_adapter.py  Jooble REST API
│   │   │   ├── adzuna_adapter.py  Adzuna REST API
│   │   │   └── orchestrator.py    Fan-out concurrent search
│   │   │
│   │   ├── enrichment/
│   │   │   └── jd_enricher.py     Fetch + parse full JD from canonical URL
│   │   │
│   │   ├── filtering/
│   │   │   └── hard_filter.py     Rule-based rejection (pre-AI)
│   │   │
│   │   ├── deduplication/
│   │   │   └── deduplicator.py    Hash + fuzzy match + source merge
│   │   │
│   │   ├── ai/
│   │   │   ├── base.py            Abstract LLMProvider interface
│   │   │   ├── gemini.py          Gemini implementation
│   │   │   └── prompt_builder.py  Builds structured prompts
│   │   │
│   │   ├── scoring/
│   │   │   ├── scoring_engine.py  Deterministic weighted scoring
│   │   │   ├── preference_engine.py  Role + company preference lookup
│   │   │   └── career_engine.py   Career relevance rules
│   │   │
│   │   ├── resume/
│   │   │   ├── parser.py          Parse PDF/DOCX resumes to structured data
│   │   │   ├── selector.py        Choose appropriate resume for a job
│   │   │   └── tailor.py          Future: AI-assisted rephrasing (truthful)
│   │   │
│   │   ├── application/
│   │   │   ├── router.py          Determine application method
│   │   │   └── email_generator.py Personalized application email
│   │   │
│   │   └── analytics/
│   │       ├── metrics.py         Compute conversion rates, breakdowns
│   │       └── feedback.py        Rule-based ranking adjustments
│   │
│   ├── repositories/              Storage abstraction layer
│   │   ├── base.py                Abstract Repository interface
│   │   ├── jobs_repository.py     JobsRepository abstract class
│   │   ├── applications_repository.py
│   │   ├── sheets/
│   │   │   ├── sheets_client.py   Google Sheets gspread wrapper
│   │   │   ├── sheets_jobs.py     GoogleSheetsJobsRepository
│   │   │   └── sheets_applications.py
│   │   └── postgres/              (Phase 18 — stub only initially)
│   │       └── pg_jobs.py
│   │
│   ├── config/
│   │   └── loader.py              Loads/validates all config/*.json files
│   │
│   └── utils/
│       ├── logging.py             Structured logging setup
│       ├── hashing.py             SHA-256 fingerprinting
│       ├── normalization.py       Text/salary/location normalization
│       └── retry.py               Exponential backoff decorator
│
├── config/
│   ├── candidate.json
│   ├── roles.json
│   ├── companies.json
│   ├── locations.json
│   ├── salary.json
│   ├── scoring.json
│   ├── blacklist.json
│   └── sources.json
│
├── resumes/
│   ├── biomedical_resume.pdf
│   └── operations_resume.pdf
│
├── tests/
│   ├── unit/
│   │   ├── test_normalization.py
│   │   ├── test_deduplicator.py
│   │   ├── test_hard_filter.py
│   │   ├── test_scoring.py
│   │   └── test_salary_parsing.py
│   └── integration/
│       ├── test_jobspy_adapter.py
│       ├── test_gemini_parsing.py
│       ├── test_sheets_repository.py
│       └── test_api_endpoints.py
│
├── n8n/
│   ├── workflows/
│   │   ├── 01_job_discovery.json
│   │   ├── 02_job_intelligence.json
│   │   ├── 03_daily_shortlist.json
│   │   ├── 04_application_router.json
│   │   ├── 05_follow_up.json
│   │   ├── 06_inbox_tracker.json
│   │   └── 07_weekly_analytics.json
│   └── README.md
│
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 7. Job Discovery Strategy

### 7.1 Search Matrix Generation
```
roles.json × locations.json × sources.json  →  search_tasks[]
```

For Phase 1 with 20 roles and 2 locations across 3 sources, this generates ~120 search tasks. These are deduplicated (same role+location+source won't run twice within a session).

### 7.2 Concurrent Execution
```python
# orchestrator.py pattern
async def search_all(tasks: list[SearchTask]) -> list[RawJob]:
    adapters = load_enabled_adapters()
    async with asyncio.TaskGroup() as tg:
        results = [tg.create_task(adapter.search(task)) for adapter in adapters for task in tasks]
    return flatten(results)
```

Each adapter has its own rate limiter and retry logic. If one adapter raises a terminal error, it is skipped; others continue.

### 7.3 Source Priority for India
| Source | Coverage | India Quality | Rate Limit | Cost |
|--------|----------|--------------|------------|------|
| JobSpy (Indeed India) | High | ✅ Good | Moderate | Free |
| JobSpy (LinkedIn) | High | ✅ Good | Strict (429 common) | Free |
| JobSpy (Google Jobs) | Medium | ✅ Good | Moderate | Free |
| Jooble API | Medium | ✅ Good | Generous free tier | Free |
| Adzuna API | Low-Medium | ⚠️ Limited India biomedical | 250/day | Free |
| JobSpy (Glassdoor) | Low | ⚠️ Limited India | Moderate | Free |

**LinkedIn via JobSpy** will be attempted but proxied/throttled carefully to avoid 429s.

### 7.4 Freshness Policy
- Default: Jobs posted within last **7 days**
- For niche roles (Biomedical): extend to **14 days**
- Configurable per role category in `roles.json`

---

## 8. Ranking Strategy

### 8.1 Two-Phase Scoring

**Phase A — AI Semantic Scoring (per job, via Gemini):**
```json
{
  "resume_match": 85,
  "career_relevance": 92,
  "experience_match": 88,
  "qualification_match": 100
}
```

**Phase B — Deterministic Weighted Score (Python, no LLM):**
```python
final_score = (
    ai.resume_match        * weights["resume_match"]       +   # 25%
    ai.career_relevance    * weights["career_relevance"]   +   # 20%
    role_pref_score        * weights["role_preference"]    +   # 15%
    company_pref_score     * weights["company_preference"] +   # 10%
    salary_score           * weights["salary"]             +   # 10%
    ai.experience_match    * weights["experience"]         +   # 8%
    location_score         * weights["location"]           +   # 5%
    freshness_score        * weights["freshness"]          +   # 4%
    work_conditions_score  * weights["work_conditions"]        # 3%
)
```

### 8.2 Role Preference Score
Derived from `roles.json` priority field. Biomedical Engineer (priority=100) → role_pref_score=100. Customer Support (priority=40) → role_pref_score=40.

### 8.3 Career Relevance Override
If `category == "BIOMEDICAL"` and `salary_score` is slightly lower, career_relevance weight is amplified by 1.3x before normalization. This implements the spec requirement that a biomedical role should outrank an unrelated role even if salary is slightly lower.

### 8.4 Priority Classification
| Score | Label |
|-------|-------|
| 90-100 | TOP_PRIORITY |
| 80-89 | HIGH_PRIORITY |
| 70-79 | RECOMMENDED |
| 60-69 | OPTIONAL |
| < 60 | REJECT (not shown in shortlist) |

All thresholds configurable in `scoring.json`.

---

## 9. n8n Strategy

Seven loosely-coupled workflows, each callable independently:

| Workflow | Trigger | Calls FastAPI | Touches Sheets | Sends Email |
|----------|---------|--------------|----------------|-------------|
| 01 · Discovery | CRON 06:30 | `POST /jobs/search` | Write raw batch | No |
| 02 · Intelligence | Webhook from WF1 | `POST /jobs/{id}/analyse` | Update scores | No |
| 03 · Shortlist | CRON 08:00 | `GET /jobs?status=shortlisted` | Read | Yes (summary) |
| 04 · Application | Approval form | `POST /applications` | Update status | Yes (app email) |
| 05 · Follow-up | CRON daily | `GET /applications?followup_due=true` | Update | Yes (follow-up) |
| 06 · Inbox | Gmail trigger | `POST /applications/{id}/match_email` | Update | No |
| 07 · Analytics | CRON Sunday | `GET /analytics` | Read/write | Yes (report) |

**Approval flow (WF03 → WF04):**
n8n will present the top 25 jobs via a Gmail digest with approve/hold/reject links. Each link is a unique n8n webhook URL that triggers WF04.

---

## 10. Application Strategy

```
APPROVED job
     │
     ├── recruiter_email IS NOT NULL → MODE 1: Email Application
     │        └── Gmail API → send personalized email + resume attachment
     │
     ├── apply_url contains known ATS (Workday, Lever, Greenhouse)
     │   with official API → MODE 2: Authorized API
     │
     └── everything else → MODE 3: Manual Portal
              └── Prepare all materials → Notify candidate with direct link
```

**Email generation constraints:**
- Uses only actual skills from resume
- Personalizes by referencing specific JD requirements
- Max 200 words body + 2-sentence intro
- Subject: `Application for [Role] — [Name] | [Key Credential]`

---

## 11. Security & Compliance

| Concern | Mitigation |
|---------|-----------|
| API keys | `.env` file only, never in code, `.gitignore` enforced |
| LinkedIn ToS | Rate-limited, no mass scraping, JobSpy used responsibly |
| Recruiter privacy | Only publicly listed contact info used, never generated |
| CAPTCHA/anti-bot | No circumvention — manual portal mode is the fallback |
| Candidate PII | Resume text truncated before sending to Gemini — only relevant sections |
| n8n credentials | Stored in n8n encrypted credential store |
| Google OAuth | OAuth2 scopes limited to Gmail send + Sheets read/write + Drive read |

**JobSpy note:** LinkedIn via JobSpy may get 429 errors at scale. We handle this gracefully — LinkedIn is one of N sources. If it fails, other sources continue.

---

## 12. Cost Strategy (V1 — Target ₹0/month)

| Service | Cost |
|---------|------|
| n8n Community self-hosted | ₹0 (Docker on local machine) |
| python-jobspy | ₹0 (open source) |
| Jooble API | ₹0 (free tier) |
| Adzuna API | ₹0 (free tier, 250 req/day sufficient for daily batch) |
| Gemini API (Flash) | ₹0 (free tier, batch 180 jobs/day is well within limits) |
| Google Sheets | ₹0 (Google account) |
| Gmail API | ₹0 (Google account) |
| Docker (local) | ₹0 |
| **Total** | **₹0** |

**Gemini free-tier reality check:** The daily analysis batch of ~180 jobs, each requiring ~2000-3000 tokens (JD + resume summary + prompt), fits well within Gemini Flash free tier RPD limits for a personal project. Implement a semaphore to cap concurrent requests.

---

## 13. Technical Risks

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|-----------|
| LinkedIn 429 blocking | High | Medium | Retry backoff; LinkedIn is one of N sources |
| Gemini JSON validation failures | Medium | Low | Retry with repair prompt; mark AI_ANALYSIS_FAILED if repeated |
| Google Sheets API quota (100 req/100s) | Medium | Low | Batch writes; respect quota |
| JobSpy breaking on site changes | Medium | Medium | Version-pin jobspy; monitor; fallback to other sources |
| Adzuna low India biomedical coverage | Medium | Low | It's tertiary; primary value from jobspy + jooble |
| Job description HTML parsing failures | High | Low | Graceful degradation — use scraped snippet if full JD unavailable |
| Salary data missing | High | Low | Mark salary_disclosed=False; salary_score uses salary_not_disclosed penalty |
| n8n webhook timeout on large batches | Medium | Medium | Split batch into chunks; use async processing pattern |
| Resume PDF parsing errors | Low | Medium | Multiple parser fallback (pypdf2 → pdfminer → textract) |

---

## 14. Development Roadmap

```
PHASE 0  ──  Environment & Infrastructure Setup
             Docker Compose skeleton · .env.example · .gitignore
             requirements.txt · Pydantic models · Config loader
             
PHASE 1  ──  Candidate Configuration System
             config/*.json · CandidateProfile model · Config loader tests
             
PHASE 2  ──  Job Discovery Proof-of-Concept
             JobSourceAdapter ABC · JobSpyAdapter · Orchestrator
             Raw job retrieval test (real search, dev only)
             
PHASE 3  ──  Normalization + Deduplication
             Canonical Job model · Normalization utils · SHA-256 hasher
             Fuzzy dedup · Source merging · Unit tests
             
PHASE 4  ──  Hard Filter Engine
             Rule-based filters · Unit tests with fixture jobs
             
PHASE 5  ──  JD Enrichment Engine
             HTTP fetch · BeautifulSoup parsing · Structured field extraction
             
PHASE 6  ──  AI Intelligence Engine (Gemini)
             LLMProvider ABC · GeminiProvider · Prompt builder
             JSON output validation · Retry logic · Unit tests
             
PHASE 7  ──  Preference + Deterministic Scoring
             ScoringEngine · PreferenceEngine · CareerEngine
             Configurable weights · Priority classification · Tests
             
PHASE 8  ──  Google Sheets Integration
             gspread setup · GoogleSheetsJobsRepository
             Sheet schema · Write/read tests
             
PHASE 9  ──  FastAPI Backend
             All endpoints · Pydantic request/response · Structured errors
             
PHASE 10 ──  n8n Workflows 1-3
             Discovery · Intelligence · Shortlist
             
PHASE 11 ──  Jooble + Adzuna Adapters
             Both adapters · Integration tests
             
PHASE 12 ──  Daily Shortlist + Approval
             Gmail digest · n8n approval form · Approval webhook
             
PHASE 13 ──  Application Router + Email Generator
             Resume selector · Email generator · Gmail send via n8n WF4
             
PHASE 14 ──  Application Tracking
             ApplicationsRepository · Status state machine · WF4 completion
             
PHASE 15 ──  Gmail Inbox Monitor + Response Classification
             WF6 · Gemini email classifier · Application matcher
             
PHASE 16 ──  Follow-up Engine
             WF5 · Follow-up date calculator · Email templates
             
PHASE 17 ──  Weekly Analytics
             MetricsEngine · WF7 · Weekly email report
             
PHASE 18 ──  Feedback Learning
             Rule-based outcome weighting · Scoring adjustments
             
PHASE 19 ──  PostgreSQL Migration (if needed)
             PostgresJobsRepository · Migration scripts
             
PHASE 20 ──  Optional React Dashboard
```

---

## 15. First Milestone Definition

**End-to-end working system outputting to Google Sheets:**

**Inputs:**
- `config/candidate.json` — profile + preferences
- `config/roles.json` — 20+ role search terms with priorities
- `config/locations.json` — Ahmedabad, Gandhinagar
- `resumes/biomedical_resume.pdf` + `resumes/operations_resume.pdf`

**Pipeline:** Discovery → Normalize → Deduplicate → Hard Filter → JD Enrich → AI Analyze → Score → Rank

**Outputs in Google Sheets `Jobs_Master` tab:**
- Company, Role (normalized), Full JD, Location, Salary, Experience, Skills
- Source, Apply URL, Posted Date
- Resume Match (%), Career Score, Role Score, Salary Score, Company Score, Final Score (0-100)
- Priority Label, AI Recommendation, Reason, Missing Skills, Recommended Resume

**Success criteria:**
- ≥ 50 unique, current, relevant jobs surfaced (quality metric)
- Zero duplicate applications
- Zero hallucinated recruiter contact details
- All scores deterministically calculated
- At least one TOP_PRIORITY and one HIGH_PRIORITY biomedical role present

---

## 16. Immediate Next Task

> **PHASE 0 + PHASE 1 combined — Foundation Setup**

Implement in this exact order:

1. **`docker-compose.yml`** — n8n + backend services with volumes
2. **`Dockerfile`** — Python 3.11 FastAPI backend
3. **`.env.example`** — all required variables documented
4. **`.gitignore`** — Python + secrets + resumes excluded
5. **`requirements.txt`** — pinned dependencies
6. **`config/candidate.json`** — complete candidate profile (Biomedical Engineering graduate)
7. **`config/roles.json`** — all 3 tiers of roles with priorities
8. **`config/locations.json`** — Ahmedabad + Gandhinagar
9. **`config/scoring.json`** — initial weights
10. **`config/blacklist.json`** — empty structure ready
11. **`config/companies.json`** — preferred companies structure
12. **`app/models/`** — all Pydantic models
13. **`app/config/loader.py`** — typed config loading with validation
14. **Unit tests for config loader**

This gives us a validated, type-safe foundation before a single external API is called.

---

## Open Questions

> [!IMPORTANT]
> Please review these before implementation begins.

1. **Resume files** — Do you have PDF/DOCX resumes ready to add to the project, or should we create placeholder structured data (skills, experience as JSON) for the AI analysis phase first?

2. **Gemini API key** — Do you have a Google AI Studio API key ready? (Required for Phase 6)

3. **Google account for Sheets/Gmail** — Is the Google account set up with OAuth for Google Sheets API and Gmail API?

4. **n8n hosting** — Will n8n run on the same Windows machine (via Docker Desktop) or on a separate server/VPS? This affects the webhook URL strategy for Google OAuth callback.

5. **Preferred companies list** — Do you have specific companies in Ahmedabad/Gandhinagar that should receive higher priority scores? (e.g., Zydus, Intas, Sun Pharma, Siemens Healthineers, Philips India, Becton Dickinson, etc.)

6. **Minimum salary floor** — What is the minimum acceptable monthly CTC (INR) for Tier 1 biomedical roles vs. Tier 3 fallback roles? This drives the hard filter and salary score.

7. **Jooble/Adzuna API keys** — Do you need guidance on obtaining these free API keys?

---

## Verification Plan

### Automated Tests
```bash
pytest tests/unit/ -v
pytest tests/integration/ -v --mock-external
```

### Manual Verification — Phase 0+1
- Config loads without errors
- All required fields validated
- Missing required config raises clear error message
- Docker Compose starts both services

### Manual Verification — Phase 2 (Discovery)
- Run discovery script
- Verify ≥ 10 jobs returned for "Biomedical Engineer Ahmedabad"
- Verify JSON structure matches canonical Job model
- Verify no crashes when one source returns 0 results
