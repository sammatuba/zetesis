import os
from typing import Optional

from posthog import Posthog
from sqlalchemy.orm import Session

POSTHOG_API_KEY = os.getenv("POSTHOG_API_KEY", None)
DEBUG = os.getenv("DEBUG", "False").lower() in ("true", "1", "t")

# Disabled means no client, exception hooks, or event properties in stdout.
# Automatic exception capture can include document URLs or request data.
def _client(*, sync: bool):
    if not POSTHOG_API_KEY or DEBUG:
        return None
    return Posthog(
        POSTHOG_API_KEY,
        host="https://us.i.posthog.com",
        sync_mode=sync,
        enable_exception_autocapture=False,
    )


posthog = _client(sync=False)
posthog_sync = _client(sync=True)


def track_event(
    event_name,
    properties=None,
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
    client = posthog_sync if sync else posthog
    if client is None:
        return
    client.capture(
        distinct_id=user_id if user_id is not None else "anonymous",
        event=event_name,
        properties=properties or {},
    )
