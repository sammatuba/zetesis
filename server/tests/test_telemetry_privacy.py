"""Private reading data must not be printed when analytics are off."""
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from app.database import telemetry


class TelemetryPrivacyTests(unittest.TestCase):
    def test_no_client_or_console_fallback(self):
        for key, debug in [(None, False), ("", False), ("unused", True)]:
            with patch.object(telemetry, "POSTHOG_API_KEY", key), patch.object(telemetry, "DEBUG", debug):
                self.assertIsNone(telemetry._client(sync=False))
                self.assertIsNone(telemetry._client(sync=True))
        with patch.object(telemetry, "posthog", None), patch.object(telemetry, "posthog_sync", None):
            output = io.StringIO()
            with redirect_stdout(output):
                for sync in [False, True]:
                    telemetry.track_event("note", {"title": "private"}, "reader", sync=sync)
            self.assertEqual(output.getvalue(), "")

    def test_enabled_client_never_attaches_exception_hooks(self):
        with patch.object(telemetry, "POSTHOG_API_KEY", "test"), patch.object(
            telemetry, "DEBUG", False
        ), patch.object(telemetry, "Posthog") as posthog:
            for sync in [False, True]:
                telemetry._client(sync=sync)
                posthog.assert_called_with(
                    "test", host="https://us.i.posthog.com", sync_mode=sync,
                    enable_exception_autocapture=False,
                )

    def test_explicit_event_delivery(self):
        client = Mock()
        with patch.object(telemetry, "posthog_sync", client):
            telemetry.track_event("finish", sync=True)
        client.capture.assert_called_once_with(distinct_id="anonymous", event="finish", properties={})
