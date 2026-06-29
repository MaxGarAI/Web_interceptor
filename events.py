import os
from datetime import datetime
from typing import Optional
from database import Database


class EventLogger:
    def __init__(self, log_path: Optional[str] = None, db: Optional[Database] = None):
        self.log_path = log_path or os.getenv("EVENTS_LOG_PATH", "events.log")
        self.db = db
    
    def log_event(self, event_type: str, message: str) -> None:
        timestamp = datetime.now().isoformat()
        log_line = f"[{timestamp}] {event_type}: {message}\n"
        
        # Log to file
        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(log_line)
        except IOError:
            pass  # Silently fail file logging
        
        # Log to database
        if self.db:
            try:
                self.db.log_event(event_type, message)
            except Exception:
                pass  # Silently fail DB logging


_event_logger_instance: Optional[EventLogger] = None

def get_event_logger() -> EventLogger:
    global _event_logger_instance
    if _event_logger_instance is None:
        log_path = os.getenv("EVENTS_LOG_PATH", "events.log")
        from database import get_db
        _event_logger_instance = EventLogger(log_path, get_db())
    return _event_logger_instance