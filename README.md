# FluidAI
# Enterprise AI Assistant

A lightweight FastAPI service that answers natural-language questions and performs real business actions (employee lookup, ticket creation) through a single `/ask` endpoint. Built as part of an AI Solutions Engineer take-home challenge.

## Overview

The assistant accepts a plain-English question, classifies its intent, and either:
- Looks up an employee's details from a directory, or
- Creates a support/HR ticket with extracted details (employee, issue, priority)

If the request is incomplete or ambiguous, the system asks for clarification instead of guessing — this is the core engineering decision behind the project.

## Tech Stack

- **FastAPI** — API framework
- **Pydantic** — request/response validation
- **Uvicorn** — ASGI server
- **Anthropic Claude** (optional) — used only for ambiguous intent classification and fallback phrasing; the app works fully without it

## Project Structure

```
fluid_ai/
├── main.py              
├── requirements.txt         
├── README.md
└── tests/
    └── test_ask.py       # Automated tests for both required scenarios
```

## Getting Started

### 1. Clone and set up environment

```bash
git clone <your-repo-url>
cd ai_assistant
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. (Optional) Enable LLM-assisted intent classification

```bash
create .env
# then add your key inside .env
export ANTHROPIC_API_KEY=your_key_here
```

The app runs fully without this step — Claude is only used as an enhancement for ambiguous queries.

### 4. Run the server

```bash
uvicorn main:app --reload
```

Visit `http://localhost:8000/docs` for interactive Swagger docs.

## API Usage

**Endpoint:** `POST /ask`

**Request:**
```json
{ "question": "Create a ticket for John Mehta: laptop not turning on, high priority" }
```

**Response:**
```json
{
  "intent": "create_ticket",
  "action_taken": true,
  "response": "Ticket TCK-1001 created for John Mehta (priority: high). Our team will follow up shortly.",
  "data": {
    "ticket_id": "TCK-1001",
    "employee": "John Mehta",
    "issue": "laptop not turning on, high priority",
    "priority": "high",
    "status": "open",
    "created_at": "2026-07-04T11:22:04.225323"
  },
  "needs_clarification": false
}
```

**Ambiguous/incomplete example:**
```json
{ "question": "I need help with something for an employee" }
```
```json
{
  "intent": "get_employee_info",
  "action_taken": false,
  "response": "I can look up employee details, but I couldn't tell which employee you mean. Could you give me their full name?",
  "data": null,
  "needs_clarification": true
}
```

## Running Tests

```bash
python3 tests/test_ask.py
```

Covers:
1. A normal business query (ticket creation)
2. A challenging/ambiguous query (missing employee name)
3. Invalid input (empty/whitespace) → validation guardrail

## Design Tradeoff: Reliability vs. Sophistication

LLM usage is intentionally optional rather than load-bearing. Rule-based keyword matching and slot extraction handle the core scenarios reliably on their own.

- **Pro:** the system can't fail due to an API key issue, rate limit, or network blip.
- **Con:** it's less flexible with completely novel phrasings than a fully LLM-driven agent would be.

Given the project's scope, reliability was prioritized over handling every possible phrasing.

## Author

Rishika Deshmukh — Backend Software Engineer (Python, Django, DRF)
[LinkedIn](https://linkedin.com/in/rishika-deshmukh-558a2222a)
