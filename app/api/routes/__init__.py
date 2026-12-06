from fastapi import APIRouter

from app.api.routes import companies, feeds, health, insights, news, system

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(feeds.router, prefix="/feeds", tags=["feeds"])
api_router.include_router(news.router, prefix="/news", tags=["news"])
api_router.include_router(companies.router, prefix="/companies", tags=["companies"])
api_router.include_router(insights.router, prefix="/insights", tags=["insights"])
api_router.include_router(system.router, prefix="/system", tags=["system"])
