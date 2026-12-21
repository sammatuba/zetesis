"""The limits of this instance follow SELF_HOSTED_PLAN and default to
researcher. No subscription row decides them."""

import os
import unittest
import uuid
from unittest import mock

from app.database.models import SubscriptionPlan
from app.helpers import subscription_limits
from app.schemas.user import CurrentUser


def _user() -> CurrentUser:
    return CurrentUser(id=uuid.uuid4(), email="reader@example.org", name="Reader")


class InstancePlan(unittest.TestCase):
    def _plan(self, value):
        env = {} if value is None else {"SELF_HOSTED_PLAN": value}
        with mock.patch.dict(os.environ, env):
            if value is None:
                os.environ.pop("SELF_HOSTED_PLAN", None)
            return subscription_limits.get_user_subscription_plan(
                mock.Mock(), _user()
            )

    def test_named_plan_is_the_plan(self):
        self.assertEqual(self._plan("researcher"), SubscriptionPlan.RESEARCHER)
        self.assertEqual(self._plan("basic"), SubscriptionPlan.BASIC)
        self.assertEqual(self._plan(" Basic "), SubscriptionPlan.BASIC)

    def test_unset_or_empty_is_researcher(self):
        self.assertEqual(self._plan(None), SubscriptionPlan.RESEARCHER)
        self.assertEqual(self._plan(""), SubscriptionPlan.RESEARCHER)

    def test_value_that_is_not_a_plan_is_researcher_with_a_warning(self):
        with self.assertLogs(subscription_limits.logger, level="WARNING") as logs:
            plan = self._plan("platinum")
        self.assertEqual(plan, SubscriptionPlan.RESEARCHER)
        self.assertIn("platinum", logs.output[0])
        self.assertIn("is not a plan", logs.output[0])

    def test_no_database_read_decides_the_plan(self):
        db = mock.Mock()
        with mock.patch.dict(os.environ, {"SELF_HOSTED_PLAN": "basic"}):
            plan = subscription_limits.get_user_subscription_plan(db, _user())
        self.assertEqual(plan, SubscriptionPlan.BASIC)
        self.assertEqual(db.mock_calls, [])
        self.assertFalse(hasattr(subscription_limits, "subscription_crud"))


class LimitsFollowThePlan(unittest.TestCase):
    """A check built on the limits stops at the number of the plan in force
    and names that number, with no offer."""

    def _project_check(self, plan_value, project_count):
        db = mock.Mock()
        db.query.return_value.join.return_value.filter.return_value.scalar.return_value = (
            project_count
        )
        env = {"SELF_HOSTED_PLAN": plan_value}
        with mock.patch.dict(os.environ, env), mock.patch.object(
            subscription_limits, "track_event"
        ):
            return subscription_limits.can_user_create_project(db, _user())

    def test_project_limit_is_the_one_of_the_plan(self):
        basic = subscription_limits.SUBSCRIPTION_LIMITS[SubscriptionPlan.BASIC]
        researcher = subscription_limits.SUBSCRIPTION_LIMITS[
            SubscriptionPlan.RESEARCHER
        ]
        basic_limit = basic[subscription_limits.PROJECTS_KEY]
        researcher_limit = researcher[subscription_limits.PROJECTS_KEY]
        self.assertLess(basic_limit, researcher_limit)

        # At the basic limit: refused on basic, allowed on researcher.
        allowed, reason = self._project_check("basic", basic_limit)
        self.assertFalse(allowed)
        self.assertIn(f"({basic_limit} projects)", reason)
        self.assertEqual(self._project_check("researcher", basic_limit), (True, None))

        allowed, reason = self._project_check("researcher", researcher_limit)
        self.assertFalse(allowed)
        self.assertIn(f"({researcher_limit} projects)", reason)

    def test_default_limits_are_the_researcher_limits(self):
        with mock.patch.dict(os.environ, {"SELF_HOSTED_PLAN": ""}):
            plan = subscription_limits.get_instance_plan()
        self.assertEqual(
            subscription_limits.get_plan_limits(plan),
            subscription_limits.SUBSCRIPTION_LIMITS[SubscriptionPlan.RESEARCHER],
        )

    def test_a_reached_limit_offers_no_upgrade(self):
        _, reason = self._project_check("basic", 99)
        self.assertIn("limit", reason)
        for word in ("upgrade", "subscription", "plan", "http", "/pricing"):
            self.assertNotIn(word, reason.lower())


if __name__ == "__main__":
    unittest.main()
