"""
Application tracking model.
Represents a submitted (or approved-pending) job application.
Maintains full status history and email thread tracking.
"""

from datetime import date, datetime
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field

from app.models.enums import ApplicationMethod, ApplicationStatus


class StatusEvent(BaseModel):
    """Immutable record of a status change. Preserves full application history."""
    status: ApplicationStatus
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    note: str = ""
    triggered_by: str = "SYSTEM"   # "SYSTEM" | "USER" | "EMAIL_MONITOR"


class EmailMatch(BaseModel):
    """Records a Gmail thread matched to this application."""
    gmail_thread_id: str
    gmail_message_id: str
    classification: str            # EmailClassification value
    subject: str
    received_at: datetime
    action_required: Optional[str] = None
    interview_datetime: Optional[datetime] = None
    assessment_deadline: Optional[date] = None


class Application(BaseModel):
    """
    Complete record of a job application lifecycle.

    State machine:
    APPROVED → APPLICATION_READY → APPLIED → [FOLLOW_UP_DUE → FOLLOWED_UP]*
    → ASSESSMENT | INTERVIEW | REJECTED | OFFER | WITHDRAWN
    """

    application_id: str = Field(default_factory=lambda: str(uuid4()))
    job_id: str                    # Foreign key to Job.job_id

    # Application content
    resume_used: str               # "biomedical" or "operations"
    application_method: ApplicationMethod

    # For EMAIL method
    email_subject: Optional[str] = None
    email_body: Optional[str] = None
    email_to: Optional[str] = None
    email_cc: Optional[str] = None

    # For PORTAL_MANUAL method
    portal_url: Optional[str] = None
    portal_instructions: Optional[str] = None

    # Status tracking
    status: ApplicationStatus = ApplicationStatus.APPLICATION_READY
    status_history: list[StatusEvent] = Field(default_factory=list)

    # Dates
    created_at: datetime = Field(default_factory=datetime.utcnow)
    date_applied: Optional[datetime] = None
    followup_dates: list[date] = Field(default_factory=list)
    next_followup_date: Optional[date] = None
    followup_count: int = 0

    # Interview / Assessment
    interview_datetime: Optional[datetime] = None
    assessment_deadline: Optional[date] = None

    # Gmail integration
    email_matches: list[EmailMatch] = Field(default_factory=list)

    notes: str = ""

    def transition(self, new_status: ApplicationStatus, note: str = "", triggered_by: str = "SYSTEM") -> None:
        """
        Moves application to a new status and records the event.
        Always use this method — never set status directly.
        """
        self.status_history.append(
            StatusEvent(status=new_status, note=note, triggered_by=triggered_by)
        )
        self.status = new_status

    def is_active(self) -> bool:
        """Returns True if the application is in a non-terminal state."""
        terminal = {
            ApplicationStatus.REJECTED,
            ApplicationStatus.OFFER,
            ApplicationStatus.WITHDRAWN,
            ApplicationStatus.EXPIRED,
        }
        return self.status not in terminal
