from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .config import MAX_UPLOAD_BYTES
from .db import Base, Report, User, engine, get_db
from .extract import ExtractionError, extract_text
from .parser import parse_results
from .ratelimit import check_login_allowed, clear_failures, record_failure
from .security import create_token, current_user, hash_password, verify_password
from .summary import summarize


class Credentials(BaseModel):
    email: str = Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8)

    @field_validator("email")
    @classmethod
    def lowercase(cls, value: str) -> str:
        return value.lower()

    @field_validator("password")
    @classmethod
    def fits_bcrypt(cls, value: str) -> str:
        if len(value.encode()) > 72:
            raise ValueError("Password is too long")
        return value


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ReportListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    created_at: datetime


class ReportOut(ReportListItem):
    method: str
    results: list[dict]
    summary: str
    summary_source: str


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="AI Medical Report Analyzer", version="1.0.0", lifespan=lifespan)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/register", response_model=Token, status_code=201)
def register(body: Credentials, db: Session = Depends(get_db)):
    user = User(email=body.email, password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "That email is already registered")
    return Token(access_token=create_token(user.id))


@app.post("/api/login", response_model=Token)
def login(request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    ip, email = request.client.host if request.client else "", form.username.lower()
    check_login_allowed(ip, email)
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(form.password, user.password_hash):
        record_failure(ip, email)
        raise HTTPException(401, "Wrong email or password")
    clear_failures(ip, email)
    return Token(access_token=create_token(user.id))


@app.post("/api/reports", response_model=ReportOut, status_code=201)
def analyze(file: UploadFile, user: User = Depends(current_user), db: Session = Depends(get_db)):
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Files can be at most 10 MB")
    try:
        text, method = extract_text(data)
    except ExtractionError as error:
        raise HTTPException(422, str(error))
    results = parse_results(text)
    if not results:
        raise HTTPException(422, "No test results with reference ranges were found in this file")
    summary, source = summarize(results)
    report = Report(
        user_id=user.id, filename=(file.filename or "report")[:255], method=method,
        results=results, summary=summary, summary_source=source,
    )
    db.add(report)
    db.commit()
    return report


@app.get("/api/reports", response_model=list[ReportListItem])
def history(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Report).where(Report.user_id == user.id).order_by(Report.id.desc())).all()


def own_report(report_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)) -> Report:
    report = db.get(Report, report_id)
    if report is None or report.user_id != user.id:
        raise HTTPException(404, "Report not found")
    return report


@app.get("/api/reports/{report_id}", response_model=ReportOut)
def get_report(report: Report = Depends(own_report)):
    return report


@app.delete("/api/reports/{report_id}", status_code=204)
def delete_report(report: Report = Depends(own_report), db: Session = Depends(get_db)):
    db.delete(report)
    db.commit()


# In Docker the built frontend is served by the API, so the app has one address.
static = Path(__file__).parent.parent / "static"
if static.is_dir():
    app.mount("/", StaticFiles(directory=static, html=True), name="frontend")
