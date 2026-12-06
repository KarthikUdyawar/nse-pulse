from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.core.config import get_settings
from app.models import DailyBriefing
from app.schemas.schemas import (
    BriefingOut,
    OverviewOut,
    ProcessResultOut,
    SectorInsight,
    TrendingCompany,
)
from app.services.insight_service import InsightService

router = APIRouter()


@router.get("/overview", response_model=OverviewOut)
def market_overview(db: Session = Depends(get_db)) -> OverviewOut:
    return InsightService(db).get_overview()


@router.get("/trending", response_model=list[TrendingCompany])
def trending(db: Session = Depends(get_db)) -> list[TrendingCompany]:
    return InsightService(db).trending_companies()


@router.get("/sectors", response_model=list[SectorInsight])
def sectors(db: Session = Depends(get_db)) -> list[SectorInsight]:
    return InsightService(db).sector_insights()


@router.get("/briefing", response_model=BriefingOut)
def daily_briefing(db: Session = Depends(get_db)) -> DailyBriefing:
    from fastapi import HTTPException

    briefing = db.query(DailyBriefing).order_by(DailyBriefing.briefing_date.desc()).first()
    if not briefing:
        raise HTTPException(404, "No briefing available yet")
    return briefing


@router.post("/process-pending", response_model=ProcessResultOut)
def process_pending(db: Session = Depends(get_db)) -> ProcessResultOut:
    settings = get_settings()
    svc = InsightService(db)
    n = svc.process_pending_batch(batch_size=settings.ai_batch_size)
    return ProcessResultOut(processed=n)
