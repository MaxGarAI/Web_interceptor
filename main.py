import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request, Depends, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
import sqlite3

from models import LeadCreate, LeadResponse
from database import Database, get_db, init_db
from events import get_event_logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    init_db()
    yield
    # Shutdown (if needed)


app = FastAPI(
    title="Lead Webhook Service",
    version="1.0.0",
    lifespan=lifespan
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Convert errors to serializable format
    serializable_errors = []
    for error in exc.errors():
        serializable_error = error.copy()
        if 'ctx' in serializable_error and 'error' in serializable_error['ctx']:
            # Convert ValueError to string
            serializable_error['ctx'] = {'error': str(serializable_error['ctx']['error'])}
        serializable_errors.append(serializable_error)
    
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": "Invalid request data", "errors": serializable_errors}
    )


@app.exception_handler(ValidationError)
async def pydantic_validation_exception_handler(request: Request, exc: ValidationError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": "Invalid request data", "errors": exc.errors()}
    )


@app.exception_handler(sqlite3.Error)
async def database_exception_handler(request: Request, exc: sqlite3.Error):
    get_event_logger().log_event("db_error", f"Database error: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Database unavailable"}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    get_event_logger().log_event("server_error", f"Internal error: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"}
    )


@app.post("/lead", response_model=LeadResponse, status_code=status.HTTP_201_CREATED)
async def create_lead(lead: LeadCreate, db: Database = Depends(get_db)):
    try:
        lead_id = db.insert_lead(
            name=lead.name,
            contact=lead.contact,
            source=lead.source,
            comment=lead.comment
        )
        
        # Log event
        get_event_logger().log_event("lead_created", f"New lead saved: {lead_id}")
        
        # Return created lead
        created_lead = db.get_lead(lead_id)
        return LeadResponse(**created_lead)
    
    except sqlite3.Error as e:
        get_event_logger().log_event("db_error", f"Failed to insert lead: {str(e)}")
        raise HTTPException(status_code=500, detail="Database unavailable")


@app.get("/health")
async def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host=host, port=port)