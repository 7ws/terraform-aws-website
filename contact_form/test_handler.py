import base64
import logging

import boto3
import pytest
from botocore.stub import Stubber

from handler import handle


def test_contact_form__complete_submission__reaches_our_inbox(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    # Given
    caplog.set_level(logging.INFO)
    monkeypatch.setenv("DOMAIN", "example.org")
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
            "ReplyToAddresses": ["jose@example.com"],
            "Content": {
                "Simple": {
                    "Subject": {"Data": "New contact from example.org"},
                    "Body": {
                        "Text": {
                            "Data": "Name: José Silva\nCompany: Padaria & Cia\nEmail: jose@example.com",
                            "Charset": "UTF-8",
                        }
                    },
                }
            },
        },
    )
    body = b"name=Jos%C3%A9+Silva&company=Padaria+%26+Cia&email=jose%40example.com"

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
        "name=Ana&company=Acme",
        "name=Ana&company=+&email=ana%40example.com",
        f"name={'a' * 257}&company=Acme&email=ana%40example.com",
    ],
    ids=["empty", "missing email", "blank company", "name too long"],
)
def test_contact_form__invalid_submission__is_refused_without_emailing_us(
    body: str | None, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    # Given
    caplog.set_level(logging.INFO)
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
