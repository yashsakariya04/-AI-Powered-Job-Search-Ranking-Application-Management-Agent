"""
Shared enumerations used across all data models.
All business-logic string constants live here — no magic strings elsewhere.
"""

from enum import Enum


# ── Work & Employment ─────────────────────────────────────────────────────────

class WorkMode(str, Enum):
    ONSITE = "ONSITE"
    HYBRID = "HYBRID"
    REMOTE = "REMOTE"
    UNKNOWN = "UNKNOWN"


class EmploymentType(str, Enum):
    FULL_TIME = "FULL_TIME"
    PART_TIME = "PART_TIME"
    CONTRACT = "CONTRACT"
    INTERNSHIP = "INTERNSHIP"
    FREELANCE = "FREELANCE"
    UNKNOWN = "UNKNOWN"


class ShiftType(str, Enum):
    GENERAL = "GENERAL"
    MORNING = "MORNING"
    EVENING = "EVENING"
    NIGHT = "NIGHT"
    ROTATIONAL = "ROTATIONAL"
    FLEXIBLE = "FLEXIBLE"
    UNKNOWN = "UNKNOWN"


# ── Job Categories (must match roles.json category values) ────────────────────

class JobCategory(str, Enum):
    BIOMEDICAL = "BIOMEDICAL"
    MEDICAL_DEVICE = "MEDICAL_DEVICE"
    CLINICAL_ENGINEERING = "CLINICAL_ENGINEERING"
    QUALITY_MEDICAL_DEVICE = "QUALITY_MEDICAL_DEVICE"
    REGULATORY_AFFAIRS = "REGULATORY_AFFAIRS"
    HOSPITAL_BIOMEDICAL = "HOSPITAL_BIOMEDICAL"
    FIELD_SERVICE_MEDICAL = "FIELD_SERVICE_MEDICAL"
    CLINICAL_DOCUMENTATION = "CLINICAL_DOCUMENTATION"
    MEDICAL_DEVICE_SUPPORT = "MEDICAL_DEVICE_SUPPORT"
    HEALTHCARE_OPERATIONS = "HEALTHCARE_OPERATIONS"
    OPERATIONS = "OPERATIONS"
    CUSTOMER_SUPPORT = "CUSTOMER_SUPPORT"
    ADMINISTRATION = "ADMINISTRATION"
    COORDINATION = "COORDINATION"
    UNKNOWN = "UNKNOWN"


# ── Salary ────────────────────────────────────────────────────────────────────

class SalaryPeriod(str, Enum):
    MONTHLY = "MONTHLY"
    ANNUAL = "ANNUAL"
    HOURLY = "HOURLY"
    UNKNOWN = "UNKNOWN"


class SalaryCurrency(str, Enum):
    INR = "INR"
    USD = "USD"
    OTHER = "OTHER"


# ── AI Analysis ───────────────────────────────────────────────────────────────

class AIAnalysisStatus(str, Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"          # e.g. filtered before AI stage


class AIRecommendation(str, Enum):
    HIGH_PRIORITY = "HIGH_PRIORITY"
    RECOMMENDED = "RECOMMENDED"
    OPTIONAL = "OPTIONAL"
    REJECT = "REJECT"


# ── Scoring / Priority ────────────────────────────────────────────────────────

class PriorityLevel(str, Enum):
    TOP_PRIORITY = "TOP_PRIORITY"         # 90-100
    HIGH_PRIORITY = "HIGH_PRIORITY"       # 80-89
    RECOMMENDED = "RECOMMENDED"           # 70-79
    OPTIONAL = "OPTIONAL"                 # 60-69
    REJECT = "REJECT"                     # < 60


# ── Approval ──────────────────────────────────────────────────────────────────

class ApprovalStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    HOLD = "HOLD"
    REJECTED = "REJECTED"


# ── Application ───────────────────────────────────────────────────────────────

class ApplicationMethod(str, Enum):
    EMAIL = "EMAIL"                        # Send via Gmail API
    PORTAL_MANUAL = "PORTAL_MANUAL"        # Candidate applies manually
    API = "API"                            # Authorized ATS API
    UNKNOWN = "UNKNOWN"


class ApplicationStatus(str, Enum):
    DISCOVERED = "DISCOVERED"
    SHORTLISTED = "SHORTLISTED"
    APPROVED = "APPROVED"
    APPLICATION_READY = "APPLICATION_READY"
    APPLIED = "APPLIED"
    FOLLOW_UP_DUE = "FOLLOW_UP_DUE"
    FOLLOWED_UP = "FOLLOWED_UP"
    ASSESSMENT = "ASSESSMENT"
    INTERVIEW = "INTERVIEW"
    REJECTED = "REJECTED"
    OFFER = "OFFER"
    WITHDRAWN = "WITHDRAWN"
    EXPIRED = "EXPIRED"


# ── Hard Filter Rejection Reasons ─────────────────────────────────────────────

class FilterRejectionReason(str, Enum):
    WRONG_LOCATION = "WRONG_LOCATION"
    DUPLICATE = "DUPLICATE"
    BELOW_MIN_SALARY = "BELOW_MIN_SALARY"
    OVER_EXPERIENCED = "OVER_EXPERIENCED"
    INTERNSHIP_DISABLED = "INTERNSHIP_DISABLED"
    CONTRACT_DISABLED = "CONTRACT_DISABLED"
    BLACKLISTED_ROLE = "BLACKLISTED_ROLE"
    BLACKLISTED_COMPANY = "BLACKLISTED_COMPANY"
    EXPIRED_LISTING = "EXPIRED_LISTING"
    TOO_OLD = "TOO_OLD"
    UNSUPPORTED_EMPLOYMENT_TYPE = "UNSUPPORTED_EMPLOYMENT_TYPE"
    CLEARLY_IRRELEVANT = "CLEARLY_IRRELEVANT"


# ── Email Classification ──────────────────────────────────────────────────────

class EmailClassification(str, Enum):
    INTERVIEW = "INTERVIEW"
    ASSESSMENT = "ASSESSMENT"
    REJECTION = "REJECTION"
    OFFER = "OFFER"
    ACKNOWLEDGEMENT = "ACKNOWLEDGEMENT"
    FOLLOW_UP = "FOLLOW_UP"
    OTHER = "OTHER"
