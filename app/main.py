from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import HTTPException, RequestValidationError
from fastapi.responses import JSONResponse

from .database import engine
from .models import Base
from .routers.rule_sets import router as rule_sets_router
from .routers.rules import router as rules_router


def _error_body(message: str, details: list[str] | None = None) -> dict:
    return {
        "message": message,
        "errorCode": 0,
        "details": details or [],
        "links": [],
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(title="RuleSet API", version="1.0.0", lifespan=lifespan)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_body(detail),
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    details = []
    for error in exc.errors():
        loc = " -> ".join(str(x) for x in error.get("loc", ()))
        msg = error.get("msg", "")
        details.append(f"{loc}: {msg}")
    return JSONResponse(
        status_code=400,
        content=_error_body("Validation failed", details),
    )


app.include_router(rule_sets_router)
app.include_router(rules_router)