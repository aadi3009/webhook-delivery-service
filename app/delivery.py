import json

import httpx

from app.repositories import (
    get_delivery_context,
    mark_delivery_delivered,
    mark_delivery_failed,
    mark_delivery_in_progress,
    record_delivery_attempt,
    schedule_delivery_retry,
)
from app.retry import (
    get_backoff_seconds,
    has_attempts_remaining,
    is_retryable_status_code,
)
from app.signing import create_signature


REQUEST_TIMEOUT_SECONDS = 5


def build_webhook_body(context: dict) -> dict:
    """
    Build the JSON body sent to the subscriber URL.
    """

    return {
        "event_id": context["event_id"],
        "delivery_id": context["delivery_id"],
        "type": context["event_type"],
        "payload": context["payload"],
    }


def deliver_once(delivery_id: int):
    """
    Attempt to deliver one webhook delivery.

    This function:
    - loads event and subscription details
    - sends HTTP POST to target URL
    - records the attempt
    - updates delivery status
    """

    context = get_delivery_context(delivery_id)

    if context is None:
        return {
            "delivery_id": delivery_id,
            "status": "not_found",
        }

    claimed = mark_delivery_in_progress(delivery_id)

    if not claimed:
        return {
            "delivery_id": delivery_id,
            "status": "already_claimed_or_not_due",
        }

    next_attempt_number = context["attempt_count"] + 1

    webhook_body = build_webhook_body(context)
    webhook_body_text = json.dumps(webhook_body, separators=(",", ":"), sort_keys=True)

    headers = {
        "Content-Type": "application/json",
        "X-Webhook-Event-Id": str(context["event_id"]),
        "X-Webhook-Event-Type": context["event_type"],
        "X-Webhook-Delivery-Id": str(context["delivery_id"]),
    }

    if context["secret"]:
        headers["X-Webhook-Signature"] = create_signature(
            secret=context["secret"],
            payload_body=webhook_body_text,
        )

    status_code = None
    error = None
    success = False

    try:
        response = httpx.post(
            context["target_url"],
            content=webhook_body_text,
            headers=headers,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )

        status_code = response.status_code
        success = 200 <= status_code <= 299

    except httpx.RequestError as exc:
        error = str(exc)
        success = False

    record_delivery_attempt(
        delivery_id=delivery_id,
        attempt_number=next_attempt_number,
        status_code=status_code,
        success=success,
        error=error,
    )

    if success:
        mark_delivery_delivered(
            delivery_id=delivery_id,
            attempt_count=next_attempt_number,
            status_code=status_code,
        )

        return {
            "delivery_id": delivery_id,
            "status": "delivered",
            "status_code": status_code,
            "attempt_number": next_attempt_number,
        }

    retryable = is_retryable_status_code(status_code)

    if retryable and has_attempts_remaining(next_attempt_number):
        backoff_seconds = get_backoff_seconds(next_attempt_number)

        schedule_delivery_retry(
            delivery_id=delivery_id,
            attempt_count=next_attempt_number,
            status_code=status_code,
            error=error or f"HTTP {status_code}",
            backoff_seconds=backoff_seconds,
        )

        return {
            "delivery_id": delivery_id,
            "status": "retrying",
            "status_code": status_code,
            "attempt_number": next_attempt_number,
            "next_retry_in_seconds": backoff_seconds,
        }

    mark_delivery_failed(
        delivery_id=delivery_id,
        attempt_count=next_attempt_number,
        status_code=status_code,
        error=error or f"HTTP {status_code}",
    )

    return {
        "delivery_id": delivery_id,
        "status": "failed",
        "status_code": status_code,
        "attempt_number": next_attempt_number,
    }