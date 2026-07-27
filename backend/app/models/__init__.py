"""app/models/__init__.py — Public model exports."""

from app.models.enums import (
    AIAnalysisStatus,
    AIRecommendation,
    ApplicationMethod,
    ApplicationStatus,
    ApprovalStatus,
    EmailClassification,
    EmploymentType,
    FilterRejectionReason,
    JobCategory,
    PriorityLevel,
    SalaryCurrency,
    SalaryPeriod,
    ShiftType,
    WorkMode,
)
from app.models.score import AIAnalysis, JobScores
from app.models.job import Job, JobSource
from app.models.candidate import (
    CandidateProfile,
    CandidateSkills,
    Education,
    EmploymentPreferences,
    ResumeFiles,
)
from app.models.company import CompanyDatabase, PreferredCompany
from app.models.application import Application, StatusEvent, EmailMatch

__all__ = [
    # Enums
    "AIAnalysisStatus", "AIRecommendation", "ApplicationMethod", "ApplicationStatus",
    "ApprovalStatus", "EmailClassification", "EmploymentType", "FilterRejectionReason",
    "JobCategory", "PriorityLevel", "SalaryCurrency", "SalaryPeriod", "ShiftType", "WorkMode",
    # Scores
    "AIAnalysis", "JobScores",
    # Jobs
    "Job", "JobSource",
    # Candidate
    "CandidateProfile", "CandidateSkills", "Education", "EmploymentPreferences", "ResumeFiles",
    # Companies
    "CompanyDatabase", "PreferredCompany",
    # Applications
    "Application", "StatusEvent", "EmailMatch",
]
