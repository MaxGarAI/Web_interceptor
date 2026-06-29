import pytest
import os
import tempfile
import sqlite3
from database import Database, init_db, get_db


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    os.environ["DATABASE_PATH"] = tmp.name
    
    db = Database(tmp.name)
    db.init_db()
    
    yield db
    
    # Cleanup
    os.unlink(tmp.name)
    if "DATABASE_PATH" in os.environ:
        del os.environ["DATABASE_PATH"]


def test_init_db_creates_leads_table(temp_db):
    """Test that init_db creates the leads table."""
    import sqlite3
    conn = sqlite3.connect(temp_db.db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='leads'")
    assert cursor.fetchone() is not None
    conn.close()


def test_init_db_creates_events_table(temp_db):
    """Test that init_db creates the events table."""
    import sqlite3
    conn = sqlite3.connect(temp_db.db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='events'")
    assert cursor.fetchone() is not None
    conn.close()


def test_insert_lead(temp_db):
    """Test inserting a lead returns an ID."""
    lead_id = temp_db.insert_lead("Ирина", "+799****0000", "landing", "Хочу консультацию")
    assert lead_id == 1
    
    lead = temp_db.get_lead(lead_id)
    assert lead is not None
    assert lead["name"] == "Ирина"
    assert lead["contact"] == "+799****0000"
    assert lead["source"] == "landing"
    assert lead["comment"] == "Хочу консультацию"
    assert "created_at" in lead


def test_insert_lead_without_comment(temp_db):
    """Test inserting a lead without comment."""
    lead_id = temp_db.insert_lead("Петр", "+798****1111", "referral")
    assert lead_id == 1
    
    lead = temp_db.get_lead(lead_id)
    assert lead["comment"] is None


def test_get_lead_not_found(temp_db):
    """Test getting a non-existent lead returns None."""
    lead = temp_db.get_lead(999)
    assert lead is None


def test_get_all_leads(temp_db):
    """Test getting all leads with pagination."""
    temp_db.insert_lead("Lead 1", "+799****0001", "source1")
    temp_db.insert_lead("Lead 2", "+799****0002", "source2")
    temp_db.insert_lead("Lead 3", "+799****0003", "source3")
    
    leads = temp_db.get_all_leads(limit=2, offset=0)
    assert len(leads) == 2
    assert leads[0]["name"] == "Lead 3"  # Most recent first
    assert leads[1]["name"] == "Lead 2"
    
    leads = temp_db.get_all_leads(limit=2, offset=2)
    assert len(leads) == 1
    assert leads[0]["name"] == "Lead 1"


def test_log_event(temp_db):
    """Test logging an event to the events table."""
    event_id = temp_db.log_event("lead_created", "New lead saved: 1")
    assert event_id == 1
    
    event = temp_db.get_event_latest()
    assert event is not None
    assert event["event_type"] == "lead_created"
    assert event["message"] == "New lead saved: 1"
    assert "created_at" in event


def test_get_event_latest_empty(temp_db):
    """Test getting latest event from empty table."""
    event = temp_db.get_event_latest()
    assert event is None


def test_get_all_events(temp_db):
    """Test getting all events with pagination."""
    temp_db.log_event("event1", "Message 1")
    temp_db.log_event("event2", "Message 2")
    temp_db.log_event("event3", "Message 3")
    
    events = temp_db.get_all_events(limit=2, offset=0)
    assert len(events) == 2
    assert events[0]["event_type"] == "event3"  # Most recent first
    assert events[1]["event_type"] == "event2"
    
    events = temp_db.get_all_events(limit=2, offset=2)
    assert len(events) == 1
    assert events[0]["event_type"] == "event1"


def test_database_connection_error_handling(temp_db):
    """Test that database errors are properly raised."""
    # Close the connection by deleting the file
    db_path = temp_db.db_path
    os.unlink(db_path)
    
    with pytest.raises(sqlite3.Error):
        temp_db.insert_lead("Test", "+799****0000", "test")
    
    # Recreate the file for fixture cleanup
    open(db_path, 'w').close()


def test_global_get_db_singleton(temp_db):
    """Test that get_db returns singleton instance."""
    import database
    # Reset global instance
    database._db_instance = None
    os.environ["DATABASE_PATH"] = temp_db.db_path
    
    db1 = get_db()
    db2 = get_db()
    assert db1 is db2
    
    # Cleanup
    database._db_instance = None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])