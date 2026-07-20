import uuid
from pathlib import Path

import pandas as pd
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.candidate import Candidate
from app.db.models.job_description import JobDescription
from app.db.models.match_score import MatchScore
from app.db.models.pipeline_status import PipelineStatus
from app.db.models.resume import Resume
from app.services.storage import get_storage


def export_job_candidates_to_excel(db: Session, job_id: uuid.UUID) -> str:
    job = db.get(JobDescription, job_id)

    rows = db.execute(
        select(MatchScore, Candidate, Resume)
        .join(Resume, Resume.id == MatchScore.resume_id)
        .join(Candidate, Candidate.id == Resume.candidate_id)
        .where(MatchScore.job_id == job_id)
        .order_by(MatchScore.overall_score.desc())
    ).all()

    latest_status_by_candidate: dict[uuid.UUID, str] = {}
    statuses = db.scalars(
        select(PipelineStatus).where(PipelineStatus.job_id == job_id).order_by(PipelineStatus.created_at)
    )
    for s in statuses:
        latest_status_by_candidate[s.candidate_id] = s.status.value

    records = [
        {
            "Candidate Name": candidate.name,
            "Email": candidate.email,
            "Match %": round(score.overall_score * 100, 1),
            "Skills": ", ".join(resume.parsed_json.get("skills", [])),
            "Experience (yrs)": candidate.total_experience_years,
            "Status": latest_status_by_candidate.get(candidate.id, "applied"),
            "Priority": score.priority.value,
            "Interview Date": "",
            "Rationale": score.rationale,
        }
        for score, candidate, resume in rows
    ]

    df = pd.DataFrame(records)
    storage = get_storage()
    directory = Path(storage.job_dir(job.title, job.id))
    output_path = directory / f"{job.title}_candidates.xlsx"

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Candidates")
        sheet = writer.sheets["Candidates"]
        for col_idx, column in enumerate(df.columns, start=1):
            sheet.cell(row=1, column=col_idx).font = Font(bold=True)
            width = max(12, min(60, df[column].astype(str).map(len).max() if not df.empty else 12))
            sheet.column_dimensions[get_column_letter(col_idx)].width = width

    return str(output_path)
