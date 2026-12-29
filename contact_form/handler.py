import base64
import logging
import os
from typing import NotRequired, TypedDict
from urllib.parse import parse_qsl

import boto3

MAX_FIELD_LENGTH = 4096

logger = logging.getLogger(__name__)


class Request(TypedDict):
    body: NotRequired[str | None]
    isBase64Encoded: bool


class Response(TypedDict):
    statusCode: int
    body: str


def handle(event: Request, context: object) -> Response:
    """Email a contact form submission to us, with replies going to its author's email, if asked for."""
    body = event.get("body") or ""
    if event["isBase64Encoded"]:
        body = base64.b64decode(body).decode(errors="replace")
    submitted = {name: value.strip() for name, value in parse_qsl(body)}
    fields = {
        name: submitted[name]
        for name in os.environ["FIELDS"].split(",")
        if submitted.get(name)
    }

    too_long = [name for name, value in fields.items() if len(value) > MAX_FIELD_LENGTH]
    if too_long or not fields:
        logger.warning("contact_form.refused", extra={"too_long_fields": too_long})
        return {"statusCode": 400, "body": "Fields are missing or too long"}

    message = "\n".join(f"{name.title()}: {value}" for name, value in fields.items())
    boto3.client("sesv2").send_email(
        FromEmailAddress=os.environ["SENDER"],
        Destination={"ToAddresses": [os.environ["RECIPIENT"]]},
        ReplyToAddresses=[fields["email"]] if "email" in fields else [],
        Content={
            "Simple": {
                "Subject": {"Data": f"New contact from {os.environ['DOMAIN']}"},
                "Body": {"Text": {"Data": message, "Charset": "UTF-8"}},
            }
        },
    )
    logger.info("contact_form.sent")
    return {"statusCode": 200, "body": "Thank you! Your submission has been received!"}
