import base64
import io
import logging

import boto3
import pytest
from botocore.stub import Stubber

from handler import handle


@pytest.mark.parametrize(
    ("fields", "body", "message", "reply_to"),
    [
        (
            "name,company,email",
            b"name=Jos%C3%A9+Silva&company=Padaria+%26+Cia&email=jose%40example.com&cf-turnstile-response=solved",
            "Name: José Silva\nCompany: Padaria & Cia\nEmail: jose@example.com",
            ["jose@example.com"],
        ),
        (
            "name,whatsapp",
            b"name=Jos%C3%A9+Silva&whatsapp=%2811%29+98765-4321&cf-turnstile-response=solved",
            "Name: José Silva\nWhatsapp: (11) 98765-4321",
            [],
        ),
        (
            "name",
            b"name=Ana&coupon=FREE&cf-turnstile-response=solved",
            "Name: Ana",
            [],
        ),
        (
            "name,message",
            b"name=Ana&cf-turnstile-response=solved&message=" + b"a" * 4096,
            f"Name: Ana\nMessage: {'a' * 4096}",
            [],
        ),
    ],
    ids=[
        "reachable by email",
        "reachable by WhatsApp",
        "more than our fields",
        "long message",
    ],
)
def test_contact_form__submission__reaches_our_inbox_with_the_fields_we_ask_for(
    fields: str,
    body: bytes,
    message: str,
    reply_to: list[str],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # Given
    caplog.set_level(logging.INFO)
    monkeypatch.setenv("DOMAIN", "example.org")
    monkeypatch.setenv("FIELDS", fields)
    monkeypatch.setenv("PATTERNS", r'{"whatsapp": "\\(\\d{2}\\) \\d{5}-\\d{4}"}')
    monkeypatch.setenv("SENDER", "website@example.org")
    monkeypatch.setenv("RECIPIENT", "info@example.org")
    monkeypatch.setenv("TURNSTILE_SECRET", "secret")
    challenges = {
        b"secret=secret&response=solved": b'{"success": true, "hostname": "example.org"}'
    }
    monkeypatch.setattr(
        "handler.urlopen", lambda url, data, timeout: io.BytesIO(challenges[data])
    )
    ses = boto3.client("sesv2", region_name="us-east-1")
    monkeypatch.setattr("handler.boto3.client", lambda service: ses)
    mailbox = Stubber(ses)
    mailbox.add_response(
        "send_email",
        {"MessageId": "1"},
        {
            "FromEmailAddress": "website@example.org",
            "Destination": {"ToAddresses": ["info@example.org"]},
            "ReplyToAddresses": reply_to,
            "Content": {
                "Simple": {
                    "Subject": {"Data": "New contact from example.org"},
                    "Body": {"Text": {"Data": message, "Charset": "UTF-8"}},
                }
            },
        },
    )

    # When
    with mailbox:
        response = handle(
            {"body": base64.b64encode(body).decode(), "isBase64Encoded": True}, None
        )

    # Then
    assert response["statusCode"] == 200
    mailbox.assert_no_pending_responses()
    assert [
        record.message for record in caplog.records if record.name == "handler"
    ] == ["contact_form.sent"]


@pytest.mark.parametrize(
    ("body", "invalid_fields"),
    [
        (None, ["name", "whatsapp"]),
        ("name=+&whatsapp=", ["name", "whatsapp"]),
        ("coupon=FREE", ["name", "whatsapp"]),
        ("name=Ana", ["whatsapp"]),
        (f"name={'a' * 4097}&whatsapp=11987654321", ["name"]),
        ("name=Ana&whatsapp=https://spam.example", ["whatsapp"]),
    ],
    ids=[
        "empty",
        "blank fields",
        "none of our fields",
        "only some of our fields",
        "name too long",
        "not a phone number",
    ],
)
def test_contact_form__invalid_submission__is_refused_without_emailing_us(
    body: str | None,
    invalid_fields: list[str],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # Given
    caplog.set_level(logging.INFO)
    monkeypatch.setenv("FIELDS", "name,whatsapp")
    monkeypatch.setenv("PATTERNS", r'{"whatsapp": "\\d{11}"}')
    ses = boto3.client("sesv2", region_name="sa-east-1")
    monkeypatch.setattr("handler.boto3.client", lambda service: ses)

    # When
    with Stubber(ses):
        response = handle({"body": body, "isBase64Encoded": False}, None)

    # Then
    assert response["statusCode"] == 400
    assert [
        (record.message, record.__dict__["invalid_fields"])
        for record in caplog.records
        if record.name == "handler"
    ] == [("contact_form.refused", invalid_fields)]


@pytest.mark.parametrize(
    ("token", "verdict", "reasons"),
    [
        ("", None, ["missing-input-response"]),
        (
            "forged",
            b'{"success": false, "error-codes": ["invalid-input-response"]}',
            ["invalid-input-response"],
        ),
        (
            "borrowed",
            b'{"success": true, "hostname": "example.com", "error-codes": []}',
            ["other-hostname"],
        ),
    ],
    ids=["no challenge", "forged challenge", "challenge of another website"],
)
def test_contact_form__submission_by_a_bot__is_refused_without_emailing_us(
    token: str,
    verdict: bytes | None,
    reasons: list[str],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # Given
    caplog.set_level(logging.INFO)
    monkeypatch.setenv("DOMAIN", "example.org")
    monkeypatch.setenv("FIELDS", "name")
    monkeypatch.setenv("PATTERNS", "{}")
    monkeypatch.setenv("TURNSTILE_SECRET", "secret")
    monkeypatch.setattr(
        "handler.urlopen", lambda url, data, timeout: io.BytesIO(verdict)
    )
    ses = boto3.client("sesv2", region_name="us-east-1")
    monkeypatch.setattr("handler.boto3.client", lambda service: ses)

    # When
    with Stubber(ses):
        response = handle(
            {
                "body": f"name=Ana&cf-turnstile-response={token}",
                "isBase64Encoded": False,
            },
            None,
        )

    # Then
    assert response["statusCode"] == 403
    assert [
        (record.message, record.__dict__["reasons"])
        for record in caplog.records
        if record.name == "handler"
    ] == [("contact_form.bot_refused", reasons)]
