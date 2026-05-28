# Decisions

## Storage

I used SQLite because the assignment needs persistence across restarts, but does not require production infrastructure. SQLite keeps the project easy to run with one local command and is enough for a single-process service. I considered in-memory storage, but rejected it because events and delivery attempts would be lost after restart. I also considered Postgres, but it would add setup overhead without improving the core assignment demonstration.

## Concurrency / Worker Model

I used a single in-process background worker. It polls the database for due deliveries and attempts them one by one. This keeps the worker behaviour easy to inspect and fits the assignment constraint of not building a distributed system. I considered Celery, Redis queues, and separate worker processes, but they felt too heavy for the expected scope. The current approach is not meant for high throughput, but it clearly demonstrates durable delivery and retry behaviour.

## Retry Policy

I used a maximum of 5 attempts with fixed backoff intervals of 10, 30, 60, 120, and 300 seconds. Network errors, 408, 429, and 5xx responses are treated as retryable. Most other 4xx responses are marked as failed because they usually indicate a bad URL, bad request, or permission issue that retrying will not fix. With more time, I would add jitter and per-subscriber rate limits to reduce retry spikes.

## Payload Signing

If a subscription has a secret, the service signs the JSON webhook body using HMAC-SHA256 and sends it in the `X-Webhook-Signature` header. I chose this because it is simple, common in webhook systems, and easy for subscribers to verify. I considered skipping signing because it is optional, but included it because it adds useful security without much complexity.

## Dashboard Scope

I kept the dashboard intentionally plain. It shows subscriptions, recent events, event details, delivery status, attempt history, and a manual retry button. I avoided charts, search, filters, and heavy styling because the assignment is mainly about correctness and design judgement, not frontend polish. The dashboard is meant to make the system state visible during review.