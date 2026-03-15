import base64
import json
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from langchain_core.tools import tool

from nexa.auth.google_oauth import get_google_credentials

GMAIL_SCOPES = ["https://mail.google.com/"]


def _extract_body(payload: dict) -> str:
    """Extract plain text body from a Gmail message payload."""
    if "parts" in payload:
        for part in payload["parts"]:
            if part["mimeType"] == "multipart/alternative":
                for subpart in part.get("parts", []):
                    if subpart["mimeType"] == "text/plain" and "data" in subpart.get("body", {}):
                        return base64.urlsafe_b64decode(subpart["body"]["data"]).decode("utf-8")
            elif part["mimeType"] == "text/plain" and "data" in part.get("body", {}):
                return base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8")
    elif "body" in payload and "data" in payload["body"]:
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8")
    return "(No text body available)"


def _get_header(headers: list[dict], name: str, default: str = "") -> str:
    """Extract a header value by name from Gmail headers."""
    return next(
        (h["value"] for h in headers if h["name"].lower() == name.lower()),
        default,
    )


def _get_email_details(service, msg_id: str) -> dict:
    """Fetch full details of a single email message."""
    message = service.users().messages().get(userId="me", id=msg_id, format="full").execute()
    payload = message["payload"]
    headers = payload.get("headers", [])

    body = _extract_body(payload)

    return {
        "subject": _get_header(headers, "Subject", "No subject"),
        "from": _get_header(headers, "From", "Unknown"),
        "to": _get_header(headers, "To", ""),
        "date": _get_header(headers, "Date", ""),
        "snippet": message.get("snippet", ""),
        "body_preview": body[:200],
        "starred": "STARRED" in message.get("labelIds", []),
    }


@tool
def check_mail(query: str) -> str:
    """Check the user's Gmail inbox for recent messages.

    Returns the last 10 emails with subject, sender, date, and preview.
    """
    creds = get_google_credentials(GMAIL_SCOPES, token_path="token_gmail_v1.json")

    try:
        service = build("gmail", "v1", credentials=creds)

        result = service.users().messages().list(
            userId="me", labelIds=["INBOX"], maxResults=10
        ).execute()

        messages = result.get("messages", [])
        if not messages:
            return "No messages found in inbox."

        emails = []
        for msg in messages:
            details = _get_email_details(service, msg["id"])
            emails.append(details)

        return json.dumps(emails, indent=2)

    except HttpError as error:
        return f"Gmail API error: {error}"


@tool
def send_mail(to: str, subject: str, body: str) -> str:
    """Send an email on behalf of the user.

    Args:
        to: Recipient email address.
        subject: Email subject line.
        body: Email body text.
    """
    creds = get_google_credentials(GMAIL_SCOPES, token_path="token_gmail_v1.json")

    try:
        service = build("gmail", "v1", credentials=creds)

        message = MIMEMultipart()
        message["to"] = to
        message["subject"] = subject
        message.attach(MIMEText(body, "plain"))

        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

        sent = service.users().messages().send(
            userId="me", body={"raw": raw_message}
        ).execute()

        return f"Email sent successfully to {to} (Message ID: {sent['id']})"

    except HttpError as error:
        return f"Gmail API error: {error}"
