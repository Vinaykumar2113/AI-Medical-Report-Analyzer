import io
import shutil

import pytest
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas

LINES = ["Patient Name: Test Person", "Hemoglobin 11.2 g/dL 13.0 - 17.0", "Sodium 140 mmol/L 135 - 145"]


def make_pdf(lines=LINES):
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    for i, line in enumerate(lines):
        pdf.drawString(60, 760 - i * 20, line)
    pdf.save()
    return buffer.getvalue()


def make_image(fmt):
    image = Image.new("RGB", (1400, 400), "white")
    draw = ImageDraw.Draw(image)
    for i, line in enumerate(LINES):
        draw.text((60, 50 + i * 90), line, fill="black", font=ImageFont.load_default(size=44))
    buffer = io.BytesIO()
    image.save(buffer, fmt)
    return buffer.getvalue()


def upload(client, headers, data, name="report.pdf"):
    return client.post("/api/reports", headers=headers, files={"file": (name, data)})


def test_pdf_is_analyzed_and_saved(client, login):
    headers = login("a@example.com")
    response = upload(client, headers, make_pdf())
    assert response.status_code == 201
    body = response.json()
    assert body["method"] == "text" and body["summary_source"] == "rules"
    assert {r["name"]: r["status"] for r in body["results"]} == {"Hemoglobin": "low", "Sodium": "normal"}
    assert "Test Person" not in response.text
    assert body["id"] in [r["id"] for r in client.get("/api/reports", headers=headers).json()]


@pytest.mark.skipif(not shutil.which("tesseract"), reason="Tesseract is not installed")
@pytest.mark.parametrize("fmt, name", [("PNG", "scan.png"), ("PDF", "scan.pdf")])
def test_scans_are_read_with_ocr(client, login, fmt, name):
    response = upload(client, login("a@example.com"), make_image(fmt), name)
    assert response.status_code == 201, response.text
    assert response.json()["method"] == "ocr"
    assert response.json()["results"][0]["value"] == 11.2


@pytest.mark.parametrize("data", [b"not a report", b"%PDF-1.4 broken", make_pdf(["Nothing useful is on this page at all"])])
def test_unreadable_files_get_a_clear_error(client, login, data):
    response = upload(client, login("a@example.com"), data)
    assert response.status_code == 422 and isinstance(response.json()["detail"], str)


def test_large_files_are_refused(client, login):
    assert upload(client, login("a@example.com"), b"x" * (10 * 1024 * 1024 + 1)).status_code == 413


def test_users_cannot_reach_each_others_reports(client, login):
    owner, other = login("a@example.com"), login("b@example.com")
    url = f"/api/reports/{upload(client, owner, make_pdf()).json()['id']}"
    assert client.get(url, headers=other).status_code == 404
    assert client.delete(url, headers=other).status_code == 404
    assert client.delete(url, headers=owner).status_code == 204
    assert client.get(url, headers=owner).status_code == 404


def test_login_rules(client, login):
    login("a@example.com")
    assert client.get("/api/reports").status_code == 401
    assert client.get("/api/reports", headers={"Authorization": "Bearer nope"}).status_code == 401
    assert client.post("/api/login", data={"username": "a@example.com", "password": "wrong"}).status_code == 401
    assert client.post("/api/login", data={"username": "A@Example.com", "password": "correct-horse"}).status_code == 200
    assert client.post("/api/register", json={"email": "a@example.com", "password": "correct-horse"}).status_code == 409
    assert client.post("/api/register", json={"email": "c@example.com", "password": "short"}).status_code == 422


def test_repeated_wrong_logins_are_blocked(client, login):
    login("guess@example.com")
    wrong = {"username": "guess@example.com", "password": "wrong"}
    assert [client.post("/api/login", data=wrong).status_code for _ in range(6)] == [401] * 5 + [429]
    assert client.post("/api/login", data=wrong | {"password": "correct-horse"}).status_code == 429


def test_llm_failure_falls_back_to_rules(client, login, monkeypatch):
    monkeypatch.setattr("app.summary.OPENAI_API_KEY", "invalid")
    monkeypatch.setattr("openai.OpenAI", lambda **_: (_ for _ in ()).throw(RuntimeError("down")))
    assert upload(client, login("a@example.com"), make_pdf()).json()["summary_source"] == "rules"
