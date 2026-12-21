import logging

from app.auth.dependencies import get_required_user
from app.database.database import get_db
from app.helpers.subscription_limits import get_user_usage_info
from app.schemas.user import CurrentUser
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/user-subscription")
async def get_user_subscription(
    current_user: CurrentUser = Depends(get_required_user),
):
    """This instance takes no payment, so no user has a subscription.

    The path and the fields stay for clients that read them; every field has
    the constant value of "no subscription". The limits that apply are in
    /usage."""
    return {
        "has_subscription": False,
        "had_subscription": False,
        "requires_payment_update": False,
        "subscription": None,
        "scheduled_change": None,
    }


@router.get("/usage")
async def get_user_usage(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_required_user),
):
    """Get the current user's usage and the limits of this instance"""
    try:
        usage_info = get_user_usage_info(db, current_user)
        return usage_info
    except Exception as e:
        logger.error(f"Error getting user usage: {e}")
        raise HTTPException(status_code=500, detail=str(e))
