import base64
import json
import logging
import os
import re
from typing import NotRequired, TypedDict
from urllib.parse import parse_qsl, urlencode
from urllib.request import urlopen

import boto3

CHALLENGE_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
MAX_FIELD_LENGTH = 4096

logger = logging.getLogger(__name__)


class Request(TypedDict):
    body: NotRequired[str | None]
    isBase64Encoded: bool


class Response(TypedDict):
    statusCode: int
    body: str


def find_bot_reasons(token: str) -> list[str]:
    """Tell why Cloudflare does not vouch for a human on our website, or nothing if it does."""
    if not token:
        return ["missing-input-response"]
    answer = {"secret": os.environ["TURNSTILE_SECRET"], "response": token}
    with urlopen(CHALLENGE_URL, data=urlencode(answer).encode(), timeout=5) as response:
        verdict = json.load(response)
    if not verdict["success"]:
        return verdict.get("error-codes") or ["unexplained"]
    return [] if verdict["hostname"] == os.environ["DOMAIN"] else ["other-hostname"]


def handle(event: Request, context: object) -> Response:
    """Email a contact form submission to us, with replies going to its author's email, if asked for."""
    body = event.get("body") or ""
    if event["isBase64Encoded"]:
        body = base64.b64decode(body).decode(errors="replace")
    submitted = {name: value.strip() for name, value in parse_qsl(body)}
    fields = {name: submitted.get(name, "") for name in os.environ["FIELDS"].split(",")}

    patterns: dict[str, str] = json.loads(os.environ["PATTERNS"])
    invalid = [
        name
        for name, value in fields.items()
        if not 0 < len(value) <= MAX_FIELD_LENGTH
        or (name in patterns and not re.fullmatch(patterns[name], value))
    ]
    if invalid:
        logger.warning("contact_form.refused", extra={"invalid_fields": invalid})
        return {"statusCode": 400, "body": "Fields are missing or invalid"}

    bot_reasons = find_bot_reasons(submitted.get("cf-turnstile-response", ""))
    if bot_reasons:
        logger.warning("contact_form.bot_refused", extra={"reasons": bot_reasons})
        return {"statusCode": 403, "body": "Could not confirm you are human"}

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
