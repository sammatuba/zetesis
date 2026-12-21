"""The two usage endpoints keep their paths and their fields, and the payment
and referral routes are gone.

The field names below are the ones the endpoints answered with before the
payment code was removed; the client's limit checks read them."""

import os
import unittest
import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.api.subscription import subscription_router
from app.api.webhook_api import webhook_router
from app.auth.dependencies import get_required_user
from app.database.database import get_db
from app.helpers import subscription_limits
from app.schemas.user import CurrentUser
from fastapi import FastAPI
from fastapi.testclient import TestClient

LIMIT_FIELDS = {
    "paper_uploads",
    "knowledge_base_size",
    "chat_credits_weekly",
    "audio_overviews_weekly",
    "projects",
    "data_tables_weekly",
    "discover_searches_weekly",
    "project_papers",
}

USAGE_FIELDS = {
    "paper_uploads",
    "paper_uploads_remaining",
    "knowledge_base_size",
    "knowledge_base_size_remaining",
    "chat_credits_used",
    "chat_credits_remaining",
    "audio_overviews_used",
    "audio_overviews_remaining",
    "projects",
    "projects_remaining",
    "data_tables_used",
    "data_tables_remaining",
    "discover_searches_used",
    "discover_searches_remaining",
}

SUBSCRIPTION_FIELDS = {
    "has_subscription",
    "had_subscription",
    "requires_payment_update",
    "subscription",
    "scheduled_change",
}

REMOVED = (
    ("post", "/api/subscription/create-checkout-session"),
    ("get", "/api/subscription/session-status"),
    ("post", "/api/subscription/change-interval"),
    ("post", "/api/subscription/cancel-scheduled-change"),
    ("post", "/api/subscription/create-portal-session"),
    ("post", "/api/subscription/resubscribe"),
    ("post", "/api/subscription/stripe"),
    ("post", f"/api/webhooks/internal/referral-settle/{uuid.uuid4()}"),
)


class UsageEndpoints(unittest.TestCase):
    def setUp(self) -> None:
        app = FastAPI()
        app.include_router(subscription_router, prefix="/api/subscription")
        app.include_router(webhook_router, prefix="/api/webhooks")
        self.db = MagicMock()
        app.dependency_overrides[get_db] = lambda: self.db
        app.dependency_overrides[get_required_user] = lambda: CurrentUser(
            id=uuid.uuid4(), email="reader@example.org", name="Reader"
        )
        self.app = app
        self.client = TestClient(app)

        # The counts come from the database; here each one is a fixed number.
        counts = (
            (subscription_limits.paper_crud, "get_total_paper_count", 3),
            (subscription_limits.paper_crud, "get_size_of_knowledge_base", 2048),
            (subscription_limits.message_crud, "get_chat_credits_used_this_week", 40),
            (
                subscription_limits.audio_overview_crud,
                "get_audio_overviews_used_this_week",
                1,
            ),
            (
                subscription_limits.data_table_job_crud,
                "get_data_table_jobs_used_this_week",
                2,
            ),
            (subscription_limits.discover_search_crud, "get_searches_this_week", 5),
            (
                subscription_limits.project_crud,
                "get_all_projects_by_user_with_metadata",
                [object(), object()],
            ),
        )
        for target, name, value in counts:
            patcher = patch.object(target, name, return_value=value)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = patch.object(subscription_limits, "track_event")
        patcher.start()
        self.addCleanup(patcher.stop)

    def _usage(self, plan: str):
        with patch.dict(os.environ, {"SELF_HOSTED_PLAN": plan}):
            response = self.client.get("/api/subscription/usage")
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_usage_keeps_its_fields(self):
        body = self._usage("researcher")
        self.assertEqual(set(body), {"plan", "limits", "usage"})
        self.assertEqual(set(body["limits"]), LIMIT_FIELDS)
        self.assertEqual(set(body["usage"]), USAGE_FIELDS)
        self.assertEqual(body["plan"], "researcher")
        self.assertEqual(body["limits"]["paper_uploads"], 500)
        self.assertEqual(body["limits"]["projects"], 100)
        self.assertEqual(body["usage"]["paper_uploads"], 3)
        self.assertEqual(body["usage"]["paper_uploads_remaining"], 497)
        self.assertEqual(body["usage"]["projects"], 2)
        self.assertEqual(body["usage"]["projects_remaining"], 98)
        self.assertEqual(body["usage"]["chat_credits_remaining"], 150000 - 40)

    def test_usage_follows_the_plan_of_the_instance(self):
        body = self._usage("basic")
        self.assertEqual(body["plan"], "basic")
        self.assertEqual(body["limits"]["paper_uploads"], 10)
        self.assertEqual(body["limits"]["projects"], 2)
        self.assertEqual(body["usage"]["projects_remaining"], 0)

        with patch.dict(os.environ, {"SELF_HOSTED_PLAN": ""}):
            unset = self.client.get("/api/subscription/usage").json()
        self.assertEqual(unset["plan"], "researcher")
        self.assertEqual(unset["limits"], self._usage("researcher")["limits"])

    def test_user_subscription_keeps_its_fields_and_says_no_subscription(self):
        response = self.client.get("/api/subscription/user-subscription")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(set(body), SUBSCRIPTION_FIELDS)
        self.assertEqual(
            body,
            {
                "has_subscription": False,
                "had_subscription": False,
                "requires_payment_update": False,
                "subscription": None,
                "scheduled_change": None,
            },
        )
        # No subscription row is read to answer.
        self.assertEqual(self.db.mock_calls, [])

    def test_removed_routes_answer_404(self):
        for method, path in REMOVED:
            with self.subTest(path=path):
                response = getattr(self.client, method)(path)
                self.assertEqual(response.status_code, 404)

    def test_only_the_two_usage_routes_remain_and_no_referral_route(self):
        paths = set(self.app.openapi()["paths"])
        self.assertEqual(
            {path for path in paths if path.startswith("/api/subscription")},
            {"/api/subscription/user-subscription", "/api/subscription/usage"},
        )
        self.assertEqual({path for path in paths if "referral" in path}, set())

    def test_the_server_registers_no_payment_referral_or_survey_router(self):
        app_dir = Path(__file__).resolve().parents[1] / "app"
        main = (app_dir / "main.py").read_text(encoding="utf-8")
        for needle in ("referral", "onboarding", "stripe"):
            self.assertNotIn(needle, main.lower())
        self.assertIn('prefix="/api/subscription"', main)
        for path in app_dir.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("import stripe", text, path.name)
            self.assertNotIn("stripe.", text.replace("stripe.com", ""), path.name)


if __name__ == "__main__":
    unittest.main()
