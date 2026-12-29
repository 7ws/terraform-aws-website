import base64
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
            b"name=Jos%C3%A9+Silva&company=Padaria+%26+Cia&email=jose%40example.com",
            "Name: José Silva\nCompany: Padaria & Cia\nEmail: jose@example.com",
            ["jose@example.com"],
        ),
        (
            "name,whatsapp",
            b"name=Jos%C3%A9+Silva&whatsapp=%2811%29+98765-4321",
            "Name: José Silva\nWhatsapp: (11) 98765-4321",
            [],
        ),
        (
            "name,company,email",
            b"name=Ana&company=+&email=&coupon=FREE",
            "Name: Ana",
            [],
        ),
        (
            "name,message",
            b"name=Ana&message=" + b"a" * 4096,
            f"Name: Ana\nMessage: {'a' * 4096}",
            [],
        ),
    ],
    ids=[
        "reachable by email",
        "reachable by WhatsApp",
        "only some of our fields",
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
    monkeypatch.setenv("SENDER", "website@example.org")
    monkeypatch.setenv("RECIPIENT", "info@example.org")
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
    "body",
    [
        None,
        "name=+&company=",
        "coupon=FREE",
        f"name=Ana&message={'a' * 4097}",
    ],
    ids=["empty", "blank fields", "none of our fields", "message too long"],
)
def test_contact_form__invalid_submission__is_refused_without_emailing_us(
    body: str | None, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    # Given
    caplog.set_level(logging.INFO)
    monkeypatch.setenv("FIELDS", "name,company,email,message")
    ses = boto3.client("sesv2", region_name="sa-east-1")
    monkeypatch.setattr("handler.boto3.client", lambda service: ses)

    # When
    with Stubber(ses):
        response = handle({"body": body, "isBase64Encoded": False}, None)

    # Then
    assert response["statusCode"] == 400
    assert [
        record.message for record in caplog.records if record.name == "handler"
    ] == ["contact_form.refused"]
