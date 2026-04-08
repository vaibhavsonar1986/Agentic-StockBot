import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.orders import router as orders_router
from app.api.portfolio import router as portfolio_router
from app.api.recommendations import router as recommendations_router
from app.api.reports import router as reports_router
from app.api.settings import router as settings_router
from app.api.stocks import router as stocks_router
from app.api.watchlist import router as watchlist_router
from app.config import settings

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: start scheduler
    try:
        from app.scheduler.setup import create_scheduler
        scheduler = create_scheduler()
        scheduler.start()
        logger.info("Scheduler started")
    except Exception as e:
        logger.warning(f"Scheduler failed to start: {e}")
        scheduler = None

    yield

    # Shutdown: stop scheduler
    if scheduler:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")


app = FastAPI(title="StockBot", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(portfolio_router)
app.include_router(orders_router)
app.include_router(watchlist_router)
app.include_router(stocks_router)
app.include_router(recommendations_router)
app.include_router(settings_router)
app.include_router(reports_router)


@app.get("/api/health")
def health_check():
    return {"status": "ok"}
