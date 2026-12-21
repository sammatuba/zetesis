"""What the removal of billing must leave true, beyond the limits themselves."""

import inspect
import unittest
from unittest.mock import patch

from app.api import auth_api
from app.database import admin, telemetry
from app.helpers import subscription_limits


class BillingRemovedTests(unittest.TestCase):
    def test_sign_in_sends_no_welcome_flag(self):
        # A client built before the survey was removed opens it on welcome=true,
        # and its endpoint is gone.
        self.assertNotIn("welcome=true", inspect.getsource(auth_api))

    def test_telemetry_reads_no_subscription_row(self):
        self.assertFalse(hasattr(telemetry, "_lookup_subscription"))
        self.assertFalse(hasattr(telemetry, "subscription_crud"))
        with patch.object(telemetry, "POSTHOG_API_KEY", "key"), patch.object(
            telemetry, "DEBUG", False
        ), patch.object(telemetry.posthog, "capture") as capture:
            telemetry.track_event(
                "project_created",
                properties={},
                user_id="00000000-0000-4000-8000-000000000001",
            )
            capture.assert_called_once()
            sent = capture.call_args.kwargs["properties"]
            self.assertNotIn("subscription_plan", sent)
            self.assertNotIn("subscription_status", sent)

    def test_admin_has_no_billing_or_survey_view(self):
        self.assertFalse(hasattr(admin, "SubscriptionAdmin"))
        self.assertFalse(hasattr(admin, "OnboardingAdmin"))

    def test_storage_limit_is_shown_in_its_unit(self):
        limits = subscription_limits.SUBSCRIPTION_LIMITS
        plan = subscription_limits.SubscriptionPlan
        key = subscription_limits.KB_SIZE_KEY
        self.assertEqual(subscription_limits._format_kb(limits[plan.BASIC][key]), "200 MB")
        self.assertEqual(
            subscription_limits._format_kb(limits[plan.RESEARCHER][key]), "3 GB"
        )


if __name__ == "__main__":
    unittest.main()
