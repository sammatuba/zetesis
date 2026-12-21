import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from app.database.crud.base_crud import CRUDBase
from app.database.models import Subscription, SubscriptionStatus
from pydantic import BaseModel
from sqlalchemy.orm import Session


class SubscriptionCreate(BaseModel):
    """Schema for creating a subscription"""

    user_id: uuid.UUID
    status: str = SubscriptionStatus.INCOMPLETE.value
    current_period_start: Optional[datetime] = None
    current_period_end: Optional[datetime] = None
    cancel_at_period_end: bool = False


class SubscriptionUpdate(BaseModel):
    """Schema for updating a subscription"""

    status: Optional[str] = None
    current_period_start: Optional[datetime] = None
    current_period_end: Optional[datetime] = None
    cancel_at_period_end: Optional[bool] = None


class CRUDSubscription(CRUDBase[Subscription, SubscriptionCreate, SubscriptionUpdate]):
    """Access to the subscription rows of the original project.

    This instance takes no payment and no row decides a plan or a limit
    (see app.helpers.subscription_limits). The table and its rows stay."""

    def get_by_user_id(self, db: Session, user_id: uuid.UUID) -> Optional[Subscription]:
        """Get subscription by user_id"""
        return db.query(self.model).filter(self.model.user_id == user_id).first()

    def create_or_update(
        self, db: Session, user_id: uuid.UUID, subscription_data: Dict[str, Any]
    ) -> Subscription:
        """Create a subscription or update if exists"""
        subscription = self.get_by_user_id(db, user_id)

        if subscription:
            # Update existing subscription
            for key, value in subscription_data.items():
                setattr(subscription, key, value)
            db.commit()
            db.refresh(subscription)
            return subscription

        # Create new subscription
        create_data = SubscriptionCreate(user_id=user_id, **subscription_data)
        return self.create(db, obj_in=create_data)


subscription_crud = CRUDSubscription(Subscription)
