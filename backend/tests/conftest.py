import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["OPENAI_API_KEY"] = ""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def login(client):
    def _login(email):
        body = {"email": email, "password": "correct-horse"}
        response = client.post("/api/register", json=body)
        if response.status_code == 409:
            response = client.post("/api/login", data={"username": email, "password": body["password"]})
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _login
