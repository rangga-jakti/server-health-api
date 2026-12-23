import os
from contextlib import asynccontextmanager
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .alert import check_and_alert
from .auth.router import router as auth_router
from .database import Base, SessionLocal, engine
from .metrics.collector import get_summary
from .metrics.router import router as metrics_router
from .models import MetricHistory

STATIC_DIR = Path(__file__).resolve().parent / "static"
scheduler = BackgroundScheduler()


def collect_metrics():
    db = SessionLocal()
    try:
        data = get_summary()
        cpu = data["cpu"]["cpu_percent"]
        ram = data["ram"]["ram_percent"]
        disk = data["disk"]["disk_percent"]
        db.add(
            MetricHistory(
                cpu_percent=cpu,
                ram_percent=ram,
                disk_percent=disk,
            )
        )
        db.commit()
        check_and_alert(cpu, ram, disk)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def scheduler_enabled() -> bool:
    return os.getenv("ENABLE_SCHEDULER", "true").lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if scheduler_enabled() and not scheduler.running:
        scheduler.add_job(
            collect_metrics,
            "interval",
            minutes=5,
            id="collect_metrics",
            replace_existing=True,
        )
        scheduler.start()
    try:
        yield
    finally:
        if scheduler.running:
            scheduler.shutdown(wait=False)


app = FastAPI(
    title="Server Health Monitor API",
    description="Monitor CPU, RAM, Disk, and Processes via REST API",
    version="1.0.0",
    lifespan=lifespan,
)

if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

app.include_router(auth_router)
app.include_router(metrics_router)


@app.get("/")
def root():
    index = STATIC_DIR / "index.html"
    if index.is_file():
        return FileResponse(index)
    return {"name": "Server Health Monitor API", "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "ok"}
