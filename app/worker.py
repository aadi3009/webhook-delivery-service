import asyncio
import logging

from app.delivery import deliver_once
from app.repositories import get_due_deliveries


logger = logging.getLogger(__name__)

WORKER_POLL_INTERVAL_SECONDS = 2
WORKER_BATCH_SIZE = 10


async def delivery_worker_loop():
    """
    Background worker loop.

    This worker periodically checks the database for deliveries
    that are due and attempts them one by one.
    """

    logger.info("Delivery worker started")

    while True:
        try:
            due_deliveries = get_due_deliveries(limit=WORKER_BATCH_SIZE)

            for delivery in due_deliveries:
                delivery_id = delivery["id"]

                logger.info("Attempting delivery_id=%s", delivery_id)

                result = deliver_once(delivery_id)

                logger.info(
                    "Delivery attempt result for delivery_id=%s: %s",
                    delivery_id,
                    result,
                )

        except Exception:
            logger.exception("Unexpected error in delivery worker loop")

        await asyncio.sleep(WORKER_POLL_INTERVAL_SECONDS)