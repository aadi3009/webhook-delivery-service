from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class SubscriptionCreate(BaseModel):
    target_url: HttpUrl
    secret: str | None = None
    event_filter: str = Field(default="*", min_length=1)


class EventCreate(BaseModel):
    type: str = Field(min_length=1)
    payload: dict[str, Any]