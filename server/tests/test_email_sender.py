"""An instance sends email only when it has a provider key and its own sender."""

import unittest
from unittest.mock import patch

from app.helpers import email


class EmailSenderTests(unittest.TestCase):
    def test_no_sender_means_no_provider_call(self):
        with patch.object(email, "RESEND_API_KEY", "key"), patch.object(
            email, "MAIL_FROM_ADDRESS", None
        ), patch.object(email.resend.Emails, "send") as send:
            self.assertFalse(email.send_email("a@example.org", "s", "<p>b</p>"))
            self.assertFalse(
                email.send_project_invite_email("a@example.org", "Someone", "Title")
            )
            send.assert_not_called()

    def test_no_key_means_no_provider_call(self):
        with patch.object(email, "RESEND_API_KEY", None), patch.object(
            email, "MAIL_FROM_ADDRESS", "noreply@example.org"
        ), patch.object(email.resend.Emails, "send") as send:
            self.assertFalse(email.send_email("a@example.org", "s", "<p>b</p>"))
            send.assert_not_called()

    def test_sender_set_sends_once_from_that_address(self):
        with patch.object(email, "RESEND_API_KEY", "key"), patch.object(
            email, "MAIL_FROM_ADDRESS", "noreply@example.org"
        ), patch.object(email, "MAIL_REPLY_TO", "owner@example.org"), patch.object(
            email.resend.Emails, "send"
        ) as send:
            self.assertTrue(email.send_email("a@example.org", "s", "<p>b</p>"))
            send.assert_called_once()
            payload = send.call_args.args[0]
            self.assertEqual(payload["from"], "Zetesis <noreply@example.org>")
            self.assertEqual(payload["reply_to"], "owner@example.org")

    def test_every_remaining_email_goes_through_the_one_sender(self):
        with patch.object(email, "RESEND_API_KEY", "key"), patch.object(
            email, "MAIL_FROM_ADDRESS", "noreply@example.org"
        ), patch.object(email.resend.Emails, "send") as send:
            email.send_project_invite_email("a@example.org", "Someone", "Title")
            email.send_general_invite_email("a@example.org", "Someone")
            email.send_data_table_complete_email(
                "a@example.org", "T", ["c"], 1, "P", "pid", "rid"
            )
            self.assertEqual(send.call_count, 3)
            for call in send.call_args_list:
                self.assertEqual(call.args[0]["from"], "Zetesis <noreply@example.org>")

    def test_no_address_of_the_original_project_remains(self):
        import pathlib

        root = pathlib.Path(email.__file__).parent
        for path in [root / "email.py", *sorted((root / "templates").iterdir())]:
            text = path.read_text(encoding="utf-8")
            for needle in ("openpaper.ai", "khoj.dev", "Open Paper"):
                self.assertNotIn(needle, text, f"{needle} in {path.name}")


if __name__ == "__main__":
    unittest.main()
