"""The admin user form leaves the rows of the removed features alone."""

import asyncio
import unittest
from unittest.mock import MagicMock

from app.database import admin
from sqlalchemy.orm import Session

LEGACY_FIELDS = {
    "subscription",
    "onboarding",
    "referral_code",
    "referrals_made",
    "referral_received",
}
LEGACY_TABLES = ("subscriptions", "onboarding", "referral")


class AdminUserFormTests(unittest.TestCase):
    def _scaffold(self):
        statements = []

        def execute(statement, *args, **kwargs):
            statements.append(str(statement).lower())
            result = MagicMock()
            result.scalars.return_value.all.return_value = []
            result.scalars.return_value.unique.return_value.all.return_value = []
            return result

        session = MagicMock()
        session.execute.side_effect = execute
        session.__enter__.return_value = session
        view = admin.UserAdmin
        previous = (getattr(view, "session_maker", None), getattr(view, "is_async", None))
        maker = MagicMock(return_value=session)
        maker.class_ = Session  # sqladmin asks whether the maker is async
        view.session_maker = maker
        view.is_async = False
        try:
            form = asyncio.run(view().scaffold_form())
        finally:
            view.session_maker, view.is_async = previous
        return set(form()._fields), statements

    def test_form_offers_no_legacy_relationship_and_reads_no_legacy_table(self):
        fields, statements = self._scaffold()
        self.assertFalse(fields & LEGACY_FIELDS, fields & LEGACY_FIELDS)
        self.assertIn("email", fields)
        for statement in statements:
            for table in LEGACY_TABLES:
                self.assertNotIn(table, statement)

    def test_details_show_no_legacy_relationship(self):
        shown = set(admin.UserAdmin()._details_prop_names)
        self.assertFalse(shown & LEGACY_FIELDS, shown & LEGACY_FIELDS)


if __name__ == "__main__":
    unittest.main()
