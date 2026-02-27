import pytest
from fastapi.testclient import TestClient
from jobapp_tracker.main import app, get_session
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

sqlite_url = "sqlite://"

engine = create_engine(
    sqlite_url, connect_args={"check_same_thread": False}, poolclass=StaticPool
)


@pytest.fixture(name="session")
def session_fixture():
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    SQLModel.metadata.drop_all(engine)


@pytest.fixture(name="client")
def client_fixture(session: Session):
    def get_session_override():
        return session

    app.dependency_overrides[get_session] = get_session_override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


# --- Tests ---


def test_create_job(client: TestClient):
    response = client.post(
        "/jobs/", json={"title": "Software Engineer", "company": "Google"}
    )
    data = response.json()
    assert response.status_code == 200
    assert data["title"] == "Software Engineer"
    assert "id" in data


def test_read_jobs(client: TestClient):
    client.post("/jobs/", json={"title": "Data Scientist", "company": "OpenAI"})
    response = client.get("/jobs/")
    data = response.json()
    assert response.status_code == 200
    assert len(data) >= 1


def test_create_status_event(client: TestClient):
    job_resp = client.post("/jobs/", json={"title": "DevOps", "company": "Amazon"})
    job_id = job_resp.json()["id"]

    event_data = {"status": "applied", "notes": "Applied on LinkedIn"}
    response = client.post(f"/jobs/{job_id}/events/", json=event_data)
    data = response.json()

    assert response.status_code == 200
    assert data["status"] == "applied"
    assert data["job_id"] == job_id


def test_read_job_with_events(client: TestClient):
    job_resp = client.post("/jobs/", json={"title": "Frontend", "company": "Meta"})
    job_id = job_resp.json()["id"]
    client.post(f"/jobs/{job_id}/events/", json={"status": "applied"})

    response = client.get(f"/jobs/{job_id}")
    data = response.json()

    assert response.status_code == 200
    assert len(data["events"]) == 1


def test_404_on_missing_job(client: TestClient):
    assert client.get("/jobs/9999").status_code == 404
    assert (
        client.post("/jobs/9999/events/", json={"status": "applied"}).status_code == 404
    )
