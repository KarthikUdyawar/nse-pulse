from fastapi import APIRouter

from app.schemas.schemas import HealthOut

router = APIRouter()


@router.get("/health")
def health() -> HealthOut:
    return HealthOut(status="healthy", service="nse-pulse")
