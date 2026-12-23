# AI Medical Report Analyzer

[![CI](https://github.com/Vinaykumar2113/AI-Medical-Report-Analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/Vinaykumar2113/AI-Medical-Report-Analyzer/actions/workflows/ci.yml)

Upload a lab report as a PDF, scan or photo. The app reads the results, marks those outside the range printed on the report, and explains them in plain language.

> For learning and information only. It is not medical advice, and it can misread a report. Check values against the original and discuss them with a doctor.

![A report with two results outside their range](docs/screenshot.png)

## Features

- Reads text PDFs directly, and scanned PDFs and images with Tesseract OCR
- Finds each test's name, value, unit and reference range
- Marks results as low, normal or high
- Writes a summary with an OpenAI model, or with fixed rules if no API key is set or the call fails
- Accounts with JWT login, and a private report history that can be deleted

## How it works

```
PDF or image -> extract.py (pypdf / OCR) -> parser.py (results + status) -> summary.py -> database
```

- **The ranges come from the report.** They differ between labs and by age and sex, so the app never supplies its own. A line without a range is skipped.
- **The status is decided by code, not the LLM.** The LLM only words the summary.
- **Little personal data is kept.** The uploaded file and its raw text are discarded. Only test names, values and ranges go to OpenAI.

## Run it

**With Docker** (app and PostgreSQL): copy `.env.example` to `.env`, fill it in, then:

```bash
docker compose up --build
```

Open http://localhost:8000. The API docs are at `/docs`.

**For development** (uses SQLite; needs Python 3.12+, Node 22+ and [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html)):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

```bash
cd frontend
npm install
npm run dev
```

Run the tests with `pytest` in `backend`.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/register`, `/api/login` | Get an access token |
| POST | `/api/reports` | Upload and analyze a report |
| GET | `/api/reports` | List your reports |
| GET, DELETE | `/api/reports/{id}` | Open or delete one report |

## Limits

- Expects one test per line, with its range on the same line. Other layouts may be missed.
- Text results such as "Positive" are not read.
- Files can be up to 10 MB and 20 pages.
- Five wrong logins block that email and address for 15 minutes. Counts are kept in memory, so they work for one server process.

## Stack

React, Vite, Python, FastAPI, SQLAlchemy, PostgreSQL, Tesseract, OpenAI API, Docker
