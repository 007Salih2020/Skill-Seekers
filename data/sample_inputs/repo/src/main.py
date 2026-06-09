import logging
import os
import uuid
from datetime import UTC, datetime

from fastapi import FastAPI, Request


def configure_logger() -> logging.Logger:
    logger = logging.getLogger("sample-service")
    if logger.handlers:
        return logger
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    return logger


logger = configure_logger()
app = FastAPI(title="Sample Service")


@app.middleware("http")
async def request_logging(request: Request, call_next):
    correlation_id = request.headers.get("x-correlation-id", str(uuid.uuid4()))
    logger.info(
        "request.started",
        extra={
            "correlation_id": correlation_id,
            "path": request.url.path,
            "method": request.method,
        },
    )
    response = await call_next(request)
    logger.info(
        "request.completed",
        extra={
            "correlation_id": correlation_id,
            "status_code": response.status_code,
        },
    )
    response.headers["x-correlation-id"] = correlation_id
    return response


def emit_audit_event(actor: str, action: str, outcome: str) -> None:
    logger.warning(
        "audit.event",
        extra={
            "actor": actor,
            "action": action,
            "outcome": outcome,
            "event_time": datetime.now(UTC).isoformat(),
        },
    )


@app.get("/health")
async def health():
    emit_audit_event(actor="system", action="health_check", outcome="success")
    return {"status": "ok"}
