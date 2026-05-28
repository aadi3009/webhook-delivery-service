import hashlib
import hmac


def create_signature(secret: str, payload_body: str) -> str:
    """
    Create an HMAC-SHA256 signature for the webhook payload.

    The receiver can use the same secret and payload body
    to calculate the signature again and verify authenticity.
    """

    signature = hmac.new(
        key=secret.encode("utf-8"),
        msg=payload_body.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).hexdigest()

    return f"sha256={signature}"