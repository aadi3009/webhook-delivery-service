# AI Log

## 1. Understanding the assignment

I first used AI to break down the assignment into plain language because I was not fully comfortable with webhooks and delivery workers. The useful output was the explanation of subscriptions, event ingestion, fan-out, retries, and persistence. I kept the overall mental model, but avoided adding advanced distributed-system concepts that were outside the assignment scope.

## 2. Choosing the stack

I asked AI to suggest a practical stack for a small webhook delivery service. It suggested both Node.js and Python options. I chose Python with FastAPI and SQLite because the code would be easier for me to read, explain, and debug during the walkthrough. I rejected heavier options like Kafka, Redis, and Celery because the assignment explicitly allows a single-process service.

## 3. Database structure

I asked AI for a simple schema. The initial suggestion had subscriptions, events, and deliveries. I added a separate `delivery_attempts` table because I wanted the dashboard to show the actual attempt history, not just the latest status. This made the system easier to inspect and explain.

## 4. Event matching

I used AI to clarify how filters like `order.*` and `*` should work. I kept the matching logic intentionally small: exact match, prefix wildcard, and match-all. I rejected more complex pattern matching because it would add edge cases without improving the assignment.

## 5. Retry rules

I asked AI how webhook retries are usually handled. I kept the rule that 5xx, 408, 429, and network errors should retry, while most 4xx responses should fail. I used a simple fixed backoff schedule instead of a more complex exponential model so that the behaviour remains easy to test locally.

## 6. Payload signing

I asked AI how webhook payload signing is usually implemented. I kept the HMAC-SHA256 approach and added the signature as a request header. I rejected asymmetric signing and key rotation because those are more relevant for production systems and not necessary here.

## 7. Worker model

I used AI to compare worker options. It suggested an in-process loop, a thread-based worker, and queue-backed workers. I chose the in-process polling worker because it matched the assignment’s single-process expectation and was easiest to reason about. I added a simple claim step before delivery attempts to avoid obvious duplicate processing within the process.

## 8. Dashboard scope

I asked AI what dashboard features would be enough. I kept the event list, event detail page, delivery attempt table, subscription list, and manual retry. I rejected charts, filters, and frontend frameworks because they would take time away from the core delivery behaviour.

## 9. Documentation

I used AI to help structure the README and decisions file. I edited the wording to keep it specific to this implementation and removed generic claims that I would not be comfortable defending in a walkthrough.