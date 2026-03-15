import base64
import json
from unittest.mock import MagicMock, patch
from email.mime.text import MIMEText

from nexa.tools.gmail import _extract_body, _get_header


class TestExtractBody:
    def test_plain_text_body(self):
        """Should extract plain text from a simple payload."""
        text = "Hello, world!"
        encoded = base64.urlsafe_b64encode(text.encode()).decode()
        payload = {"body": {"data": encoded}}

        assert _extract_body(payload) == text

    def test_multipart_plain(self):
        """Should extract plain text from multipart payload."""
        text = "Multipart body"
        encoded = base64.urlsafe_b64encode(text.encode()).decode()
        payload = {
            "parts": [
                {"mimeType": "text/plain", "body": {"data": encoded}},
                {"mimeType": "text/html", "body": {"data": encoded}},
            ]
        }

        assert _extract_body(payload) == text

    def test_no_body_available(self):
        """Should return fallback when no body data exists."""
        payload = {"parts": [{"mimeType": "image/png", "body": {}}]}

        assert _extract_body(payload) == "(No text body available)"


class TestGetHeader:
    def test_finds_header(self):
        headers = [
            {"name": "From", "value": "alice@example.com"},
            {"name": "Subject", "value": "Test"},
        ]
        assert _get_header(headers, "Subject") == "Test"

    def test_case_insensitive(self):
        headers = [{"name": "Content-Type", "value": "text/plain"}]
        assert _get_header(headers, "content-type") == "text/plain"

    def test_missing_header_returns_default(self):
        headers = [{"name": "From", "value": "alice@example.com"}]
        assert _get_header(headers, "Subject", "No subject") == "No subject"
