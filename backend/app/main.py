import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1 import api_router
from app.core.config import settings
from app.services.rate_sync import rate_sync_loop
from app.services.uploads import upload_dir, use_blob_storage


@asynccontextmanager
async def lifespan(_: FastAPI):
    sync_task: asyncio.Task | None = None
    if settings.RATE_SYNC_ENABLED and settings.rate_sync_mode == "loop":
        sync_task = asyncio.create_task(rate_sync_loop())
    yield
    if sync_task is not None:
        sync_task.cancel()
        try:
            await sync_task
        except asyncio.CancelledError:
            pass


app = FastAPI(title=f"{settings.APP_NAME} API", debug=settings.DEBUG, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-XSS-Protection"] = "0"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    if not settings.DEBUG:
        response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    if settings.DEBUG:
        raise exc
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


app.include_router(api_router)
# Local disk uploads only; on Vercel the filesystem is read-only and images live in Blob.
if not use_blob_storage() and not settings.is_serverless:
    app.mount("/uploads", StaticFiles(directory=str(upload_dir())), name="uploads")


@app.get("/api/health")
def health_check() -> dict:
    return {"status": "ok", "app": settings.APP_NAME}
