from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from app.database import init_db
from app.matching import matches_filter
from app.repositories import (
    create_delivery,
    create_event,
    create_subscription,
    get_deliveries_for_event,
    get_delivery_attempts_for_event,
    get_event,
    list_events,
    list_subscriptions,
    manually_retry_delivery,
)
from app.schemas import EventCreate, SubscriptionCreate
from app.delivery import deliver_once
import asyncio
from app.worker import delivery_worker_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Runs once when the application starts.

    We initialize the database and start the background delivery worker.
    """
    init_db()

    worker_task = asyncio.create_task(delivery_worker_loop())

    try:
        yield
    finally:
        worker_task.cancel()    

app = FastAPI(
    title="Webhook Delivery Service",
    lifespan=lifespan,
)

templates = Jinja2Templates(directory="app/templates")
@app.get("/")
def health_check():
    return {
        "message": "Webhook Delivery Service is running"
    }


@app.post("/subscriptions")
def create_subscription_endpoint(subscription: SubscriptionCreate):
    created_subscription = create_subscription(
        target_url=str(subscription.target_url),
        secret=subscription.secret,
        event_filter=subscription.event_filter,
    )

    return {
        "message": "Subscription created successfully",
        "subscription": created_subscription,
    }


@app.get("/subscriptions")
def list_subscriptions_endpoint():
    subscriptions = list_subscriptions()

    return {
        "subscriptions": subscriptions
    }


@app.post("/events")
def create_event_endpoint(event: EventCreate):
    created_event = create_event(
        event_type=event.type,
        payload=event.payload,
    )

    subscriptions = list_subscriptions()
    matching_subscriptions = []

    for subscription in subscriptions:
        if matches_filter(
            event_type=created_event["event_type"],
            event_filter=subscription["event_filter"],
        ):
            matching_subscriptions.append(subscription)

    created_deliveries = []

    for subscription in matching_subscriptions:
        delivery = create_delivery(
            event_id=created_event["id"],
            subscription_id=subscription["id"],
        )
        created_deliveries.append(delivery)

    return {
        "message": "Event accepted successfully",
        "event": created_event,
        "matching_subscriptions": len(matching_subscriptions),
        "deliveries_created": len(created_deliveries),
        "deliveries": created_deliveries,
    }


@app.get("/events")
def list_events_endpoint():
    events = list_events()

    return {
        "events": events
    }


@app.get("/events/{event_id}")
def get_event_endpoint(event_id: int):
    event = get_event(event_id)

    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")

    deliveries = get_deliveries_for_event(event_id)

    return {
        "event": event,
        "deliveries": deliveries,
    }

@app.post("/deliveries/{delivery_id}/attempt")
def attempt_delivery_endpoint(delivery_id: int):
    result = deliver_once(delivery_id)

    return result


@app.post("/test-receiver")
def test_receiver(payload: dict):
    return {
        "message": "Webhook received successfully",
        "received_payload": payload,
    }


@app.get("/dashboard")
def dashboard_home():
    return RedirectResponse(url="/dashboard/events", status_code=303)


@app.get("/dashboard/subscriptions")
def dashboard_subscriptions(request: Request):
    subscriptions = list_subscriptions()

    return templates.TemplateResponse(
        "subscriptions.html",
        {
            "request": request,
            "subscriptions": subscriptions,
        },
    )


@app.get("/dashboard/events")
def dashboard_events(request: Request):
    events = list_events()

    return templates.TemplateResponse(
        "events.html",
        {
            "request": request,
            "events": events,
        },
    )


@app.get("/dashboard/events/{event_id}")
def dashboard_event_detail(request: Request, event_id: int):
    event = get_event(event_id)

    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")

    deliveries = get_deliveries_for_event(event_id)
    attempts = get_delivery_attempts_for_event(event_id)

    return templates.TemplateResponse(
        "event_detail.html",
        {
            "request": request,
            "event": event,
            "deliveries": deliveries,
            "attempts": attempts,
        },
    )


@app.post("/dashboard/deliveries/{delivery_id}/retry")
def dashboard_retry_delivery(delivery_id: int, event_id: int):
    manually_retry_delivery(delivery_id)

    return RedirectResponse(
        url=f"/dashboard/events/{event_id}",
        status_code=303,
    )