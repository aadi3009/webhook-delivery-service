MAX_ATTEMPTS = 5
BACKOFF_SECONDS = [10, 30, 60, 120, 300]


def is_retryable_status_code(status_code: int | None) -> bool:
    """
    Decide whether an HTTP response status should be retried.

    Retry:
    - No status code, usually network error
    - 408 request timeout
    - 429 too many requests
    - 5xx server errors

    Do not retry:
    - Most 4xx client errors
    """

    if status_code is None:
        return True

    if status_code in (408, 429):
        return True

    if 500 <= status_code <= 599:
        return True

    return False


def get_backoff_seconds(attempt_count: int) -> int:
    """
    Return the wait time before the next retry.

    attempt_count is the number of attempts already made.
    Example:
    - after attempt 1, wait 10 seconds
    - after attempt 2, wait 30 seconds
    """

    index = max(0, attempt_count - 1)

    if index >= len(BACKOFF_SECONDS):
        return BACKOFF_SECONDS[-1]

    return BACKOFF_SECONDS[index]


def has_attempts_remaining(attempt_count: int) -> bool:
    """
    Return True if we can still try again.
    """

    return attempt_count < MAX_ATTEMPTS