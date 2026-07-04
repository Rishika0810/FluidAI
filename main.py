

import os
import re
from datetime import datetime
from enum import Enum
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

app = FastAPI(title="Enterprise AI Assistant", version="1.0.0")


EMPLOYEES = {
    "john mehta": {"id": "E101", "role": "Recruiter", "department": "HR", "email": "john.mehta@company.com"},
    "priya singh": {"id": "E102", "role": "HR Manager", "department": "HR", "email": "priya.singh@company.com"},
    "arjun rao": {"id": "E103", "role": "Backend Engineer", "department": "Engineering", "email": "arjun.rao@company.com"},
}

TICKETS = []  
_ticket_counter = 1000



class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)

    @field_validator("question")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("question cannot be empty or whitespace-only")
        return v.strip()


class IntentType(str, Enum):
    GET_EMPLOYEE = "get_employee_info"
    CREATE_TICKET = "create_ticket"
    UNKNOWN = "unknown"


class AskResponse(BaseModel):
    intent: IntentType
    action_taken: bool
    response: str
    data: Optional[dict] = None
    needs_clarification: bool = False



def llm_available() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def call_llm(prompt: str) -> Optional[str]:

    if not llm_available():
        return None
    try:
        import anthropic 
        client = anthropic.Anthropic()
        msg = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}],
        )
        return msg.content[0].text.strip()
    except Exception:
  
        return None


def parse_intent(question: str) -> IntentType:
    q = question.lower()
    ticket_signals = ["ticket", "issue", "not working", "broken", "report a problem", "raise a request"]
    employee_signals = ["employee", "details for", "info for", "who is", "look up", "lookup", "find employee"]

    if any(s in q for s in ticket_signals):
        return IntentType.CREATE_TICKET
    if any(s in q for s in employee_signals):
        return IntentType.GET_EMPLOYEE

    if llm_available():
        llm_guess = call_llm(
            f"Classify this request into exactly one word: 'ticket', 'employee', or 'unknown'.\n"
            f"Request: {question}\nAnswer with one word only."
        )
        if llm_guess:
            g = llm_guess.lower()
            if "ticket" in g:
                return IntentType.CREATE_TICKET
            if "employee" in g:
                return IntentType.GET_EMPLOYEE

    return IntentType.UNKNOWN


def extract_employee_name(question: str) -> Optional[str]:
    q = question.lower()
    for name in EMPLOYEES:
        if name in q:
            return name
    match = re.search(r"for ([a-z]+ [a-z]+)", q)
    if match and match.group(1) in EMPLOYEES:
        return match.group(1)
    return None


def extract_ticket_details(question: str):

    q = question.lower()
    employee_name = extract_employee_name(question)

    priority = "medium"
    if any(w in q for w in ["urgent", "high priority", "asap", "critical"]):
        priority = "high"
    elif any(w in q for w in ["low priority", "whenever", "no rush"]):
        priority = "low"

    issue = None
    if ":" in question:
        issue = question.split(":", 1)[1].strip()
    elif len(question.split()) > 6:
        issue = question.strip()

    return employee_name, issue, priority


def action_get_employee(question: str) -> AskResponse:
    name = extract_employee_name(question)
    if not name:
        return AskResponse(
            intent=IntentType.GET_EMPLOYEE,
            action_taken=False,
            needs_clarification=True,
            response=(
                "I can look up employee details, but I couldn't tell which employee you mean. "
                "Could you give me their full name? (e.g. 'Get details for John Mehta')"
            ),
        )

    record = EMPLOYEES.get(name)
    if not record:
        return AskResponse(
            intent=IntentType.GET_EMPLOYEE,
            action_taken=False,
            response=f"I couldn't find an employee named '{name.title()}' in the directory.",
        )

    return AskResponse(
        intent=IntentType.GET_EMPLOYEE,
        action_taken=True,
        response=(
            f"{name.title()} — {record['role']} in {record['department']}. "
            f"Employee ID: {record['id']}, Email: {record['email']}."
        ),
        data=record,
    )


def action_create_ticket(question: str) -> AskResponse:
    global _ticket_counter
    employee_name, issue, priority = extract_ticket_details(question)

    missing = []
    if not employee_name:
        missing.append("employee name")
    if not issue:
        missing.append("a description of the issue")

    if missing:
        return AskResponse(
            intent=IntentType.CREATE_TICKET,
            action_taken=False,
            needs_clarification=True,
            response=(
                "I can raise a ticket, but I still need "
                + " and ".join(missing)
                + ". For example: 'Create a ticket for John Mehta: laptop not turning on, high priority'."
            ),
        )

    _ticket_counter += 1
    ticket = {
        "ticket_id": f"TCK-{_ticket_counter}",
        "employee": employee_name.title(),
        "issue": issue,
        "priority": priority,
        "status": "open",
        "created_at": datetime.utcnow().isoformat(),
    }
    TICKETS.append(ticket)

    return AskResponse(
        intent=IntentType.CREATE_TICKET,
        action_taken=True,
        response=(
            f"Ticket {ticket['ticket_id']} created for {ticket['employee']} "
            f"(priority: {priority}). Our team will follow up shortly."
        ),
        data=ticket,
    )


def action_unknown(question: str) -> AskResponse:

    llm_answer = call_llm(
        f"You are an enterprise assistant that can (1) look up employee info and "
        f"(2) create support tickets. A user asked something outside that scope: "
        f"'{question}'. Politely explain you can't do that yet and mention what you CAN do, in 2 sentences."
    )
    if llm_answer:
        return AskResponse(intent=IntentType.UNKNOWN, action_taken=False, response=llm_answer)

    return AskResponse(
        intent=IntentType.UNKNOWN,
        action_taken=False,
        needs_clarification=True,
        response=(
            "I'm not sure what you're asking. Right now I can (1) look up employee "
            "details, or (2) create a support ticket. Could you rephrase your question?"
        ),
    )




@app.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest):
    try:
        intent = parse_intent(payload.question)
    except Exception as e:
     
        raise HTTPException(status_code=500, detail=f"Failed to process question: {e}")

    if intent == IntentType.GET_EMPLOYEE:
        return action_get_employee(payload.question)
    if intent == IntentType.CREATE_TICKET:
        return action_create_ticket(payload.question)
    return action_unknown(payload.question)




@app.get("/")
def root():
    return {
        "status": "ok",
        "llm_enabled": llm_available(),
        "endpoints": {"ask": "POST /ask {'question': str}"},
    }