"""
Candidate profile model.
Loaded from config/candidate.json at startup and used throughout all services.
This is the reference profile that all job scoring is measured against.
"""

from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

from app.models.enums import EmploymentType, ShiftType, WorkMode


class Education(BaseModel):
    degree: str
    field: str
    institution: str
    year_of_passing: int
    percentage_or_cgpa: Optional[str] = None


class ContactInfo(BaseModel):
    email: str
    phone: str
    linkedin_url: str = ""


class CandidateSkills(BaseModel):
    biomedical: list[str] = Field(default_factory=list)
    quality_and_regulatory: list[str] = Field(default_factory=list)
    software: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)

    def all_skills(self) -> list[str]:
        """Flat list of all skills for AI prompt construction."""
        return (
            self.biomedical
            + self.quality_and_regulatory
            + self.software
            + self.soft_skills
        )


class Certification(BaseModel):
    name: str
    issuer: Optional[str] = None
    year: Optional[int] = None


class Language(BaseModel):
    language: str
    proficiency: str


class PreferredRoles(BaseModel):
    tier1: list[str] = Field(default_factory=list, description="Category names for highest priority roles")
    tier2: list[str] = Field(default_factory=list)
    tier3: list[str] = Field(default_factory=list)


class EmploymentPreferences(BaseModel):
    preferred_work_modes: list[WorkMode] = Field(default_factory=list)
    acceptable_work_modes: list[WorkMode] = Field(default_factory=list)
    preferred_employment_types: list[EmploymentType] = Field(default_factory=list)
    acceptable_employment_types: list[EmploymentType] = Field(default_factory=list)
    internship_acceptable: bool = False
    part_time_acceptable: bool = False
    preferred_shifts: list[ShiftType] = Field(default_factory=list)
    acceptable_shifts: list[ShiftType] = Field(default_factory=list)
    night_shift_acceptable: bool = False
    max_commute_minutes: int = 60


class ResumeFiles(BaseModel):
    biomedical: str = "biomedical_resume.pdf"
    operations: str = "operations_resume.pdf"

    def get_path(self, resume_key: str, resumes_dir: Path) -> Optional[Path]:
        filename = getattr(self, resume_key, None)
        if not filename:
            return None
        path = resumes_dir / filename
        return path if path.exists() else None


class CandidateProfile(BaseModel):
    """
    Complete candidate configuration.
    Loaded once at startup from config/candidate.json.
    All services receive this object — nothing is hardcoded.
    """

    name: str
    contact: ContactInfo
    education: list[Education]
    experience_years: float
    experience_description: str = ""
    skills: CandidateSkills
    certifications: list[Certification] = Field(default_factory=list)
    languages: list[Language] = Field(default_factory=list)
    preferred_roles: PreferredRoles
    employment_preferences: EmploymentPreferences
    preferred_industries: list[str] = Field(default_factory=list)
    resume_files: ResumeFiles = Field(default_factory=ResumeFiles)

    def is_tier1_category(self, category: str) -> bool:
        return category in self.preferred_roles.tier1

    def is_tier2_category(self, category: str) -> bool:
        return category in self.preferred_roles.tier2

    def is_acceptable_employment_type(self, emp_type: EmploymentType) -> bool:
        return emp_type in self.employment_preferences.acceptable_employment_types

    def skills_summary_for_prompt(self, max_skills: int = 15) -> str:
        """
        Returns a condensed skills string for AI prompts.
        Limits length to avoid excessive token usage.
        """
        all_skills = self.skills.all_skills()
        truncated = all_skills[:max_skills]
        return ", ".join(truncated)

    def education_summary(self) -> str:
        if not self.education:
            return "Not specified"
        edu = self.education[0]
        return f"{edu.degree} in {edu.field} ({edu.institution}, {edu.year_of_passing})"
