# Webhook Delivery Service

A small webhook delivery service built for the engineering take-home assignment.

The service lets clients register webhook subscriptions, ingest events, create delivery jobs for matching subscriptions, deliver webhook requests, retry failures, persist state in SQLite, and inspect activity through a simple dashboard.

The focus is on a small system that actually works: persistence, retries, delivery status, attempt history, and manual retry.

---

## Tech Stack

- Python
- FastAPI
- SQLite
- Jinja2
- httpx
- pytest

I chose this stack because it is simple to run locally and keeps the core delivery logic easy to inspect during the walkthrough.

---

## How to Run

Create and activate a virtual environment:

```bash
python -m venv venv

powershell
.\venv\Scripts\Activate.ps1

#Install dependencies:

pip install -r requirements.txt

#Run the app:

python -m uvicorn app.main:app --reload

#Open API docs:

http://127.0.0.1:8000/docs

#Open dashboard:

http://127.0.0.1:8000/dashboard

