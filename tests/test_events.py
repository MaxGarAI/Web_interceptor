import pytest
import os
import tempfile
from events import EventLogger, get_event_logger
from database import Database


@pytest.fixture
def temp_db_and_log():
    """Create a temporary database and log file for testing."""
    tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp_db.close()
    tmp_log = tempfile.NamedTemporaryFile(suffix=".log", delete=False)
    tmp_log.close()
    
    os.environ["DATABASE_PATH"] = tmp_db.name
    os.environ["EVENTS_LOG_PATH"] = tmp_log.name
    
    db = Database(tmp_db.name)
    db.init_db()
    
    yield db, tmp_log.name
    
    # Cleanup
    os.unlink(tmp_db.name)
    os.unlink(tmp_log.name)
    if "DATABASE_PATH" in os.environ:
        del os.environ["DATABASE_PATH"]
    if "EVENTS_LOG_PATH" in os.environ:
        del os.environ["EVENTS_LOG_PATH"]


def test_log_event_to_file(temp_db_and_log):
    """Test logging an event to file."""
    db, log_path = temp_db_and_log
    logger = EventLogger(log_path)
    logger.log_event("lead_created", "New lead saved: 1")
    
    with open(log_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    assert "New lead saved: 1" in content
    assert "lead_created" in content
    assert "[" in content and "]" in content  # Timestamp format


def test_log_event_to_database(temp_db_and_log):
    """Test logging an event to database."""
    db, log_path = temp_db_and_log
    logger = EventLogger(log_path, db)
    logger.log_event("lead_created", "New lead saved: 1")
    
    event = db.get_event_latest()
    assert event is not None
    assert event["event_type"] == "lead_created"
    assert "New lead saved: 1" in event["message"]


def test_log_event_both_file_and_db(temp_db_and_log):
    """Test logging to both file and database simultaneously."""
    db, log_path = temp_db_and_log
    logger = EventLogger(log_path, db)
    logger.log_event("test_event", "Test message")
    
    # Check file
    with open(log_path, "r", encoding="utf-8") as f:
        content = f.read()
    assert "Test message" in content
    assert "test_event" in content
    
    # Check database
    event = db.get_event_latest()
    assert event["event_type"] == "test_event"
    assert event["message"] == "Test message"


def test_log_event_file_only(temp_db_and_log):
    """Test logging only to file (no database)."""
    db, log_path = temp_db_and_log
    logger = EventLogger(log_path)  # No database
    logger.log_event("file_only", "File only message")
    
    with open(log_path, "r", encoding="utf-8") as f:
        content = f.read()
    assert "File only message" in content
    assert "file_only" in content


def test_log_event_db_only(temp_db_and_log):
    """Test logging only to database (no file path)."""
    db, log_path = temp_db_and_log
    # Use a non-existent path that will fail silently
    logger = EventLogger("/nonexistent/path/events.log", db)
    logger.log_event("db_only", "DB only message")
    
    event = db.get_event_latest()
    assert event["event_type"] == "db_only"
    assert event["message"] == "DB only message"


def test_get_event_logger_singleton(temp_db_and_log):
    """Test that get_event_logger returns singleton instance."""
    import events
    # Reset global instance
    events._event_logger_instance = None
    
    logger1 = get_event_logger()
    logger2 = get_event_logger()
    assert logger1 is logger2


def test_log_event_special_characters(temp_db_and_log):
    """Test logging events with special characters."""
    db, log_path = temp_db_and_log
    logger = EventLogger(log_path, db)
    logger.log_event("special", "Message with émojis 🎉 and Cyrillic: Привет")
    
    with open(log_path, "r", encoding="utf-8") as f:
        content = f.read()
    assert "🎉" in content
    assert "Привет" in content
    
    event = db.get_event_latest()
    assert "🎉" in event["message"]
    assert "Привет" in event["message"]


def test_multiple_events_logged(temp_db_and_log):
    """Test that multiple events are all logged."""
    db, log_path = temp_db_and_log
    logger = EventLogger(log_path, db)
    
    logger.log_event("event1", "First event")
    logger.log_event("event2", "Second event")
    logger.log_event("event3", "Third event")
    
    with open(log_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    lines = content.strip().split("\n")
    assert len(lines) == 3
    assert "First event" in lines[0]
    assert "Second event" in lines[1]
    assert "Third event" in lines[2]
    
    events = db.get_all_events()
    assert len(events) == 3
    assert events[0]["message"] == "Third event"  # Most recent first
    assert events[1]["message"] == "Second event"
    assert events[2]["message"] == "First event"