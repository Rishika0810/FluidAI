
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def pretty(label, response):
    print(f"\n=== {label} ===")
    print(f"Status: {response.status_code}")
    print(json.dumps(response.json(), indent=2))


if __name__ == "__main__":
    r1 = client.post(
        "/ask",
        json={"question": "Create a ticket for John Mehta: laptop not turning on, high priority"},
    )
    pretty("TEST 1: Normal query (create ticket)", r1)

    r2 = client.post(
        "/ask",
        json={"question": "I need help with something for an employee"},
    )
    pretty("TEST 2: Challenging query (ambiguous, missing details)", r2)

    r3 = client.post("/ask", json={"question": "   "})
    pretty("TEST 3 (bonus): Invalid input (empty/whitespace)", r3)
