import base64
import logging
import os
from typing import NotRequired, TypedDict
from urllib.parse import parse_qs

import boto3

FIELDS = ("name", "company", "email")
MAX_FIELD_LENGTH = 256

logger = logging.getLogger(__name__)


class Request(TypedDict):
    body: NotRequired[str | None]
    isBase64Encoded: bool


class Response(TypedDict):
    statusCode: int
    body: str


def handle(event: Request, context: object) -> Response:
    """Email a contact form submission to us, with replies going to its author."""
    body = event.get("body") or ""
    if event["isBase64Encoded"]:
        body = base64.b64decode(body).decode(errors="replace")
    submitted = parse_qs(body)
    fields = {name: submitted.get(name, [""])[0].strip() for name in FIELDS}

    invalid = [
        name for name, value in fields.items() if not 0 < len(value) <= MAX_FIELD_LENGTH
    ]
    if invalid:
        logger.warning("contact_form.refused", extra={"invalid_fields": invalid})
        return {"statusCode": 400, "body": f"Invalid fields: {', '.join(invalid)}"}

    message = "\n".join(f"{name.title()}: {value}" for name, value in fields.items())
    boto3.client("sesv2").send_email(
        FromEmailAddress=os.environ["SENDER"],
        Destination={"ToAddresses": [os.environ["RECIPIENT"]]},
        ReplyToAddresses=[fields["email"]],
        Content={
            "Simple": {
                "Subject": {"Data": f"New contact from {os.environ['DOMAIN']}"},
                "Body": {"Text": {"Data": message, "Charset": "UTF-8"}},
            }
        },
    )
    logger.info("contact_form.sent")
    return {"statusCode": 200, "body": "Thank you! Your submission has been received!"}
