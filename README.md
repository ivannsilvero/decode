# Decode

Chat conversation analyzer. Upload a WhatsApp or Instagram export and get back metrics on response times, message balance, tone, and communication patterns.

## Requirements

- Python 3.11+

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install fastapi uvicorn pydantic anthropic pandas python-multipart
```

## Run

```bash
source venv/bin/activate
uvicorn app.main:app --reload
```

API runs at `http://localhost:8000`
Swagger docs at `http://localhost:8000/docs`

## Export your chats

**WhatsApp:** Open chat → ⋮ → More → Export chat → Without media → upload the `.txt` file

**Instagram:** Settings → Your activity → Download your information → Messages → export as JSON *(coming soon)*
