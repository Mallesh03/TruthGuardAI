import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers.health import router as health_router
from app.routers.history import router as history_router
from app.routers.verify import router as verify_router

# ── Logging setup ──────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-7s │ %(name)s │ %(message)s",
    datefmt="%H:%M:%S",
    stream=sys.stdout,
)
logger = logging.getLogger("truthguard")

# ── Rate limiting ──────────────────────────────────────────────────
try:
    from slowapi import Limiter, _rate_limit_exceeded_handler
    from slowapi.errors import RateLimitExceeded
    from slowapi.util import get_remote_address

    limiter = Limiter(key_func=get_remote_address, default_limits=["60/minute"])
    _rate_limiter_available = True
except ImportError:
    limiter = None
    _rate_limiter_available = False
    logger.warning("slowapi not installed — rate limiting disabled")


# ── Lifespan ───────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(application: FastAPI):
    logger.info("Starting %s v0.2.0", settings.app_name)
    logger.info("CORS origins: %s", settings.parsed_cors_origins())
    logger.info("Model fallback: %s", settings.allow_model_fallback)
    logger.info("Rate limiting: %s", "enabled" if _rate_limiter_available else "disabled")
    yield
    logger.info("Shutting down %s", settings.app_name)


# ── App ────────────────────────────────────────────────────────────
app = FastAPI(
    title=settings.app_name,
    version="0.2.0",
    description="AI-powered social media post verification system",
    lifespan=lifespan,
)

if _rate_limiter_available and limiter is not None:
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.parsed_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix=settings.api_prefix)
app.include_router(verify_router, prefix=settings.api_prefix)
app.include_router(history_router, prefix=settings.api_prefix)


@app.get("/")
def root() -> dict[str, str]:
    return {"message": f"{settings.app_name} is running"}
