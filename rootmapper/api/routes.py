"""API routes for RootMapper."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from rootmapper import __version__
from rootmapper.config import LLMProvider, get_settings
from rootmapper.data.loader import Ticket, TicketCorpus
from rootmapper.data.validator import validate_corpus
from rootmapper.extraction.parser import parse_extraction, Problem
from rootmapper.clustering.cluster import cluster_problems
from rootmapper.causal.discovery import discover_causal_edges
from rootmapper.impact.quantifier import find_root_causes

router = APIRouter()


class TicketPayload(BaseModel):
    id: str
    text: str
    timestamp: str | None = None


class AnalyzeRequest(BaseModel):
    tickets: list[TicketPayload]
    min_tickets: int = 5


class RootCauseResult(BaseModel):
    problem_type: str
    description: str
    downstream_count: int
    total_tickets: int
    avg_severity: float
    score: float


class AnalyzeResponse(BaseModel):
    status: str
    root_causes_found: int
    causal_edges_found: int
    results: list[RootCauseResult]


@router.get("/health")
def health():
    return {"status": "ok", "version": __version__}


@router.get("/providers")
def list_providers():
    return {"providers": [p.value for p in LLMProvider]}


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze_tickets(request: AnalyzeRequest):
    """Run root cause analysis on submitted tickets."""
    # Convert to Ticket objects
    tickets = []
    for tp in request.tickets:
        ts = datetime.fromisoformat(tp.timestamp) if tp.timestamp else datetime.now()
        tickets.append(Ticket(id=tp.id, text=tp.text, timestamp=ts))

    corpus = TicketCorpus(tickets=tickets, source_path="api")
    validation = validate_corpus(corpus, min_tickets=request.min_tickets)
    if not validation.is_valid:
        raise HTTPException(status_code=422, detail=validation.errors)

    # For API, we skip the LLM extraction and just use simple heuristic parsing
    # In production, you'd wire up the LLM adapter here
    problems: list[Problem] = []
    for ticket in corpus.tickets:
        if not ticket.text.strip():
            continue
        # Basic heuristic extraction for API (LLM extraction requires async handling)
        problems.append(Problem(
            problem_type="extracted",
            description=ticket.text[:100],
            severity=3,
            ticket_ids=[ticket.id],
            first_seen=ticket.timestamp,
        ))

    clustered = cluster_problems(problems)
    settings = get_settings()
    edges = discover_causal_edges(
        clustered,
        min_cooccurrence=settings.min_cooccurrence,
        min_confidence=settings.min_confidence,
    )
    root_causes = find_root_causes(clustered, edges)

    return AnalyzeResponse(
        status="success",
        root_causes_found=len(root_causes),
        causal_edges_found=len(edges),
        results=[
            RootCauseResult(
                problem_type=rc.problem.problem_type,
                description=rc.problem.description,
                downstream_count=len(rc.downstream_problems),
                total_tickets=rc.total_ticket_count,
                avg_severity=rc.avg_severity,
                score=rc.score,
            )
            for rc in root_causes[:10]
        ],
    )
