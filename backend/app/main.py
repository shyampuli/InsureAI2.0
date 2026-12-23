from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from app.api.routes import router
from app.config import settings
from app.db.session import Base, engine
from app.db.seed import seed_database
from app.services.observability import create_request_id, observability


# ============================================================================
# DATABASE INITIALIZATION
# ============================================================================

Base.metadata.create_all(bind=engine)

# Safe and idempotent for the local/demo application.
seed_database()


# ============================================================================
# APPLICATION
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    observability.shutdown()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "Enterprise-style AI Insurance "
        "Customer Service Assistant"
    ),
    lifespan=lifespan,
)


# ============================================================================
# CORS
# ============================================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# REQUEST ID
# ============================================================================

@app.middleware("http")
async def request_id_middleware(
    request: Request,
    call_next,
):
    request_id = create_request_id()

    request.state.request_id = request_id

    try:
        response = await call_next(request)

        response.headers["X-Request-ID"] = request_id

        return response

    except Exception as exc:
        print(
            f"[REQUEST ERROR] "
            f"{request.method} "
            f"{request.url} "
            f"request_id={request_id} "
            f"error={exc}"
        )

        raise


# ============================================================================
# GLOBAL EXCEPTION HANDLER
# ============================================================================

@app.exception_handler(Exception)
async def global_exception_handler(
    request: Request,
    exc: Exception,
):
    request_id = getattr(
        request.state,
        "request_id",
        None,
    )

    print(
        f"[ERROR] "
        f"{request.method} "
        f"{request.url} "
        f"request_id={request_id} "
        f"{type(exc).__name__}: {exc}"
    )

    return JSONResponse(
        status_code=500,
        content={
            "detail": (
                "An unexpected error occurred. "
                "Please try again."
            ),
            "request_id": request_id,
        },
    )


# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
    }


# ============================================================================
# ROOT
# ============================================================================

@app.get("/")
def root():
    return {
        "application": settings.APP_NAME,
        "status": "running",
        "environment": settings.APP_ENV,
    }


# ============================================================================
# API ROUTES
# ============================================================================

# routes.py already contains:
#
# router = APIRouter(prefix="/api")
#
# Therefore:
#
# POST /api/voice/transcribe
# POST /api/voice/synthesize
# POST /api/query
# POST /api/auth/login
# GET  /api/customer/dashboard
#
app.include_router(router)
