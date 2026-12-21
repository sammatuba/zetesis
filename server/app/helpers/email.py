import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Union

import resend

logger = logging.getLogger(__name__)

RESEND_API_KEY = os.getenv("RESEND_API_KEY")

resend.api_key = RESEND_API_KEY

CLIENT_DOMAIN = os.getenv("CLIENT_DOMAIN", "http://localhost:3000")

SERVICE_NAME = "Zetesis"

# The sender and the reply address belong to whoever runs this instance, so they
# come from the environment and have no default. With no provider key or no
# sender, no email is sent.
MAIL_FROM_ADDRESS = os.getenv("MAIL_FROM_ADDRESS")
MAIL_REPLY_TO = os.getenv("MAIL_REPLY_TO")


def mail_enabled() -> bool:
    return bool(RESEND_API_KEY and MAIL_FROM_ADDRESS)


def _sender(name: str = SERVICE_NAME) -> str:
    return f"{name} <{MAIL_FROM_ADDRESS}>"


def _deliver(payload: dict) -> bool:
    """Send one email, or skip it when this instance has no sender."""
    if not mail_enabled():
        logger.info("Email not sent: no provider key or MAIL_FROM_ADDRESS is set.")
        return False
    if MAIL_REPLY_TO and "reply_to" not in payload:
        payload["reply_to"] = MAIL_REPLY_TO
    resend.Emails.send(payload)  # type: ignore
    return True


def load_email_template(template_name: str) -> str:
    """Load HTML email template from templates directory"""
    # Get the directory of the current file
    current_dir = Path(__file__).parent
    template_path = current_dir / "templates" / template_name

    try:
        with open(template_path, "r", encoding="utf-8") as file:
            return file.read()
    except FileNotFoundError:
        raise FileNotFoundError(
            f"Template {template_name} not found at {template_path}"
        )


def notify_converted_billing_interval(
    email: str,
    new_interval: str,
    name: Union[str, None] = None,
) -> None:
    """
    Notify user about their billing interval change.

    Args:
        email (str): The email address of the user.
        name (str): The name of the user.
        new_interval (str): The new billing interval (e.g., "yearly").
    """
    try:
        subject = f"{new_interval.zfill(1).capitalize()} Cycle Activated - Zetesis"
        payload = resend.Emails.SendParams = {  # type: ignore
            "from": _sender(),
            "to": [email],
            "subject": subject,
            "text": f"Hello {name},\n\nYour cycle has been successfully changed to {new_interval}. Thank you for your continued support for open research!\n\nZetesis Team",
        }

        _deliver(payload)

    except Exception as e:
        logger.error(f"Failed to notify billing interval change: {e}", exc_info=True)


def notify_billing_issue(email: str, issue: str, name: Union[str, None] = None) -> None:
    """
    Notify user about a billing issue.

    Args:
        email (str): The email address of the user.
        name (str): The name of the user.
        issue (str): The type of billing issue (e.g., "payment").
    """
    try:
        manage_url = f"{CLIENT_DOMAIN}/pricing"
        payload = resend.Emails.SendParams = {  # type: ignore
            "from": _sender(),
            "to": [email],
            "subject": "Zetesis - Fulfillment Issue Detected",
            "text": f"Hello {name},\n\nWe have detected an issue with your account. {issue}.\n\nVisit {manage_url} for assistance.\n\n- Zetesis",
        }

        _deliver(payload)

    except Exception as e:
        logger.error(f"Failed to notify billing issue: {e}", exc_info=True)


def send_subscription_welcome_email(
    email: str,
) -> None:
    """Send a welcome email to a new subscriber."""
    try:
        payload = resend.Emails.SendParams = {  # type: ignore
            "from": _sender(),
            "to": [email],
            "subject": "You're all set - Zetesis",
            "html": load_email_template("subscription_welcome.html"),
        }

        _deliver(payload)

    except Exception as e:
        logger.error(f"Failed to send subscription welcome email: {e}", exc_info=True)


def send_general_invite_email(
    to_email: str,
    from_name: str,
) -> bool:
    """
    Send a general invitation email using Resend.

    Args:
        to_email: Recipient email address
        from_name: Name of the person sending the invite

    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    try:
        signup_link = f"{CLIENT_DOMAIN}/login"
        subject = f"{from_name} invited you to join Zetesis"
        html_content = (
            load_email_template("general_invite.html")
            .replace("{{from_name}}", from_name)
            .replace("{{signup_link}}", signup_link)
        )

        payload = resend.Emails.SendParams = {  # type: ignore
            "from": _sender(),
            "to": to_email,
            "subject": subject,
            "html": html_content,
        }

        return _deliver(payload)

    except Exception as e:
        logger.error(f"Failed to send invite email to {to_email}: {e}", exc_info=True)
        return False


def send_project_invite_email(
    to_email: str,
    from_name: str,
    project_title: str,
) -> bool:
    """
    Send a project invitation email using Resend.

    Args:
        to_email: Recipient email address
        from_name: Name of the person sending the invite
        project_title: Title of the project

    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    try:
        invite_link = f"{CLIENT_DOMAIN}/projects?openInvites=true"
        subject = f"{from_name} invited you to collaborate on '{project_title}'"
        html_content = (
            load_email_template("project_invite.html")
            .replace("{{from_name}}", from_name)
            .replace("{{project_title}}", project_title)
            .replace("{{invite_link}}", invite_link)
        )

        payload = resend.Emails.SendParams = {  # type: ignore
            "from": _sender(),
            "to": to_email,
            "subject": subject,
            "html": html_content,
        }

        return _deliver(payload)

    except Exception as e:
        logger.error(f"Failed to send invite email to {to_email}: {e}", exc_info=True)
        return False


def send_confirmation_cancellation_email(
    to_email: str,
    name: Union[str, None] = None,
) -> bool:
    """
    Send a confirmation email when user has cancelled their paid subscription.

    Args:
        to_email: Recipient email address
        from_name: Name of the person cancelling the invite

    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    try:

        user_name_str = f", {name}" if name else ""

        subject = f"Sorry to see you go{user_name_str} - Zetesis"

        payload = resend.Emails.SendParams = {  # type: ignore
            "from": _sender(),
            "to": to_email,
            "subject": subject,
            "text": f"Hello{user_name_str},\n\nThis email is to confirm that your subscription has been successfully cancelled. We're sorry to see you go!\n\nIf you have any feedback or if there's anything we can do to improve your experience, please let us know.\n\nThank you for being a part of Zetesis.",
        }

        return _deliver(payload)

    except Exception as e:
        logger.error(f"Failed to send invite email to {to_email}: {e}", exc_info=True)
        return False


def send_referral_threshold_alert(
    referrer_email: str,
    referrer_id: str,
    pending_plus_available_cents: int,
) -> None:
    """Email admin when a single referrer's earnings cross the review threshold."""
    admin_email = os.getenv("ROOT_EMAIL")
    if not admin_email:
        logger.info("Referral threshold alert not sent: ROOT_EMAIL is not set.")
        return
    html = f"""
    <div style="font-family:sans-serif;max-width:700px;margin:0 auto;">
        <h2 style="color:#d35400;">Referral Review Threshold Crossed</h2>
        <p>
            <b>{referrer_email}</b> (id <code>{referrer_id}</code>) has accumulated
            <b>${pending_plus_available_cents / 100:.2f}</b> in referral credits.
        </p>
        <p>Worth a quick look at their recent referrals in the admin panel.</p>
    </div>
    """
    try:
        send_email(
            to_email=admin_email,
            subject=f"[Referral Review] {referrer_email} crossed ${pending_plus_available_cents / 100:.0f}",
            html_content=html,
            from_name=f"{SERVICE_NAME} Alerts",
        )
    except Exception as e:
        logger.error(f"Failed to send referral threshold alert: {e}", exc_info=True)


def send_referral_converted_email(
    to_email: str,
    referee_email: str,
    credit_cents: int,
    available_at: datetime,
) -> bool:
    """
    Notify a referrer that someone they referred has just upgraded. Credit is
    pending until `available_at`.
    """
    try:
        dollars = credit_cents / 100
        available_str = available_at.strftime("%B %d, %Y")
        text = (
            f"Hi,\n\n"
            f"Great news — {referee_email} just upgraded to Researcher using your "
            f"referral link. You've earned a ${dollars:.2f} credit toward your "
            f"Zetesis subscription.\n\n"
            f"Your credit will clear our 30-day hold on {available_str}, at which "
            f"point it'll be ready to apply against your next invoice.\n\n"
            f"Thanks for spreading the word!"
        )
        payload = resend.Emails.SendParams = {  # type: ignore
            "from": _sender(),
            "to": [to_email],
            "subject": f"Someone you referred just upgraded - ${dollars:.0f} credit pending",
            "text": text,
        }
        return _deliver(payload)
    except Exception as e:
        logger.error(f"Failed to send referral_converted email: {e}", exc_info=True)
        return False


def send_referral_credit_available_email(
    to_email: str,
    credit_cents: int,
) -> bool:
    """Notify a referrer that their pending credit has cleared the hold."""
    try:
        dollars = credit_cents / 100
        text = (
            f"Hi,\n\n"
            f"Your ${dollars:.2f} referral credit has cleared the 30-day hold "
            f"and is now ready to apply against your Zetesis subscription. "
            f"It'll come off your next invoice automatically — nothing else for "
            f"you to do.\n\n"
            f"If you haven't yet, you can keep sharing your link from the "
            f"account menu inside Zetesis. Give $6, get $6.\n\n"
            f"Thanks again!"
        )
        payload = resend.Emails.SendParams = {  # type: ignore
            "from": _sender(),
            "to": [to_email],
            "subject": f"Your ${dollars:.0f} referral credit is ready",
            "text": text,
        }
        return _deliver(payload)
    except Exception as e:
        logger.error(
            f"Failed to send referral_credit_available email: {e}", exc_info=True
        )
        return False


def send_data_table_complete_email(
    to_email: str,
    table_title: str,
    columns: list[str],
    row_count: int,
    project_name: str,
    project_id: str,
    result_id: str,
) -> bool:
    """
    Send an email notification when a data table extraction job completes.

    Args:
        to_email: Recipient email address
        table_title: Title of the data table
        columns: List of column names extracted
        row_count: Number of rows extracted
        project_name: Name of the project containing the data table
        project_id: ID of the project for constructing the view URL
        result_id: ID of the data table result for deep linking

    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    try:
        view_url = f"{CLIENT_DOMAIN}/projects/{project_id}/tables/{result_id}"
        subject = f"Data table ready: {table_title}"
        columns_str = ", ".join(columns)

        html_content = (
            load_email_template("data_table_complete.html")
            .replace("{{table_title}}", table_title)
            .replace("{{columns}}", columns_str)
            .replace("{{row_count}}", str(row_count))
            .replace("{{project_name}}", project_name)
            .replace("{{view_url}}", view_url)
        )

        payload = resend.Emails.SendParams = {  # type: ignore
            "from": _sender(),
            "to": to_email,
            "subject": subject,
            "html": html_content,
        }

        return _deliver(payload)

    except Exception as e:
        logger.error(
            f"Failed to send data table complete email to {to_email}: {e}",
            exc_info=True,
        )
        return False


def send_email(
    to_email: str,
    subject: str,
    html_content: str,
    text_content: str = "",
    from_name: str = SERVICE_NAME,
) -> bool:
    """
    Send a generic email using Resend.

    Args:
        to_email: Recipient email address
        subject: Email subject
        html_content: HTML content of the email
        text_content: Plain text content (optional)
        from_name: Sender name

    Returns:
        bool: True if email was sent, False if it failed or was skipped
    """
    try:
        payload = resend.Emails.SendParams = {  # type: ignore
            "from": _sender(from_name),
            "to": to_email,
            "subject": subject,
            "html": html_content,
        }

        # Add text content if provided
        if text_content:
            payload["text"] = text_content

        return _deliver(payload)

    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}", exc_info=True)
        return False
