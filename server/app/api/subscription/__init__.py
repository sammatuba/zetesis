from app.api.subscription.status import router as status_router
from fastapi import APIRouter

subscription_router = APIRouter()
subscription_router.include_router(status_router)
