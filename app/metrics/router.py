from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from ..auth.utils import decode_token
from ..database import get_db
from ..models import MetricHistory
from . import collector

router = APIRouter(prefix="/metrics", tags=["metrics"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme)) -> str:
    username = decode_token(token)
    if not username:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return username


@router.get("/cpu")
def cpu(user: str = Depends(get_current_user)):
    return collector.get_cpu()


@router.get("/ram")
def ram(user: str = Depends(get_current_user)):
    return collector.get_ram()


@router.get("/disk")
def disk(user: str = Depends(get_current_user)):
    return collector.get_disk()


@router.get("/processes")
def processes(user: str = Depends(get_current_user)):
    return collector.get_processes()


@router.get("/network")
def network(user: str = Depends(get_current_user)):
    return collector.get_network()


@router.get("/summary")
def summary(db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    data = collector.get_summary()
    record = MetricHistory(
        cpu_percent=data["cpu"]["cpu_percent"],
        ram_percent=data["ram"]["ram_percent"],
        disk_percent=data["disk"]["disk_percent"],
    )
    try:
        db.add(record)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return data


@router.get("/history")
def history(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: str = Depends(get_current_user),
):
    records = (
        db.query(MetricHistory)
        .order_by(MetricHistory.recorded_at.desc(), MetricHistory.id.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": record.id,
            "cpu_percent": record.cpu_percent,
            "ram_percent": record.ram_percent,
            "disk_percent": record.disk_percent,
            "recorded_at": record.recorded_at,
        }
        for record in records
    ]
