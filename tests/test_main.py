import pytest
from httpx import AsyncClient, ASGITransport
from main import app
from database import get_db
import os
import tempfile
import sqlite3
import events
import database


@pytest.fixture
def test_db():
    """Create a temporary database for testing."""
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    os.environ["DATABASE_PATH"] = tmp.name
    os.environ["EVENTS_LOG_PATH"] = tmp.name.replace(".db", ".log")
    
    from database import Database
    db = Database(tmp.name)
    db.init_db()
    
    # Override FastAPI dependency
    app.dependency_overrides[get_db] = lambda: db
    
    # Also override the module-level get_db function
    original_get_db = database.get_db
    database._db_instance = db
    
    # Reset event logger singleton to use the new database
    events._event_logger_instance = None
    
    yield db
    
    # Cleanup
    app.dependency_overrides.clear()
    database._db_instance = None
    os.unlink(tmp.name)
    log_path = tmp.name.replace(".db", ".log")
    if os.path.exists(log_path):
        os.unlink(log_path)
    if "DATABASE_PATH" in os.environ:
        del os.environ["DATABASE_PATH"]
    if "EVENTS_LOG_PATH" in os.environ:
        del os.environ["EVENTS_LOG_PATH"]
    events._event_logger_instance = None


@pytest.mark.asyncio
async def test_create_lead_success(test_db):
    """Test successful lead creation."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/lead", json={
            "name": "Ирина",
            "contact": "+799****0000",
            "source": "landing",
            "comment": "Хочу консультацию по тарифам"
        })
    
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Ирина"
    assert data["contact"] == "+799****0000"
    assert data["source"] == "landing"
    assert data["comment"] == "Хочу консультацию по тарифам"
    assert "id" in data
    assert "created_at" in data
    assert data["id"] == 1
     # Verify event was logged
    event = test_db.get_event_latest()
    assert event is not None
    assert event["event_type"] == "lead_created"
    assert "New lead saved: 1" in event["message"]


@pytest.mark.asyncio
async def test_create_lead_without_comment(test_db):
    """Test lead creation without optional comment."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/lead", json={
            "name": "Петр",
            "contact": "+798****1111",
            "source": "referral"
        })
    
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Петр"
    assert data["comment"] is None
    assert data["id"] == 1


@pytest.mark.asyncio
async def test_create_lead_missing_contact(test_db):
    """Test lead creation with missing contact field."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/lead", json={
            "name": "Ирина",
            "source": "landing"
        })
    
    assert response.status_code == 400
    data = response.json()
    assert "detail" in data
    assert "Invalid request data" in data["detail"]
    assert "errors" in data


@pytest.mark.asyncio
async def test_create_lead_invalid_json(test_db):
    """Test lead creation with invalid JSON."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/lead", content="not json", headers={"Content-Type": "application/json"})
    
    assert response.status_code == 400
    data = response.json()
    assert "detail" in data


@pytest.mark.asyncio
async def test_create_lead_empty_contact(test_db):
    """Test lead creation with empty contact."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/lead", json={
            "name": "Ирина",
            "contact": "",
            "source": "landing"
        })
    
    assert response.status_code == 400
    data = response.json()
    assert "detail" in data


@pytest.mark.asyncio
async def test_create_lead_empty_name(test_db):
    """Test lead creation with empty name."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/lead", json={
            "name": "",
            "contact": "+799****0000",
            "source": "landing"
        })
    
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_lead_empty_source(test_db):
    """Test lead creation with empty source."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/lead", json={
            "name": "Ирина",
            "contact": "+799****0000",
            "source": ""
        })
    
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_health_check(test_db):
    """Test health check endpoint."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health")
    
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_database_error_handling(test_db):
    """Test database error returns 500."""
    # Delete the database file to simulate DB unavailability
    db_path = test_db.db_path
    os.unlink(db_path)
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/lead", json={
            "name": "Test",
            "contact": "+799****0000",
            "source": "test"
        })
    
    assert response.status_code == 500
    data = response.json()
    assert data["detail"] == "Database unavailable"
    
    # Check that error was logged
    # Note: We can't easily check the log here since the DB is gone


@pytest.mark.asyncio
async def test_multiple_leads(test_db):
    """Test creating multiple leads."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # First lead
        response1 = await client.post("/lead", json={
            "name": "Lead 1",
            "contact": "+799****0001",
            "source": "source1"
        })
        assert response1.status_code == 201
        data1 = response1.json()
        assert data1["id"] == 1
        
        # Second lead
        response2 = await client.post("/lead", json={
            "name": "Lead 2",
            "contact": "+799****0002",
            "source": "source2"
        })
        assert response2.status_code == 201
        data2 = response2.json()
        assert data2["id"] == 2
    
    # Verify both in database
    lead1 = test_db.get_lead(1)
    lead2 = test_db.get_lead(2)
    assert lead1["name"] == "Lead 1"
    assert lead2["name"] == "Lead 2"
    
    # Verify both events logged
    events = test_db.get_all_events()
    assert len(events) == 2
    assert events[0]["message"] == "New lead saved: 2"
    assert events[1]["message"] == "New lead saved: 1"