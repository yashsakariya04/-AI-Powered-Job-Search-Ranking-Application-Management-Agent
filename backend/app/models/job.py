"""
Canonical Job data model.
Every job source adapter must produce a Job instance.
Downstream services (filter, AI, scoring, sheets) only ever see Job — never raw source data.
"""

from datetime import date, datetime
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field, HttpUrl, field_validator

from app.models.enums import (
    AIAnalysisStatus,
    ApprovalStatus,
    ApplicationStatus,
    EmploymentType,
    JobCategory,
    PriorityLevel,
    SalaryCurrency,
    SalaryPeriod,
    ShiftType,
    WorkMode,
)
from app.models.score import AIAnalysis, JobScores


# ── Source Metadata ───────────────────────────────────────────────────────────

class JobSource(BaseModel):
    """Records that a specific job was found on a specific source."""
    source_id: str          # matches sources.json id, e.g. "jobspy_indeed"
    source_name: str        # e.g. "Indeed India (via JobSpy)"
    source_url: str         # URL as found on that source
    discovered_at: datetime = Field(default_factory=datetime.utcnow)


# ── Canonical Job Model ───────────────────────────────────────────────────────

class Job(BaseModel):
    """
    Single canonical representation of a job vacancy.
    Instances are created by source adapters after normalization.
    All fields downstream-safe: no source-specific quirks.

    CRITICAL RULES:
    - recruiter_email, recruiter_phone, recruiter_name: NEVER hallucinate.
      Must come only from legitimate public sources. Use None if unknown.
    - estimated_market_salary: AI inference only — must NEVER be presented
      as employer-disclosed salary.
    - job_hash: immutable after creation — used for deduplication.
    """

    # ── Identity ──────────────────────────────────────────────────────────────
    job_id: str = Field(default_factory=lambda: str(uuid4()))
    job_hash: str = Field(description="SHA-256 fingerprint for deduplication. Set by deduplicator.")

    # ── Sources (merged on deduplication) ────────────────────────────────────
    sources: list[JobSource] = Field(default_factory=list)
    primary_source_id: str = Field(description="Source ID to credit for this job")
    apply_url: Optional[str] = None
    company_career_url: Optional[str] = None

    # ── Company ───────────────────────────────────────────────────────────────
    company_name: str
    company_normalized: str = Field(description="Lowercase, stripped company name for matching")
    industry: Optional[str] = None

    # ── Role ──────────────────────────────────────────────────────────────────
    original_title: str
    normalized_role: Optional[str] = None          # set by AI or rule-based normalization
    category: Optional[JobCategory] = None         # set by AI

    # ── Location ──────────────────────────────────────────────────────────────
    location_raw: str
    city: Optional[str] = None
    state: Optional[str] = None
    country: str = "India"
    work_mode: WorkMode = WorkMode.UNKNOWN

    # ── Description ───────────────────────────────────────────────────────────
    description: str = ""
    description_enriched: bool = False             # True if full JD was fetched
    responsibilities: Optional[list[str]] = None
    requirements: Optional[list[str]] = None
    skills_required: Optional[list[str]] = None
    benefits: Optional[list[str]] = None

    # ── Salary ────────────────────────────────────────────────────────────────
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_period: SalaryPeriod = SalaryPeriod.UNKNOWN
    salary_currency: SalaryCurrency = SalaryCurrency.INR
    salary_disclosed: bool = False
    # AI/market estimated salary — ESTIMATED label must be preserved everywhere
    estimated_market_salary_monthly: Optional[float] = None

    # ── Experience ────────────────────────────────────────────────────────────
    experience_min: Optional[float] = None         # years
    experience_max: Optional[float] = None

    # ── Employment Details ────────────────────────────────────────────────────
    employment_type: EmploymentType = EmploymentType.UNKNOWN
    shift: ShiftType = ShiftType.UNKNOWN
    working_days: Optional[str] = None
    work_timing: Optional[str] = None

    # ── Recruiter ─────────────────────────────────────────────────────────────
    # IMPORTANT: These fields must NEVER be AI-generated.
    # Only set from legitimate, publicly listed hiring contact information.
    recruiter_name: Optional[str] = None
    recruiter_email: Optional[str] = None
    recruiter_phone: Optional[str] = None

    # ── Dates ─────────────────────────────────────────────────────────────────
    posted_date: Optional[date] = None
    discovered_date: date = Field(default_factory=date.today)
    expiry_date: Optional[date] = None

    # ── AI Analysis ───────────────────────────────────────────────────────────
    ai_analysis: Optional[AIAnalysis] = None
    ai_analysis_status: AIAnalysisStatus = AIAnalysisStatus.PENDING

    # ── Scores ────────────────────────────────────────────────────────────────
    scores: Optional[JobScores] = None
    final_score: Optional[float] = Field(default=None, ge=0, le=100)
    priority: Optional[PriorityLevel] = None

    # ── Application ───────────────────────────────────────────────────────────
    recommended_resume: Optional[str] = None       # "biomedical" or "operations"
    approval_status: ApprovalStatus = ApprovalStatus.PENDING
    application_status: Optional[ApplicationStatus] = ApplicationStatus.DISCOVERED
    date_applied: Optional[date] = None
    followup_date: Optional[date] = None
    followup_count: int = 0

    # ── Meta ──────────────────────────────────────────────────────────────────
    notes: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("company_normalized", mode="before")
    @classmethod
    def normalize_company_name(cls, v: str) -> str:
        if not v:
            return ""
        return v.lower().strip()

    @property
    def age_days(self) -> Optional[int]:
        """How many days ago this job was posted."""
        if self.posted_date:
            return (date.today() - self.posted_date).days
        return None

    @property
    def is_scored(self) -> bool:
        return self.final_score is not None

    @property
    def is_analysed(self) -> bool:
        return self.ai_analysis_status == AIAnalysisStatus.COMPLETED

    def best_apply_url(self) -> Optional[str]:
        """
        Returns the most authoritative application URL.
        Prefers direct company career page over aggregator URLs.
        """
        if self.company_career_url:
            return self.company_career_url
        if self.apply_url:
            return self.apply_url
        # Fall back to first source URL
        if self.sources:
            return self.sources[0].source_url
        return None

    def to_sheets_row(self) -> dict:
        """
        Flattens the model to a dict suitable for Google Sheets row insertion.
        Scores are rounded to 1 decimal place.
        """
        scores_dict = self.scores.to_display_dict() if self.scores else {}
        return {
            "job_id": self.job_id,
            "job_hash": self.job_hash,
            "company_name": self.company_name,
            "industry": self.industry or "",
            "original_title": self.original_title,
            "normalized_role": self.normalized_role or "",
            "category": self.category.value if self.category else "",
            "location": self.location_raw,
            "city": self.city or "",
            "work_mode": self.work_mode.value,
            "description": self.description[:5000],  # Sheets cell limit
            "salary_min": self.salary_min or "",
            "salary_max": self.salary_max or "",
            "salary_period": self.salary_period.value,
            "salary_disclosed": self.salary_disclosed,
            "experience_min": self.experience_min or "",
            "experience_max": self.experience_max or "",
            "employment_type": self.employment_type.value,
            "shift": self.shift.value,
            "source": self.primary_source_id,
            "apply_url": self.best_apply_url() or "",
            "recruiter_name": self.recruiter_name or "",
            "recruiter_email": self.recruiter_email or "",
            "recruiter_phone": self.recruiter_phone or "",
            "posted_date": str(self.posted_date) if self.posted_date else "",
            "discovered_date": str(self.discovered_date),
            **scores_dict,
            "ai_reason": self.ai_analysis.reason if self.ai_analysis else "",
            "strengths": ", ".join(self.ai_analysis.strengths) if self.ai_analysis else "",
            "missing_skills": ", ".join(self.ai_analysis.missing_skills) if self.ai_analysis else "",
            "recommended_resume": self.recommended_resume or "",
            "approval_status": self.approval_status.value,
            "application_status": self.application_status.value if self.application_status else "",
            "notes": self.notes,
        }
