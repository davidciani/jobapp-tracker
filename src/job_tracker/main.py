import os
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func
from sqlmodel import Field, Relationship, Session, SQLModel, create_engine, select

# --- Enums & Configuration ---


class StatusCategory(str, Enum):
    APPLIED = "applied"
    RECRUITER_CONTACT = "recruiter_contact"
    INTERVIEW = "interview"
    OFFER = "offer"
    NOT_PROCEEDING = "not_proceeding"


# Read from environment, or use localhost for local non-Docker development
DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://postgres:password@localhost:5432/jobapp_tracker"
)

engine = create_engine(DATABASE_URL, echo=True)

# --- Database Models ---


class StatusEventBase(SQLModel):
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: StatusCategory
    notes: Optional[str] = None


class StatusEvent(StatusEventBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    job_id: int = Field(foreign_key="jobopportunity.id")
    job: "JobOpportunity" = Relationship(back_populates="events")


class StatusEventCreate(StatusEventBase):
    pass


class StatusEventRead(StatusEventBase):
    id: int
    job_id: int = Field(foreign_key="jobopportunity.id")


class StatusEventUpdate(SQLModel):
    status: Optional[StatusCategory] = None
    notes: Optional[str] = None
    timestamp: Optional[datetime] = None


class JobOpportunityBase(SQLModel):
    title: str
    company: str


class JobOpportunity(JobOpportunityBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    events: List[StatusEvent] = Relationship(
        back_populates="job", sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )


class JobOpportunityCreate(JobOpportunityBase):
    pass


class JobOpportunityRead(JobOpportunityBase):
    id: int
    created_at: datetime


class JobOpportunityReadWithEvents(JobOpportunityRead):
    events: List[StatusEventRead] = []


# Add this near JobOpportunityCreate
class JobOpportunityUpdate(SQLModel):
    title: Optional[str] = None
    company: Optional[str] = None


# --- Database Dependency ---


def get_session():
    with Session(engine) as session:
        yield session


# --- FastAPI App ---

app = FastAPI(title="Job Tracker API")

# @app.on_event("startup")
# def on_startup():
#     SQLModel.metadata.create_all(engine)

# --- Endpoints ---


@app.post("/jobs/", response_model=JobOpportunityRead)
def create_job(job: JobOpportunityCreate, session: Session = Depends(get_session)):
    db_job = JobOpportunity.model_validate(job)
    session.add(db_job)
    session.commit()
    session.refresh(db_job)
    return db_job


@app.delete("/jobs/{job_id}")
def delete_job(job_id: int, session: Session = Depends(get_session)):
    job = session.get(JobOpportunity, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job opportunity not found")

    session.delete(job)
    session.commit()

    return {"message": "Job deleted successfully"}


@app.patch("/jobs/{job_id}", response_model=JobOpportunityRead)
def update_job(
    job_id: int,
    job_update: JobOpportunityUpdate,
    session: Session = Depends(get_session),
):
    db_job = session.get(JobOpportunity, job_id)
    if not db_job:
        raise HTTPException(status_code=404, detail="Job opportunity not found")

    # Extract only the fields that were explicitly set in the request
    update_data = job_update.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(db_job, key, value)

    session.add(db_job)
    session.commit()
    session.refresh(db_job)

    return db_job


@app.get("/jobs/", response_model=List[JobOpportunityRead])
def read_jobs(skip: int = 0, limit: int = 100, session: Session = Depends(get_session)):
    jobs = session.exec(select(JobOpportunity).offset(skip).limit(limit)).all()
    return jobs


@app.get("/jobs/{job_id}", response_model=JobOpportunityReadWithEvents)
def read_job(job_id: int, session: Session = Depends(get_session)):
    job = session.get(JobOpportunity, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job opportunity not found")
    return job


@app.post("/jobs/{job_id}/events/", response_model=StatusEventRead)
def create_status_event(
    job_id: int, event: StatusEventCreate, session: Session = Depends(get_session)
):
    job = session.get(JobOpportunity, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job opportunity not found")

    # Create the database model by combining the validated event data with the job_id from the URL
    db_event = StatusEvent(**event.model_dump(), job_id=job_id)

    session.add(db_event)
    session.commit()
    session.refresh(db_event)
    return db_event


@app.patch("/events/{event_id}", response_model=StatusEventRead)
def update_status_event(
    event_id: int,
    event_update: StatusEventUpdate,
    session: Session = Depends(get_session),
):
    db_event = session.get(StatusEvent, event_id)
    if not db_event:
        raise HTTPException(status_code=404, detail="Event not found")

    update_data = event_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_event, key, value)

    session.add(db_event)
    session.commit()
    session.refresh(db_event)
    return db_event


@app.delete("/events/{event_id}")
def delete_status_event(event_id: int, session: Session = Depends(get_session)):
    db_event = session.get(StatusEvent, event_id)
    if not db_event:
        raise HTTPException(status_code=404, detail="Event not found")

    session.delete(db_event)
    session.commit()
    return {"message": "Event deleted successfully"}


@app.get("/stats/status_counts", response_model=Dict[StatusCategory, int])
def read_status_counts(session: Session = Depends(get_session)):
    """Fetches the latest status for every job and returns aggregated counts."""
    subquery = (
        select(StatusEvent.job_id, func.max(StatusEvent.id).label("max_id"))
        .group_by(StatusEvent.job_id)
        .subquery()
    )

    query = (
        select(StatusEvent.status, func.count(StatusEvent.id))
        .join(subquery, StatusEvent.id == subquery.c.max_id)
        .group_by(StatusEvent.status)
    )

    results = session.exec(query).all()

    counts = {s.value: 0 for s in StatusCategory}
    for status, count in results:
        counts[status] = count

    return counts


# --- Serve Frontend ---

# Calculate the absolute path to the directory containing main.py
BASE_DIR = Path(__file__).resolve().parent

# Mount the static directory relative to this file
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/")
def read_index():
    return FileResponse(BASE_DIR / "static" / "index.html")
