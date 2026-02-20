"""Synthetic ticket data for testing."""

from __future__ import annotations

from datetime import datetime, timedelta


def generate_causal_chain_tickets() -> list[dict]:
    """
    Generate tickets with a known causal chain: A → B → C
    
    Chain: confusing_error → user_retries → account_locked → cant_find_refund
    
    Expected root cause: confusing_error (eliminates all downstream tickets).
    """
    t0 = datetime(2025, 1, 1, 10, 0, 0)
    
    tickets = [
        # Phase 1: confusing_error appears
        {
            "ticket_id": "T001",
            "timestamp": t0.isoformat(),
            "text": "I tried to pay but got a weird error that says 'transaction failed'. My card works fine everywhere else. Very confusing error message.",
            "user_id": "U001",
            "severity": 3,
        },
        {
            "ticket_id": "T002",
            "timestamp": (t0 + timedelta(hours=2)).isoformat(),
            "text": "Payment error says 'invalid card' but I just used it at the store. The error message is really confusing and doesn't explain what went wrong.",
            "user_id": "U002",
            "severity": 3,
        },
        {
            "ticket_id": "T003",
            "timestamp": (t0 + timedelta(hours=5)).isoformat(),
            "text": "Got a confusing payment error. Doesn't tell me if it's my card or your system. Very frustrating.",
            "user_id": "U003",
            "severity": 4,
        },
        {
            "ticket_id": "T004",
            "timestamp": (t0 + timedelta(hours=8)).isoformat(),
            "text": "Confusing error when trying to pay. Says 'failed' but no details. Tried multiple times.",
            "user_id": "U004",
            "severity": 3,
        },

        # Phase 2: user_retries (users try again incorrectly)
        {
            "ticket_id": "T005",
            "timestamp": (t0 + timedelta(days=1)).isoformat(),
            "text": "After the confusing payment error, I tried paying again and again. Now I have 5 pending charges on my card. Why does retrying cause duplicate charges?",
            "user_id": "U001",
            "severity": 4,
        },
        {
            "ticket_id": "T006",
            "timestamp": (t0 + timedelta(days=1, hours=3)).isoformat(),
            "text": "I kept retrying payment because the error was unclear. Now I see multiple charges. The retry caused duplicate transactions.",
            "user_id": "U002",
            "severity": 4,
        },
        {
            "ticket_id": "T007",
            "timestamp": (t0 + timedelta(days=1, hours=6)).isoformat(),
            "text": "Retried my payment after the confusing error and now have duplicate charges. Please help.",
            "user_id": "U003",
            "severity": 4,
        },

        # Phase 3: account_locked (retry triggers security)
        {
            "ticket_id": "T008",
            "timestamp": (t0 + timedelta(days=2)).isoformat(),
            "text": "My account got locked! I think it's because I tried to pay too many times after the error. Now I can't even log in.",
            "user_id": "U001",
            "severity": 5,
        },
        {
            "ticket_id": "T009",
            "timestamp": (t0 + timedelta(days=2, hours=4)).isoformat(),
            "text": "Account locked after multiple payment retries. The security system flagged me as suspicious. I was just trying to pay!",
            "user_id": "U002",
            "severity": 5,
        },
        {
            "ticket_id": "T010",
            "timestamp": (t0 + timedelta(days=2, hours=6)).isoformat(),
            "text": "Locked out of my account. Too many retries triggered a lock after the payment errors.",
            "user_id": "U004",
            "severity": 5,
        },

        # Phase 4: cant_find_refund (locked users can't refund)
        {
            "ticket_id": "T011",
            "timestamp": (t0 + timedelta(days=3)).isoformat(),
            "text": "My account is locked AND I have duplicate charges. I can't find the refund button because I'm locked out. Need help getting refund.",
            "user_id": "U001",
            "severity": 5,
        },
        {
            "ticket_id": "T012",
            "timestamp": (t0 + timedelta(days=3, hours=2)).isoformat(),
            "text": "Can't find refund option. Account is locked so I can't access my transaction history. Need duplicate charge refund.",
            "user_id": "U002",
            "severity": 5,
        },

        # Unrelated tickets (noise)
        {
            "ticket_id": "T013",
            "timestamp": (t0 + timedelta(days=1)).isoformat(),
            "text": "The mobile app is really slow when searching for products. Takes 10 seconds to load results.",
            "user_id": "U005",
            "severity": 2,
        },
        {
            "ticket_id": "T014",
            "timestamp": (t0 + timedelta(days=2)).isoformat(),
            "text": "Search performance on mobile is terrible. Very slow loading.",
            "user_id": "U006",
            "severity": 2,
        },
        {
            "ticket_id": "T015",
            "timestamp": (t0 + timedelta(days=2)).isoformat(),
            "text": "How do I change my notification settings? Can't find it in the menu.",
            "user_id": "U007",
            "severity": 1,
        },
    ]
    
    return tickets


def generate_simple_tickets() -> list[dict]:
    """Simple 3-ticket dataset for basic tests."""
    t0 = datetime(2025, 3, 1)
    return [
        {"ticket_id": "S001", "timestamp": t0.isoformat(), "text": "Login keeps failing with wrong password error."},
        {"ticket_id": "S002", "timestamp": (t0 + timedelta(days=1)).isoformat(), "text": "Can't log in. Password reset doesn't work."},
        {"ticket_id": "S003", "timestamp": (t0 + timedelta(days=2)).isoformat(), "text": "After login failure, my account got locked. Need to reset."},
    ]
