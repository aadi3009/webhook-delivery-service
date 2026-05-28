def matches_filter(event_type: str, event_filter: str) -> bool:
    """
    Check whether an event type matches a subscription filter.

    Supported filters:
    - "*" matches every event
    - "order.*" matches "order.created", "order.cancelled", etc.
    - "order.created" matches only "order.created"
    """

    if event_filter == "*":
        return True

    if event_filter.endswith(".*"):
        prefix = event_filter[:-2]
        return event_type.startswith(prefix + ".")

    return event_type == event_filter