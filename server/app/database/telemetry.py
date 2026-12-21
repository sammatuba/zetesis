import logging
import os
from typing import Optional

from posthog import Posthog
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

POSTHOG_API_KEY = os.getenv("POSTHOG_API_KEY", None)
DEBUG = os.getenv("DEBUG", "False").lower() in ("true", "1", "t")

posthog = Posthog(
    POSTHOG_API_KEY,
    host="https://us.i.posthog.com",
    enable_exception_autocapture=True,
)

posthog_sync = Posthog(
    POSTHOG_API_KEY,
    host="https://us.i.posthog.com",
    sync_mode=True,
    enable_exception_autocapture=True,
)

if DEBUG:
    posthog.debug = True


def track_event(
    event_name,
    properties={},
    user_id=None,
    sync=False,
    db: Optional[Session] = None,
):
    """
    Track an event with PostHog.

    :param event_name: Name of the event to track.
    :param properties: Optional dictionary of properties to associate with the event.
    :param user_id: User ID to associate with the event, or None for anonymous.
    :param sync: If True, send the event synchronously (blocks until sent).
    :param db: Unused. Kept for the callers that pass their session.
    """
    if POSTHOG_API_KEY and not DEBUG:
        if user_id is None:
            user_id = "anonymous"

        if sync:
            posthog_sync.capture(
                distinct_id=user_id, event=event_name, properties=properties
            )
        else:
            posthog.capture(
                distinct_id=user_id, event=event_name, properties=properties
            )
    else:
        print(
            f"PostHog tracking disabled. Event: {event_name}, Properties: {properties}"
        )
