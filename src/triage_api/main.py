"""FastAPI application."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from triage_api import __version__
from triage_api.classifier import Area, Priority, classify
from triage_api.db import Ticket, get_session, init_db
from triage_api.schemas import ClassificationOut, StatsOut, TicketIn, TicketOut


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(title="Ticket Triage API", version=__version__, lifespan=lifespan)

SessionDep = Annotated[Session, Depends(get_session)]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@app.post("/classify", response_model=ClassificationOut)
def classify_only(ticket: TicketIn) -> ClassificationOut:
    """Classify a ticket without storing it."""
    result = classify(ticket.title, ticket.description)
    return ClassificationOut(**result.__dict__)


@app.post("/tickets", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
def create_ticket(ticket: TicketIn, session: SessionDep) -> Ticket:
    result = classify(ticket.title, ticket.description)
    row = Ticket(
        title=ticket.title,
        description=ticket.description,
        area=result.area,
        priority=result.priority,
        confidence=result.confidence,
        matched_keywords=",".join(result.matched_keywords),
    )
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


@app.get("/tickets", response_model=list[TicketOut])
def list_tickets(
    session: SessionDep,
    area: Area | None = None,
    priority: Priority | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Ticket]:
    query = select(Ticket).order_by(Ticket.id.desc())
    if area is not None:
        query = query.where(Ticket.area == area)
    if priority is not None:
        query = query.where(Ticket.priority == priority)
    return list(session.scalars(query.limit(limit).offset(offset)))


@app.get("/tickets/{ticket_id}", response_model=TicketOut)
def get_ticket(ticket_id: int, session: SessionDep) -> Ticket:
    ticket = session.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@app.get("/stats", response_model=StatsOut)
def stats(session: SessionDep) -> StatsOut:
    by_area = dict(session.execute(select(Ticket.area, func.count()).group_by(Ticket.area)).all())
    by_priority = dict(
        session.execute(select(Ticket.priority, func.count()).group_by(Ticket.priority)).all()
    )
    return StatsOut(total=sum(by_area.values()), by_area=by_area, by_priority=by_priority)
