"""LLM prompts for problem extraction and fix recommendation."""

from __future__ import annotations

EXTRACTION_SYSTEM_PROMPT = """You are a senior product engineer analyzing customer support tickets.
Your job is to extract structured problem information from unstructured ticket text.
Be specific, not vague. Use lowercase_snake_case for problem types.
Always respond with valid JSON only."""

EXTRACTION_USER_PROMPT = """Analyze this support ticket and extract structured information.

Ticket:
{ticket_text}

Extract:
1. problem_type — a short snake_case label (e.g. payment_error, login_issue, ui_confusion, data_loss, performance, feature_request, account_locked, other)
2. description — one sentence summary of the problem
3. severity — integer 1 (minor annoyance) to 5 (critical blocker)
4. prior_problems — list of problem_type strings the user mentions experiencing before this one (empty list if none)

Output ONLY valid JSON:
{{
  "problem_type": "...",
  "description": "...",
  "severity": 3,
  "prior_problems": []
}}"""

FIX_SYSTEM_PROMPT = """You are a senior product engineer suggesting fixes for root cause problems.
Be specific and actionable. Reference the causal chain when explaining why this fix matters."""

FIX_USER_PROMPT = """A root cause analysis found this problem is the upstream cause of {downstream_count} downstream issues, impacting {ticket_count} total tickets.

Root Problem: {problem_type}
Description: {description}
Downstream problems: {downstream_list}

Suggest a specific, actionable fix in 1-2 sentences. Focus on eliminating the root cause, not treating symptoms."""


def format_extraction_prompt(ticket_text: str) -> str:
    return EXTRACTION_USER_PROMPT.format(ticket_text=ticket_text)


def format_fix_prompt(
    problem_type: str,
    description: str,
    downstream_list: str,
    downstream_count: int,
    ticket_count: int,
) -> str:
    return FIX_USER_PROMPT.format(
        problem_type=problem_type,
        description=description,
        downstream_list=downstream_list,
        downstream_count=downstream_count,
        ticket_count=ticket_count,
    )
